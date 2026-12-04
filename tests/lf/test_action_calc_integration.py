from pathlib import Path

import pytest
from sysmlc.sysml.loading import load_model
from sysmlc_models.sm_examples import SM_EXAMPLES_DIR

from sysmlc_rosetta.builder import build_program
from sysmlc_rosetta.targets.base import LfTarget
from sysmlc_rosetta.targets.c import CTarget
from sysmlc_rosetta.targets.python import PythonTarget
from sysmlc_rosetta.targets.uc import UcTarget
from tests.test_lf_harness import execute_observing


@pytest.mark.lf
@pytest.mark.parametrize("kind", [PythonTarget, CTarget, UcTarget])
def test_ordered_calculation_result_survives_operand_write(
    tmp_path: Path, kind: type[LfTarget]
) -> None:
    target = kind()
    program = build_program(
        load_model(SM_EXAMPLES_DIR / "reusable-actions"),
        "OrderedCalculation::Machine",
        target=target,
    )
    run = execute_observing(
        tmp_path,
        program,
        target,
        mode_name="passed",
        attributes={"operand", "observed"},
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "__SYSMLC_VALUE__ operand 40" in run.stdout.splitlines()
    assert "__SYSMLC_VALUE__ observed 6" in run.stdout.splitlines()


@pytest.mark.lf
@pytest.mark.parametrize("kind", [PythonTarget, CTarget, UcTarget])
def test_two_calls_to_typed_action_using_twice(
    tmp_path: Path, kind: type[LfTarget]
) -> None:
    target = kind()
    program = build_program(
        load_model(SM_EXAMPLES_DIR / "reusable-actions"),
        "OrderedCalculation::TwoCalls",
        target=target,
    )
    run = execute_observing(
        tmp_path,
        program,
        target,
        mode_name="passed",
        attributes={"firstResult", "secondResult"},
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "__SYSMLC_VALUE__ firstResult 6" in run.stdout.splitlines()
    assert "__SYSMLC_VALUE__ secondResult 14" in run.stdout.splitlines()
