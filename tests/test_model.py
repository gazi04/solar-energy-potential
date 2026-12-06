"""Offline tests for model.py (M3 step 2): least squares, leakage rules, time split (synthetic data)."""

import numpy as np
import pandas as pd
import pytest

from solar_gjilan import model


@pytest.fixture(scope="module")
def synthetic_ds() -> pd.DataFrame:
    """Daily frame 2019–2023 with the model's columns and y = Xβ + small noise."""
    rng = np.random.default_rng(1)
    idx = pd.date_range("2019-01-01", "2023-12-31", freq="D", name="date")
    n = len(idx)
    ds = pd.DataFrame({
        "cloud_era5_day": rng.uniform(0, 100, n),
        "temp_era5_day": rng.normal(12, 8, n),
        "rh_era5_day": rng.uniform(30, 95, n),
        "wind_era5_day": rng.uniform(0, 6, n),
        "clear_kwh": rng.uniform(10, 34, n),
    }, index=idx)
    ds["kwh"] = 0.0
    ds = model.add_features(ds)
    beta = np.array([-0.1, 0.3, -0.2, -1.0, 1.5, -2.0, 0.6])
    ds["kwh"] = 5 + ds[model.FEATURES].to_numpy() @ beta + rng.normal(0, 0.01, n)
    return ds


def test_simple_regression_equals_polyfit():
    rng = np.random.default_rng(2)
    x = rng.uniform(0, 100, 500)
    y = 30 - 0.2 * x + rng.normal(0, 2, 500)
    s = model.simple_regression(x, y)
    slope, intercept = np.polyfit(x, y, 1)
    assert s["slope"] == pytest.approx(slope, rel=1e-10)
    assert s["intercept"] == pytest.approx(intercept, rel=1e-10)


def test_linear_recovers_coefficients_and_matches_lstsq(synthetic_ds):
    train, test = model.split(synthetic_ds)
    fit = model.fit_linear(train, test)
    np.testing.assert_allclose(fit["coef"].to_numpy(), [-0.1, 0.3, -0.2, -1.0, 1.5, -2.0, 0.6], atol=2e-3)
    assert fit["intercept"] == pytest.approx(5, abs=0.02)
    assert fit["check"]["max_diff_lstsq_vs_sklearn"] < 1e-8
    assert fit["check"]["max_diff_normal_eq_vs_lstsq"] < 1e-6
    assert fit["test"]["r2"] > 0.999


def test_time_split(synthetic_ds):
    train, test = model.split(synthetic_ds)
    assert train["year"].max() == 2022 and set(test["year"]) == {2023}
    assert len(train) + len(test) == len(synthetic_ds)


def test_no_radiation_features():
    for feats in model.LADDER.values():
        model.check_no_leakage(feats)  # must not raise
    for bad in (["ghi"], ["e35_kwh"], ["clear_cal"], ["kt_daily"], ["poa35"], ["h_kwh_m2"], ["sun_height_pvgis"]):
        with pytest.raises(ValueError):
            model.check_no_leakage(bad)


def test_calendar_features(synthetic_ds):
    assert np.allclose(synthetic_ds["doy_sin"] ** 2 + synthetic_ds["doy_cos"] ** 2, 1)
    assert synthetic_ds.loc["2023-01-15", "season"] == "DJF"
    assert synthetic_ds.loc["2023-07-15", "season"] == "JJA"


def test_loyo_one_value_per_training_year(synthetic_ds):
    lo = model.loyo_rmse(synthetic_ds, model.FEATURES)
    assert list(lo.index) == [2019, 2020, 2021, 2022]
    assert (lo < 0.05).all()


def test_forest_runs(synthetic_ds):
    train, test = model.split(synthetic_ds)
    rf = model.fit_rf(train, test)
    assert rf["train"]["r2"] >= rf["test"]["r2"] - 0.05
    assert rf["importance"].sum() == pytest.approx(1)


def test_sse_curve_is_parabola_with_minimum_at_least_squares_slope():
    rng = np.random.default_rng(3)
    x = rng.uniform(0, 100, 400)
    y = 30 - 0.2 * x + rng.normal(0, 3, 400)
    b_star = model.simple_regression(x, y)["slope"]
    slopes = np.linspace(b_star - 0.1, b_star + 0.1, 201)
    sse = model.sse_curve(x, y, slopes)
    assert slopes[np.argmin(sse)] == pytest.approx(b_star, abs=1e-3)
    for b in (b_star, b_star + 0.05):  # direct sum with a = ȳ − b x̄
        a = y.mean() - b * x.mean()
        assert float(model.sse_curve(x, y, b)) == pytest.approx(float(np.sum((y - a - b * x) ** 2)), rel=1e-10)


def test_regression_steps_normal_equations():
    rng = np.random.default_rng(0)
    x = rng.uniform(0, 100, 500)
    y = 30 - 0.2 * x + rng.normal(0, 3, x.size)
    d = model.regression_steps(x, y, 0.0, x[:100], y[:100])
    ls = model.simple_regression(x, y)
    assert d["slope"] == pytest.approx(ls["slope"]) and d["intercept"] == pytest.approx(ls["intercept"])
    assert d["r2"] == pytest.approx(d["r"] ** 2)
    assert d["mse"] == pytest.approx(np.var(y))  # slope 0 = predict the mean
    assert d["mse_min"] < d["mse"]
    assert d["mse_min"] == pytest.approx(np.mean((y - ls["intercept"] - ls["slope"] * x) ** 2))
    assert 0 < d["r2_test"] < 1
