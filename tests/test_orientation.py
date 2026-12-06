"""Offline tests for orientation.py (M4 step 2) and optimize.active_rows / closed_form_2d."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from solar_gjilan import clean, data, optimize
from solar_gjilan import orientation as ori

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def fixture_inp() -> dict[str, np.ndarray]:
    pvgis = data.load_pvgis_hourly(path=FIX / "pvgis_hourly_sample.csv")
    pvgis35 = data.load_pvgis_hourly(35, path=FIX / "pvgis_tilt35_sample.csv")
    era5 = data.load_openmeteo_hourly(path=FIX / "openmeteo_hourly_sample.csv")
    df = clean.add_geometry(clean.align(*clean.rename_and_convert(pvgis, pvgis35, era5)))
    hourly = clean.fill_short_gaps(clean.apply_gaps(df, clean.detect_gaps(df)))
    return optimize.prepare(hourly, clean.build_daily(hourly))


@pytest.fixture(scope="module")
def mirrored() -> dict[str, np.ndarray]:
    """Synthetic sun, azimuth 150–210°, elevation 30–70°; each hour has a twin at azimuth 360° − A.

    Morning and afternoon are mirror images, so B2 = 0 and γ* = 180°. For tilts ≤ 40° and azimuths
    150–210° the sun is never behind the panel (no clip), so the closed form is exact.
    """
    rng = np.random.default_rng(2)
    n = 1000
    az = rng.uniform(150, 180, n)
    elev = rng.uniform(30, 70, n)
    ghi = rng.uniform(200, 900, n)
    bhi = ghi * rng.uniform(0.3, 0.8, n)
    twin = lambda a: np.concatenate([a, a])  # noqa: E731
    return {"ghi": twin(ghi), "bhi": twin(bhi), "dhi": twin(ghi - bhi), "elevation": twin(elev),
            "azimuth": np.concatenate([az, 360 - az]), "w": np.full(2 * n, 1 / (2 * n)),
            "month": twin(rng.integers(1, 13, n))}


def test_active_rows_is_exact(fixture_inp):
    sub = optimize.active_rows(fixture_inp)
    assert len(sub["w"]) < len(fixture_inp["w"])
    full = optimize.monthly_kwh(fixture_inp, [0.0, 30.0, 60.0], [90.0, 180.0, 300.0], mounting="free_standing")
    part = optimize.monthly_kwh(sub, [0.0, 30.0, 60.0], [90.0, 180.0, 300.0], mounting="free_standing")
    np.testing.assert_allclose(part, full, rtol=0, atol=1e-9)


def test_mirrored_sun_faces_south_and_closed_form_equals_sweep(mirrored):
    cf = optimize.closed_form_2d(mirrored)
    assert cf["B2"] == pytest.approx(0.0, abs=1e-9 * cf["R"])
    assert cf["gamma_star"] == pytest.approx(180.0, abs=1e-6)
    tilts = np.array([0.0, 10.0, 25.0, 40.0, 40.0])
    azs = np.array([180.0, 150.0, 200.0, 210.0, 165.0])
    sweep = optimize.monthly_kwh(mirrored, tilts, azs).sum(axis=0)
    np.testing.assert_allclose(sweep, optimize.closed_form_2d_surface(cf, tilts, azs), rtol=1e-10)


def test_closed_form_2d_matches_m3_closed_form_south(fixture_inp):
    cf2 = optimize.closed_form_2d(fixture_inp)
    cf1 = optimize.closed_form(fixture_inp).iloc[0]
    assert cf2["A"] == pytest.approx(cf1["A"], rel=1e-12)
    assert cf2["C"] == pytest.approx(cf1["C"], rel=1e-12)
    # at γ = 180°: B1 cos γ + B2 sin γ = −B1 = M3's B
    assert -cf2["B1"] == pytest.approx(cf1["B"], rel=1e-9)


def test_optimizer_gradient_and_hessian_on_mirrored_sun(mirrored):
    f = ori.energy_function(mirrored, mounting=None)
    e = ori.grid(f, np.arange(0.0, 41.0, 2.0), np.arange(150.0, 211.0, 5.0))
    b = ori.best(f, e, np.arange(0.0, 41.0, 2.0), np.arange(150.0, 211.0, 5.0))
    chk = ori.closed_form_check(mirrored)
    assert b["tilt"] == pytest.approx(chk["beta_star"], abs=0.05)
    assert b["azimuth"] == pytest.approx(180.0, abs=0.05)
    np.testing.assert_allclose(b["gradient_kwh_per_deg"], 0.0, atol=1e-6 * b["kwh"])
    h = b["hessian_kwh_per_deg2"]
    assert h[0, 0] == pytest.approx(chk["H_beta_beta"], rel=1e-3)
    assert h[1, 1] == pytest.approx(chk["H_gamma_gamma"], rel=1e-3)
    assert abs(h[0, 1]) < 1e-3 * abs(h[0, 0])
    assert b["is_maximum"] and b["det_D"] > 0 and np.all(b["eigenvalues"] < 0)


def test_taylor_matches_exact_for_small_errors(mirrored):
    f = ori.energy_function(mirrored, mounting=None)
    chk = ori.closed_form_check(mirrored)
    h = np.array([[chk["H_beta_beta"], 0.0], [0.0, chk["H_gamma_gamma"]]])
    t = ori.install_errors(f, (chk["beta_star"], chk["gamma_star"]), h, steps=((1.0, 0.0), (0.0, 2.0)))
    np.testing.assert_allclose(t["taylor2_kwh"], t["exact_kwh"], rtol=0.02)
    assert (t["exact_kwh"] < 0).all()


def test_roof_table_and_bands():
    tilts = np.arange(0.0, 91.0, 2.0)
    azs = np.arange(0.0, 360.0, 5.0)
    bb, gg = np.meshgrid(tilts, azs, indexing="ij")
    e = 100 - (bb - 30) ** 2 / 10 - ((gg - 180) / 10) ** 2  # toy bowl, max 100 at (30°, 180°)

    def f(x):
        x = np.asarray(x, dtype=float)
        return 100 - (x[0] - 30) ** 2 / 10 - ((x[1] - 180) / 10) ** 2

    r = ori.roof_table(f, e, 100.0, tilts, azs)
    assert r["best_tilt"]["S"] == 30.0
    assert isinstance(r["pct_of_optimum"], pd.DataFrame)
    assert r["pct_of_optimum"].loc["S", "30"] == pytest.approx(0.0)
    assert r["pct_of_optimum"].loc["S", "15"] == pytest.approx(-22.5)
    band = ori.bands(e, tilts, azs, pcts=(1,))["1pct"]
    assert band["tilt"] == [28.0, 32.0] and band["azimuth"] == [170.0, 190.0]


# --- step-by-step numbers (Math page, Optimization tab) ------------------------


def test_point_steps_on_quadratic_bowl():
    tilts, az = np.arange(0.0, 81.0, 2.0), np.arange(60.0, 301.0, 5.0)
    h = np.array([[-1.4, 0.0], [0.0, -0.36]])
    best = {"tilt": 30.0, "azimuth": 180.0, "kwh": 6700.0, "hessian_kwh_per_deg2": h.tolist()}
    tt, aa = np.meshgrid(tilts, az, indexing="ij")
    e = 6700.0 + 0.5 * (h[0, 0] * (tt - 30) ** 2 + h[1, 1] * (aa - 180) ** 2)
    d = ori.point_steps(e, tilts, az, best, 50, 120)
    assert d["d_beta"] == pytest.approx(h[0, 0] * 20)  # central differences are exact for a quadratic
    assert d["d_gamma"] == pytest.approx(h[1, 1] * -60)
    assert d["quad_loss"] == pytest.approx(d["grid_loss"])
    assert d["D"] > 0 and d["equal_loss"] == pytest.approx(np.sqrt(1.4 / 0.36))
