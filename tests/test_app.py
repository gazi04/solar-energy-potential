"""Smoke tests for the Streamlit app (offline; read data/processed/)."""

import json

import pytest

from solar_gjilan import config as cfg

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

HOME = cfg.ROOT / "app" / "Home.py"
NEEDED = [cfg.PROCESSED_DIR / f"{n}_summary.json" for n in ("payback", "orientation", "probability")]
NEEDED += [cfg.PROCESSED_DIR / "hourly_2005_2023.csv", cfg.PROCESSED_DIR / "daily_2005_2023.csv"]

pytestmark = pytest.mark.skipif(not all(p.exists() for p in NEEDED),
                                reason="processed data missing (run the package CLIs)")


def _run() -> AppTest:
    at = AppTest.from_file(str(HOME), default_timeout=60).run()
    assert not at.exception
    return at


def _metrics(at: AppTest) -> dict[str, str]:
    return {m.label: m.value for m in at.metric}


def _slider(at: AppTest, label: str):
    return next(s for s in at.slider if s.label == label)


def test_results_defaults_match_payback_summary() -> None:
    base = json.loads((cfg.PROCESSED_DIR / "payback_summary.json").read_text())["base"]
    m = _metrics(_run())
    assert m["Yearly energy (5 kWp)"] == f"{base['kwh']:,.0f} kWh"
    assert m["Simple payback"] == f"{base['simple_years']:.1f} years"
    assert m["Discounted payback"] == f"{base['discounted_years']:.1f} years"
    assert m["Net present value"] == f"€{base['npv_eur']:,.0f}"
    assert m["Chance of a bad day"] == "47 %"  # January


def test_results_widgets() -> None:
    at = _run()
    simple = _metrics(at)["Simple payback"]
    _slider(at, "Tilt (°)").set_value(0).run()
    assert not at.exception
    flat = next(x for x in at.metric if x.label == "Yearly energy (5 kWp)")
    assert flat.delta == "+0.0 % vs flat"
    _slider(at, "Tilt (°)").set_value(30).run()
    _slider(at, "System size (kWp)").set_value(7.0).run()
    assert _metrics(at)["Simple payback"] == simple  # size cancels in cost / savings
    at.select_slider[0].set_value("Jul").run()
    assert _metrics(at)["Chance of a bad day"] == "2 %"


def test_math_page() -> None:
    at = _run().switch_page("views/math.py").run()
    assert not at.exception
    assert len(at.tabs) == 8
    assert len(at.subheader) == 8
    m = _metrics(at)
    assert m["Newton root"] == "4.4408 h"  # 21 June, geometric sunrise (sanity value 4.44 h)
    assert m["Elevation α"] == "48.4°"
    assert not at.warning


def test_math_page_widgets() -> None:
    at = _run().switch_page("views/math.py").run()
    at.slider(key="n_t0").set_value(11.5).run()
    assert not at.exception
    assert at.warning  # converges to a root of the periodic function, not today's sunrise
    at.slider(key="d_t").set_value(12.0).run()
    assert _metrics(at)["dα/dt (chain rule)"] in ("+0.00 °/h", "-0.00 °/h")
    at.slider(key="r_n").set_value(16).run()
    at.radio(key="r_part").set_value("sunrise → noon").run()
    at.slider(key="o_beta").set_value(30).run()
    at.slider(key="g_b").set_value(-0.2).run()
    at.radio(key="g_season").set_value("JJA").run()
    at.radio(key="t_order").set_value(4).run()
    at.slider(key="t_half").set_value(5.0).run()
    assert not at.exception
