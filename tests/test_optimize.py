"""Offline tests for optimize.py (M3 step 1) and energy.hour_weights: synthetic sun + fixtures."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from solar_gjilan import clean, data, energy, optimize

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cleaned_fixture() -> pd.DataFrame:
    pvgis = data.load_pvgis_hourly(path=FIX / "pvgis_hourly_sample.csv")
    pvgis35 = data.load_pvgis_hourly(35, path=FIX / "pvgis_tilt35_sample.csv")
    era5 = data.load_openmeteo_hourly(path=FIX / "openmeteo_hourly_sample.csv")
    df = clean.add_geometry(clean.align(*clean.rename_and_convert(pvgis, pvgis35, era5)))
    return clean.fill_short_gaps(clean.apply_gaps(df, clean.detect_gaps(df)))


@pytest.fixture(scope="module")
def synthetic() -> dict[str, np.ndarray]:
    """Sun always due south (azimuth 180°), elevation 5–75°: cos θ = sin(α + β) ≥ 0, so no clip."""
    rng = np.random.default_rng(0)
    n = 2000
    elev = rng.uniform(5, 75, n)
    ghi = rng.uniform(50, 900, n)
    bhi = ghi * rng.uniform(0.2, 0.8, n)
    return {"ghi": ghi, "bhi": bhi, "dhi": ghi - bhi, "elevation": elev, "azimuth": np.full(n, 180.0),
            "w": np.full(n, 1 / n), "month": rng.integers(1, 13, n)}


# --- hour weights ------------------------------------------------------------------------------


def test_hour_weights_reproduce_complete_day_mean(cleaned_fixture):
    daily = clean.build_daily(cleaned_fixture)
    w = energy.hour_weights(cleaned_fixture, daily["complete"])
    expected = energy.yearly_kwh(energy.daily_kwh(cleaned_fixture, "p_w"), daily["complete"])["complete_day_mean"]
    assert w @ np.nan_to_num(cleaned_fixture["p_w"].to_numpy()) / 1000 == pytest.approx(expected, rel=1e-9)
    assert expected > 0
    assert (w >= 0).all() and (w == 0).any()  # the partial local day gets weight 0


# --- closed form (unclipped) ----------------------------------------------------------------------


def test_sweep_equals_closed_form_without_clip(synthetic):
    assert optimize.clip_share(synthetic, 60) == 0
    numeric = optimize.yearly_curve(synthetic)
    abc = optimize.closed_form(synthetic).iloc[0]
    np.testing.assert_allclose(numeric, optimize.closed_form_curve(abc), rtol=1e-9)


def test_grid_and_brent_find_atan_b_over_a(synthetic):
    abc = optimize.closed_form(synthetic).iloc[0]
    best = optimize.best_tilt(synthetic)
    assert best["grid_tilt"] == pytest.approx(abc["beta_star"], abs=0.5)
    assert best["brent_tilt"] == pytest.approx(abc["beta_star"], abs=0.05)
    assert best["gain_vs_flat_pct"] > 0


def test_second_derivative_is_minus_e_minus_c(synthetic):
    """E'' = −(E − C) for E = A cos β + B sin β + C (per rad²), so E is concave where E > C."""
    abc = optimize.closed_form(synthetic).iloc[0]
    b = np.linspace(0.1, 1.4, 200)  # radians
    e = optimize.closed_form_curve(abc, np.rad2deg(b))
    d2 = np.gradient(np.gradient(e, b), b)
    np.testing.assert_allclose(d2[2:-2], -(e - abc["C"])[2:-2], rtol=1e-3)
    assert (d2[2:-2] < 0).all()


def test_monthly_coefficients_add_up_to_year(synthetic):
    month = optimize.closed_form(synthetic, by_month=True)
    year = optimize.closed_form(synthetic).iloc[0]
    for c in ("A", "B", "C"):
        assert month[c].sum() == pytest.approx(year[c], rel=1e-12)


# --- seasons, clear sky ------------------------------------------------------------------------------


def test_seasonal_gains():
    tilts = np.array([0.0, 30.0, 60.0])
    monthly = np.tile([1.0, 2.0, 1.0], (12, 1))
    monthly[[0, 1, 2, 9, 10, 11]] = [0.5, 1.0, 1.5]  # winter months prefer 60°
    s = optimize.seasonal(monthly, tilts)
    assert s["best_tilt_by_month"][1] == 60 and s["best_tilt_by_month"][6] == 30
    assert s["summer_tilt"] == 30 and s["winter_tilt"] == 60
    assert s["two_season_gain_pct"] == pytest.approx(100 * (21 / 18 - 1))
    assert s["monthly_retilt_kwh"] >= s["two_season_kwh"] >= s["fixed_kwh"]


def test_clearsky_optimum_2023():
    cs = optimize.clearsky_optimum(2023)
    assert cs["tilt"] == pytest.approx(39, abs=2)
    assert cs["gain_vs_flat_pct"] == pytest.approx(23, abs=2)


# --- step-by-step numbers (Math page, Optimization tab) ------------------------


def test_tilt_steps_closed_form_and_newton():
    abc = {"A": 4385.2948, "B": 2477.6044, "C": 1952.8562}
    tilts = np.arange(0.0, 91.0)
    kwh = optimize.closed_form_curve(abc, tilts)
    for beta in (45, 0, 90):
        d = optimize.tilt_steps(abc, tilts, kwh, beta)
        assert d["beta_star"] == pytest.approx(np.degrees(np.arctan2(abc["B"], abc["A"])))
        assert d["newton"][-1] == pytest.approx(d["beta_star"], abs=1e-6)  # Newton on E′ converges
    assert d["beta_star"] == pytest.approx(29.47, abs=0.01)
    assert d["d2_star_deg"] == pytest.approx(-d["R"] * (np.pi / 180) ** 2)
    assert d["e_max_cf"] == pytest.approx(d["R"] + d["C"])
    assert d["band_half"] == pytest.approx(9.55, abs=0.01)  # 1 % loss band from the Taylor polynomial
    d = optimize.tilt_steps(abc, tilts, kwh, 45)
    assert d["d1_cf"] == pytest.approx(d["d1_grid"], abs=0.01)  # grid = closed form here


# --- function study: every property of E(β) through its derivatives ------------

ABC = {"A": 4385.2948, "B": 2477.6044, "C": 1952.8562}


def test_closed_form_derivatives_match_central_differences():
    b, h = np.linspace(1, 89, 45), 1e-3
    d1, d2 = optimize.closed_form_derivatives(ABC, b)
    e0, ep, em = (optimize.closed_form_curve(ABC, x) for x in (b, b + h, b - h))
    np.testing.assert_allclose(d1, (ep - em) / (2 * h), atol=1e-5)
    np.testing.assert_allclose(d2, (ep - 2 * e0 + em) / h**2, atol=1e-2)


def test_function_study_values():
    st = optimize.function_study(ABC)
    assert st["beta_star"] == pytest.approx(29.466, abs=1e-3)
    assert st["points"]["e"] == pytest.approx([6338.15, 6989.65, 4430.46], abs=0.01)
    assert st["points"]["d1"] == pytest.approx([43.24, 0, -76.54], abs=0.01)
    assert st["points"]["d1"][1] == pytest.approx(0, abs=1e-10)
    assert st["points"]["d2"][1] == pytest.approx(-1.534, abs=1e-3)
    assert st["R"] == pytest.approx(5036.80, abs=0.01) and st["tan_star"] == pytest.approx(0.5650, abs=1e-4)
    assert st["min"] == {"tilt": 90.0, "kwh": pytest.approx(4430.46, abs=0.01)}
    assert st["inflections"] == pytest.approx([-60.53, 119.47], abs=0.01)
    assert st["zeros"] == pytest.approx([-83.35, 142.28], abs=0.01)
    np.testing.assert_allclose(optimize.closed_form_curve(ABC, st["zeros"]), 0, atol=1e-8)
    np.testing.assert_allclose(optimize.closed_form_derivatives(ABC, st["inflections"])[1], 0, atol=1e-12)
    assert optimize.closed_form_curve(ABC, st["same_as_flat"]) == pytest.approx(st["points"]["e"][0])


def test_function_study_agrees_with_brute_force():
    st = optimize.function_study(ABC)
    b = np.linspace(0, 90, 9001)
    e = optimize.closed_form_curve(ABC, b)
    assert b[np.argmax(e)] == pytest.approx(st["max"]["tilt"], abs=0.01)
    assert b[np.argmin(e)] == st["min"]["tilt"]
    assert (np.diff(e[b <= st["beta_star"]]) > 0).all() and (np.diff(e[b >= st["beta_star"]]) < 0).all()
    assert (e > 0).all() and (optimize.closed_form_derivatives(ABC, b)[1] < 0).all()


def test_function_study_other_coefficients():
    assert optimize.function_study({"A": 1.0, "B": 2.0, "C": 0.5})["min"]["tilt"] == 0  # B > A: flat is the minimum
    assert optimize.function_study({"A": 1.0, "B": 2.0, "C": 10.0})["zeros"] == []  # C > R: never 0
    for bad in ({"A": 0.0, "B": 1.0, "C": 1.0}, {"A": 1.0, "B": -1.0, "C": 1.0}):
        with pytest.raises(ValueError):
            optimize.function_study(bad)


def test_curve_check():
    good = optimize.curve_check(optimize.closed_form_curve(ABC))
    assert good["increasing_before"] and good["decreasing_after"] and good["concave"]
    assert good["peak_tilt"] == 29 and good["min_tilt"] == 90
    humps = optimize.curve_check(np.sin(np.deg2rad(6 * optimize.TILTS)))
    assert not (humps["increasing_before"] and humps["decreasing_after"])
    assert not humps["concave"]
