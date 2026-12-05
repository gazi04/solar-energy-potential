"""Static checks on the saved notebooks (M5 step 1): no kernel is started, runs in milliseconds.

Execution itself is checked by re-running them with nbconvert (see notebooks/README.md);
these tests make sure the saved files are the result of such a clean run and keep the labels.
"""

import re
from pathlib import Path

import nbformat
import pytest

NOTEBOOK_DIR = Path(__file__).resolve().parents[1] / "notebooks"
NOTEBOOKS = sorted(NOTEBOOK_DIR.glob("*.ipynb"))
KERNEL = "solar_energy_potential_in_gjilan"

SECTION = re.compile(r"^## \d+\. (.+)$", re.MULTILINE)
LABEL = re.compile(r"\((?:[^()]|\([^()]*\))*(week|first lecture|learning outcome|data, no course math)", re.IGNORECASE)
EXEMPT = re.compile(r"^(Overview|Summary|Limitations|One-line answers)", re.IGNORECASE)
STALE = ["not included yet", "grows with M4", "Open point for M3"]


def _read(path: Path) -> nbformat.NotebookNode:
    return nbformat.read(path, as_version=4)


def test_all_notebooks_found() -> None:
    assert [p.name[:2] for p in NOTEBOOKS] == ["00", "01", "02", "03", "04"]


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_kernel(path: Path) -> None:
    assert _read(path).metadata["kernelspec"]["name"] == KERNEL


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_ran_top_to_bottom_without_errors(path: Path) -> None:
    code = [c for c in _read(path).cells if c.cell_type == "code"]
    assert [c.execution_count for c in code] == list(range(1, len(code) + 1))
    errors = [o for c in code for o in c.outputs if o.output_type == "error"]
    assert not errors


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_every_section_has_a_week_label(path: Path) -> None:
    text = "\n".join(c.source for c in _read(path).cells if c.cell_type == "markdown")
    titles = SECTION.findall(text)
    assert titles
    missing = [t for t in titles if not EXEMPT.match(t) and not LABEL.search(t)]
    assert not missing


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_no_stale_wording(path: Path) -> None:
    text = "\n".join(c.source for c in _read(path).cells if c.cell_type == "markdown")
    assert not [s for s in STALE if s.lower() in text.lower()]


def test_label_pattern() -> None:
    assert LABEL.search("Power (week 1: polynomial functions)")
    assert LABEL.search("Angle (first lecture: linear algebra)")
    assert not LABEL.search("Angle between sun and panel")
    assert not LABEL.search("Scenarios (sensitivity analysis)")
