"""The final report (reports/report.md): key numbers match the JSON summaries, references resolve,
and the PDF builds (M5 step 2).

Each check formats a value from data/processed/*_summary.json with the rounding the text uses and
asserts that the formatted string (with its context, e.g. a unit) occurs in report.md. If a code
change moves a headline number, this fails until the report is updated.
"""

import importlib.util
import json
import re
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from solar_gjilan import optimize

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PROCESSED = ROOT / "data" / "processed"


@cache
def _summary(name: str) -> dict[str, Any]:
    file = "quality_report.json" if name == "quality" else f"{name}_summary.json"
    return json.loads((PROCESSED / file).read_text())


def _get(name: str, path: str) -> Any:
    value: Any = _summary(name)
    for key in path.split("|"):
        value = value[key]
    return value


def _report_text() -> str:
    """report.md with non-breaking spaces and line breaks collapsed to single spaces."""
    return " ".join((REPORTS / "report.md").read_text().replace("\u00a0", " ").split())


def _pct(x: float) -> float:
    return 100 * x


def _waterfall_gap() -> float:
    w = _get("temperature", "validation|waterfall_kwh")
    return 100 * (w["own_with_temperature"] / w["pvcalc"] - 1)


# (summary, key path with "|" separators, template filled with the value, optional transform)
Check = tuple[str, str, str, Callable[[Any], Any] | None]
CHECKS: list[Check] = [
    # data
    ("quality", "gap_sensitivity|5|hours", "found {:d} hours", None),
    ("quality", "gap_sensitivity|5|mean_ghi_era5", "mean of {:.0f} W/m²", None),
    ("quality", "fill_validation|ghi|rmse", "RMSE {:.0f} W/m²", None),
    ("quality", "alignment|lag_corr_after|0", "r = {:.3f}", None),
    # energy, integrals, validation
    ("energy", "validation|waterfall_kwh|own", "**{:,.0f} kWh**", None),
    ("energy", "validation|waterfall_kwh|pvcalc", "PVcalc {:,.0f} kWh", None),
    ("energy", "validation|own_vs_pvcalc_pct", "+{:.1f} % above PVcalc", None),
    ("energy", "validation|waterfall_kwh|transposition_isotropic_vs_pvgis", "give {:.0f} kWh *more*", None),
    ("energy", "validation|waterfall_kwh|pvgis_extra_losses_aoi_temp_spectral", "subtracts {:.0f} kWh", abs),
    ("energy", "validation|waterfall_kwh|pvcalc_vs_seriescalc", "adds {:.0f} kWh", None),
    ("energy", "h0_study|h0_exact_wh_m2", "{:,.0f} Wh/m²", None),
    ("energy", "h0_study|orders_half_day|riemann", "{:.2f} (Riemann)", None),
    ("energy", "h0_study|orders_half_day|trapezoid", "{:.2f} (trapezoid)", None),
    ("energy", "h0_study|orders_half_day|simpson", "{:.2f} (Simpson)", None),
    ("energy", "validation|daily|r", "r = {:.3f}", None),
    ("energy", "validation|poa_vs_pvgis|isotropic|own_kwh_m2_yr", "{:,.0f} vs", None),
    ("energy", "validation|poa_vs_pvgis|isotropic|pvgis_kwh_m2_yr", "vs {:,.0f} kWh/m²", None),
    ("energy", "validation|poa_vs_pvgis|isotropic|bias_pct", "{:.1f} % below PVGIS", abs),
    ("energy", "validation|poa_vs_pvgis|haydavies|bias_pct", "gap to −{:.1f} %", abs),
    ("energy", "clearsky_days|2023-06-21|tilt35_kwh", "({:.1f} vs", None),
    ("energy", "clearsky_days|2023-12-21|flat_kwh", "vs {:.1f} kWh)", None),
    # optimal tilt
    ("optimize", "best|grid_kwh", "**{:,.0f} kWh**", None),
    ("optimize", "best|gain_vs_flat_pct", "**{:.1f} % more than a flat", None),
    ("optimize", "closed_form_year|beta_star", "\\beta^* = {:.1f}°", None),
    ("optimize", "closed_form_year|A", "A = {:,.0f}", lambda v: f"{v:,.0f}".replace(",", "{,}")),
    ("optimize", "clip_share_at_opt", "on {:.1f} % of", _pct),
    ("optimize", "best|ref_tilt_vs_opt_pct", "loses only {:.1f} %", abs),
    # temperature
    ("temperature", "yearly_kwh|free_standing", "**{:,.0f} kWh**", None),
    ("temperature", "yearly_kwh|roof_mounted", "**{:,.0f} kWh**", None),
    ("temperature", "loss_pct|free_standing", "**{:.1f} %** of the yearly", abs),
    ("temperature", "loss_pct|roof_mounted", "**{:.1f} %** on a roof", abs),
    ("temperature", "climate_plus_1c|differential_kwh", "costs {:.0f} kWh per year", abs),
    # orientation
    ("orientation", "mountings|free_standing|best|tilt", "**{:.1f}° tilt", None),
    ("orientation", "mountings|free_standing|best|azimuth", "{:.1f}° azimuth**", None),
    ("orientation", "mountings|free_standing|best|kwh", "{:,.0f} kWh (free-standing)", None),
    ("orientation", "mountings|free_standing|best|hessian_kwh_per_deg2", "diag}}(-{:.2f}", lambda h: abs(h[0][0])),
    ("orientation", "mountings|free_standing|best|hessian_kwh_per_deg2", "-{:.2f})", lambda h: abs(h[1][1])),
    ("orientation", "morning_beam_share", "({:.1f} % /", _pct),
    # regression
    ("model", "linear|test|r2", "**R² {:.2f}, RMSE", None),
    ("model", "linear|test|rmse", "RMSE {:.1f} kWh**", None),
    ("model", "forest|test|r2", "(test R² {:.2f})", None),
    ("model", "forest|train|r2", "(train R² {:.2f})", None),
    ("model", "simple_cloud|test|r2", "(R² {:.2f})", None),
    ("model", "n_days|train", "({:,d} and", None),
    ("model", "test_mean_kwh", "(mean {:.1f} kWh", None),
    # probability
    ("probability", "p_bad", "**{:.0f} %** of days are bad", _pct),
    ("probability", "p_bad_by_month|p_bad|1", "{:.0f} % in January", _pct),
    ("probability", "p_bad_by_month|p_bad|12", "{:.0f} % in December", _pct),
    ("probability", "markov|oct_mar|p11", "= {:.2f}$ against", None),
    ("probability", "markov|oct_mar|stationary", "stationary share ({:.3f})", None),
    ("probability", "markov|oct_mar|p_bad", "observed {:.3f}", None),
    # payback
    ("payback", "base|value_eur_per_kwh", "**{:.2f} c**", lambda v: 100 * v),
    ("payback", "base|kwh", "produces {:,.0f} kWh", None),
    ("payback", "base|savings_eur", "€{:,.0f} per year", None),
    ("payback", "base|cost_eur", "€{:,.0f} and", None),
    ("payback", "low_tariff_share", "Only {:.1f} % of the energy", _pct),
    ("payback", "base|simple_years", "**{:.2f} years**", None),
    ("payback", "base|degradation_years", "with degradation {:.2f}", None),
    ("payback", "base|discounted_years", "**{:.2f} years**", None),
    ("payback", "base|npv_eur", "**€{:,.0f}**", None),
    ("payback", "base|irr", "**{:.1f} %** a year", _pct),
    ("payback", "base|lcoe_eur_per_kwh", "**{:.2f} c**", lambda v: 100 * v),
    ("payback", "newton|iterations", "Newton: {:d} iterations", None),
    # Taylor
    ("taylor", "days|21 June|p0", "$P_0$ = {:,.0f} W", None),
    ("taylor", "days|21 June|p2", "-{:.0f}$ W/h²", lambda v: abs(v)),
    ("taylor", "days|21 June|parabola_kwh", "gives {:.1f} of", None),
    ("taylor", "days|21 June|true_kwh", "of {:.1f} kWh", None),
    ("taylor", "days|21 June|parabola_ratio", "in June ({:.0f} %)", _pct),
    ("taylor", "days|21 June|window_h|order2_1pct", "1 % for ±{:.1f} h", None),
    ("taylor", "days|21 December|window_h|order2_1pct", "(±{:.1f} h in", None),
]


@pytest.mark.parametrize(("name", "path", "template", "transform"), CHECKS, ids=[f"{c[0]}:{c[1]}" for c in CHECKS])
def test_number_in_report(name: str, path: str, template: str, transform: Callable[[Any], Any] | None) -> None:
    value = _get(name, path)
    if transform is not None:
        value = transform(value)
    expected = " ".join((template.replace("{:,.0f}", "{}") if isinstance(value, str) else template).format(value).split())
    assert expected in _report_text(), expected


def test_temperature_gap_to_pvcalc() -> None:
    assert f"+{_waterfall_gap():.1f} %" in _report_text()


def test_function_study_in_report() -> None:
    """Section "Optimal tilt": the sign table and the quoted properties match optimize.function_study, and
    the hourly curve still behaves as the text says."""
    st = optimize.function_study(_get("optimize", "closed_form_year"))
    pt, text = st["points"], _report_text()
    star = f"{st['beta_star']:.1f}°"

    def signed(x: float, nd: int) -> str:
        return f"{x:+.{nd}f}".replace("-", "−")

    e0, e_max, e90 = (f"{e:,.0f}" for e in pt["e"])
    d1, d2 = [signed(x, 1) for x in pt["d1"]], [signed(x, 2) for x in pt["d2"]]
    assert st["min"]["tilt"] == 90
    c = f"{_get('optimize', 'closed_form_year|C'):,.0f}".replace(",", "{,}")
    grid = _get("optimize", "grid")
    check = optimize.curve_check(grid["kwh"], grid["tilt"])
    assert check["increasing_before"] and check["decreasing_after"] and check["concave"]
    assert check["min_tilt"] == 90
    for expected in (
        f"| 0° | (0°, {star}) | {star} | ({star}, 90°) | 90° |",
        f"| {d1[0]} | $+$ | 0 | $-$ | {d1[2]} |",
        f"| {d2[0]} | $-$ | {d2[1]} | $-$ | {d2[2]} |",
        f"| {e0} | increasing | {e_max} (max) | decreasing | {e90} (min) |",
        f"$C = {c}$ kWh",
        f"= {st['inflections'][1]:.1f}°, outside the domain",
        f"({pt['d1'][0]:.0f} kWh per degree at 0°)",
        f"down to {check['min_kwh']:,.0f} kWh at 90°",
    ):
        assert expected in text, expected
    flat_again = float(np.interp(-grid["kwh"][0], -np.array(grid["kwh"][30:]), grid["tilt"][30:]))
    assert f"than about {st['same_as_flat']:.0f}–{flat_again:.0f}° produces less" in text


def test_sign_table_on_slide_7() -> None:
    """The talk quotes the same function study (reports/slides/final.md, slide 7 = Presentation step 7)."""
    st = optimize.function_study(_get("optimize", "closed_form_year"))
    pt, text = st["points"], (REPORTS / "slides" / "final.md").read_text()
    d1 = [f"{x:+.1f}".replace("-", "−") for x in pt["d1"]]
    d2 = [f"{x:+.2f}".replace("-", "−") for x in pt["d2"]]
    e0, e_max, e90 = (f"{e:,.0f}" for e in pt["e"])
    for row in (
        f"| β | 0° | | {st['beta_star']:.1f}° | | 90° |",
        f"| E′ | {d1[0]} | + | 0 | − | {d1[2]} |",
        f"| E″ | {d2[0]} | − | {d2[1]} | − | {d2[2]} |",
        f"| E | {e0} | ↗ | {e_max} max | ↘ | {e90} min |",
    ):
        assert row in text, row


def _report_abstract() -> str:
    """The `abstract: |` block of report.md's YAML header, as one line."""
    match = re.search(r"^abstract: \|\n((?:  .*\n)+)", (REPORTS / "report.md").read_text(), re.MULTILINE)
    assert match is not None
    return " ".join(match.group(1).split())


@pytest.mark.parametrize("copy", ["README.md", "docs/SOLAR_PROJECT_CONTEXT.md"])
def test_abstract_copies_match_report(copy: str) -> None:
    text = (ROOT / copy).read_text()
    match = re.search(r"<!-- abstract:start[^>]*-->\n(.*?)<!-- abstract:end -->", text, re.DOTALL)
    assert match is not None, f"no abstract markers in {copy}"
    assert " ".join(match.group(1).split()) == _report_abstract()


def test_figures_exist() -> None:
    figures = re.findall(r"!\[[^\]]*\]\((figures/[^)]+)\)", _report_text())
    assert len(figures) >= 12
    assert all((REPORTS / f).is_file() for f in figures)


def test_references_and_labels_resolve() -> None:
    text = _report_text()
    cited = set(re.findall(r"@([A-Za-z][\w:-]*\w)", text))
    labels = set(re.findall(r"\{#((?:fig|tbl|sec):[\w-]+)", text))
    bib_keys = set(re.findall(r"^@\w+\{([^,]+),", (REPORTS / "references.bib").read_text(), re.MULTILINE))
    refs = {c for c in cited if c.split(":")[0] in {"fig", "tbl", "sec", "eq"}}
    assert refs <= labels, refs - labels
    assert cited - refs <= bib_keys, (cited - refs) - bib_keys
    assert bib_keys <= cited, bib_keys - cited  # no unused entries


@pytest.mark.skipif(
    importlib.util.find_spec("typst") is None or importlib.util.find_spec("pypandoc") is None,
    reason="report toolchain (dev dependencies) not installed",
)
def test_pdf_builds(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("build_report", ROOT / "scripts" / "build_report.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pdf, pages, warnings = module.build(tmp_path / "report.pdf")
    assert pdf.stat().st_size > 1_000_000
    assert 18 <= pages <= 26
    assert not warnings
