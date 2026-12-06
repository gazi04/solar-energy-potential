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
