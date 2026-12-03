"""Energy = integral of power over time (milestone M2, step 2; syllabus weeks 8–9).

1. **Fundamental Theorem of Calculus, exact case.** The extraterrestrial
   irradiance on a horizontal plane is g0(t) = I0 · sin α(t) with
   sin α = sin φ sin δ + cos φ cos δ cos h, h = (π/12)(t − 12). Its antiderivative
   is elementary, so the daily total has a closed form (Duffie & Beckman,
   *Solar Engineering of Thermal Processes*, eq. 1.10.3)::

       H0 = ∫ g0 dt = (24/π) · I0 · (cos φ cos δ sin ω_s + ω_s sin φ sin δ)   [Wh/m²]

   with ω_s = arccos(−tan φ tan δ) the sunset hour angle in radians. This gives
   an exact answer to measure the integration rules against.
2. **Numerical rules** (``scipy.integrate``): left Riemann sum (rectangles),
   trapezoid (straight lines between samples, error O(h²)) and Simpson
   (parabolas through three samples, error O(h⁴)). The orders hold only for
   smooth integrands; real power curves have kinks (sunrise, sun moving behind
   the panel), which ``clearsky_step_study`` shows.
3. **Daily and yearly kWh** on the hourly data: trapezoid on the HH:10 samples.
   Night values at both ends of a day are 0, so the trapezoid equals the hourly
   sum Σ P · 1 h exactly (the M1 numbers). Simpson is a comparison only.

Run ``uv run python -m solar_gjilan.energy`` to print the summary and write
``data/processed/energy_summary.json`` (every M2 number used in the notebook and slides).
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
import pandas as pd
from pvlib import irradiance, solarposition
from scipy import integrate

from solar_gjilan import clean, data, derivatives, power, sun
from solar_gjilan import config as cfg

N_YEARS = clean.N_YEARS
SUMMARY_PATH = cfg.PROCESSED_DIR / "energy_summary.json"
METHODS = ("riemann", "trapezoid", "simpson")
CLEAR_DAY = "2023-06-21"
WINTER_DAY = "2023-12-21"


# --- 1. Exact integral (FTC) ---------------------------------------------------


def _day_constants(n: int) -> tuple[float, float]:
    """I0 [W/m²] (pvlib, Spencer Earth–Sun distance) and declination δ [rad] (Spencer) for day n."""
    return float(np.asarray(irradiance.get_extra_radiation(n))), float(np.asarray(solarposition.declination_spencer71(n)))


def g0_curve(n: int, t: Any) -> Any:
    """Integrand g0(t) = I0 · sin α(t) [W/m²], t in solar hours; negative below the horizon.

    Uses ``sun.horizon_f`` (= sin α), the same δ and I0 as ``h0_exact``, so the
    numeric and exact integrals describe exactly the same function.
    """
    i0, delta = _day_constants(n)
    return i0 * sun.horizon_f(t, delta)


def h0_exact(n: int) -> float:
    """Daily extraterrestrial irradiation on a horizontal plane [Wh/m²], closed form (FTC)."""
    i0, delta = _day_constants(n)
    phi = sun.PHI
    ws = np.arccos(-np.tan(phi) * np.tan(delta))
    return float(24 / np.pi * i0 * (np.cos(phi) * np.cos(delta) * np.sin(ws) + ws * np.sin(phi) * np.sin(delta)))


def rule_errors(f: Callable[[np.ndarray], Any], a: float, b: float, exact: float,
                n_list: Sequence[int] = (8, 16, 32, 64, 128, 256)) -> pd.DataFrame:
    """|numeric − exact| for the three rules on n equal intervals of [a, b] (n even).

    Index: step h in minutes. Riemann uses the left end of each interval.
    """
    rows = []
    for n in n_list:
        if n % 2:
            raise ValueError("n must be even (classic Simpson)")
        t = np.linspace(a, b, n + 1)
        y = np.asarray(f(t), dtype=float)
        h = (b - a) / n
        rows.append(
            {
                "step_min": h * 60,
                "riemann": abs(h * y[:-1].sum() - exact),
                "trapezoid": abs(float(integrate.trapezoid(y, x=t)) - exact),
                "simpson": abs(float(integrate.simpson(y, x=t)) - exact),
            }
        )
    return pd.DataFrame(rows).set_index("step_min")


def orders(errors: pd.DataFrame, floor: float = 1e-9) -> pd.Series:
    """Error order p (error ≈ C·hᵖ) per rule: slope of log error vs log h.

    Rows with error below ``floor`` (round-off level) are left out of each fit.
    Uses ``derivatives.convergence_order`` (same least-squares slope as in M1).
    """
    return pd.Series(
        {c: float(derivatives.convergence_order(errors[[c]][errors[c] > floor]).iloc[0]) for c in errors.columns}
    )


def h0_study(n: int = 172) -> dict[str, Any]:
    """Integration-rule errors for the exact case, on [sunrise, sunset] and [sunrise, noon].

    Over the whole day g0 is 0 at both ends, so Riemann = trapezoid (both O(h²)).
    Up to solar noon the right end is not 0, and the textbook orders appear:
    Riemann 1, trapezoid 2, Simpson 4. By symmetry the exact half-day value is H0/2.
    """
    sr = float(sun.sunrise_exact(n))
    exact = h0_exact(n)

    def f(t: np.ndarray) -> Any:
        return g0_curve(n, t)

    full = rule_errors(f, sr, 24 - sr, exact)
    half = rule_errors(f, sr, 12.0, exact / 2)
    return {
        "n": n,
        "h0_exact_wh_m2": exact,
        "h0_quad_wh_m2": float(integrate.quad(lambda t: float(g0_curve(n, t)), sr, 24 - sr)[0]),
        "full_day": full,
        "half_day": half,
        "orders_full_day": orders(full, floor=1e-10 * exact),
        "orders_half_day": orders(half, floor=1e-10 * exact),
    }


# --- 2. Clear-sky power curve at round steps -------------------------------------


def clearsky_day(date: str, step_s: float, tilt: float = cfg.REF_TILT) -> tuple[np.ndarray, pd.DataFrame]:
    """Clear-sky frame over one local day (00:00 to 24:00 inclusive) and time in hours since midnight."""
    start = pd.Timestamp(date, tz=cfg.TZ)
    end = start + pd.Timedelta(days=1)
    times = pd.date_range(start, end, freq=pd.Timedelta(seconds=step_s))
    cs = power.clearsky(times.tz_convert("UTC"), tilt=tilt)
    hours = (times - start).total_seconds().to_numpy() / 3600
    return hours, cs


def clearsky_kwh(date: str, tilt: float = cfg.REF_TILT, step_s: float = 60) -> float:
    """Clear-sky energy of one local day [kWh] (trapezoid on a fine grid)."""
    x, cs = clearsky_day(date, step_s, tilt)
    return float(integrate.trapezoid(cs["power_w"].to_numpy(), x=x)) / 1000


def clearsky_step_study(date: str = CLEAR_DAY, steps_min: Sequence[float] = (60, 30, 15, 5, 1),
                        tilt: float = cfg.REF_TILT, ref_step_s: float = 10) -> dict[str, Any]:
    """Trapezoid and Simpson error on a clear-sky power curve vs a fine reference.

    Reference: Simpson on a ``ref_step_s`` grid (10 s); its own change from a 20 s
    grid is reported to show it has converged. The power curve is not smooth
    (kinks where it starts at sunrise and where cos θ reaches 0), so the orders are
    lower and less regular than in ``h0_study``. All errors are small.
    """
    x, cs = clearsky_day(date, ref_step_s, tilt)
    ref = float(integrate.simpson(cs["power_w"].to_numpy(), x=x)) / 1000
    x2, cs2 = clearsky_day(date, 2 * ref_step_s, tilt)
    ref2 = float(integrate.simpson(cs2["power_w"].to_numpy(), x=x2)) / 1000
    rows = []
    for m in steps_min:
        xs, c = clearsky_day(date, m * 60, tilt)
        y = c["power_w"].to_numpy()
        rows.append(
            {
                "step_min": m,
                "trapezoid": abs(float(integrate.trapezoid(y, x=xs)) / 1000 - ref),
                "simpson": abs(float(integrate.simpson(y, x=xs)) / 1000 - ref),
            }
        )
    errors = pd.DataFrame(rows).set_index("step_min")
    return {"date": date, "reference_kwh": ref, "reference_change_kwh": abs(ref - ref2),
            "errors_kwh": errors, "orders": orders(errors, floor=1e-12)}


# --- 3. Daily and yearly kWh on the hourly data ----------------------------------


def _integrate_day(y: np.ndarray, method: str) -> float:
    y = np.nan_to_num(y)  # NaN hours count as 0, like clean.build_daily
    if method == "riemann":
        return float(y.sum())
    if method == "trapezoid":
        return float(integrate.trapezoid(y, dx=1.0))
    if method == "simpson":
        return float(integrate.simpson(y, dx=1.0))
    raise ValueError(f"unknown method {method!r}")


def daily_kwh(hourly: pd.DataFrame, col: str, method: str = "trapezoid") -> pd.Series:
    """Energy per local day [kWh or kWh/m²] from hourly samples, Δt = 1 h.

    Same rules as ``clean.build_daily``: local calendar day (Europe/Belgrade);
    NaN hours count as 0; days with < 23 rows are dropped (UTC→local edge days);
    days without any valid hour at sun > 5° (full-gap days) are NaN, not 0.
    ``hourly`` needs ``col`` and ``elevation``.
    """
    local = data.to_local(hourly)
    day = pd.Index(data.time_index(local).date, name="date")
    values = local[col]
    out = values.groupby(day).agg(lambda s: _integrate_day(s.to_numpy(dtype=float), method)) / 1000
    sun_up = local["elevation"] > clean.GAP_THRESHOLD
    no_data = (values.notna() & sun_up).groupby(day).sum() == 0
    out[no_data] = np.nan
    out = out[values.groupby(day).size() >= 23]
    out.index = pd.DatetimeIndex(out.index, name="date")
    return out.rename(f"{col}_{method}_kwh")


def monthly_complete_mean(daily: pd.Series, complete: pd.Series) -> pd.Series:
    """Estimated energy per (year, month): mean of complete days × days in the month."""
    comp = daily[complete.reindex(daily.index).fillna(False).astype(bool)]
    idx = data.time_index(comp)
    mean = comp.groupby([idx.year, idx.month]).mean()
    days = pd.Series([pd.Period(year=y, month=m, freq="M").days_in_month for y, m in mean.index], index=mean.index)
    return mean * days


def yearly_kwh(daily: pd.Series, complete: pd.Series) -> dict[str, float]:
    """Mean yearly energy two ways (as in ``clean.yearly_totals``), ÷ 19 years.

    * ``sum``: all daily values summed (NaN days skipped, long gaps count as 0).
    * ``complete_day_mean``: per month, mean of complete days × days in the month
      (the M1 headline, not biased low by the gaps).
    """
    return {
        "sum": float(daily.sum()) / N_YEARS,
        "complete_day_mean": float(monthly_complete_mean(daily, complete).sum()) / N_YEARS,
    }


def hour_weights(hourly: pd.DataFrame, complete: pd.Series) -> np.ndarray:
    """Weight per hourly row so that ``w @ P / 1000`` is the complete-day-mean yearly kWh.

    ``yearly_kwh(...)["complete_day_mean"]`` is linear in the hourly values: per
    (year, month) it averages the complete days and multiplies by the days in the
    month, then divides by 19. So each hour of a complete day gets the weight
    days_in_month / n_complete_days(year, month) / 19, every other hour 0 (same day
    rules as ``daily_kwh``: local day, ≥ 23 rows). One matrix-vector product then
    gives the yearly energy of many panel orientations at once (M3 tilt sweep, M4 grid).
    """
    local = data.to_local(hourly)
    dates = pd.DatetimeIndex(data.time_index(local).date)
    n_rows = pd.Series(1, index=dates).groupby(level=0).size()
    keep = complete.reindex(n_rows.index).fillna(False).astype(bool) & (n_rows >= 23)
    kept = pd.DatetimeIndex(n_rows.index[keep.to_numpy()])
    n_comp = pd.Series(1, index=kept).groupby([kept.year, kept.month]).size()
    days_in = np.array([pd.Period(year=y, month=m, freq="M").days_in_month for y, m in n_comp.index])
    w_month = pd.Series(days_in / n_comp.to_numpy() / N_YEARS, index=n_comp.index)
    w_day = pd.Series(w_month.loc[list(zip(kept.year, kept.month))].to_numpy(), index=kept)
    return w_day.reindex(dates).fillna(0.0).to_numpy(dtype=float)


def per_year(daily: pd.Series, complete: pd.Series) -> pd.Series:
    """kWh per calendar year, complete-day-mean method (gap years not biased low)."""
    m = monthly_complete_mean(daily, complete)
    return m.groupby(level=0).sum()


def clearsky_hourly(index: pd.DatetimeIndex, tilt: float = cfg.REF_TILT) -> pd.DataFrame:
    """Clear-sky power on the hourly key grid (sampled at HH:10 like PVGIS), same index."""
    cs = power.clearsky(index + power.STAMP_OFFSET, tilt=tilt)
    return cs.set_axis(index)


def clearsky_daily_kwh(index: pd.DatetimeIndex, tilt: float = cfg.REF_TILT) -> pd.Series:
    """Clear-sky kWh per local date, on the same hourly HH:10 grid, model and day rule as the measured kWh.

    M3 uses it for the "bad day" threshold (< 30 % of clear sky). Measured / clear
    can exceed 1 on some days: the Linke turbidity is a monthly climatology, and
    broken clouds can reflect extra light (cloud enhancement).
    """
    cs = clearsky_hourly(index, tilt)
    return daily_kwh(cs, "power_w").rename("clear_kwh")


# --- 4. Validation against PVGIS -----------------------------------------------------


def _stats(own: pd.Series, ref: pd.Series) -> dict[str, float]:
    m = own.notna() & ref.notna()
    o, r = own[m], ref[m]
    pos = r > 0
    return {
        "own_kwh_m2_yr": float(o.sum()) / 1000 / N_YEARS,
        "pvgis_kwh_m2_yr": float(r.sum()) / 1000 / N_YEARS,
        "bias_pct": 100 * float(o.sum() / r.sum() - 1),
        "rmse_w_m2": float(np.sqrt(((o[pos] - r[pos]) ** 2).mean())),
        "r": float(np.corrcoef(o, r)[0, 1]),
    }


def monthly_bias(own: pd.Series, ref: pd.Series) -> pd.Series:
    """Bias of own vs PVGIS POA per calendar month [%] (valid hours only)."""
    m = own.notna() & ref.notna()
    month = data.time_index(own[m]).month
    return 100 * (own[m].groupby(month).sum() / ref[m].groupby(month).sum() - 1)


def model_frame(hourly: pd.DataFrame, angles: pd.DataFrame | None = None) -> pd.DataFrame:
    """Hourly frame with own POA and power at 35° plus the PVGIS reference columns."""
    angles = power.sun_angles(data.time_index(hourly)) if angles is None else angles
    p = power.poa(hourly, angles=angles)
    out = hourly[["ghi", "poa35", "p35_w", "elevation"]].copy()
    out["poa_own"] = p["poa_global"]
    out["p_own_w"] = power.pv_power(p["poa_global"])
    out["p_on_pvgis_poa_w"] = power.pv_power(hourly["poa35"])  # our power model on PVGIS's own POA
    return out


def validation(hourly: pd.DataFrame, daily: pd.DataFrame) -> dict[str, Any]:
    """All M2 validation numbers (see module docstring)."""
    angles = power.sun_angles(data.time_index(hourly))
    frame = model_frame(hourly, angles)
    complete = daily["complete"]
    pvcalc = data.load_pvcalc()

    # Transposition: hourly POA vs PVGIS 35°
    models = {"isotropic": frame["poa_own"]}
    models["haydavies"] = power.poa_model(hourly, "haydavies", angles=angles)
    models["perez"] = power.poa_model(hourly, "perez", angles=angles)
    poa_stats = {k: _stats(v, hourly["poa35"]) for k, v in models.items()}
    albedo = {
        str(a): _stats(power.poa(hourly, albedo=a, angles=angles)["poa_global"], hourly["poa35"])["own_kwh_m2_yr"]
        for a in (0.15, 0.2, 0.25)
    }
    bias_month = pd.DataFrame({k: monthly_bias(v, hourly["poa35"]) for k, v in models.items() if k != "perez"})

    # Daily and yearly energy
    own_day = daily_kwh(frame, "p_own_w")
    pvgis_day = daily_kwh(frame, "p35_w")
    on_pvgis_poa_day = daily_kwh(frame, "p_on_pvgis_poa_w")
    poa_own_day = daily_kwh(frame, "poa_own")
    poa_pvgis_day = daily_kwh(frame, "poa35")
    both = complete.reindex(own_day.index).fillna(False).astype(bool) & own_day.notna() & pvgis_day.notna()
    yearly = {
        "own": yearly_kwh(own_day, complete),
        "pvgis_p35": yearly_kwh(pvgis_day, complete),
        "own_power_model_on_pvgis_poa": yearly_kwh(on_pvgis_poa_day, complete),
        "own_poa_kwh_m2": yearly_kwh(poa_own_day, complete),
        "pvgis_poa_kwh_m2": yearly_kwh(poa_pvgis_day, complete),
        "pvcalc": {"E_y": pvcalc["E_y"], "H_y": pvcalc["H_y"], "l_total": pvcalc["l_total"]},
    }
    own_y = yearly["own"]["complete_day_mean"]
    waterfall = {
        "own": own_y,
        "transposition_isotropic_vs_pvgis": yearly["own_power_model_on_pvgis_poa"]["complete_day_mean"] - own_y,
        "pvgis_extra_losses_aoi_temp_spectral": yearly["pvgis_p35"]["complete_day_mean"]
        - yearly["own_power_model_on_pvgis_poa"]["complete_day_mean"],
        "pvcalc_vs_seriescalc": pvcalc["E_y"] - yearly["pvgis_p35"]["complete_day_mean"],
        "pvcalc": pvcalc["E_y"],
    }

    # Integration rules on the hourly data
    rules = {m: daily_kwh(frame, "p_own_w", m) for m in METHODS}
    rule_cmp = {
        "yearly_sum": {m: float(s.sum()) / N_YEARS for m, s in rules.items()},
        "max_abs_day_diff_trapezoid_vs_riemann": float((rules["trapezoid"] - rules["riemann"]).abs().max()),
        "max_abs_day_diff_simpson_vs_trapezoid": float((rules["simpson"] - rules["trapezoid"]).abs().max()),
    }

    return {
        "poa_vs_pvgis": poa_stats,
        "albedo_sensitivity_kwh_m2": albedo,
        "monthly_bias_pct": bias_month,
        "daily": {
            "days_compared": int(both.sum()),
            "r": float(np.corrcoef(own_day[both], pvgis_day[both])[0, 1]),
            "mean_own_kwh": float(own_day[both].mean()),
            "mean_pvgis_kwh": float(pvgis_day[both].mean()),
        },
        "yearly_kwh": yearly,
        "per_year": pd.DataFrame({"own": per_year(own_day, complete), "pvgis_p35": per_year(pvgis_day, complete)}),
        "own_vs_pvcalc_pct": 100 * (own_y / pvcalc["E_y"] - 1),
        "waterfall_kwh": waterfall,
        "rules_hourly": rule_cmp,
        "own_daily": own_day,
    }


# --- 5. Summary / CLI -----------------------------------------------------------------


def _jsonable(obj: Any, nd: int = 4) -> Any:
    if isinstance(obj, dict):
        return {str(k): _jsonable(v, nd) for k, v in obj.items()}
    if isinstance(obj, pd.DataFrame):
        return {str(c): _jsonable(obj[c], nd) for c in obj.columns}
    if isinstance(obj, pd.Series):
        return {str(k): _jsonable(v, nd) for k, v in obj.items()}
    if isinstance(obj, np.ndarray):  # arrays are rounded element-wise; plain lists pass through unchanged
        return _jsonable_list(obj.tolist(), nd)
    if isinstance(obj, (float, np.floating)):
        return round(float(obj), nd)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    return obj


def _jsonable_list(obj: Any, nd: int) -> Any:
    if isinstance(obj, list):
        return [_jsonable_list(v, nd) for v in obj]
    return _jsonable(obj, nd)


def build_summary(hourly: pd.DataFrame | None = None, daily: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M2 reports, as one JSON-ready dict."""
    hourly = clean.load_hourly() if hourly is None else hourly
    daily = clean.load_daily() if daily is None else daily
    val = validation(hourly, daily)
    val.pop("own_daily")
    h0 = h0_study()
    cs = clearsky_step_study()
    clear = {
        d: {"tilt35_kwh": clearsky_kwh(d, 35), "flat_kwh": clearsky_kwh(d, 0)} for d in (CLEAR_DAY, WINTER_DAY)
    }
    return _jsonable(
        {
            "system": {"peak_kwp": cfg.PEAK_KWP, "loss_pct": cfg.LOSS_PCT, "tilt": cfg.REF_TILT,
                       "azimuth_pvlib": cfg.PVLIB_AZIMUTH, "albedo": cfg.ALBEDO, "sky_model": "isotropic"},
            "validation": val,
            "h0_study": h0,
            "clearsky_step_study": cs,
            "clearsky_days": clear,
        }
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M2: own POA, power and kWh, validated against PVGIS (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    v = s["validation"]
    y = v["yearly_kwh"]
    print(f"POA vs PVGIS 35°: {v['poa_vs_pvgis']}")
    print(f"yearly kWh own {y['own']}, PVGIS P35 {y['pvgis_p35']}, PVcalc {y['pvcalc']['E_y']}  → own vs PVcalc {v['own_vs_pvcalc_pct']:+.2f} %")
    print(f"waterfall: {v['waterfall_kwh']}")
    print(f"rules on hourly data: {v['rules_hourly']}")
    print(f"H0 exact {s['h0_study']['h0_exact_wh_m2']} Wh/m², orders half day {s['h0_study']['orders_half_day']}")
    print(f"clear-sky step study orders {s['clearsky_step_study']['orders']}, clear days {s['clearsky_days']}")
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
