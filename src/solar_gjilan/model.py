"""Predict daily energy from weather: least squares and random forest (milestone M3, step 2).

Course math: linear regression and random forest (first-lecture topics), linear algebra.

1. **Dataset.** One row per complete day (``daily_dataset``). Target y = own daily kWh
   of the 5 kWp system at 35° (M2 model). Features are weather and calendar only:
   ERA5 daylight means of cloud cover, temperature, humidity and wind, sin/cos of the
   day of year, and the clear-sky kWh of the date. **No radiation feature**: the
   radiation *is* the answer (target leakage). Split by time: train 2005–2022, test 2023.
2. **Simple regression** y = a + b·x: least squares gives b = cov(x, y) / var(x),
   a = ȳ − b·x̄.
3. **Multiple regression** y = Xβ + ε: least squares minimises ‖y − Xβ‖². Setting the
   gradient to 0 gives the normal equations XᵀX β = Xᵀy. sklearn's
   ``LinearRegression`` solves the same problem (via an SVD-based ``lstsq``); the
   notebook checks it against ``np.linalg.lstsq`` and against solving the normal
   equations directly.
4. **Random forest** (Breiman 2001): many decision trees on bootstrap samples,
   prediction = their mean. It captures non-linear effects (cloud × season) without
   hand-made features, but can overfit (train R² much higher than test R²).

Run ``uv run python -m solar_gjilan.model`` to print the summary and write
``data/processed/model_summary.json``.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score

from solar_gjilan import clean, data, energy, power
from solar_gjilan import config as cfg

SUMMARY_PATH = cfg.PROCESSED_DIR / "model_summary.json"
TEST_YEAR = cfg.END_YEAR
TARGET = "kwh"
FEATURES = ["cloud_era5_day", "temp_era5_day", "rh_era5_day", "wind_era5_day", "doy_sin", "doy_cos", "clear_kwh"]
LADDER = {
    "cloud": ["cloud_era5_day"],
    "+ clear sky": ["cloud_era5_day", "clear_kwh"],
    "+ temp, humidity": ["cloud_era5_day", "clear_kwh", "temp_era5_day", "rh_era5_day"],
    "all 7": FEATURES,
    "all 7 + clear×cloud": [*FEATURES, "clear_x_cloud"],
}
# Columns that carry the measured radiation (or a value derived from it): never a feature.
LEAKAGE = re.compile(r"ghi|bhi|dhi|poa|p_w|p35|e_kwh|e35|h_kwh|h0|kt|g0|sun_height|clear_cal|ratio|kwh$")
SEASONS = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
           6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
RF_PARAMS: dict[str, Any] = {"n_estimators": 300, "min_samples_leaf": 5, "random_state": 0, "n_jobs": -1}


def check_no_leakage(features: Sequence[str]) -> None:
    """Raise if a feature name looks like a radiation / energy column."""
    bad = [f for f in features if LEAKAGE.search(f) and f not in ("clear_kwh", "clear_x_cloud")]
    if bad:
        raise ValueError(f"radiation-derived features not allowed (target leakage): {bad}")


# --- 1. Dataset ------------------------------------------------------------------------


def add_features(ds: pd.DataFrame) -> pd.DataFrame:
    """Calendar features (sin/cos of the day of year), season and the clear×cloud interaction."""
    out = ds.copy()
    idx = data.time_index(out)
    doy = idx.day_of_year.to_numpy()
    out["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    out["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    out["clear_x_cloud"] = out["clear_kwh"] * out["cloud_era5_day"] / 100
    out["year"] = idx.year
    out["month"] = idx.month
    out["season"] = idx.month.map(SEASONS)
    return out


def daily_dataset(hourly: pd.DataFrame | None = None, daily: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per complete day: own kWh at 35° (target), raw clear-sky kWh, ERA5 weather, calendar.

    Shared by regression and probability. Clear sky = ``energy.clearsky_daily_kwh``
    (same grid, model and day rule as the measured kWh), not calibrated here.
    """
    hourly = clean.load_hourly() if hourly is None else hourly
    daily = clean.load_daily() if daily is None else daily
    idx = data.time_index(hourly)
    frame = energy.model_frame(hourly, power.sun_angles(idx))
    own = energy.daily_kwh(frame, "p_own_w").rename(TARGET)
    clear = energy.clearsky_daily_kwh(idx)
    weather = daily[["cloud_era5_day", "temp_era5_day", "rh_era5_day", "wind_era5_day", "complete"]]
    ds = weather.join(own, how="inner").join(clear, how="inner")
    ds = ds[ds["complete"].astype(bool) & ds[TARGET].notna() & ds["clear_kwh"].notna()].drop(columns="complete")
    return add_features(ds)


def split(ds: pd.DataFrame, test_year: int = TEST_YEAR) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Time split: train = years before ``test_year``, test = ``test_year``."""
    return ds[ds["year"] < test_year], ds[ds["year"] == test_year]


def scores(y: Any, p: Any) -> dict[str, float]:
    """R² and RMSE [kWh]."""
    return {"r2": float(r2_score(y, p)), "rmse": float(np.sqrt(mean_squared_error(y, p)))}


# --- 2. Least squares --------------------------------------------------------------------


def simple_regression(x: Any, y: Any) -> dict[str, float]:
    """y = a + b·x by least squares: b = cov(x, y) / var(x), a = ȳ − b·x̄."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    b = float(np.cov(x, y, ddof=0)[0, 1] / np.var(x))
    return {"intercept": float(y.mean() - b * x.mean()), "slope": b}


def regression_steps(x: Any, y: Any, slope: float, x_test: Any = None, y_test: Any = None) -> dict[str, float]:
    """Every number of the one-feature least-squares fit, for the step-by-step display (Math page).

    Normal equations: ∂SSE/∂a = 0 ⇒ a = ȳ − b·x̄; ∂SSE/∂b = 0 ⇒ b* = Sxy / Sxx, with the centred sums
    Sxx = Σ(x − x̄)², Sxy = Σ(x − x̄)(y − ȳ), Syy = Σ(y − ȳ)². SSE_min = Syy − b*·Sxy, R² = 1 − SSE/Syy = r².
    ``mse`` is the mean squared error of the line with slope ``slope`` (and its best intercept);
    ``mse_mean`` = Syy/n is the error of predicting ȳ for every day (slope 0). ``r2_test``: R² of the
    fitted line on (x_test, y_test), NaN if not given.
    """
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    n = x.size
    dx, dy = x - x.mean(), y - y.mean()
    sxx, sxy, syy = float(dx @ dx), float(dx @ dy), float(dy @ dy)
    b = sxy / sxx
    a = float(y.mean() - b * x.mean())
    sse_min = syy - b * sxy
    r2_test = float("nan")
    if x_test is not None and y_test is not None:
        xt, yt = np.asarray(x_test, dtype=float), np.asarray(y_test, dtype=float)
        r2_test = float(1 - ((yt - a - b * xt) ** 2).sum() / ((yt - yt.mean()) ** 2).sum())
    return {
        "n": n, "x_mean": float(x.mean()), "y_mean": float(y.mean()), "sxx": sxx, "sxy": sxy, "syy": syy,
        "slope": b, "intercept": a, "sse_min": sse_min, "mse_min": sse_min / n,
        "mse": float(sse_curve(x, y, slope)) / n, "mse_mean": syy / n,
        "r": sxy / float(np.sqrt(sxx * syy)), "r2": 1 - sse_min / syy, "r2_test": r2_test,
    }


def sse_curve(x: Any, y: Any, slopes: Any) -> np.ndarray:
    """Sum of squared errors SSE(b) = Σ (yᵢ − a − b xᵢ)² for each slope b, with the best intercept a = ȳ − b·x̄.

    With that a, SSE(b) = Σ ((yᵢ − ȳ) − b (xᵢ − x̄))² = Syy − 2b·Sxy + b²·Sxx: a parabola in b (Sxx > 0,
    opens upward). dSSE/db = −2Sxy + 2b·Sxx = 0 gives the least-squares slope b* = Sxy / Sxx = cov / var.
    """
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    dx, dy = x - x.mean(), y - y.mean()
    b = np.asarray(slopes, dtype=float)
    return (dy @ dy) - 2 * b * (dx @ dy) + b**2 * (dx @ dx)


def least_squares_check(x: Any, y: Any, model: LinearRegression) -> dict[str, float]:
    """sklearn vs ``np.linalg.lstsq`` vs normal equations XᵀXβ = Xᵀy (with a column of ones)."""
    xa = np.column_stack([np.ones(len(x)), np.asarray(x, dtype=float)])
    y = np.asarray(y, dtype=float)
    beta_lstsq = np.linalg.lstsq(xa, y, rcond=None)[0]
    beta_normal = np.linalg.solve(xa.T @ xa, xa.T @ y)
    beta_sk = np.concatenate([[model.intercept_], model.coef_])
    return {
        "max_diff_lstsq_vs_sklearn": float(np.abs(beta_lstsq - beta_sk).max()),
        "max_diff_normal_eq_vs_lstsq": float(np.abs(beta_normal - beta_lstsq).max()),
        "condition_number": float(np.linalg.cond(xa)),
    }


def fit_linear(train: pd.DataFrame, test: pd.DataFrame, features: Sequence[str] = FEATURES) -> dict[str, Any]:
    """Multiple linear regression: coefficients, standardised effects, scores, least-squares check."""
    check_no_leakage(features)
    feats = list(features)
    m = LinearRegression().fit(train[feats], train[TARGET])
    coef = pd.Series(m.coef_, index=feats)
    return {
        "model": m,
        "intercept": float(m.intercept_),
        "coef": coef,
        "coef_per_std": coef * train[feats].std(),  # kWh change per one standard deviation of the feature
        "train": scores(train[TARGET], m.predict(train[feats])),
        "test": scores(test[TARGET], m.predict(test[feats])),
        "check": least_squares_check(train[feats], train[TARGET], m),
    }


def fit_rf(train: pd.DataFrame, test: pd.DataFrame, features: Sequence[str] = FEATURES) -> dict[str, Any]:
    """Random forest with fixed, untuned settings (no peeking at the test year)."""
    check_no_leakage(features)
    feats = list(features)
    m = RandomForestRegressor(**RF_PARAMS).fit(train[feats], train[TARGET])
    return {
        "model": m,
        "importance": pd.Series(m.feature_importances_, index=feats).sort_values(ascending=False),
        "train": scores(train[TARGET], m.predict(train[feats])),
        "test": scores(test[TARGET], m.predict(test[feats])),
    }


def climatology(train: pd.DataFrame, test: pd.DataFrame) -> dict[str, float]:
    """Baseline without weather: predict the training mean of the calendar month."""
    mean = train.groupby("month")[TARGET].mean()
    return scores(test[TARGET], test["month"].map(mean))


def loyo_rmse(ds: pd.DataFrame, features: Sequence[str],
              make: Callable[[], Any] = LinearRegression) -> pd.Series:
    """Leave-one-year-out RMSE over the training years: how much one test year can vary."""
    feats = list(features)
    train_all = ds[ds["year"] < TEST_YEAR]
    out = {}
    for yr in sorted(train_all["year"].unique()):
        tr, te = train_all[train_all["year"] != yr], train_all[train_all["year"] == yr]
        out[int(yr)] = scores(te[TARGET], make().fit(tr[feats], tr[TARGET]).predict(te[feats]))["rmse"]
    return pd.Series(out, name="rmse")


def ablation(ds: pd.DataFrame) -> pd.DataFrame:
    """What each feature group adds: test 2023 scores and the leave-one-year-out RMSE range."""
    train, test = split(ds)
    rows = [{"model": "climatology (month mean)", **climatology(train, test)}]
    for name, feats in LADDER.items():
        fit = fit_linear(train, test, feats)
        lo = loyo_rmse(ds, feats)
        rows.append({"model": f"linear: {name}", **fit["test"],
                     "loyo_rmse_min": float(lo.min()), "loyo_rmse_median": float(lo.median()), "loyo_rmse_max": float(lo.max())})
    rf = fit_rf(train, test)
    rows.append({"model": "random forest: all 7", **rf["test"]})
    return pd.DataFrame(rows).set_index("model")


def predictions(ds: pd.DataFrame) -> pd.DataFrame:
    """Test-year actual vs linear and random-forest predictions (for the plots)."""
    train, test = split(ds)
    lin, rf = fit_linear(train, test), fit_rf(train, test)
    return pd.DataFrame({
        "actual": test[TARGET],
        "linear": lin["model"].predict(test[FEATURES]),
        "forest": rf["model"].predict(test[FEATURES]),
    }, index=test.index)


# --- Summary / CLI ---------------------------------------------------------------------------


def build_summary(ds: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M3 step 2 reports, JSON-ready."""
    ds = daily_dataset() if ds is None else ds
    train, test = split(ds)
    lin = fit_linear(train, test)
    rf = fit_rf(train, test)
    simple = simple_regression(train["cloud_era5_day"], train[TARGET])
    lin.pop("model")
    rf.pop("model")
    lin["check"] = {k: f"{v:.2e}" for k, v in lin["check"].items()}  # tiny differences would round to 0
    return energy._jsonable({
        "n_days": {"all": len(ds), "train": len(train), "test": len(test)},
        "target": "own daily kWh, 5 kWp at 35° (M2 model)",
        "features": FEATURES,
        "test_mean_kwh": float(test[TARGET].mean()),
        "test_std_kwh": float(test[TARGET].std()),
        "simple_cloud": {**simple, "test": scores(test[TARGET], simple["intercept"] + simple["slope"] * test["cloud_era5_day"])},
        "linear": lin,
        "forest": rf,
        "ablation": ablation(ds),
        "correlation_with_target": ds[[TARGET, *FEATURES]].corr()[TARGET].drop(TARGET),
    })


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M3: daily kWh from weather, linear regression vs random forest (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    print(f"days {s['n_days']}; test mean {s['test_mean_kwh']:.2f} kWh (std {s['test_std_kwh']:.2f})")
    print(f"simple cloud-only: {s['simple_cloud']}")
    print(f"linear: test {s['linear']['test']} train {s['linear']['train']}; check {s['linear']['check']}")
    print(f"coef {s['linear']['coef']}")
    print(f"forest: test {s['forest']['test']} train {s['forest']['train']}; importance {s['forest']['importance']}")
    print(pd.DataFrame(s["ablation"]).round(3).to_string())
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
