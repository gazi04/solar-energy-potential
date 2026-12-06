"""Offline tests for energy.py (M2): FTC exact case, rule orders, daily/yearly kWh."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import integrate

from solar_gjilan import clean, data, energy, sun

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cleaned_fixture() -> pd.DataFrame:
    """Fixture hours through the M1 cleaning steps (gap flags, fill), ready for build_daily."""
    pvgis = data.load_pvgis_hourly(path=FIX / "pvgis_hourly_sample.csv")
    pvgis35 = data.load_pvgis_hourly(35, path=FIX / "pvgis_tilt35_sample.csv")
    era5 = data.load_openmeteo_hourly(path=FIX / "openmeteo_hourly_sample.csv")
    df = clean.add_geometry(clean.align(*clean.rename_and_convert(pvgis, pvgis35, era5)))
    return clean.fill_short_gaps(clean.apply_gaps(df, clean.detect_gaps(df)))


# --- exact integral ------------------------------------------------------------------


def test_h0_closed_form_equals_quad():
    for n in (1, 80, 172, 355):
        sr = float(sun.sunrise_exact(n))
        num = integrate.quad(lambda t: float(energy.g0_curve(n, t)), sr, 24 - sr)[0]
        assert energy.h0_exact(n) == pytest.approx(num, rel=1e-8)


def test_h0_june_larger_than_december():
    assert energy.h0_exact(172) > 2.5 * energy.h0_exact(355)


def test_rule_orders_half_day():
    s = energy.h0_study(172)
    o = s["orders_half_day"]
    assert o["riemann"] == pytest.approx(1, abs=0.1)
    assert o["trapezoid"] == pytest.approx(2, abs=0.1)
    assert o["simpson"] == pytest.approx(4, abs=0.2)


def test_full_day_riemann_equals_trapezoid():
    # g0 = 0 at sunrise and sunset, so the two rules give the same sum.
    full = energy.h0_study(172)["full_day"]
    assert np.allclose(full["riemann"], full["trapezoid"], rtol=1e-9)


def test_rule_errors_needs_even_n():
    with pytest.raises(ValueError):
        energy.rule_errors(np.sin, 0, 1, 0.0, n_list=(3,))


# --- hourly data --------------------------------------------------------------------


def test_trapezoid_equals_riemann_with_zero_ends():
    y = np.array([0.0, 0.0, 120.0, 800.0, 950.0, 400.0, 0.0])
    assert energy._integrate_day(y, "trapezoid") == pytest.approx(energy._integrate_day(y, "riemann"))


def test_daily_kwh_reproduces_build_daily(cleaned_fixture):
    expected = clean.build_daily(cleaned_fixture)
    for col, dcol in (("p_w", "e_kwh"), ("p35_w", "e35_kwh")):
        got = energy.daily_kwh(cleaned_fixture, col)
        pd.testing.assert_series_equal(got, expected[dcol], check_names=False, atol=1e-9)
    # 47 UTC hours → only 22 June is a full local day (21 June starts at 02:00 local)
    assert len(got) == 1


def test_daily_kwh_full_gap_day_is_nan():
    idx = pd.date_range("2023-06-20 22:00", periods=24, freq="h", tz="UTC")  # one local day
    elev = 60 * np.sin(np.linspace(0, np.pi, 24))
    df = pd.DataFrame({"p": np.nan, "elevation": elev}, index=idx)
    assert energy.daily_kwh(df, "p").isna().all()


def test_yearly_kwh_complete_day_mean():
    idx = pd.DatetimeIndex(pd.date_range("2023-06-01", "2023-06-30"), name="date")
    daily = pd.Series(10.0, index=idx)
    daily.iloc[0] = 0.0  # an incomplete (gap) day
    complete = pd.Series(True, index=idx)
    complete.iloc[0] = False
    out = energy.yearly_kwh(daily, complete)
    assert out["complete_day_mean"] == pytest.approx(30 * 10.0 / energy.N_YEARS)
    assert out["sum"] == pytest.approx(29 * 10.0 / energy.N_YEARS)


# --- step-by-step numbers (Math page, Trapezoid vs Simpson tab) ----------------


def test_rule_steps_sums_predictions_and_bounds():
    from scipy import integrate as si

    d = energy.rule_steps(172, 6)
    t, y = d["nodes"]["t_i"].to_numpy(), d["nodes"]["y_i"].to_numpy()
    assert d["trapezoid"] == pytest.approx(float(si.trapezoid(y, x=t)), abs=1e-9)
    assert d["simpson"] == pytest.approx(float(si.simpson(y, x=t)), abs=1e-9)
    assert d["riemann"] == pytest.approx(d["trapezoid"], abs=1e-9)  # full day: y0 = yn = 0
    assert d["err_trapezoid"] == pytest.approx(-229.11, abs=0.01)
    assert d["simp_first"] == pytest.approx(2832.58, abs=0.01)
    assert d["pred_trap"] == pytest.approx(d["err_trapezoid"], rel=0.02)  # Euler–Maclaurin end terms
    assert d["pred_simp"] == pytest.approx(d["err_simpson"], rel=0.10)
    assert abs(d["err_trapezoid"]) <= d["bound_trap"] and abs(d["err_simpson"]) <= d["bound_simp"]


def test_rule_steps_orders():
    d = energy.rule_steps(172, 16)
    assert d["ratio_trapezoid"] == pytest.approx(4, rel=0.02)
    assert d["ratio_simpson"] == pytest.approx(16, rel=0.02)
    half = energy.rule_steps(172, 16, half_day=True)
    assert half["ratio_riemann"] == pytest.approx(2, rel=0.05)  # end value at noon is not 0
    with pytest.raises(ValueError):
        energy.rule_steps(172, 5)


@pytest.mark.parametrize("n", [172, 355])
def test_h0_steps_ftc(n):
    d = energy.h0_steps(n)
    assert d["ftc"] == pytest.approx(d["exact"], rel=1e-10)  # G(t_ss) − G(t_sr) = closed form
    assert d["quad"] == pytest.approx(d["exact"], rel=1e-8)
    assert d["dG"] == pytest.approx(d["g0_t"], rel=1e-6)  # G′ = g0
    assert d["t_sr"] == pytest.approx(float(sun.sunrise_exact(n)), abs=1e-9)
    assert d["day_length"] == pytest.approx(2 * d["ws"] / d["omega"])
    assert d["term_sin"] + d["term_ws"] == pytest.approx(d["exact"] * np.pi / (24 * d["i0"]))
