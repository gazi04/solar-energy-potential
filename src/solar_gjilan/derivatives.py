"""Derivatives (milestone M1, step 5; syllabus weeks 4-5).

Two uses in the project:

1. **Sun elevation** dα/dt: analytic formula (``sun.elevation_rate``) vs numerical
   differences. The error study shows how the error shrinks with the step Δt:
   forward difference O(Δt), central difference O(Δt²) (Taylor series argument).
   dα/dt = 0 at solar noon is the first "derivative = 0 → maximum" example; M3
   uses the same idea for the optimal tilt (dE/dβ = 0).
2. **PV power** dP/dt on the real hourly data: smooth on clear days, jumps on
   cloudy days. Ramp statistics say how fast production swings.

Central differences on sampled data come from ``numpy.gradient``. NumPy has no
forward-difference function, so ``forward_diff`` is one line of own code; the
central difference of a callable is also written out so both appear side by side
in the error study (it matches ``numpy.gradient`` exactly, see tests).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
import pandas as pd

from solar_gjilan import data, sun

Func = Callable[[np.ndarray], Any]

RAMP_THRESHOLD_KW_H = 1.0  # kW per hour, for a 5 kWp system = 20 % of peak per hour
SEASONS = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
           6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}


# --- 1. Difference formulas --------------------------------------------------


def forward_diff(f: Func, t: np.ndarray, dt: float) -> np.ndarray:
    """f'(t) ≈ (f(t + Δt) − f(t)) / Δt. Taylor: error = f''(t)·Δt/2 + … → O(Δt)."""
    return (np.asarray(f(t + dt)) - np.asarray(f(t))) / dt


def central_diff(f: Func, t: np.ndarray, dt: float) -> np.ndarray:
    """f'(t) ≈ (f(t + Δt) − f(t − Δt)) / (2Δt). The f'' terms cancel: error = f'''(t)·Δt²/6 + … → O(Δt²)."""
    return (np.asarray(f(t + dt)) - np.asarray(f(t - dt))) / (2 * dt)


def elevation_steps(n: int, t: float, dt_lin: float = 0.25, dt_num: float = 1 / 60) -> dict[str, float]:
    """Every intermediate number of dα/dt at solar time t on day n, for the step-by-step display.

    sin α = u = A + B cos h, A = sin φ sin δ, B = cos φ cos δ, h = 15°(t − 12).
    Implicit differentiation: cos α · α′ = u′ = −B sin h · π/12  ⇒  α′ = u′ / cos α  [rad/h].
    Noon (h = 0): α′ = 0, α_max = 90° − |φ − δ|, α″(12) = −B (π/12)² / cos α_max (closed form).

    Keys: delta_deg, A, B, h_deg, u, alpha_deg, cos_alpha, uprime [rad/h], rate_rad [rad/h],
    rate_deg [°/h], central_deg (central difference, step dt_num h), alpha_max_deg,
    alpha2_noon_deg [°/h²] (closed form), alpha2_noon_num (second central difference, step dt_num),
    alpha_next_lin / alpha_next_true (α at t + dt_lin from the tangent line / from the formula),
    noon_drop_true (α(12) − α(12 + dt_lin)).
    """
    from pvlib import solarposition

    delta = float(np.asarray(solarposition.declination_spencer71(n)))
    a = float(np.sin(sun.PHI) * np.sin(delta))
    b = float(np.cos(sun.PHI) * np.cos(delta))
    h = np.deg2rad(15.0 * (t - 12.0))
    u = a + b * float(np.cos(h))
    alpha = float(np.arcsin(u))
    uprime = -b * float(np.sin(h)) * np.pi / 12.0
    rate_rad = uprime / float(np.cos(alpha))
    alpha_max = float(np.arcsin(a + b))

    def f(x: np.ndarray) -> np.ndarray:
        return np.asarray(sun.elevation_formula(n, x), dtype=float)

    noon = np.array([12.0 - dt_num, 12.0, 12.0 + dt_num])
    a_m, a_0, a_p = f(noon)
    alpha_deg = float(np.rad2deg(alpha))
    return {
        "delta_deg": float(np.rad2deg(delta)),
        "A": a,
        "B": b,
        "h_deg": 15.0 * (t - 12.0),
        "u": u,
        "alpha_deg": alpha_deg,
        "cos_alpha": float(np.cos(alpha)),
        "uprime": uprime,
        "rate_rad": rate_rad,
        "rate_deg": float(np.rad2deg(rate_rad)),
        "central_deg": float(central_diff(f, np.array(t), dt_num)),
        "alpha_max_deg": float(np.rad2deg(alpha_max)),
        "alpha2_noon_deg": float(np.rad2deg(-b * (np.pi / 12.0) ** 2 / np.cos(alpha_max))),
        "alpha2_noon_num": float((a_p - 2 * a_0 + a_m) / dt_num**2),
        "alpha_next_lin": alpha_deg + float(np.rad2deg(rate_rad)) * dt_lin,
        "alpha_next_true": float(f(np.array(t + dt_lin))),
        "noon_drop_true": float(a_0 - f(np.array(12.0 + dt_lin))),
    }


ROUNDOFF_STEPS_H = (1e-2, 1e-5, 1e-8, 1e-12)


def difference_steps(n: int, t: float, dt_min: float) -> dict[str, float]:
    """Every number of the forward/central difference of α(t) at solar time t, step dt_min minutes.

    Taylor: forward = α′ + α″Δt/2 + α‴Δt²/6 + …, central = α′ + α‴Δt²/6 + … (α″ cancels).
    α″ and α‴ come from the exact α′ (``sun.elevation_rate``) by small central differences
    (steps 1e-3 h and 1e-2 h: errors ~1e-7 and ~1e-5, far below the effects shown).

    Keys: dt_h; alpha_m, alpha_0, alpha_p (α at t − Δt, t, t + Δt); exact, forward, central [°/h];
    err_fwd, err_cen; a2 [°/h²], a3 [°/h³]; pred_fwd1 (α″Δt/2), pred_fwd2 (+ α‴Δt²/6), pred_cen
    (α‴Δt²/6); err_fwd_half, err_cen_half (step Δt/2); ratio_fwd, ratio_cen (error / half error, NaN when
    the half error is below 1e-12); hourly_fwd, hourly_cen (errors at Δt = 1 h, the data step);
    round_<step> (central error for each step in ``ROUNDOFF_STEPS_H``, in hours).
    """

    def f(x: np.ndarray) -> np.ndarray:
        return np.asarray(sun.elevation_formula(n, x), dtype=float)

    def rate(x: float) -> float:
        return float(sun.elevation_rate(n, x))

    dt = dt_min / 60.0
    tt = np.array(t)
    exact = rate(t)
    a_m, a_0, a_p = f(np.array([t - dt, t, t + dt]))
    fwd = float(forward_diff(f, tt, dt))
    cen = float(central_diff(f, tt, dt))
    a2 = (rate(t + 1e-3) - rate(t - 1e-3)) / 2e-3
    a3 = (rate(t + 1e-2) - 2 * exact + rate(t - 1e-2)) / 1e-4
    err_fwd_half = float(forward_diff(f, tt, dt / 2)) - exact
    err_cen_half = float(central_diff(f, tt, dt / 2)) - exact

    def ratio(err: float, half: float) -> float:
        return err / half if abs(half) > 1e-12 else float("nan")

    out = {
        "dt_h": dt,
        "alpha_m": float(a_m),
        "alpha_0": float(a_0),
        "alpha_p": float(a_p),
        "exact": exact,
        "forward": fwd,
        "central": cen,
        "err_fwd": fwd - exact,
        "err_cen": cen - exact,
        "a2": a2,
        "a3": a3,
        "pred_fwd1": a2 * dt / 2,
        "pred_fwd2": a2 * dt / 2 + a3 * dt**2 / 6,
        "pred_cen": a3 * dt**2 / 6,
        "err_fwd_half": err_fwd_half,
        "err_cen_half": err_cen_half,
        "ratio_fwd": ratio(fwd - exact, err_fwd_half),
        "ratio_cen": ratio(cen - exact, err_cen_half),
        "hourly_fwd": float(forward_diff(f, tt, 1.0)) - exact,
        "hourly_cen": float(central_diff(f, tt, 1.0)) - exact,
    }
    for step in ROUNDOFF_STEPS_H:
        out[f"round_{step:.0e}"] = float(central_diff(f, tt, step)) - exact
    return out


# --- 2. Error study on the sun elevation -------------------------------------


def elevation_curve(n: int, step_min: float = 1.0) -> pd.DataFrame:
    """α(t), analytic dα/dt and ``np.gradient`` dα/dt over one day (solar time grid)."""
    t = np.arange(0, 24 + 1e-9, step_min / 60)
    alpha = sun.elevation_formula(n, t)
    return pd.DataFrame(
        {
            "elevation": alpha,
            "rate_analytic": sun.elevation_rate(n, t),
            "rate_gradient": np.gradient(alpha, t),
        },
        index=pd.Index(t, name="solar_time"),
    )


def step_error_study(n: int = 172, steps_min: Sequence[float] = (60, 30, 15, 5, 1)) -> pd.DataFrame:
    """Max |numerical − analytic| dα/dt [°/h] over daylight hours for each step Δt.

    Evaluated at fixed points (every 10 min between sunrise + 30 min and sunset − 30 min),
    so only Δt changes between rows.
    """
    rs = sun.sunrise_sunset(n).iloc[0]
    t = np.arange(rs["sunrise"] + 0.5, rs["sunset"] - 0.5, 1 / 6)
    exact = sun.elevation_rate(n, t)

    def f(x: np.ndarray) -> Any:
        return sun.elevation_formula(n, x)

    rows = []
    for m in steps_min:
        dt = m / 60
        rows.append(
            {
                "step_min": m,
                "forward": np.abs(forward_diff(f, t, dt) - exact).max(),
                "central": np.abs(central_diff(f, t, dt) - exact).max(),
            }
        )
    return pd.DataFrame(rows).set_index("step_min")


def convergence_order(errors: pd.DataFrame) -> pd.Series:
    """Slope of log(error) vs log(Δt) per column (least squares): ≈ 1 forward, ≈ 2 central."""
    x = np.log(errors.index.to_numpy(dtype=float))
    return pd.Series({col: np.polyfit(x, np.log(errors[col].to_numpy()), 1)[0] for col in errors.columns})


# --- 3. dP/dt on the real hourly data ----------------------------------------


def power_rate(hourly: pd.DataFrame, col: str = "p_w") -> pd.DataFrame:
    """PV power and its rate of change, local time index.

    Columns:
        p_kw        power [kW] (5 kWp, flat; PVGIS)
        dpdt        central difference ``np.gradient`` [kW/h], P'(t) ≈ (P(t+1) − P(t−1)) / 2
        step        hour-to-hour change P(t) − P(t−1) [kW/h], the ramp the grid sees
        elevation   our sun elevation [°]
    NaN gap hours give NaN rates next to them (not filled).
    """
    local = data.to_local(hourly)
    p = local[col] / 1000
    return pd.DataFrame(
        {
            "p_kw": p,
            "dpdt": np.gradient(p.to_numpy()),
            "step": p.diff().to_numpy(),
            "elevation": local["elevation"],
        },
        index=local.index,
    )


def pick_days(daily: pd.DataFrame, rate: pd.DataFrame, year: int, month: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Clearest day (max kt_daily) and most variable day of a month (complete days only).

    Variability = total variation Σ|ΔP| − 2·max P. A smooth one-hump curve rises once
    to its peak and falls once, so Σ|ΔP| = 2·max P and the excess is 0; every extra
    up/down swing (passing cloud) adds to it.
    """
    didx = data.time_index(daily)
    days = daily[(didx.year == year) & (didx.month == month) & daily["complete"]]
    clear = data.argmax_date(days["kt_daily"])
    date = pd.DatetimeIndex(data.time_index(rate).date)
    tv = rate["step"].abs().groupby(date).sum()
    peak = rate["p_kw"].groupby(date).max()
    excess = (tv - 2 * peak).reindex(days.index)
    return clear, data.argmax_date(excess)


def one_day(rate: pd.DataFrame, date: pd.Timestamp | str) -> pd.DataFrame:
    """Rows of ``rate`` for one local calendar day."""
    d = pd.Timestamp(date).date()
    return rate[data.time_index(rate).date == d]


def ramp_stats(rate: pd.DataFrame, threshold: float = RAMP_THRESHOLD_KW_H) -> dict[str, Any]:
    """Ramp statistics over daylight hours (elevation > 0, NaN dropped).

    Returns share of hours above ``threshold`` (central and hour-to-hour), |rate|
    quantiles per season, and the 10 largest hour-to-hour ramps.
    """
    day = rate[rate["elevation"] > 0].dropna(subset=["dpdt", "step"])
    season = pd.Series(data.time_index(day).month, index=day.index).map(SEASONS)
    per_season = (
        day["step"].abs().groupby(season).quantile(np.array([0.5, 0.9, 0.99])).unstack()
        .reindex(["Winter", "Spring", "Summer", "Autumn"])
    )
    per_season.columns = ["p50", "p90", "p99"]
    share_season = (day["step"].abs() > threshold).groupby(season).mean()
    per_season["share_above"] = share_season
    top = day.reindex(day["step"].abs().nlargest(10).index)[["p_kw", "step", "elevation"]]
    return {
        "n_hours": int(len(day)),
        "threshold_kw_h": threshold,
        "share_above_central": float((day["dpdt"].abs() > threshold).mean()),
        "share_above_step": float((day["step"].abs() > threshold).mean()),
        "max_abs_central": float(day["dpdt"].abs().max()),
        "max_abs_step": float(day["step"].abs().max()),
        "per_season": per_season,
        "top10": top,
    }
