"""Optimal panel tilt (milestone M3, step 1; syllabus weeks 4–7: derivatives, max/min, concavity).

1. **Yearly energy as a function of tilt.** For every tilt β the hourly power is
   P(t, β) = P_peak·(1 − L)·POA(t, β)/1000 (``power.pv_power``, isotropic POA from
   ``power.poa_arrays``). The yearly kWh uses the M2 complete-day-mean rule, which
   is a weighted sum over hours: E(β) = wᵀ P(β) / 1000 (``energy.hour_weights``).
   All 91 tilts come from one broadcast array operation, so E(β) at 35° is exactly
   the M2 headline (6,977 kWh).
2. **Maximum.** Grid search 0…90° (1°) for the plot, then
   ``scipy.optimize.minimize_scalar(method="bounded")`` on −E as a cross-check.
   Bounded Brent (Brent 1973) narrows the interval by golden-section steps and
   speeds up with parabolic interpolation through three points.
3. **Analytic view.** For a south-facing panel
   cos θ = sin α cos β + cos α sin β cos(A − A_p). Without the clip at 0 (sun
   behind the panel), every term of POA is a cos β, sin β or constant term, so::

       E(β) = A cos β + B sin β + C = R cos(β − β*) + C,   R = √(A² + B²),  tan β* = B / A
       A = k Σ w (bhi + dhi/2 − ρ·ghi/2)        (beam on the horizontal, sky, ground)
       B = k Σ w · DNI · cos α · cos(A − A_p)   (beam from the south part of the sky)
       C = k Σ w (dhi/2 + ρ·ghi/2),             k = P_peak(1 − L)/1000

   E'(β) = −R sin(β − β*) = 0 only at β*, and E''(β) = −(E − C) < 0: concave, one
   maximum. This proof holds for the unclipped model; with the clip max(0, ·) the
   real E is checked numerically (``np.gradient``: E'' < 0 on the whole grid).
   ``function_study`` collects every property of E(β) (monotonicity, extremes, concavity,
   inflection, zeros); ``curve_check`` asks the same of the real curve.

Run ``uv run python -m solar_gjilan.optimize`` to print the summary and write
``data/processed/optimize_summary.json``.
"""

from __future__ import annotations

import argparse
import json
from typing import Any

import numpy as np
import pandas as pd
from scipy import optimize as sopt

from solar_gjilan import clean, data, energy, power
from solar_gjilan import config as cfg

TILTS = np.arange(0.0, 91.0, 1.0)
SUMMARY_PATH = cfg.PROCESSED_DIR / "optimize_summary.json"
K_KWH = cfg.PEAK_KWP * (1 - cfg.LOSS_PCT / 100) / 1000  # kWh per (W/m² · h) of POA
SUMMER_MONTHS = (4, 5, 6, 7, 8, 9)  # two-season re-tilt: Apr–Sep / Oct–Mar
CHUNK = 16  # tilts per array operation (caps memory at ~150 MB per chunk)


# --- inputs ----------------------------------------------------------------------


def prepare(hourly: pd.DataFrame, daily: pd.DataFrame, angles: pd.DataFrame | None = None) -> dict[str, np.ndarray]:
    """Arrays the sweep needs: irradiance, sun angles, hour weights and local month."""
    idx = data.time_index(hourly)
    angles = power.sun_angles(idx) if angles is None else angles
    return {
        "ghi": hourly["ghi"].to_numpy(dtype=float),
        "bhi": hourly["bhi"].to_numpy(dtype=float),
        "dhi": hourly["dhi"].to_numpy(dtype=float),
        "elevation": angles["elevation"].to_numpy(dtype=float),
        "azimuth": angles["azimuth"].to_numpy(dtype=float),
        "w": energy.hour_weights(hourly, daily["complete"]),
        "month": data.time_index(data.to_local(hourly)).month.to_numpy(),
        "temp_air": hourly["t2m_pvgis"].to_numpy(dtype=float),  # M4 temperature derating (decision G2)
        "wind": hourly["ws10m_pvgis"].to_numpy(dtype=float),
    }


def active_rows(inp: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Only the rows that can change E: weight > 0 and GHI > 0 (M4 step 2 speed-up, exact).

    A row with zero weight adds nothing, and zero GHI means zero beam, sky and ground light on
    any panel. (Filtering on sun elevation > 0 is *not* exact: a few HH:10 samples have light
    while the geometric sun is just below the horizon.) About half the rows remain.
    """
    keep = (inp["w"] > 0) & (np.nan_to_num(inp["ghi"]) > 0)
    return {k: v[keep] for k, v in inp.items()}


# --- 1. E(β) -------------------------------------------------------------------------


def monthly_kwh(inp: dict[str, np.ndarray], tilts: Any = TILTS, surface_azimuth: Any = cfg.PVLIB_AZIMUTH,
                mounting: str | None = None) -> np.ndarray:
    """Mean kWh per calendar month (rows 1–12) for each panel orientation (columns).

    The yearly energy is the column sum. NaN hours (data gaps) only occur on
    incomplete days, whose weight is 0. ``mounting=None`` keeps the 25 °C cell
    (M2/M3); ``"free_standing"`` or ``"roof_mounted"`` uses the Faiman cell
    temperature for every orientation (M4, ``temperature.cell_temperature``).
    """
    from solar_gjilan import temperature  # local import: temperature imports this module
    tilts = np.atleast_1d(np.asarray(tilts, dtype=float))
    az = np.broadcast_to(np.asarray(surface_azimuth, dtype=float), tilts.shape)
    onehot = (inp["month"][None, :] == np.arange(1, 13)[:, None]) * inp["w"][None, :]  # (12, N) weighted
    out = np.empty((12, tilts.size))
    for s in range(0, tilts.size, CHUNK):
        sl = slice(s, s + CHUNK)
        g = power.poa_arrays(inp["ghi"], inp["bhi"], inp["dhi"], inp["elevation"], inp["azimuth"],
                             tilts[sl], az[sl])["global"]
        t_cell = 25.0 if mounting is None else temperature.cell_temperature(
            g, inp["temp_air"][:, None], inp["wind"][:, None], mounting)
        out[:, sl] = onehot @ np.nan_to_num(power.pv_power(g, temp_cell=t_cell)) / 1000
    return out


def yearly_curve(inp: dict[str, np.ndarray], tilts: Any = TILTS) -> np.ndarray:
    """E(β): mean yearly kWh for each tilt (south-facing)."""
    return monthly_kwh(inp, tilts).sum(axis=0)


def best_tilt(inp: dict[str, np.ndarray], tilts: np.ndarray = TILTS, curve: np.ndarray | None = None) -> dict[str, Any]:
    """Grid maximum, Brent cross-check, gain vs flat and the flat-top band."""
    e = yearly_curve(inp, tilts) if curve is None else curve
    i = int(np.argmax(e))
    res = sopt.minimize_scalar(lambda b: -float(yearly_curve(inp, [b])[0]), bounds=(0.0, 90.0),
                               method="bounded", options={"xatol": 0.01})
    band = {f"{p}pct": [float(tilts[e >= (1 - p / 100) * e[i]].min()), float(tilts[e >= (1 - p / 100) * e[i]].max())]
            for p in (1, 2)}
    flat = float(e[tilts == 0][0])
    ref = float(e[tilts == cfg.REF_TILT][0])
    return {
        "grid_tilt": float(tilts[i]),
        "grid_kwh": float(e[i]),
        "brent_tilt": float(res.x),
        "brent_kwh": float(-res.fun),
        "brent_evaluations": int(res.nfev),
        "flat_kwh": flat,
        "gain_vs_flat_pct": 100 * (float(e[i]) / flat - 1),
        "ref_tilt_kwh": ref,
        "ref_tilt_vs_opt_pct": 100 * (ref / float(e[i]) - 1),
        "band_within": band,
    }


# --- 2. Analytic view -----------------------------------------------------------------


def closed_form(inp: dict[str, np.ndarray], surface_azimuth: float = cfg.PVLIB_AZIMUTH,
                albedo: float = cfg.ALBEDO, by_month: bool = False) -> pd.DataFrame:
    """Coefficients A, B, C of the unclipped E(β) = A cos β + B sin β + C [kWh], plus R and β*.

    One row for the year, or one row per month (``by_month``); the months add up to the year.
    """
    ghi, bhi, dhi = (np.nan_to_num(inp[c]) for c in ("ghi", "bhi", "dhi"))
    elev, az = np.deg2rad(inp["elevation"]), np.deg2rad(inp["azimuth"])
    dni = np.nan_to_num(power.beam_normal(bhi, inp["elevation"]))
    wk = inp["w"] * K_KWH
    terms = pd.DataFrame({
        "A": wk * (bhi + dhi / 2 - albedo * ghi / 2),
        "B": wk * dni * np.cos(elev) * np.cos(az - np.deg2rad(surface_azimuth)),
        "C": wk * (dhi / 2 + albedo * ghi / 2),
    })
    out = terms.groupby(inp["month"]).sum() if by_month else terms.sum().to_frame("year").T
    out["R"] = np.hypot(out["A"], out["B"])
    out["beta_star"] = np.rad2deg(np.arctan2(out["B"], out["A"]))
    return out


def closed_form_2d(inp: dict[str, np.ndarray], albedo: float = cfg.ALBEDO) -> dict[str, float]:
    """Unclipped E(β, γ) = A cos β + sin β (B1 cos γ + B2 sin γ) + C = A cos β + R sin β cos(γ − γ*) + C.

    With cos θ = sin α cos β + cos α sin β cos(A − γ), the beam term splits into the parts of the
    sun's horizontal direction along north (cos A) and east (sin A):
    B1 = k Σ w DNI cos α cos A, B2 = k Σ w DNI cos α sin A. Amplitude–phase form: R = √(B1² + B2²),
    γ* = atan2(B2, B1) (energy-weighted mean direction of the beam light), tan β* = R / A.
    A and C are those of ``closed_form``; at γ = 180° (south) B1 cos γ + B2 sin γ = −B1 equals its B.
    """
    ghi, bhi, dhi = (np.nan_to_num(inp[c]) for c in ("ghi", "bhi", "dhi"))
    elev, az = np.deg2rad(inp["elevation"]), np.deg2rad(inp["azimuth"])
    dni = np.nan_to_num(power.beam_normal(bhi, inp["elevation"]))
    wk = inp["w"] * K_KWH
    a = float((wk * (bhi + dhi / 2 - albedo * ghi / 2)).sum())
    c = float((wk * (dhi / 2 + albedo * ghi / 2)).sum())
    b1 = float((wk * dni * np.cos(elev) * np.cos(az)).sum())
    b2 = float((wk * dni * np.cos(elev) * np.sin(az)).sum())
    r = float(np.hypot(b1, b2))
    return {"A": a, "B1": b1, "B2": b2, "C": c, "R": r,
            "beta_star": float(np.rad2deg(np.arctan2(r, a))),
            "gamma_star": float(np.rad2deg(np.arctan2(b2, b1)) % 360)}


def closed_form_2d_surface(cf: dict[str, float], tilts: Any, azimuths: Any) -> np.ndarray:
    """E(β, γ) of the unclipped model (``tilts`` and ``azimuths`` broadcast)."""
    b, g = np.deg2rad(np.asarray(tilts, dtype=float)), np.deg2rad(np.asarray(azimuths, dtype=float))
    return cf["A"] * np.cos(b) + np.sin(b) * (cf["B1"] * np.cos(g) + cf["B2"] * np.sin(g)) + cf["C"]


def closed_form_curve(abc: pd.Series | dict[str, float], tilts: Any = TILTS) -> np.ndarray:
    """E(β) = A cos β + B sin β + C (the unclipped model)."""
    b = np.deg2rad(np.asarray(tilts, dtype=float))
    return abc["A"] * np.cos(b) + abc["B"] * np.sin(b) + abc["C"]


def closed_form_derivatives(abc: pd.Series | dict[str, float], tilts: Any = TILTS) -> tuple[np.ndarray, np.ndarray]:
    """Exact E'(β) [kWh/deg] and E''(β) [kWh/deg²] of the unclipped model (chain rule factor π/180 per derivative)."""
    k = np.pi / 180
    b = np.asarray(tilts, dtype=float) * k
    d1 = (-abc["A"] * np.sin(b) + abc["B"] * np.cos(b)) * k
    d2 = -(abc["A"] * np.cos(b) + abc["B"] * np.sin(b)) * k**2
    return d1, d2


def function_study(abc: pd.Series | dict[str, float]) -> dict[str, Any]:
    """Properties of E(β) = A cos β + B sin β + C on [0°, 90°], found through its derivatives.

    For A, B > 0 (checked) β* = atan(B/A) lies inside the domain and is the only critical point:
    E' > 0 before it (increasing) and E' < 0 after it (decreasing), so it is the global maximum and the
    minimum is the smaller endpoint. E'' = −(A cos β + B sin β) < 0 on the whole domain: concave, no
    inflection. ``inflections`` (β* ± 90°) and ``zeros`` (β* ± arccos(−C/R), empty if there are none)
    are the nearest ones and lie outside the domain. ``same_as_flat`` = 2β*: E is symmetric about β*.
    β* is computed from A and B, because a stored rounded value does not make E' exactly 0.
    """
    a, b, c = float(abc["A"]), float(abc["B"]), float(abc["C"])
    if a <= 0 or b <= 0:
        raise ValueError(f"the study needs A > 0 and B > 0, got A = {a}, B = {b}")
    lo, hi = float(TILTS[0]), float(TILTS[-1])
    r = float(np.hypot(a, b))
    star = float(np.rad2deg(np.arctan2(b, a)))
    points = np.array([lo, star, hi])
    e = closed_form_curve({"A": a, "B": b, "C": c}, points)
    d1, d2 = closed_form_derivatives({"A": a, "B": b}, points)
    i_min = 0 if e[0] <= e[2] else 2
    half = float(np.rad2deg(np.arccos(-c / r))) if abs(c) <= r else None
    return {
        "domain": [lo, hi],
        "R": r,
        "tan_star": b / a,
        "beta_star": star,
        "points": {"tilt": points.tolist(), "e": e.tolist(), "d1": d1.tolist(), "d2": d2.tolist()},
        "increasing": [lo, star],
        "decreasing": [star, hi],
        "max": {"tilt": star, "kwh": float(e[1])},
        "min": {"tilt": float(points[i_min]), "kwh": float(e[i_min])},
        "inflections": [star - 90, star + 90],
        "zeros": [] if half is None else [star - half, star + half],
        "same_as_flat": 2 * star,
    }


def curve_check(kwh: np.ndarray, tilts: np.ndarray = TILTS) -> dict[str, Any]:
    """Monotonicity and concavity of a computed curve on an even grid (a check on the grid, not a proof).

    Uses the steps ``np.diff(kwh)`` and the second differences ``np.diff(kwh, 2)``. ``derivatives`` applies
    ``np.gradient`` twice, which is one-sided at the ends and gives false E'' values there.
    """
    kwh, tilts = np.asarray(kwh, dtype=float), np.asarray(tilts, dtype=float)
    i = int(np.argmax(kwh))
    step = np.diff(kwh)
    d2 = np.diff(kwh, 2) / float(tilts[1] - tilts[0]) ** 2
    return {
        "peak_tilt": float(tilts[i]),
        "peak_kwh": float(kwh[i]),
        "increasing_before": bool((step[:i] > 0).all()),
        "decreasing_after": bool((step[i:] < 0).all()),
        "min_tilt": float(tilts[np.argmin(kwh)]),
        "min_kwh": float(kwh.min()),
        "d2_range": [float(d2.min()), float(d2.max())],
        "concave": bool((d2 < 0).all()),
    }


def derivatives(e: np.ndarray, tilts: np.ndarray = TILTS) -> dict[str, np.ndarray]:
    """E'(β) [kWh/deg] and E''(β) [kWh/deg²] by central differences (``np.gradient``)."""
    d1 = np.gradient(e, tilts)
    return {"d1": d1, "d2": np.gradient(d1, tilts)}


def tilt_steps(abc: dict[str, float], tilts: np.ndarray, kwh: np.ndarray, beta: float,
               loss: float = 0.01) -> dict[str, Any]:
    """Every number of the 1-D tilt optimum for the step-by-step display (Math page).

    Closed form E(β) = A cos β + B sin β + C = R cos(β − β*) + C (R = √(A² + B²)):
    E′ = −A sin β + B cos β = 0 ⇒ tan β* = B/A; E″ = −(A cos β + B sin β) = −R at β* ⇒ maximum.
    Per degree: E′·(π/180), E″·(π/180)². ``newton``: β_{k+1} = β_k − E′/E″ with the exact closed-form
    derivatives (the grid E″ is one-sided at the ends). ``band_half``: tilt change that costs ``loss`` of
    the maximum by the second-order Taylor polynomial, √(2·loss·E_max/|E″(β*)|).
    Grid values (``e_grid``, ``d1_grid``, ``d2_grid``) come from the real hour-by-hour curve.
    """
    a, b, c = float(abc["A"]), float(abc["B"]), float(abc["C"])
    r = float(np.hypot(a, b))
    k = np.pi / 180

    def d1(x: float) -> float:
        return float(closed_form_derivatives(abc, x)[0])

    def d2(x: float) -> float:
        return float(closed_form_derivatives(abc, x)[1])

    path = [float(beta)]
    for _ in range(6):
        step = -d1(path[-1]) / d2(path[-1])
        path.append(path[-1] + step)
        if abs(step) < 1e-6:
            break
    grid = derivatives(np.asarray(kwh, dtype=float), np.asarray(tilts, dtype=float))
    beta_star = float(np.rad2deg(np.arctan2(b, a)))
    d2_star = -r * k**2
    return {
        "A": a, "B": b, "C": c, "R": r,
        "tan_star": b / a, "beta_star": beta_star, "e_max_cf": r + c, "d2_star_deg": d2_star,
        "e_grid": float(np.interp(beta, tilts, kwh)),
        "d1_grid": float(np.interp(beta, tilts, grid["d1"])),
        "d2_grid": float(np.interp(beta, tilts, grid["d2"])),
        "e_cf": float(a * np.cos(beta * k) + b * np.sin(beta * k) + c),
        "d1_cf": d1(beta), "d2_cf": d2(beta),
        "newton": path,
        "band_half": float(np.sqrt(2 * loss * (r + c) / abs(d2_star))),
    }


def clip_share(inp: dict[str, np.ndarray], tilt: float) -> float:
    """Share of sun-up hours with the sun behind the panel (cos θ < 0, clipped)."""
    s = power.sun_vectors(inp["elevation"], inp["azimuth"])
    cos_t = (s @ power.panel_normals(tilt).T)[:, 0]
    up = inp["elevation"] > 0
    return float((cos_t[up] < 0).mean())


# --- 3. Months, seasons, other sky models ---------------------------------------------


def seasonal(monthly: np.ndarray, tilts: np.ndarray = TILTS) -> dict[str, Any]:
    """Best tilt per month and the gain of re-tilting (monthly, twice a year) vs one fixed tilt."""
    year = monthly.sum(axis=0)
    i = int(np.argmax(year))
    summer = np.isin(np.arange(1, 13), SUMMER_MONTHS)
    s_sum, w_sum = monthly[summer].sum(axis=0), monthly[~summer].sum(axis=0)
    fixed = float(year[i])
    monthly_best = float(monthly.max(axis=1).sum())
    two = float(s_sum.max() + w_sum.max())
    return {
        "best_tilt_by_month": {m: float(tilts[j]) for m, j in zip(range(1, 13), np.argmax(monthly, axis=1))},
        "fixed_kwh": fixed,
        "monthly_retilt_kwh": monthly_best,
        "monthly_retilt_gain_pct": 100 * (monthly_best / fixed - 1),
        "two_season_kwh": two,
        "two_season_gain_pct": 100 * (two / fixed - 1),
        "summer_tilt": float(tilts[np.argmax(s_sum)]),
        "winter_tilt": float(tilts[np.argmax(w_sum)]),
    }


def haydavies_optimum(hourly: pd.DataFrame, inp: dict[str, np.ndarray], angles: pd.DataFrame,
                      tilts: Any = range(20, 46)) -> dict[str, float]:
    """Optimum with the Hay-Davies sky (circumsolar light), same weights; comparison only."""
    e = {float(t): float(inp["w"] @ np.nan_to_num(np.asarray(power.pv_power(
        power.poa_model(hourly, "haydavies", tilt=float(t), angles=angles)), dtype=float)) / 1000) for t in tilts}
    best = max(e, key=lambda t: e[t])
    return {"tilt": best, "kwh": e[best], "ref_tilt_share": e[float(cfg.REF_TILT)] / e[best]}


def clearsky_optimum(year: int = 2023, tilts: np.ndarray = TILTS) -> dict[str, float]:
    """Optimum for a whole cloud-free year (Ineichen, hourly HH:10 grid like the data)."""
    times = pd.date_range(f"{year}-01-01", f"{year + 1}-01-01", freq="h", tz="UTC", inclusive="left") + power.STAMP_OFFSET
    cs = power.clearsky(times, tilt=0)
    bhi = cs["dni"].to_numpy() * np.clip(np.sin(np.deg2rad(cs["elevation"].to_numpy())), 0, None)
    g = power.poa_arrays(cs["ghi"], bhi, cs["dhi"], cs["elevation"], cs["azimuth"], tilts)["global"]
    e = np.asarray(power.pv_power(g), dtype=float).sum(axis=0) / 1000
    i = int(np.argmax(e))
    return {"tilt": float(tilts[i]), "kwh": float(e[i]), "flat_kwh": float(e[0]), "gain_vs_flat_pct": 100 * (float(e[i]) / float(e[0]) - 1)}


# --- Summary / CLI ----------------------------------------------------------------------


def build_summary(hourly: pd.DataFrame | None = None, daily: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M3 step 1 reports, JSON-ready (also the grid and A, B, C for the M4 app)."""
    hourly = clean.load_hourly() if hourly is None else hourly
    daily = clean.load_daily() if daily is None else daily
    angles = power.sun_angles(data.time_index(hourly))
    inp = prepare(hourly, daily, angles)
    monthly = monthly_kwh(inp)
    e = monthly.sum(axis=0)
    best = best_tilt(inp, curve=e)
    d = derivatives(e)
    cf_year = closed_form(inp)
    cf_month = closed_form(inp, by_month=True)
    i = int(np.argmax(e))
    return energy._jsonable({
        "best": best,
        "closed_form_year": cf_year.iloc[0],
        "closed_form_by_month": cf_month,
        "closed_form_minus_numeric_deg": float(cf_year["beta_star"].iloc[0]) - best["grid_tilt"],
        "clip_share_at_opt": clip_share(inp, best["grid_tilt"]),
        "derivative_at_opt_kwh_per_deg": float(d["d1"][i]),
        "second_derivative_range_kwh_per_deg2": [float(d["d2"].min()), float(d["d2"].max())],
        "concave_on_grid": bool((d["d2"] < 0).all()),
        "seasonal": seasonal(monthly),
        "sky_models": {
            "isotropic": {"tilt": best["grid_tilt"], "kwh": best["grid_kwh"]},
            "haydavies": haydavies_optimum(hourly, inp, angles),
            "pvcalc": {"tilt": float(data.load_pvcalc()["tilt"])},
            "clearsky_2023": clearsky_optimum(),
        },
        "grid": {"tilt": TILTS.tolist(), "kwh": np.round(e, 3).tolist(),
                 "kwh_by_month": {m: np.round(monthly[m - 1], 3).tolist() for m in range(1, 13)}},
    }, nd=4)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M3: optimal tilt from 19 years of data (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    b = s["best"]
    print(f"best tilt {b['grid_tilt']}° (Brent {b['brent_tilt']:.2f}°, {b['brent_evaluations']} evals): {b['grid_kwh']:.0f} kWh/yr, "
          f"flat {b['flat_kwh']:.0f} (+{b['gain_vs_flat_pct']:.1f} %), 35° {b['ref_tilt_kwh']:.0f} ({b['ref_tilt_vs_opt_pct']:+.2f} %)")
    print(f"within 1 %: {b['band_within']['1pct']}°, within 2 %: {b['band_within']['2pct']}°")
    print(f"closed form β* = {s['closed_form_year']['beta_star']:.2f}° (clip on {100 * s['clip_share_at_opt']:.1f} % of sun-up hours), "
          f"concave on grid: {s['concave_on_grid']}")
    print(f"seasonal: {s['seasonal']}")
    print(f"sky models: {s['sky_models']}")
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
