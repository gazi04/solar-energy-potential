"""Smoke tests for the Streamlit app (offline; read data/processed/)."""

import json

import pytest

from solar_gjilan import config as cfg
from solar_gjilan import optimize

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
    assert len(at.tabs) == 9
    titles = {"Function study": "Function study", "Derivatives": "Derivatives", "Differences": "Numerical differences",
              "Newton": "Newton's method", "FTC": "Antiderivative", "Trapezoid vs Simpson": "Trapezoid vs Simpson",
              "Optimization": "Optimization", "Regression + probability": "Regression and probability",
              "Taylor": "Taylor polynomial"}
    assert [t.label for t in at.tabs] == list(titles)
    for t in at.tabs:  # every tab shows its own title
        assert [h.value.startswith(titles[t.label]) for h in t.subheader] == [True], t.label
    m = _metrics(at)
    assert m["Newton root"] == "4.4408 h"  # 21 June, geometric sunrise (sanity value 4.44 h)
    assert m["Elevation α"] == "48.4°"
    assert not at.warning
    # Newton step-by-step (21 June, t0 = 6 h): first step by hand and clock time of sunrise
    assert any(e.label.startswith("Step by step: how Newton") for e in at.expander)
    text = " ".join(x.value for x in [*at.latex, *at.markdown])
    assert "t_1 = 6 - " in text and "= 4.4837" in text
    assert "**05:02**" in text
    # Derivatives step-by-step (21 June, t = 9 h)
    assert any(e.label.startswith("Step by step: how we get dα/dt") for e in at.expander)
    assert "10.802" in text and "70.99" in text
    # Differences step-by-step (21 June, t = 10.5 h, Δt = 30 min)
    assert any(e.label.startswith("Step by step: forward vs central") for e in at.expander)
    assert "-0.8553" in text and "-0.1251" in text
    # Trapezoid vs Simpson step-by-step (21 June, n = 6, sunrise → sunset)
    assert any(e.label.startswith("Step by step: trapezoid and Simpson") for e in at.expander)
    assert "11{,}410.99" in text and "-229.11" in text and "2{,}832.58" in text
    # Optimization step-by-step (β = 45°, point 50°/120°)
    assert any(e.label.startswith("Step by step: best tilt") for e in at.expander)
    assert any(e.label.startswith("Step by step: gradient and Hessian") for e in at.expander)
    assert "29.47" in text and "1.94" in text
    # Regression + probability step-by-step (b = 0, JJA, r0 = 0.3)
    assert any(e.label.startswith("Step by step: least squares") for e in at.expander)
    assert any(e.label.startswith("Step by step: beta distribution") for e in at.expander)
    assert "-0.22628" in text and "0.546" in text
    # Taylor step-by-step (21 June, order 2, ±3 h)
    assert any(e.label.startswith("Step by step: Taylor polynomial") for e in at.expander)
    assert "29.73" in text and "-296.37" in text and "1.5002" in text
    # FTC step-by-step (21 June)
    assert any(e.label.startswith("Step by step: energy as an area") for e in at.expander)
    assert "11{,}640.10" in text and "113.389" in text


def test_function_study_tab() -> None:
    """First Math tab: values follow the slider, the sign table and all properties match the package."""
    abc = json.loads((cfg.PROCESSED_DIR / "optimize_summary.json").read_text())["closed_form_year"]
    at = _run().switch_page("views/math.py").run()
    for beta, word in ((10.0, "increasing"), (0.0, "increasing"), (29.5, "maximum"), (30.0, "decreasing"),
                       (90.0, "decreasing")):
        at.slider(key="s_tilt").set_value(beta).run()
        assert not at.exception, beta
        d1, d2 = optimize.closed_form_derivatives(abc, beta)
        m = _metrics(at)
        assert m["E(β): yearly energy"] == f"{float(optimize.closed_form_curve(abc, beta)):,.0f} kWh"
        assert m["E′(β): slope"] == f"{float(d1):+.2f} kWh/°"
        assert m["E″(β): bending"] == f"{float(d2):+.3f} kWh/°²"
        assert f"**{word}**" in at.tabs[0].success[0].value, beta
    signs, props = (t.value for t in at.tabs[0].table)
    assert list(signs.loc["E (kWh)"]) == ["6,338", "↗ increasing", "6,990 (max)", "↘ decreasing", "4,430 (min)"]
    assert list(signs.loc["E′ (kWh/°)"])[1:4] == [r"\+", "0", "−"]
    assert list(props.index) == ["Domain", "Continuity", "Zeros", "Sign", "Derivative", "Critical point", "Monotonicity",
                                 "Maximum", "Minimum", "Concavity", "Inflection"]
    text = " ".join(x.value for x in [*at.tabs[0].latex, *at.tabs[0].markdown])
    assert all(f"**{i}. " in text for i in range(1, 10)) and "Mean Value Theorem" in text and "119.47" in text


def test_math_page_widgets() -> None:
    at = _run().switch_page("views/math.py").run()
    for t0 in (2.5, 9.5):  # slider ends: still today's sunrise (21 June 4.44 h), no warning
        at.slider(key="n_t0").set_value(t0).run()
        assert not at.exception and not at.warning
        assert _metrics(at)["Newton root"] == "4.4408 h"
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


def _presentation() -> AppTest:
    at = _run().switch_page("views/presentation.py").run()
    assert not at.exception
    return at


def test_presentation_walks_all_steps() -> None:
    at = _presentation()
    titles = []
    for _ in range(12):
        titles.append(at.title[0].value)
        assert not at.exception
        nxt = next(b for b in at.button if b.key == "p_next")
        if nxt.disabled:
            break
        nxt.click().run()
    assert len(titles) == 12 and len(set(titles)) == 12  # 12 distinct steps, Next disabled on the last
    assert titles[0].startswith("How much electricity") and titles[-1] == "Thank you"
    next(b for b in at.button if b.key == "p_back").click().run()
    assert at.title[0].value == titles[-2]


def test_presentation_live_steps() -> None:
    base = json.loads((cfg.PROCESSED_DIR / "payback_summary.json").read_text())["base"]
    at = _presentation()
    at.selectbox(key="p_step").set_value(2).run()  # step 3: sun
    assert _metrics(at)["Sun height at noon"] == "71.0°"
    at.select_slider(key="p_day").set_value(355).run()
    assert _metrics(at)["Sun height at noon"] == "24.1°"
    at.selectbox(key="p_step").set_value(6).run()  # step 7: best tilt
    at.slider(key="p_tilt").set_value(30).run()
    assert _metrics(at)["Slope E′(β)"] in {"+0.0 kWh/°", "-0.0 kWh/°", "+0.1 kWh/°", "-0.1 kWh/°"}
    signs = at.table[0].value  # the function study: rises, one maximum, falls
    assert list(signs.loc["E (kWh)"]) == ["6,338", "↗ increasing", "6,990 (max)", "↘ decreasing", "4,430 (min)"]
    at.selectbox(key="p_step").set_value(7).run()  # step 8: bad days
    at.select_slider(key="p_month").set_value("Jan").run()
    assert _metrics(at)["Chance of a bad day"] == "47 %"
    at.selectbox(key="p_step").set_value(8).run()  # step 9: payback, default price = base case
    m = _metrics(at)
    assert m["Pays back in"] == f"{base['simple_years']:.1f} years"
    assert m["Saved per year"] == f"€{base['savings_eur']:,.0f}"
    assert not at.exception


def test_rehearsal_helpers() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("app_common", cfg.ROOT / "app" / "common.py")
    assert spec is not None and spec.loader is not None
    common = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(common)
    mmss, rehearsal_times = common.mmss, common.rehearsal_times

    assert (mmss(0), mmss(75), mmss(-12.4), mmss(720)) == ("0:00", "1:15", "-0:12", "12:00")
    # steps 0 → 1 → 0 (back) → 2, now = 100: revisits add up, the last step runs until now
    log = [(0, 0.0), (1, 30.0), (0, 50.0), (2, 60.0)]
    assert rehearsal_times(log, 100.0, 4) == [40.0, 20.0, 40.0, 0.0]


def test_presentation_rehearsal_timer() -> None:
    at = _presentation()
    assert not any(e.label == "Rehearsal results" for e in at.expander)  # off by default
    at.toggle(key="p_timer").set_value(True).run()
    next(b for b in at.button if b.key == "p_next").click().run()
    assert not at.exception
    assert {"Total", "Step 2"} <= set(_metrics(at))
    assert any(e.label == "Rehearsal results" for e in at.expander)
    results = at.dataframe[0].value  # the only dataframe on the page
    assert len(results) == 12
    minutes = [int(m) + int(sec) / 60 for m, sec in (t.split(":") for t in results["Plan"])]
    assert abs(sum(minutes) - 13) < 1e-9  # M6_PLAN storyline: 13:00


def test_albanian_all_pages() -> None:
    """Language "sq": every page and every Math tab runs; labels are Albanian, numbers unchanged."""
    base = json.loads((cfg.PROCESSED_DIR / "payback_summary.json").read_text())["base"]
    at = AppTest.from_file(str(HOME), default_timeout=60)
    at.session_state["lang"] = "sq"
    at.run()
    assert not at.exception
    assert at.title[0].value == "Rezultatet"
    m = _metrics(at)
    assert m["Energjia vjetore (5 kWp)"] == f"{base['kwh']:,.0f} kWh"
    assert m["Periudha e thjeshtë e kthimit"] == f"{base['simple_years']:.1f} vjet"
    at.slider(key="res_tilt").set_value(0).run()  # keyed widgets keep their value across languages
    at.radio(key="lang").set_value("en").run()
    assert not at.exception and at.slider(key="res_tilt").value == 0

    at.radio(key="lang").set_value("sq").run()
    at.switch_page("views/math.py").run()
    assert not at.exception and at.title[0].value == "Matematika"
    assert any(e.label.startswith("Hap pas hapi: si e gjen metoda e Njutonit") for e in at.expander)
    assert _metrics(at)["Rrënja e Njutonit"] == "4.4408 h"
    assert at.tabs[0].label == "Studimi i funksionit" and "**rritës**" in at.tabs[0].success[0].value
    assert "Monotonia" in at.tabs[0].table[1].value.index
    for key, value in (("s_tilt", 29.5), ("s_tilt", 90.0), ("n_t0", 9.5), ("d_t", 12.0), ("r_n", 2), ("o_beta", 0), ("o_az", 300), ("t_half", 6.0)):
        at.slider(key=key).set_value(value).run()
        assert not at.exception, key
    at.radio(key="r_part").set_value("sunrise → noon").run()
    at.radio(key="n_kind").set_value("apparent (α₀ = −0.833°)").run()
    at.radio(key="t_order").set_value(4).run()
    for season in ("DJF", "MAM", "JJA", "SON"):
        at.radio(key="g_season").set_value(season).run()
        assert not at.exception, season

    at.switch_page("views/presentation.py").run()
    for k in range(11):
        assert not at.exception
        if k == 6:  # step 7: the sign table in Albanian, same numbers
            assert list(at.table[0].value.loc["E (kWh)"]) == ["6,338", "↗ rritës", "6,990 (max)", "↘ zbritës", "4,430 (min)"]
        next(b for b in at.button if b.key == "p_next").click().run()
    assert at.title[0].value == "Faleminderit"
