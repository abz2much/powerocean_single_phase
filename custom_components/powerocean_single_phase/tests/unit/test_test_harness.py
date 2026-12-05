"""
The test harness: Home Assistant's own pytest-homeassistant, at one exact release.

pytest-homeassistant-custom-component (PHACC) is retired and stops at Home
Assistant 2026.10.4, so a suite on it never runs a newer Home Assistant.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

TESTS = Path(__file__).parents[1]
ROOT = Path(__file__).parents[4]
OLD_HARNESS = "pytest-homeassistant-custom-component"
OLD_MODULE = "pytest_homeassistant_custom_component"


def _requirements(name: str) -> list[str]:
    lines = (ROOT / name).read_text().splitlines()
    kept = (line.split("#", 1)[0].strip() for line in lines)
    return [line for line in kept if line]


def test_the_tests_pin_one_exact_pytest_homeassistant_release() -> None:
    pins = [
        line
        for line in _requirements("requirements_test.txt")
        if line.startswith("pytest-homeassistant==")
    ]
    assert len(pins) == 1, f"expected one pytest-homeassistant pin, found {pins}"
    assert re.fullmatch(r"pytest-homeassistant==\d+\.\d+\.\d+", pins[0]), (
        f"{pins[0]} is not an exact release"
    )


def test_the_retired_harness_is_not_installed() -> None:
    # Its fixtures overlap pytest-homeassistant's.
    old = [
        line
        for line in _requirements("requirements_test.txt")
        if line.startswith(OLD_HARNESS)
    ]
    assert old == []


def test_the_tests_leave_home_assistant_to_the_harness() -> None:
    # pytest-homeassistant pins Home Assistant, pytest and pytest-asyncio
    # itself; a second pin here would fight it.
    names = [
        re.split(r"[<>=!~ ]", line, maxsplit=1)[0]
        for line in _requirements("requirements_test.txt")
    ]
    assert not {"homeassistant", "pytest", "pytest-asyncio"} & set(names)


def test_the_lint_requirements_match_the_tested_home_assistant() -> None:
    harness = next(
        line.split("==", 1)[1]
        for line in _requirements("requirements_test.txt")
        if line.startswith("pytest-homeassistant==")
    )
    assert f"homeassistant=={harness}" in _requirements("requirements.txt")


def test_no_test_imports_the_retired_harness() -> None:
    offenders = [
        str(path.relative_to(TESTS))
        for path in TESTS.rglob("*.py")
        if path != Path(__file__) and OLD_MODULE in path.read_text()
    ]
    assert offenders == []


# The minimum Home Assistant in hacs.json is one CI tests.
MINIMUM = json.loads((ROOT / "hacs.json").read_text())["homeassistant"]


def test_ci_runs_the_tests_on_the_minimum_home_assistant() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert f"pytest-homeassistant=={MINIMUM}" in workflow, (
        f"no CI job tests the minimum Home Assistant {MINIMUM} from hacs.json"
    )


def test_the_minimum_is_one_pytest_homeassistant_exists_for() -> None:
    # pytest-homeassistant starts at 2026.11.0; anything older would need PHACC.
    assert tuple(int(part) for part in MINIMUM.split(".")) >= (2026, 11, 0)


def test_the_readme_states_the_minimum() -> None:
    readme = (ROOT / "README.md").read_text()
    assert f"You need Home Assistant {MINIMUM} or newer" in readme
