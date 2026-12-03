"""Offline tests for temperature.py (M4 step 1): Faiman cell temperature and derating."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from solar_gjilan import clean, data, energy, optimize, power
from solar_gjilan import config as cfg
from solar_gjilan import temperature as temp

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
    rng = np.random.default_rng(1)
    n = 2000
    elev = rng.uniform(5, 75, n)
    ghi = rng.uniform(50, 900, n)
    bhi = ghi * rng.uniform(0.2, 0.8, n)
    return {"ghi": ghi, "bhi": bhi, "dhi": ghi - bhi, "elevation": elev, "azimuth": np.full(n, 180.0),
            "w": np.full(n, 1 / n), "month": rng.integers(1, 13, n),
            "temp_air": rng.uniform(-5, 38, n), "wind": rng.uniform(0, 8, n)}


# --- Faiman model -----------------------------------------------------------------------------


def test_no_sun_means_air_temperature():
    assert temp.cell_temperature(0.0, 12.3, 2.0) == pytest.approx(12.3)


def test_still_air_at_1000_w():
    u0, _ = temp.FAIMAN["free_standing"]
    assert temp.cell_temperature(1000.0, 20.0, 0.0) == pytest.approx(20.0 + 1000 / u0)
    assert 1000 / u0 == pytest.approx(37.17, abs=0.01)


def test_roof_runs_hotter_and_wind_cools():
    t_free = temp.cell_temperature(800.0, 25.0, 2.0, "free_standing")
    t_roof = temp.cell_temperature(800.0, 25.0, 2.0, "roof_mounted")
    assert t_roof > t_free
    winds = np.array([0.0, 1.0, 5.0, 1e6])
    t = np.asarray(temp.cell_temperature(800.0, 25.0, winds))
    assert np.all(np.diff(t) < 0)
    assert t[-1] == pytest.approx(25.0, abs=1e-3)  # asymptote: W → ∞ gives T_air


def test_partials_match_numeric_derivatives():
    g = np.linspace(100, 1000, 901)
    w = np.linspace(0, 10, 1001)
    t_g = np.asarray(temp.cell_temperature(g, 20.0, 3.0))
    t_w = np.asarray(temp.cell_temperature(700.0, 20.0, w))
    np.testing.assert_allclose(np.gradient(t_g, g)[1:-1], temp.faiman_partials(g, 3.0)["dT_dG"][1:-1], rtol=1e-9)
    np.testing.assert_allclose(np.gradient(t_w, w)[1:-1], temp.faiman_partials(700.0, w)["dT_dW"][1:-1], rtol=1e-3)


# --- power ---------------------------------------------------------------------------------------


def test_power_loses_four_tenths_percent_per_degree():
    p25 = power.pv_power(1000.0)
    assert power.pv_power(1000.0, temp_cell=35.0) == pytest.approx(0.96 * p25)
    assert power.pv_power(1000.0, temp_cell=15.0) == pytest.approx(1.04 * p25)  # cold cells gain
    assert cfg.GAMMA_PDC == -0.004


def test_differential_is_exact_for_air_temperature(synthetic):
    """P is linear in T_air, so (∂E/∂T_air)·dT equals the change E(T_air + dT) − E(T_air)."""
    g = power.poa_arrays(synthetic["ghi"], synthetic["bhi"], synthetic["dhi"], synthetic["elevation"],
                         synthetic["azimuth"])["global"][:, 0]
    frame = pd.DataFrame({"poa": g, "temp_air": synthetic["temp_air"], "wind": synthetic["wind"]})
    s = temp.climate_sensitivity(frame, synthetic["w"], dt=2.5)
    assert s["numeric_kwh"] == pytest.approx(s["differential_kwh"], rel=1e-9)
    assert s["numeric_kwh"] < 0


# --- sweep and frame -------------------------------------------------------------------------------


def test_monthly_kwh_default_unchanged_and_temperature_lowers_hot_hours(synthetic):
    tilts = [0.0, 30.0, 60.0]
    base = optimize.monthly_kwh(synthetic, tilts)
    g = power.poa_arrays(synthetic["ghi"], synthetic["bhi"], synthetic["dhi"], synthetic["elevation"],
                         synthetic["azimuth"], tilts)["global"]
    onehot = (synthetic["month"][None, :] == np.arange(1, 13)[:, None]) * synthetic["w"][None, :]
    np.testing.assert_allclose(base, onehot @ power.pv_power(g) / 1000, rtol=1e-12)
    hot = dict(synthetic, temp_air=np.full_like(synthetic["temp_air"], 35.0))
    cold = dict(synthetic, temp_air=np.full_like(synthetic["temp_air"], -20.0))
    assert np.all(optimize.monthly_kwh(hot, tilts, mounting="free_standing").sum(axis=0) < base.sum(axis=0))
    assert np.all(optimize.monthly_kwh(cold, tilts, mounting="roof_mounted").sum(axis=0) > base.sum(axis=0))


def test_hourly_frame_on_fixture(cleaned_fixture):
    f = temp.hourly_frame(cleaned_fixture)
    for m in temp.MOUNTINGS:
        hot = f[f"t_cell_{m}"] > 25
        assert (f.loc[hot, f"p_{m}_w"] <= f.loc[hot, "p_25_w"] + 1e-9).all()
        ok = f["poa"].notna()
        assert f.loc[ok, f"t_cell_{m}"].notna().all()
    assert (f["t_cell_roof_mounted"] >= f["t_cell_free_standing"] - 1e-9).all()
    # daily kWh with temperature on the June fixture day is below the 25 °C value
    d25 = energy.daily_kwh(f, "p_25_w").dropna()
    dfree = energy.daily_kwh(f, "p_free_standing_w").dropna()
    assert (dfree <= d25).all()


def test_pvcalc_losses_multiply_to_total():
    p = data.load_pvcalc(path=FIX / "pvcalc_sample.json")
    prod = (1 + p["l_aoi"] / 100) * (1 + p["l_spec"] / 100) * (1 + p["l_tg"] / 100) * (1 - cfg.LOSS_PCT / 100)
    assert 100 * (prod - 1) == pytest.approx(p["l_total"], abs=0.01)
