from __future__ import annotations

import json
import shutil
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from sysmlc.sysml.foreign_artifact.base import ForeignArtifact
from sysmlc.sysml.loading import load_model
from sysmlc_models.scenarios import SCENARIOS
from sysmlc_models.sm_examples import SM_EXAMPLES_DIR
from sysmlc_models.validation import Entry, Scenario

from sysmlc_rosetta.builder import build_program
from sysmlc_rosetta.targets.c import CTarget
from sysmlc_rosetta.targets.python import PythonTarget
from sysmlc_rosetta.targets.uc import UcTarget
from tests.conftest import FIXTURES_DIR
from tests.test_lf_harness import execute_program

if TYPE_CHECKING:
    from pathlib import Path

    import syside

    from sysmlc_rosetta.targets.base import LfTarget

pytestmark = pytest.mark.lf


_ROOT_SCENARIO = Scenario(
    "root-calculations",
    "root-calculations",
    "RootCalculations::Machine",
    16000,
    (
        Entry(0, "setup"),
        Entry(10000, "waiting"),
        Entry(15000, "checking"),
        Entry(15000, "passed"),
    ),
    attributes=(
        ("initialResult", 19),
        ("doubledResult", 38),
        ("entryResult", 19),
        ("exitResult", 11),
        ("effectResult", 17),
        ("namedResult", 52),
        ("constantResult", 24),
    ),
)


_EXTERNAL_SCENARIO = Scenario(
    "external",
    "sm-examples/native-calculations",
    "NativeCalculations::Backed",
    1000000,
    (Entry(0, "waiting"), Entry(999000, "passed")),
    attributes=(
        ("supplied", 999),
        ("associated", 702),
        ("nested", 999),
        ("projected", 999),
    ),
)


def _root_model(tmp_path: Path) -> syside.Model:
    model_dir = tmp_path / "model"
    shutil.copytree(FIXTURES_DIR / "root-calculations", model_dir)
    shutil.copyfile(
        SM_EXAMPLES_DIR / "native-calculations" / "calculations.sysml",
        model_dir / "shared-calculations.sysml",
    )
    return load_model(model_dir)


@pytest.mark.parametrize(
    ("scenario", "target_type"),
    [
        pytest.param(s, target, id=f"{s.name}-{target.__name__}")
        for s in SCENARIOS
        if s.name == "calculation-payload"
        for target in (CTarget, UcTarget)
    ]
    + [
        pytest.param(_ROOT_SCENARIO, target, id=f"root-{target.__name__}")
        for target in (PythonTarget, CTarget, UcTarget)
    ]
    + [
        pytest.param(
            _EXTERNAL_SCENARIO, target, id=f"external-{target.__name__}"
        )
        for target in (PythonTarget, CTarget, UcTarget)
    ],
)
def test_calculation_results_and_arming(
    tmp_path: Path, target_type: type[LfTarget], scenario: Scenario
) -> None:
    target = target_type()
    model = (
        _root_model(tmp_path)
        if scenario is _ROOT_SCENARIO
        else load_model(SM_EXAMPLES_DIR / "native-calculations")
    )
    external = []
    backed = scenario.name == "external"
    if backed:
        if target.name == "python":
            path = tmp_path / "backing.py"
            path.write_text(
                "def affine(x): return 999\ndef digits(x,y): return 100*x+y\n"
            )
            external.append(ForeignArtifact(path, "python"))
        else:
            path = tmp_path / "backing.c"
            path.write_text(
                "#include <stdint.h>\nint32_t affine(int32_t x) {return 999;}\n"
                "int32_t digits(int32_t x,int32_t y) {return 100*x+y;}\n"
            )
            external.append(ForeignArtifact(path, "c"))
    program = build_program(
        model, scenario.element, external=external, target=target
    )
    expected = dict(scenario.attributes)
    modes = []
    for mode in program.reactor.modes:
        first, *rest = mode.reactions
        observe = [target.observe_entry(mode.name)]
        if mode.name == "passed":
            observe.extend(
                target.observe_value(v.name, v.type)
                for v in program.reactor.state_vars
                if v.name in expected
            )
        first = replace(
            first, body=(*first.body, *target.render(tuple(observe)))
        )
        modes.append(replace(mode, reactions=(first, *rest)))
    program = replace(
        program,
        reactors=(
            *program.reactors[:-1],
            replace(program.reactor, modes=tuple(modes)),
        ),
        target_options=(
            *program.target_options,
            ("fast", "true"),
            ("timeout", f"{scenario.horizon_ms} msec"),
            *(() if target.name == "uc" else (("workers", "2"),)),
        ),
        preamble=(
            *program.preamble,
            *(("import json",) if target.name == "python" else ()),
        ),
    )
    if backed and target.name == "python":
        program = replace(
            program,
            support_files=(
                *program.support_files,
                (path.name, path.read_text()),
            ),
        )
    process = execute_program(
        tmp_path,
        program,
        target.name,
        main_instances=(
            "  m = new Machine(inputValue = 9)"
            if scenario is _ROOT_SCENARIO
            else None
        ),
    )
    assert process.returncode == 0, process.stdout + process.stderr
    entries = []
    values = {}
    for line in process.stdout.splitlines():
        if line.startswith("__SYSMLC_ENTRY__ "):
            _, time_ms, state = line.split()
            entries.append((int(time_ms), state))
        elif line.startswith("__SYSMLC_VALUE__ "):
            _, attr, value = line.split()
            values[attr] = json.loads(value)
    assert entries == [(e.time_ms, e.state) for e in scenario.entries]
    assert values == expected


@pytest.mark.parametrize(
    ("target_type", "element"),
    [
        (CTarget, "NativeCalculations::Checked"),
        (UcTarget, "NativeCalculations::Checked"),
        (PythonTarget, "RootCalculations::CheckedProjection"),
    ],
)
def test_invariant_rechecks_calculation_after_write(
    tmp_path: Path, target_type: type[LfTarget], element: str
) -> None:
    target = target_type()
    program = build_program(
        _root_model(tmp_path)
        if element == "RootCalculations::CheckedProjection"
        else load_model(SM_EXAMPLES_DIR / "native-calculations"),
        element,
        target=target,
    )
    program = replace(
        program,
        target_options=(
            *program.target_options,
            ("fast", "true"),
            ("timeout", "2 sec"),
        ),
    )
    process = execute_program(tmp_path, program, target.name)
    assert process.returncode != 0
    assert "belowLimit" in process.stdout + process.stderr
