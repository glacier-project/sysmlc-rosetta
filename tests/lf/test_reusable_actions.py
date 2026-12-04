"""Compare finite action calls with their inline execution on each LF runtime."""

from pathlib import Path

import pytest
from sysmlc.sysml.loading import load_model
from sysmlc_models.sm_examples import SM_EXAMPLES_DIR

from sysmlc_rosetta.builder import build_program
from sysmlc_rosetta.parts import build_part_program
from sysmlc_rosetta.targets.base import LfTarget
from sysmlc_rosetta.targets.c import CTarget
from sysmlc_rosetta.targets.python import PythonTarget
from sysmlc_rosetta.targets.uc import UcTarget
from tests.test_lf_harness import execute_observing


@pytest.mark.lf
@pytest.mark.parametrize("target_type", [PythonTarget, CTarget, UcTarget])
@pytest.mark.parametrize("name", ["Machine", "Inline"])
def test_reusable_actions_match_inline(
    tmp_path: Path, target_type: type[LfTarget], name: str
) -> None:
    target = target_type()
    model = load_model(SM_EXAMPLES_DIR / "reusable-actions")
    program = build_program(model, f"ReusableActions::{name}", target=target)
    expected = {
        "count": [5, 5],
        "firstOutput": [11, 11],
        "n": [7, 15],
        "result": [1115, 1131],
        "scratch": [90, 90],
        "phase": [234, 234],
    }
    instances = (
        f"  first = new {name}(seed = 7)\n  second = new {name}(seed = 3)"
    )
    run = execute_observing(
        tmp_path,
        program,
        target,
        mode_name="passed",
        attributes=set(expected),
        main_instances=instances,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    for key, values in expected.items():
        prefix = f"__SYSMLC_VALUE__ {key} "
        assert (
            sorted(
                int(line.removeprefix(prefix))
                for line in run.stdout.splitlines()
                if line.startswith(prefix)
            )
            == values
        ), run.stdout


@pytest.mark.lf
@pytest.mark.parametrize("target_type", [PythonTarget, CTarget, UcTarget])
def test_referenced_send_reaches_connected_receiver(
    tmp_path: Path, target_type: type[LfTarget]
) -> None:
    target = target_type()
    program = build_part_program(
        load_model(SM_EXAMPLES_DIR / "reusable-actions"),
        "ReusableActions::connected",
        target=target,
    )
    run = execute_observing(
        tmp_path,
        program,
        target,
        mode_name="delivered",
        attributes={"received"},
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert run.stdout.splitlines().count("__SYSMLC_VALUE__ received 42") == 1, (
        run.stdout
    )


@pytest.mark.lf
@pytest.mark.parametrize("target_type", [PythonTarget, CTarget, UcTarget])
def test_enum_action_parameters_and_locals(
    tmp_path: Path, target_type: type[LfTarget]
) -> None:
    target = target_type()
    program = build_program(
        load_model(SM_EXAMPLES_DIR / "reusable-actions"),
        "EnumActions::Machine",
        target=target,
    )
    run = execute_observing(
        tmp_path,
        program,
        target,
        mode_name="passed",
        attributes={"passedChecks"},
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "__SYSMLC_VALUE__ passedChecks true" in run.stdout.splitlines()
