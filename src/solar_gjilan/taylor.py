"""Taylor approximation of PV power near solar noon (milestone M4, optional step 5).

Course math: Taylor polynomial and remainder (learning outcome), linear/quadratic
approximation (wk 6), derivatives and concavity (wk 4–6), antiderivative of a
polynomial (wk 8–9).

1. **Taylor polynomial** around solar noon, s = solar time − 12 h::

       P(s) ≈ P(0) + P′(0)·s + P″(0)/2!·s² + P‴(0)/3!·s³ + P⁗(0)/4!·s⁴

   Noon is the maximum of a south-facing panel's power, so P′(0) ≈ 0 and P″(0) < 0
   (concave): near noon the power curve is a downward parabola. The curve is almost
   symmetric about noon, so the odd terms are close to 0 as well.
2. **Exact case, no atmosphere.** Beam light on a south panel of tilt β follows
   cos θ = a + b·cos h with a = sin δ sin(φ − β), b = cos δ cos(φ − β), h = 15°·s
   (in radians π/12·s). The Taylor series of cos is known::

       cos h = 1 − h²/2! + h⁴/4! − h⁶/6! + …

   It alternates with shrinking terms (|h| < π), so the error after the h² term is at
   most h⁴/4! and after the h⁴ term at most h⁶/6! (Lagrange form: R = cos(ξ)·h⁴/4!).
   Here P″/P = −b(π/12)²/(a + b).
3. **Real clear sky** (``power.clearsky``, Ineichen, 25 °C, 5 kWp at 35°): derivatives at
   noon by repeated central differences (``np.gradient``) on a 60 s grid (finer grids make
   P⁗ noisy: four differences amplify round-off). The air mass grows away from noon, so the
   real curve bends more than the cos model (larger |P″/P|), most in winter when the sun is
   low. Power drops to 0 with a kink at sunrise/sunset, where no polynomial fits: in
   December (sunset 4.3 h after noon) the order-4 polynomial is *worse* than order 2 beyond ~3 h.
4. **Integral of the parabola.** P(s) = P₀ − ½|P″|s² is ≥ 0 for |s| ≤ s₀ = √(2P₀/|P″|).
   Its antiderivative P₀s − |P″|s³/6 gives ∫_{−s₀}^{s₀} P ds = (4/3)·P₀·s₀: a one-line
   estimate of the day's energy from the noon power and the curvature only.

Run ``uv run python -m solar_gjilan.taylor`` to print the summary and write
``data/processed/taylor_summary.json``.
"""

from __future__ import annotations

import argparse
import json
from math import factorial
from typing import Any

import numpy as np
import pandas as pd
from pvlib import solarposition
from scipy import integrate

from solar_gjilan import config as cfg
from solar_gjilan import energy, sun

SUMMARY_PATH = cfg.PROCESSED_DIR / "taylor_summary.json"
DATES = {"21 March": "2023-03-21", "21 June": "2023-06-21", "21 December": "2023-12-21"}
STEP_S = 60.0  # grid for the derivatives: P″ is the same from 10 s to 5 min; P⁗ needs ≥ 30 s (round-off)
TOLERANCES = (0.01, 0.05)  # validity windows: relative error to P₀
COMPARE_H = 3.0  # hours from noon for the max-error comparison


# --- 1. Clear-sky power around solar noon --------------------------------------------------------


def noon_clock_hours(date: str) -> float:
    """Solar noon of ``date`` as local clock hours since midnight (e.g. 21 June: 12.59 h CEST)."""
    noon = sun.to_clock(np.array([12.0]), [date])[0]
    return float((noon - pd.Timestamp(date, tz=cfg.TZ)).total_seconds() / 3600)


def clear_day(date: str, tilt: float = cfg.REF_TILT, step_s: float = STEP_S) -> tuple[np.ndarray, np.ndarray]:
    """Clear-sky power [W] over one local day and s = hours from solar noon (``energy.clearsky_day``)."""
    hours, cs = energy.clearsky_day(date, step_s, tilt)
    return hours - noon_clock_hours(date), cs["power_w"].to_numpy(dtype=float)


def noon_derivatives(s: np.ndarray, p: np.ndarray) -> dict[str, float]:
    """P and its first four derivatives at s = 0 [W, W/h, W/h², …] by repeated central differences."""
    out, d = {}, np.asarray(p, dtype=float)
    for k in range(5):
        out[f"p{k}"] = float(np.interp(0.0, s, d))
        d = np.gradient(d, s)
    return out


def taylor_poly(s: Any, d: dict[str, float], order: int = 2) -> np.ndarray:
    """Taylor polynomial Σ_{k ≤ order} P⁽ᵏ⁾(0)/k!·sᵏ."""
    s = np.asarray(s, dtype=float)
    return sum(d[f"p{k}"] / factorial(k) * s**k for k in range(order + 1)) * np.ones_like(s)


def validity_window(s: np.ndarray, p: np.ndarray, approx: np.ndarray, p0: float, tol: float) -> float:
    """Hours from noon up to which |approx − P| ≤ tol·P₀ (the first |s| where the error exceeds it)."""
    bad = np.abs(approx - p) > tol * p0
    return float(np.abs(s[bad]).min()) if bad.any() else float(np.abs(s).max())


def parabola_energy(p0: float, p2: float) -> dict[str, float]:
    """Area under P₀ + ½P″s² where it is ≥ 0: s₀ = √(2P₀/|P″|), ∫ = (4/3)·P₀·s₀ [kWh for W and h]."""
    s0 = float(np.sqrt(2 * p0 / -p2))
    return {"s0_h": s0, "kwh": 4 / 3 * p0 * s0 / 1000}


# --- 2. Exact case: cos θ = a + b cos h ----------------------------------------------------------


def cos_coefficients(n: int, tilt: float = cfg.REF_TILT) -> tuple[float, float]:
    """a = sin δ sin(φ − β), b = cos δ cos(φ − β) for a south panel (cos θ = a + b cos h), δ from Spencer."""
    delta = float(np.asarray(solarposition.declination_spencer71(n)))
    x = sun.PHI - np.deg2rad(tilt)
    return float(np.sin(delta) * np.sin(x)), float(np.cos(delta) * np.cos(x))


def cos_taylor(h: Any, order: int = 2) -> np.ndarray:
    """Taylor polynomial of cos h of the given even order: 1 − h²/2! + h⁴/4! − …"""
    h = np.asarray(h, dtype=float)
    return sum((-1) ** k * h ** (2 * k) / factorial(2 * k) for k in range(order // 2 + 1)) * np.ones_like(h)


def cos_remainder_bound(h: Any, order: int = 2) -> np.ndarray:
    """Error bound of ``cos_taylor`` (alternating series / Lagrange): |h|^(order+2)/(order+2)!."""
    return np.abs(np.asarray(h, dtype=float)) ** (order + 2) / factorial(order + 2)


# --- 3. Summary --------------------------------------------------------------------------------


def day_summary(date: str, tilt: float = cfg.REF_TILT) -> dict[str, Any]:
    """Derivatives, validity windows, parabola energy and the cos-model comparison for one clear day."""
    s, p = clear_day(date, tilt)
    d = noon_derivatives(s, p)
    q2, q4 = taylor_poly(s, d, 2), taylor_poly(s, d, 4)
    true_kwh = float(integrate.trapezoid(p, x=s)) / 1000
    par = parabola_energy(d["p0"], d["p2"])
    n = int(pd.Timestamp(date).day_of_year)
    a, b = cos_coefficients(n, tilt)
    h = np.pi / 12 * s[np.abs(s) <= COMPARE_H]
    exact = a + b * np.cos(h)
    near = np.abs(s) <= COMPARE_H
    return {
        "date": date, "noon_clock_h": noon_clock_hours(date),
        "argmax_minus_noon_min": 60 * float(s[np.argmax(p)]),
        **{k: d[k] for k in ("p0", "p1", "p2", "p3", "p4")},
        "p2_over_p0": d["p2"] / d["p0"],
        "window_h": {f"order{o}_{int(100 * t)}pct": validity_window(s, p, q, d["p0"], t)
                     for o, q in ((2, q2), (4, q4)) for t in TOLERANCES},
        "max_rel_error_3h": {"order2": float(np.max(np.abs(q2 - p)[near]) / d["p0"]),
                             "order4": float(np.max(np.abs(q4 - p)[near]) / d["p0"])},
        "true_kwh": true_kwh, "parabola_kwh": par["kwh"], "parabola_s0_h": par["s0_h"],
        "parabola_ratio": par["kwh"] / true_kwh,
        "cos_model": {
            "a": a, "b": b, "p2_over_p0": -b * (np.pi / 12) ** 2 / (a + b),
            "max_rel_error_3h": {o: float(np.max(np.abs(a + b * cos_taylor(h, o) - exact)) / (a + b)) for o in (2, 4)},
            "bound_3h": {o: float(b * cos_remainder_bound(np.pi / 12 * COMPARE_H, o)[()] / (a + b)) for o in (2, 4)},
        },
    }


def step_numbers(date: str, order: int = 2, half: float = COMPARE_H, tilt: float = cfg.REF_TILT) -> dict[str, float]:
    """Every number of the Taylor tab for one clear day, for the step-by-step display (Math page).

    Keys: p0…p4 (derivatives at noon), c0…c4 (coefficients P⁽ᵏ⁾/k!), argmax_min (minutes from solar noon to
    the true peak), sunrise_s/sunset_s (first/last s with P > 0), drop_1h (−P″/2: drop one hour from noon by
    the parabola), err2/err4 and err (max |polynomial − P|/P₀ within ±``half``, order 2, 4 and ``order``),
    window1 (1 % window of ``order``), a, b, ratio_cos (−b(π/12)²/(a + b)), ratio_real (P″/P₀), h_half
    ((π/12)·half), cos_err and cos_bound (cos model, order ``order``, relative to a + b, within ±``half``),
    s0, parabola_kwh, true_kwh.
    """
    s, p = clear_day(date, tilt)
    d = noon_derivatives(s, p)
    inside = np.abs(s) <= half
    errs = {o: float(np.max(np.abs(taylor_poly(s, d, o) - p)[inside]) / d["p0"]) for o in (2, 4)}
    a, b = cos_coefficients(int(pd.Timestamp(date).day_of_year), tilt)
    w = np.pi / 12
    h = w * s[inside]
    par = parabola_energy(d["p0"], d["p2"])
    lit = s[p > 0]
    return {
        **d, **{f"c{k}": d[f"p{k}"] / factorial(k) for k in range(5)},
        "argmax_min": 60 * float(s[np.argmax(p)]),
        "sunrise_s": float(lit.min()), "sunset_s": float(lit.max()), "drop_1h": -d["p2"] / 2,
        "err2": errs[2], "err4": errs[4], "err": errs[order],
        "window1": validity_window(s, p, taylor_poly(s, d, order), d["p0"], 0.01),
        "a": a, "b": b, "ratio_cos": -b * w**2 / (a + b), "ratio_real": d["p2"] / d["p0"], "h_half": w * half,
        "cos_err": float(np.max(np.abs(b * (cos_taylor(h, order) - np.cos(h))))) / (a + b),
        "cos_bound": float(b * cos_remainder_bound(w * half, order)[()]) / (a + b),
        "s0": par["s0_h"], "parabola_kwh": par["kwh"], "true_kwh": float(integrate.trapezoid(p, x=s)) / 1000,
    }


def year_ratio(tilt: float = cfg.REF_TILT, year: int = 2023, step_s: float = 300.0) -> pd.DataFrame:
    """Parabola energy vs true clear-sky energy for every day of ``year`` (5-min grid)."""
    rows = []
    for day in pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D"):
        date = f"{day:%Y-%m-%d}"
        s, p = clear_day(date, tilt, step_s)
        d = noon_derivatives(s, p)
        true = float(integrate.trapezoid(p, x=s)) / 1000
        rows.append({"day_of_year": day.day_of_year, "true_kwh": true,
                     "parabola_kwh": parabola_energy(d["p0"], d["p2"])["kwh"], "p2": d["p2"]})
    out = pd.DataFrame(rows).set_index("day_of_year")
    out["ratio"] = out["parabola_kwh"] / out["true_kwh"]
    return out


def build_summary(tilt: float = cfg.REF_TILT) -> dict[str, Any]:
    """Everything step 5 reports, JSON-ready."""
    yr = year_ratio(tilt)
    return energy._jsonable({
        "system": {"kwp": cfg.PEAK_KWP, "loss_pct": cfg.LOSS_PCT, "tilt": tilt, "azimuth": "south",
                   "temp_cell_c": 25.0, "sky": "Ineichen clear sky", "step_s": STEP_S},
        "days": {name: day_summary(date, tilt) for name, date in DATES.items()},
        "year": {"ratio": yr["ratio"], "p2": yr["p2"],
                 "ratio_min": float(yr["ratio"].min()), "ratio_mean": float(yr["ratio"].mean()),
                 "ratio_max": float(yr["ratio"].max()),
                 "day_min": int(yr.index[int(np.argmin(yr["ratio"].to_numpy()))]),
                 "day_max": int(yr.index[int(np.argmax(yr["ratio"].to_numpy()))])},
    }, nd=4)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M4: Taylor approximation of power near solar noon (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    for name, d in s["days"].items():
        w = d["window_h"]
        print(f"{name}: P0 {d['p0']:.0f} W, P' {d['p1']:+.1f} W/h, P'' {d['p2']:.1f} W/h², P''/P0 {d['p2_over_p0']:.4f}"
              f" (cos model {d['cos_model']['p2_over_p0']:.4f}); window order 2: ±{w['order2_1pct']:.2f} h (1 %),"
              f" ±{w['order2_5pct']:.2f} h (5 %); order 4: ±{w['order4_1pct']:.2f} h (1 %);"
              f" parabola {d['parabola_kwh']:.2f} vs {d['true_kwh']:.2f} kWh ({100 * d['parabola_ratio']:.1f} %)")
    y = s["year"]
    print(f"parabola / true kWh over 2023: min {y['ratio_min']:.3f} (day {y['day_min']}), mean {y['ratio_mean']:.3f},"
          f" max {y['ratio_max']:.3f} (day {y['day_max']})")
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
