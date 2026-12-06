"""Best panel orientation: tilt and azimuth together (milestone M4, step 2).

Course math: trigonometric functions (wk 1), partial derivatives (wk 4–5), critical
points and the second-derivative test (wk 6), optimization (wk 7), Taylor expansion
and differentials (learning outcomes), eigenvalues (linear algebra, first lecture).

1. **Energy as a function of two angles.** For tilt β and azimuth γ (pvlib convention,
   clockwise from north: 90° east, 180° south, 270° west; PVGIS "aspect" = γ − 180°)
   the yearly energy is the M2/M3 weighted sum E(β, γ) = wᵀ P(β, γ) / 1000
   (``optimize.monthly_kwh``, which broadcasts over both angles and can include the
   M4 cell temperature). Only rows with weight > 0 and GHI > 0 can change E, so
   ``optimize.active_rows`` drops the rest (exact, about twice as fast).
2. **Grid + optimizer.** A grid (tilt 0–90° step 2°, azimuth 0–355° step 5°, the full
   circle because gable roofs also have a north side) for the maps, then
   ``scipy.optimize.minimize`` on −E with L-BFGS-B (a bounded quasi-Newton method: it
   builds an approximation of the second derivatives from successive gradients).
3. **Closed form** (no clip at cos θ < 0, 25 °C), ``optimize.closed_form_2d``::

       E(β, γ) = A cos β + sin β (B1 cos γ + B2 sin γ) + C = A cos β + R sin β cos(γ − γ*) + C

   with γ* = atan2(B2, B1), the energy-weighted mean direction of the beam light, and
   tan β* = R / A. At the optimum ∂²E/∂β² = −(E − C), ∂²E/∂γ² = −R sin β*,
   ∂²E/∂β∂γ = 0 (per rad²; × (π/180)² per deg²).
4. **Gradient and Hessian at the optimum** with ``scipy.differentiate.jacobian`` and
   ``hessian`` (finite differences with step refinement). ∇E = 0 at the maximum;
   second-derivative test D = Hββ Hγγ − Hβγ² > 0 and Hββ < 0 → maximum. Both
   eigenvalues of H are negative (H negative definite); its eigenvectors are the axes
   of the elliptical contours.
5. **Taylor / differentials.** At the optimum the first-order term ∇E·dx is 0, so the
   loss from an installation error dx = (dβ, dγ) is second order: dE ≈ ½ dxᵀ H dx.
   At a roof that is not optimal (e.g. SE, 30°) ∇E ≠ 0 and the first-order
   differential dE ≈ ∂E/∂β dβ + ∂E/∂γ dγ applies; it is accurate only where the
   gradient dominates the curvature.

Run ``uv run python -m solar_gjilan.orientation`` to print the summary and write
``data/processed/orientation_summary.json``.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
import pandas as pd
from scipy import differentiate as sdiff
from scipy import optimize as sopt

from solar_gjilan import clean, data, energy, optimize, power
from solar_gjilan import config as cfg

SUMMARY_PATH = cfg.PROCESSED_DIR / "orientation_summary.json"
TILTS = np.arange(0.0, 91.0, 2.0)
AZIMUTHS = np.arange(0.0, 360.0, 5.0)
MOUNTINGS: tuple[str | None, ...] = ("free_standing", None, "roof_mounted")  # headline first (decision H2)
COMPASS = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0, "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}
ROOF_TILTS = (0.0, 15.0, 30.0, 45.0, 60.0)
X0 = (30.0, 180.0)
BOUNDS = ((0.0, 90.0), (0.0, 360.0))
INSTALL_ERRORS = ((5.0, 0.0), (0.0, 10.0), (5.0, 10.0), (10.0, 20.0))
NON_OPTIMAL = (30.0, 135.0)  # SE roof at 30°
NON_OPTIMAL_STEPS = ((5.0, 0.0), (-5.0, 0.0), (0.0, 10.0), (0.0, -10.0))
DIFF_TOL: Any = {"atol": 1e-6, "rtol": 1e-6}  # scipy.differentiate tolerances (TypedDict in the stubs)


def label(mounting: str | None) -> str:
    return "25C" if mounting is None else mounting


# --- 1. E(β, γ) ---------------------------------------------------------------------------


def energy_function(inp: dict[str, np.ndarray], mounting: str | None = "free_standing") -> Callable[[Any], np.ndarray]:
    """Vectorized E(x) [kWh/yr]: x[0] = tilts, x[1] = azimuths (any equal shapes); result has that shape.

    The shape convention is the one ``scipy.differentiate`` uses; ``minimize`` passes a 1-D (2,) array.
    """
    def f(x: Any) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        shape = x.shape[1:]
        e = optimize.monthly_kwh(inp, x[0].ravel(), x[1].ravel(), mounting=mounting).sum(axis=0)
        return e.reshape(shape)

    return f


def grid(f: Callable[[Any], np.ndarray], tilts: np.ndarray = TILTS, azimuths: np.ndarray = AZIMUTHS) -> np.ndarray:
    """E on tilts × azimuths, shape (len(tilts), len(azimuths)), one broadcast sweep."""
    bb, gg = np.meshgrid(tilts, azimuths, indexing="ij")
    return f(np.stack([bb, gg]))


def grid_partials(e: np.ndarray, tilts: np.ndarray = TILTS, azimuths: np.ndarray = AZIMUTHS) -> dict[str, np.ndarray]:
    """∂E/∂β and ∂E/∂γ [kWh per degree] on the grid (central differences, ``np.gradient``)."""
    d_beta, d_gamma = np.gradient(e, tilts, azimuths)
    return {"dE_dbeta": d_beta, "dE_dgamma": d_gamma}


def point_steps(e: np.ndarray, tilts: np.ndarray, azimuths: np.ndarray, best: dict[str, Any],
                tilt: float, azimuth: float) -> dict[str, Any]:
    """Gradient at a grid point and the Hessian test at the optimum, for the step-by-step display.

    ``best`` is the stored optimum (``tilt``, ``azimuth``, ``kwh``, ``hessian_kwh_per_deg2``). At the grid
    point nearest to (tilt, azimuth): E, ∂E/∂β, ∂E/∂γ (``grid_partials``), |∇E|. At the optimum: H,
    D = E_ββ E_γγ − E_βγ², eigenvalues, ``equal_loss`` = √(E_ββ / E_γγ) (degrees of azimuth that cost as
    much as 1° of tilt). Quadratic (second-order Taylor) model at the point: ``quad_loss`` = ½ ΔᵀHΔ vs the
    grid ``grid_loss`` = E(point) − E*.
    """
    i, j = int(np.argmin(np.abs(tilts - tilt))), int(np.argmin(np.abs(azimuths - azimuth)))
    part = grid_partials(e, tilts, azimuths)
    db, dg = float(part["dE_dbeta"][i, j]), float(part["dE_dgamma"][i, j])
    h = np.asarray(best["hessian_kwh_per_deg2"], dtype=float)
    delta = np.array([tilts[i] - best["tilt"], azimuths[j] - best["azimuth"]])
    return {
        "tilt": float(tilts[i]), "azimuth": float(azimuths[j]), "e": float(e[i, j]),
        "d_beta": db, "d_gamma": dg, "grad_norm": float(np.hypot(db, dg)),
        "hessian": h, "D": float(h[0, 0] * h[1, 1] - h[0, 1] ** 2),
        "eigenvalues": np.linalg.eigvalsh(h),
        "equal_loss": float(np.sqrt(h[0, 0] / h[1, 1])),
        "delta": delta, "quad_loss": float(0.5 * delta @ h @ delta),
        "grid_loss": float(e[i, j] - best["kwh"]),
    }


# --- 2. Optimum, gradient, Hessian ------------------------------------------------------------


def best(f: Callable[[Any], np.ndarray], e: np.ndarray, tilts: np.ndarray = TILTS,
         azimuths: np.ndarray = AZIMUTHS) -> dict[str, Any]:
    """Grid maximum, L-BFGS-B refinement, gradient and Hessian at the optimum, second-derivative test."""
    i, j = np.unravel_index(int(np.argmax(e)), e.shape)
    res = sopt.minimize(lambda x: -float(f(np.asarray(x)[:, None])[0]), X0, method="L-BFGS-B", bounds=BOUNDS)
    x = np.asarray(res.x, dtype=float)
    jac = sdiff.jacobian(f, x, initial_step=1.0, tolerances=DIFF_TOL)
    hes = sdiff.hessian(f, x, initial_step=1.0, tolerances=DIFF_TOL)
    h = np.asarray(hes.ddf, dtype=float)
    h = (h + h.T) / 2  # symmetric by theory; average the two numeric mixed partials
    eigval, eigvec = np.linalg.eigh(h)
    flat = float(f(np.array([[0.0], [180.0]]))[0])
    e_opt = float(-res.fun)
    return {
        "grid_tilt": float(tilts[i]), "grid_azimuth": float(azimuths[j]), "grid_kwh": float(e[i, j]),
        "tilt": float(x[0]), "azimuth": float(x[1]), "aspect_pvgis": float(x[1] - 180.0), "kwh": e_opt,
        "evaluations": int(res.nfev), "flat_kwh": flat, "gain_vs_flat_pct": 100 * (e_opt / flat - 1),
        "gradient_kwh_per_deg": np.asarray(jac.df, dtype=float),
        "hessian_kwh_per_deg2": h,
        "eigenvalues": eigval, "eigenvectors": eigvec,
        "det_D": float(h[0, 0] * h[1, 1] - h[0, 1] ** 2),
        "is_maximum": bool(h[0, 0] < 0 and h[0, 0] * h[1, 1] - h[0, 1] ** 2 > 0),
        "equal_loss_azimuth_per_tilt_deg": float(np.sqrt(h[0, 0] / h[1, 1])),
    }


def closed_form_check(inp: dict[str, np.ndarray]) -> dict[str, float]:
    """Unclipped closed form (25 °C) and its analytic second derivatives at the optimum [kWh/deg²]."""
    cf = optimize.closed_form_2d(inp)
    b = np.deg2rad(cf["beta_star"])
    r2 = (np.pi / 180) ** 2
    e_minus_c = cf["A"] * np.cos(b) + cf["R"] * np.sin(b)
    return {**cf, "E_star": e_minus_c + cf["C"], "H_beta_beta": -e_minus_c * r2, "H_gamma_gamma": -cf["R"] * np.sin(b) * r2,
            "H_beta_gamma": 0.0}


# --- 3. Household answers ------------------------------------------------------------------------


def bands(e: np.ndarray, tilts: np.ndarray = TILTS, azimuths: np.ndarray = AZIMUTHS,
          pcts: Sequence[float] = (1, 2, 5)) -> dict[str, dict[str, list[float]]]:
    """Tilt and azimuth ranges where E is within p % of the grid maximum."""
    out = {}
    for p in pcts:
        m = e >= (1 - p / 100) * e.max()
        out[f"{p:g}pct"] = {"tilt": [float(tilts[m.any(axis=1)].min()), float(tilts[m.any(axis=1)].max())],
                            "azimuth": [float(azimuths[m.any(axis=0)].min()), float(azimuths[m.any(axis=0)].max())]}
    return out


def roof_table(f: Callable[[Any], np.ndarray], e: np.ndarray, e_opt: float, tilts: np.ndarray = TILTS,
               azimuths: np.ndarray = AZIMUTHS) -> dict[str, Any]:
    """kWh and % of the optimum for compass directions × roof pitches (evaluated exactly),
    and the best grid tilt per direction."""
    names = list(COMPASS)
    tt, aa = np.meshgrid(ROOF_TILTS, [COMPASS[n] for n in names])
    kwh = pd.DataFrame(f(np.stack([tt, aa])), index=names, columns=[f"{t:g}" for t in ROOF_TILTS])
    best_tilt, best_pct = {}, {}
    for name in names:
        col = e[:, azimuths == COMPASS[name]][:, 0]
        best_tilt[name] = float(tilts[int(np.argmax(col))])
        best_pct[name] = 100 * (float(col.max()) / e_opt - 1)
    return {"kwh": kwh, "pct_of_optimum": 100 * (kwh / e_opt - 1),
            "best_tilt": best_tilt, "best_tilt_pct_of_optimum": best_pct}


def by_azimuth(e: np.ndarray, e_opt: float, tilts: np.ndarray = TILTS) -> dict[str, np.ndarray]:
    """For every grid azimuth: best tilt and % of the optimum at that tilt (figure panel c, app)."""
    return {"best_tilt": tilts[np.argmax(e, axis=0)], "pct_of_optimum": 100 * (e.max(axis=0) / e_opt - 1)}


def east_west_split(f: Callable[[Any], np.ndarray], tilt: float = 15.0) -> float:
    """Half the panels facing east, half west, both at ``tilt``: mean of the two energies."""
    return float(f(np.array([[tilt, tilt], [90.0, 270.0]])).mean())


# --- 4. Taylor and differentials ------------------------------------------------------------------


def install_errors(f: Callable[[Any], np.ndarray], x_opt: Sequence[float], h: np.ndarray,
                   steps: Sequence[Sequence[float]] = INSTALL_ERRORS) -> pd.DataFrame:
    """Loss from an installation error dx at the optimum: 2nd-order Taylor ½ dxᵀ H dx vs exact."""
    x = np.asarray(x_opt, dtype=float)
    e0 = float(f(x[:, None])[0])
    rows = {}
    for dx in steps:
        d = np.asarray(dx, dtype=float)
        rows[f"dβ={d[0]:g}°, dγ={d[1]:g}°"] = {"taylor2_kwh": 0.5 * float(d @ h @ d),
                                                "exact_kwh": float(f((x + d)[:, None])[0]) - e0}
    return pd.DataFrame(rows).T


def differential_at(f: Callable[[Any], np.ndarray], x: Sequence[float] = NON_OPTIMAL,
                    steps: Sequence[Sequence[float]] = NON_OPTIMAL_STEPS) -> dict[str, Any]:
    """At a non-optimal orientation: ∇E, first-order dE ≈ ∇E·dx, second-order + ½ dxᵀ H dx, exact."""
    x0 = np.asarray(x, dtype=float)
    g = np.asarray(sdiff.jacobian(f, x0, initial_step=1.0, tolerances=DIFF_TOL).df, dtype=float)
    h = np.asarray(sdiff.hessian(f, x0, initial_step=1.0, tolerances=DIFF_TOL).ddf, dtype=float)
    h = (h + h.T) / 2
    e0 = float(f(x0[:, None])[0])
    rows = {}
    for dx in steps:
        d = np.asarray(dx, dtype=float)
        first = float(g @ d)
        rows[f"dβ={d[0]:+g}°, dγ={d[1]:+g}°"] = {"first_order_kwh": first, "second_order_kwh": first + 0.5 * float(d @ h @ d),
                                                  "exact_kwh": float(f((x0 + d)[:, None])[0]) - e0}
    return {"x": x0, "kwh": e0, "gradient_kwh_per_deg": g, "hessian_kwh_per_deg2": h, "steps": pd.DataFrame(rows).T}


# --- Summary / CLI --------------------------------------------------------------------------------


def build_summary(hourly: pd.DataFrame | None = None, daily: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M4 step 2 reports, JSON-ready (E grids per mounting for the app)."""
    hourly = clean.load_hourly() if hourly is None else hourly
    daily = clean.load_daily() if daily is None else daily
    angles = power.sun_angles(data.time_index(hourly))
    inp = optimize.active_rows(optimize.prepare(hourly, daily, angles))
    out: dict[str, Any] = {"tilts": TILTS.tolist(), "azimuths": AZIMUTHS.tolist(), "mountings": {}}
    for m in MOUNTINGS:
        f = energy_function(inp, m)
        e = grid(f)
        b = best(f, e)
        res: dict[str, Any] = {"best": b, "bands": bands(e), "roof": roof_table(f, e, b["kwh"]),
                               "by_azimuth": by_azimuth(e, b["kwh"]), "grid_kwh": np.round(e, 2).tolist()}
        if m == MOUNTINGS[0]:
            res["east_west_split_15"] = {"kwh": (ew := east_west_split(f)), "pct_of_optimum": 100 * (ew / b["kwh"] - 1)}
            res["install_errors"] = install_errors(f, (b["tilt"], b["azimuth"]), b["hessian_kwh_per_deg2"])
            res["differential_se30"] = differential_at(f)
        out["mountings"][label(m)] = res
    out["headline"] = label(MOUNTINGS[0])
    out["closed_form_25C"] = closed_form_check(inp)
    pvc = data.load_pvcalc()
    out["pvcalc"] = {"tilt": float(pvc["tilt"]), "aspect": float(pvc["azimuth"]), "azimuth": 180.0 + float(pvc["azimuth"])}
    out["morning_beam_share"] = _morning_beam_share(inp)
    return energy._jsonable(out, nd=4)


def _morning_beam_share(inp: dict[str, np.ndarray]) -> float:
    """Share of the weighted horizontal beam component (DNI cos α) that comes from the east half of the sky."""
    dni = np.nan_to_num(power.beam_normal(inp["bhi"], inp["elevation"]))
    s = inp["w"] * dni * np.cos(np.deg2rad(inp["elevation"]))
    return float(s[inp["azimuth"] < 180].sum() / s.sum())


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M4: best tilt and azimuth together (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    for k, r in s["mountings"].items():
        b = r["best"]
        print(f"{k}: grid {b['grid_tilt']:.0f}°/{b['grid_azimuth']:.0f}°, minimize {b['tilt']:.2f}°/{b['azimuth']:.2f}° "
              f"(aspect {b['aspect_pvgis']:+.2f}°) {b['kwh']:.1f} kWh in {b['evaluations']} evals, +{b['gain_vs_flat_pct']:.1f} % vs flat; "
              f"∇E {np.round(b['gradient_kwh_per_deg'], 5)}, H {np.round(b['hessian_kwh_per_deg2'], 4).tolist()}, max: {b['is_maximum']}")
    h = s["mountings"][s["headline"]]
    print(f"closed form: β* {s['closed_form_25C']['beta_star']:.2f}°, γ* {s['closed_form_25C']['gamma_star']:.2f}°; "
          f"PVcalc {s['pvcalc']}; morning beam share {s['morning_beam_share']:.3f}")
    print(f"bands: {h['bands']}")
    print("roof % of optimum:\n" + pd.DataFrame(h["roof"]["pct_of_optimum"]).round(1).to_string())
    print(f"best tilt per direction: {h['roof']['best_tilt']}")
    print(f"east-west split 15°: {h['east_west_split_15']}")
    print("install errors:\n" + pd.DataFrame(h["install_errors"]).round(1).to_string())
    print(f"SE 30° gradient {h['differential_se30']['gradient_kwh_per_deg']}:\n"
          + pd.DataFrame(h["differential_se30"]["steps"]).round(1).to_string())
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
