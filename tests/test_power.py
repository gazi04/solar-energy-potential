"""Offline tests for power.py (M2): dot product, transposition, power, clear sky."""

from pathlib import Path

import numpy as np
import pandas as pd
import pvlib
import pytest

from solar_gjilan import clean, data, energy, power

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def fixture_hourly() -> pd.DataFrame:
    """21–22 June 2023 (horizontal + 35° PVGIS, ERA5), aligned, with geometry."""
    pvgis = data.load_pvgis_hourly(path=FIX / "pvgis_hourly_sample.csv")
    pvgis35 = data.load_pvgis_hourly(35, path=FIX / "pvgis_tilt35_sample.csv")
    era5 = data.load_openmeteo_hourly(path=FIX / "openmeteo_hourly_sample.csv")
    pv, pv35, era = clean.rename_and_convert(pvgis, pvgis35, era5)
    return clean.add_geometry(clean.align(pv, pv35, era))


# --- vectors and the dot product ----------------------------------------------


def test_cos_incidence_equals_pvlib_aoi():
    rng = np.random.default_rng(0)
    elev, az = rng.uniform(0, 90, 500), rng.uniform(0, 360, 500)
    tilt, paz = np.array([0.0, 20.0, 35.0, 60.0, 90.0]), np.array([180.0, 180.0, 150.0, 200.0, 90.0])
    own = power.cos_incidence(power.sun_vectors(elev, az), power.panel_normals(tilt, paz))
    ref = np.cos(np.deg2rad(pvlib.irradiance.aoi(tilt[None, :], paz[None, :], 90 - elev[:, None], az[:, None])))
    assert own.shape == (500, 5)
    assert np.allclose(own, np.clip(ref, 0, None), atol=1e-9)


def test_flat_panel_cos_is_sin_elevation():
    elev = np.array([5.0, 30.0, 71.0])
    cos_t = power.cos_incidence(power.sun_vectors(elev, [100.0, 180.0, 250.0]), power.panel_normals(0.0))
    assert np.allclose(cos_t[:, 0], np.sin(np.deg2rad(elev)))


def test_panel_facing_the_sun_gets_cos_one_and_back_gets_zero():
    s = power.sun_vectors([40.0], [180.0])
    n = power.panel_normals([50.0, 50.0], [180.0, 0.0])  # 90° − 40° = 50° tilt faces the sun; second faces away
    assert power.cos_incidence(s, n)[0] == pytest.approx([1.0, 0.0], abs=1e-12)


def test_south_normal_matches_course_form():
    b = np.deg2rad(35)
    assert np.allclose(power.panel_normals(35.0)[0], [0.0, -np.sin(b), np.cos(b)], atol=1e-12)


def test_tilt_sweep_shape():
    out = power.poa_arrays(np.full(4, 500.0), np.full(4, 300.0), np.full(4, 200.0),
                           np.full(4, 40.0), np.full(4, 180.0), tilt=np.arange(91))
    assert out["global"].shape == (4, 91)
    assert np.allclose(out["global"][:, 0], 500.0)  # flat panel: POA = GHI


# --- transposition --------------------------------------------------------------


def test_poa_equals_pvlib_isotropic(fixture_hourly):
    own = power.poa(fixture_hourly)["poa_global"]
    ref = power.poa_model(fixture_hourly, "isotropic")
    assert np.allclose(own, ref, atol=1e-6)


def test_flat_poa_equals_ghi(fixture_hourly):
    flat = power.poa(fixture_hourly, tilt=0.0)["poa_global"]
    assert np.allclose(flat, fixture_hourly["ghi"], atol=1e-9)


def test_nan_only_in_data_gaps_and_no_beam_at_night():
    idx = pd.date_range("2023-06-21 00:00", periods=4, freq="h", tz="UTC")
    hourly = pd.DataFrame({"ghi": [0.0, np.nan, 600.0, 600.0], "bhi": [0.0, np.nan, 400.0, 400.0],
                           "dhi": [0.0, np.nan, 200.0, 200.0]}, index=idx)
    angles = pd.DataFrame({"elevation": [-10.0, 30.0, 50.0, -0.5], "azimuth": [0.0, 120.0, 180.0, 300.0]}, index=idx)
    p = power.poa(hourly, angles=angles)
    assert p["poa_global"].isna().tolist() == [False, True, False, False]
    assert p["poa_beam"].iloc[0] == 0.0 and p["poa_beam"].iloc[3] == 0.0


def test_beam_normal_is_bhi_over_sin_alpha():
    assert power.beam_normal([500.0], [30.0])[0] == pytest.approx(1000.0)
    assert power.beam_normal([5.0], [-1.0])[0] == 0.0


def test_own_daily_poa_close_to_pvgis_35(fixture_hourly):
    # Measured during planning: isotropic is 1.0–1.1 % below PVGIS on these clear June days.
    own = power.poa(fixture_hourly)["poa_global"]
    day = data.time_index(fixture_hourly).date
    ratio = own.groupby(day).sum() / fixture_hourly["poa35"].groupby(day).sum()
    assert ratio.between(0.97, 1.0).all()


# --- power and clear sky ------------------------------------------------------------


def test_pv_power_course_formula():
    assert power.pv_power(np.array([1000.0, 500.0, 0.0])) == pytest.approx([4300.0, 2150.0, 0.0])


def test_clear_june_day_about_33_kwh():
    assert energy.clearsky_kwh("2023-06-21", 35) == pytest.approx(32.7, abs=1.5)


def test_clear_december_day_tilt_beats_flat():
    assert energy.clearsky_kwh("2023-12-21", 35) > 2 * energy.clearsky_kwh("2023-12-21", 0)
