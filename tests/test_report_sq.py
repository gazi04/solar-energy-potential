"""The academic report in Albanian (reports/report_sq.md): quoted numbers match the JSON summaries, citations match
the reference list, cross-references resolve, and the Word file builds."""

import importlib.util
import json
import re
from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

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


def _flat(text: str) -> str:
    return " ".join(text.split())


@cache
def _parts() -> tuple[str, list[str]]:
    """(text before the reference list, reference entries)"""
    text = re.sub(r"<!--.*?-->", "", (REPORTS / "report_sq.md").read_text(), flags=re.DOTALL)
    body, references = text.split("# Literatura", 1)
    entries = [_flat(p) for p in references.split("\n\n") if re.search(r"\(\d{4}", p)]
    return _flat(body), [e.removeprefix('::: {custom-style="Bibliografia"} ') for e in entries]


def _pct(x: float) -> float:
    return 100 * x


# (summary, key path with "|" separators, template as in the text, optional transform)
CHECKS: list[tuple[str, str, str, Callable[[Any], Any] | None]] = [
    ("quality", "gap_sensitivity|5|hours", "gjeti {:d} orë me diell", None),
    ("quality", "alignment|lag_corr_after|0", "ERA5 është {:.3f}", None),
    ("energy", "validation|waterfall_kwh|own", "**{:,.0f} kWh** në vit kur qeliza", None),
    ("energy", "validation|waterfall_kwh|pvcalc", "për 35° është {:,.0f} kWh", None),
    ("energy", "validation|own_vs_pvcalc_pct", "25 °C është {:.1f} % më i lartë", None),
    ("energy", "h0_study|h0_exact_wh_m2", "{:,.0f} Wh/m²", None),
    ("energy", "h0_study|orders_half_day|trapezoid", "{:.2f} për trapezin", None),
    ("energy", "h0_study|orders_half_day|simpson", "{:.2f} për Simpsonin", None),
    ("energy", "validation|daily|r", "korrelacion {:.3f}", None),
    ("energy", "validation|poa_vs_pvgis|isotropic|own_kwh_m2_yr", "mbi panel, {:,.0f} kWh/m²", None),
    ("energy", "validation|poa_vs_pvgis|isotropic|pvgis_kwh_m2_yr", "PVGIS-it, {:,.0f} kWh/m²", None),
    ("energy", "validation|poa_vs_pvgis|isotropic|bias_pct", "është {:.1f} % më i vogël", abs),
    ("energy", "validation|poa_vs_pvgis|haydavies|bias_pct", "bie në {:.1f} %", abs),
    ("energy", "clearsky_days|2023-06-21|tilt35_kwh", "qershori {:.1f} kundrejt", None),
    ("energy", "clearsky_days|2023-06-21|flat_kwh", "kundrejt {:.1f} kWh (Figura", None),
    ("energy", "clearsky_days|2023-12-21|tilt35_kwh", "mbledh {:.1f} kWh", None),
    ("energy", "clearsky_days|2023-12-21|flat_kwh", "kundrejt {:.1f} kWh të panelit", None),
    ("optimize", "best|grid_kwh", "**{:,.0f} kWh**, 10.4 % më shumë", None),
    ("optimize", "best|gain_vs_flat_pct", "**6,996 kWh**, {:.1f} % më shumë", None),
    ("optimize", "best|gain_vs_flat_pct", "me {:.1f} % më shumë energji", None),
    ("optimize", "best|ref_tilt_vs_opt_pct", "35° humb vetëm {:.1f} %", abs),
    ("optimize", "best|band_within|1pct", "nga {0[0]:.0f}° deri në {0[1]:.0f}° është brenda 1 %", None),
    ("optimize", "clip_share_at_opt", "({:.1f} % e orëve me diell)", _pct),
    ("optimize", "seasonal|best_tilt_by_month|12", "nga {:.0f}° në dhjetor", None),
    ("optimize", "seasonal|best_tilt_by_month|6", "{:.0f}° në qershor", None),
    ("optimize", "seasonal|two_season_gain_pct", "fiton vetëm rreth {:.0f} %", None),
    ("optimize", "sky_models|clearsky_2023|tilt", "të dhënat tona japin {:.0f}°", None),
    ("optimize", "sky_models|clearsky_2023|gain_vs_flat_pct", "+{:.0f} % (qiell i kthjellët)", None),
    ("temperature", "yearly_kwh|free_standing", "**{:,.0f} kWh** për panele me ajrosje", None),
    ("temperature", "yearly_kwh|free_standing", "{:,.0f} kWh/kWp (35°)", lambda v: v / 5),
    ("temperature", "yearly_kwh|roof_mounted", "**{:,.0f} kWh** për panele mbi çati", None),
    ("temperature", "loss_pct|free_standing", "(−{:.1f} %)", abs),
    ("temperature", "loss_pct|roof_mounted", "(−{:.1f} %)", abs),
    ("temperature", "climate_plus_1c|differential_kwh", "vjetor me {:.0f} kWh", abs),
    ("orientation", "mountings|free_standing|best|tilt", "**{:.1f}° pjerrësi", None),
    ("orientation", "mountings|free_standing|best|azimuth", "{:.1f}° azimut**", None),
    ("orientation", "mountings|free_standing|best|kwh", "me {:,.0f} kWh (Figura", None),
    ("orientation", "mountings|free_standing|best|hessian_kwh_per_deg2", "diag}}(-{:.2f}, ", lambda h: abs(h[0][0])),
    ("orientation", "mountings|free_standing|best|hessian_kwh_per_deg2", ", -{:.2f})", lambda h: abs(h[1][1])),
    ("model", "linear|test|r2", "**R² {:.2f}**", None),
    ("model", "linear|test|rmse", "RMSE {:.1f} kWh", None),
    ("model", "test_mean_kwh", "mesatare ditore {:.1f} kWh", None),
    ("model", "forest|test|r2", "më i mirë (R² {:.2f})", None),
    ("model", "forest|train|r2", "mësimit (R² {:.2f})", None),
    ("probability", "p_bad", "**{:.0f} %** e ditëve", _pct),
    ("probability", "p_bad_by_month|p_bad|1", "{:.0f} % në janar", _pct),
    ("probability", "p_bad_by_month|p_bad|12", "{:.0f} % në dhjetor", _pct),
    ("probability", "markov|oct_mar|p11", "dite të keqe është {:.2f}", None),
    ("probability", "markov|oct_mar|p_bad", "kundrejt {:.2f} pa këtë kusht", None),
    ("payback", "low_tariff_share", "Vetëm {:.1f} % e energjisë", _pct),
    ("payback", "base|value_eur_per_kwh", "vlen {:.2f} c", _pct),
    ("payback", "base|cost_eur", "kushton {:,.0f} €", None),
    ("payback", "base|kwh", "prodhon {:,.0f} kWh", None),
    ("payback", "base|lcoe_eur_per_kwh", "kushton {:.2f} c", _pct),
    ("taylor", "days|21 June|p0", "$P_0$ = {:,.0f} W", None),
    ("taylor", "days|21 June|p2", "-{:.0f}$ W/h²", abs),
    ("taylor", "days|21 June|parabola_ratio", "jep {:.0f} % të energjisë", _pct),
    ("taylor", "days|21 June|window_h|order2_1pct", "±{:.1f} orë", None),
]


@pytest.mark.parametrize(("name", "path", "template", "transform"), CHECKS, ids=[f"{c[0]}:{c[2]}" for c in CHECKS])
def test_number_in_report(name: str, path: str, template: str, transform: Callable[[Any], Any] | None) -> None:
    value = _get(name, path)
    expected = template.format(transform(value) if transform else value)
    assert expected in _parts()[0], expected


def test_function_study() -> None:
    """The main result (§ 3.4): constants, sign table, extremes and zeros of E(β)."""
    study = optimize.function_study(_get("optimize", "closed_form_year"))
    points, body = study["points"], _parts()[0]
    star = f"{study['beta_star']:.1f}°"
    d1 = [f"{x:+.1f}".replace("-", "−") for x in points["d1"]]
    d2 = [f"{x:+.2f}".replace("-", "−") for x in points["d2"]]
    e0, e_max, e90 = (f"{e:,.0f}" for e in points["e"])
    a, b, c = (f"{_get('optimize', f'closed_form_year|{k}'):,.0f}" for k in "ABC")
    zeros = [f"{z:.1f}°".replace("-", "−") for z in study["zeros"]]
    grid = _get("optimize", "grid")
    hourly = optimize.curve_check(grid["kwh"], grid["tilt"])
    assert hourly["increasing_before"] and hourly["decreasing_after"] and hourly["concave"]
    for expected in (
        f"$A = \\text{{{a}}}$, $B = \\text{{{b}}}$ dhe $C = \\text{{{c}}}$ kWh",
        f"| 0° | (0°, {star}) | {star} | ({star}, 90°) | 90° |",
        f"| {d1[0]} | + | 0 | − | {d1[2]} |",
        f"| {d2[0]} | − | {d2[1]} | − | {d2[2]} |",
        f"| {e0} | rritës | {e_max} (maks.) | zbritës | {e90} (min.) |",
        f"\\text{{{study['R']:,.0f}}} + \\text{{{c}}} = \\text{{{e_max}}}$ kWh",
        f"së pari te {study['inflections'][1]:.1f}°",
        f"janë te {zeros[0]} dhe {zeros[1]}",
        f"zbritëse deri në {hourly['min_kwh']:,.0f} kWh te 90°",
    ):
        assert expected in body, expected


def test_both_payback_schemes() -> None:
    """Net billing is the official scheme, so every row shows it beside net metering."""
    body = _parts()[0]
    net, billing = _get("payback", "base"), _get("payback", "scenarios|net_billing")
    for row, key, fmt, scale in (
        ("Kursimi në vitin e parë", "savings_eur", "{:,.0f} €", 1), ("NPV për 25 vjet", "npv_eur", "{:,.0f} €", 1),
        ("Kthimi i thjeshtë", "simple_years", "**{:.2f} vjet**", 1),
        ("Kthimi i skontuar (5 %)", "discounted_years", "**{:.2f} vjet**", 1), ("IRR", "irr", "{:.1f} %", 100),
    ):
        expected = f"| {row} | {fmt.format(scale * net[key])} | {fmt.format(scale * billing[key])} |"
        assert expected in body, expected


def test_citations_match_reference_list() -> None:
    body, entries = _parts()
    assert len(entries) >= 40
    leads = []
    for entry in entries:
        lead = re.split(r", [A-Z]\.|\. \(", entry)[0]  # first author or organisation
        year = re.search(r"\((\d{4})", entry)
        assert year is not None
        leads.append((lead, year.group(1)))
        near = [body[m.start() : m.end() + 60] for m in re.finditer(re.escape(lead), body)]
        assert any(year.group(1) in text for text in near), f"not cited: {lead} {year.group(1)}"
    assert [k[0].lower() for k in leads] == sorted(k[0].lower() for k in leads)
    # every "Name (2020)", "Name et al., 2020" in the text has an entry
    pattern = r"([A-ZŠ][\w\-]+)(?: et al\.| (?:&|dhe) [A-Z]\w+)?,? \(?((?:19|20)\d{2})(?=[,;)])"
    known = {(lead.split()[-1], year) for lead, year in leads}
    second = {(name, year) for entry, (_, year) in zip(entries, leads) for name in re.findall(r"[A-ZŠ][\w\-]+", entry)}
    assert set(re.findall(pattern, body)) <= known | second


def test_labels_and_figures() -> None:
    body = _parts()[0]
    labels = re.findall(r"\{#((?:fig|tbl|sec):[\w-]+)", body)
    used = set(re.findall(r"@((?:fig|tbl|sec):[\w-]*\w)", body))
    assert len(labels) == len(set(labels))
    assert used <= set(labels), used - set(labels)
    shown = {x for x in labels if not x.startswith("sec:")} - {"tbl:roofs", "tbl:pay", "tbl:studies", "tbl:weeks"}
    assert shown <= used, shown - used  # figures are all mentioned; these four tables follow their own paragraph
    figures = re.findall(r"\]\((figures/[^)]+)\)", body)
    assert len(figures) == 14 and all((REPORTS / f).is_file() for f in figures)


@pytest.mark.skipif(
    importlib.util.find_spec("docx") is None or importlib.util.find_spec("pypandoc") is None,
    reason="report toolchain (dev dependencies) not installed",
)
def test_word_file_builds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from docx import Document

    spec = importlib.util.spec_from_file_location("build_report_sq", ROOT / "scripts" / "build_report_sq.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "measure_pages", lambda *_: ({}, 0))  # LibreOffice is slow and optional
    path, _, warnings = module.build(tmp_path / "report.docx")
    assert not warnings
    doc: Any = Document(str(path))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert len(doc.inline_shapes) == 14 and len(doc.tables) == 7
    assert "Figura 14. " in text and "Tabela 7. " in text and "??" not in text and "@" not in text
    xml = doc.element.xml
    assert xml.count("<m:oMathPara>") >= 20 and 'TOC \\o "1-2"' in xml
    anchors = set(re.findall(r'w:hyperlink [^>]*w:anchor="([^"]+)"', xml))
    assert anchors and anchors <= set(re.findall(r'w:bookmarkStart [^>]*w:name="([^"]+)"', xml))
