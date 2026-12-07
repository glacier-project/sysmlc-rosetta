from __future__ import annotations

import os
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from sysmlc.errors import UnsupportedConstructError
from sysmlc_models.catalog import iter_models, model_path
from sysmlc_models.scenarios import SCENARIOS
from sysmlc_models.validation import (
    BACKENDS,
    Milestone,
    Scenario,
    validate_rosetta_inertness,
    validate_scenario,
)

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.lf


# The C targets' scenarios run once the installed models know the backend.
_TARGETS = [
    backend
    for backend in ("rosetta", "rosetta-c", "rosetta-uc")
    if backend in BACKENDS
]


@pytest.mark.parametrize("backend", _TARGETS)
@pytest.mark.parametrize(
    "scenario",
    [
        pytest.param(
            s,
            marks=pytest.mark.xfail(
                s.element == "NativeCalculations::Machine",
                reason="scenario requires state-local attribute storage",
                raises=pytest.RaisesExc(
                    UnsupportedConstructError,
                    match="supports root-scope attributes only",
                ),
                strict=True,
            ),
        )
        for s in SCENARIOS
        if "rosetta" in s.backends
    ],
    ids=lambda s: s.name,
)
def test_shared_model_scenario(
    scenario: Scenario, backend: str, tmp_path: Path
) -> None:
    if backend == "rosetta-uc" and "REACTOR_UC_PATH" not in os.environ:
        pytest.skip("set REACTOR_UC_PATH to a reactor-uc checkout")
    if scenario.name == "traffic-light-testbench":
        scenario = replace(
            scenario,
            milestones=(
                Milestone("tb::done", 5000, 5000),
                Milestone("plant::showRed", 7000, 7000),
            ),
        )
    validate_scenario(scenario, backend, tmp_path)


@pytest.mark.parametrize(
    "name",
    [
        str(directory.relative_to(model_path("showcase")))
        for directory in iter_models("showcase")
    ],
)
def test_shared_showcase_inertness(name: str, tmp_path: Path) -> None:
    validate_rosetta_inertness(f"showcase/{name}", tmp_path)
