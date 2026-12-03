"""Cell temperature and temperature derating (milestone M4, step 1).

Course math: rational functions (wk 1), limits and asymptotes (wk 2–3), partial
derivatives and the chain rule (wk 4–5), linear approximation (wk 6), differentials
/ error propagation (learning outcome), the integral as a weighted sum (wk 8–9).

1. **Cell temperature, Faiman (2008)**, the model PVGIS uses (also IEC 61853)::

       T_cell = T_air + G / (U0 + U1 · W)

   G = irradiance on the panel [W/m²], W = wind speed [m/s]. It is an energy
   balance: absorbed sunlight G equals the heat the panel loses to the air,
   (U0 + U1·W)(T_cell − T_air). U0 is the loss in still air, U1·W the extra loss
   from wind. ``pvlib.temperature.faiman`` evaluates it. Coefficients for
   crystalline silicon from the JRC page "PVGIS data sources & calculation
   methods" (after Koehl et al. 2011): free-standing U0 = 26.9 W/(°C·m²),
   U1 = 6.2 W·s/(°C·m³); roof-mounted / building-integrated U0 = 20.0, U1 = 3.2
   (less air behind the panel, so it runs hotter).

   * As a function of W it is rational, with a horizontal asymptote: W → ∞ gives
     T_cell → T_air; W = 0 gives the hottest case T_air + G/U0 (+37 °C at 1000 W/m²).
   * ∂T/∂G = 1/(U0 + U1·W) > 0 and ∂T/∂W = −U1·G/(U0 + U1·W)² < 0: each extra m/s
     of wind cools less than the one before (``faiman_partials``).

2. **Power, PVWatts (Dobos 2014)**, ``power.pv_power`` with ``temp_cell``::

       P = P_peak · G/1000 · (1 + γ(T_cell − 25 °C)) · (1 − L),   γ = −0.004 /°C

   1 + γ(T − 25) is the tangent line (linear approximation) of the real
   power-temperature curve at the 25 °C test condition (STC). Below 25 °C (cold
   winter days) the factor is > 1: cold cells give more power. Inserting T_cell
   makes P quadratic in G with a negative G² term (γ < 0), so P is concave in G:
   each extra W/m² gives a little less power because it also heats the cell.
   PVGIS's 14 % "system loss" is a separate factor (PVcalc: (1 − 0.0281)(1 + 0.0101)
   (1 − 0.0764)(1 − 0.14) − 1 = −22.02 % = ``l_total``), so this is not double counting.

3. **Yearly energy** uses the M2 rule as hour weights (``energy.hour_weights``):
   E = Σ w·P / 1000. The temperature loss is ΔE = Σ w·k·G·γ(T_cell − 25), k =
   P_peak(1 − L)/1000. P is linear in T_air, so the differential dE = (∂E/∂T_air)·dT
   with ∂E/∂T_air = Σ w·k·G·γ is exact: +1 °C everywhere changes E by exactly that.

Inputs (M4 decision G2): PVGIS ``t2m_pvgis`` and ``ws10m_pvgis``, sampled at HH:10
like the radiation; Open-Meteo values are a sensitivity row (they sit 50 min later
on the same hour key, see ``data/README.md``).

Run ``uv run python -m solar_gjilan.temperature`` to print the summary and write
``data/processed/temperature_summary.json``.
"""

from __future__ import annotations

import argparse
import json
from typing import Any, cast

import numpy as np
import pandas as pd
import pvlib

from solar_gjilan import clean, data, energy, optimize, power
from solar_gjilan import config as cfg

SUMMARY_PATH = cfg.PROCESSED_DIR / "temperature_summary.json"
FAIMAN: dict[str, tuple[float, float]] = {
    "free_standing": (26.9, 6.2),  # U0 [W/(°C·m²)], U1 [W·s/(°C·m³)], PVGIS c-Si
    "roof_mounted": (20.0, 3.2),
}
MOUNTINGS = tuple(FAIMAN)
GAMMAS = {"pvwatts_v6_premium": -0.0030, "pvwatts_v6_standard": -0.0038, "project": cfg.GAMMA_PDC,
          "pvwatts_v5_standard": -0.0047}
K_W = cfg.PEAK_KWP * (1 - cfg.LOSS_PCT / 100)  # W of power per (W/m²) of POA at 25 °C


# --- 1. Cell temperature ----------------------------------------------------------------


def cell_temperature(poa: Any, temp_air: Any, wind: Any, mounting: str = "free_standing") -> Any:
    """T_cell = T_air + G / (U0 + U1·W) [°C] (``pvlib.temperature.faiman``, PVGIS coefficients)."""
    u0, u1 = FAIMAN[mounting]
    return pvlib.temperature.faiman(poa, temp_air, wind, u0=u0, u1=u1)


def faiman_partials(poa: Any, wind: Any, mounting: str = "free_standing") -> dict[str, Any]:
    """∂T_cell/∂G [°C per W/m²] and ∂T_cell/∂W [°C per m/s] of the Faiman model."""
    u0, u1 = FAIMAN[mounting]
    g, w = np.broadcast_arrays(np.asarray(poa, dtype=float), np.asarray(wind, dtype=float))
    u = u0 + u1 * w
    return {"dT_dG": 1.0 / u, "dT_dW": -u1 * g / u**2}


# --- 2. Hourly power with temperature ---------------------------------------------------------


def hourly_frame(hourly: pd.DataFrame, angles: pd.DataFrame | None = None, tilt: float = cfg.REF_TILT) -> pd.DataFrame:
    """Own isotropic POA at ``tilt``, weather, cell temperature and power per mounting.

    Columns: ``poa``, ``temp_air``, ``wind``, ``t_cell_<mounting>``, ``p_25_w`` (25 °C),
    ``p_<mounting>_w``, plus ``elevation`` (for ``energy.daily_kwh``).
    """
    angles = power.sun_angles(data.time_index(hourly)) if angles is None else angles
    g = power.poa(hourly, tilt=tilt, angles=angles)["poa_global"]
    out = pd.DataFrame({"poa": g, "temp_air": hourly["t2m_pvgis"], "wind": hourly["ws10m_pvgis"],
                        "elevation": hourly["elevation"]}, index=hourly.index)
    out["p_25_w"] = power.pv_power(g)
    for m in MOUNTINGS:
        out[f"t_cell_{m}"] = cell_temperature(g, out["temp_air"], out["wind"], m)
        out[f"p_{m}_w"] = power.pv_power(g, temp_cell=out[f"t_cell_{m}"])
    return out


def weighted_kwh(w: np.ndarray, p: Any) -> float:
    """Complete-day-mean yearly kWh from hourly power: wᵀP / 1000 (M2 rule, ``energy.hour_weights``)."""
    return float(w @ np.nan_to_num(np.asarray(p, dtype=float)) / 1000)


def monthly_kwh(w: np.ndarray, month: np.ndarray, p: Any) -> pd.Series:
    """Mean kWh per calendar month (same weights; the 12 values add up to the year)."""
    wp = w * np.nan_to_num(np.asarray(p, dtype=float))
    return pd.Series(wp, dtype=float).groupby(month).sum().rename_axis("month") / 1000


def yearly_and_monthly(frame: pd.DataFrame, w: np.ndarray, month: np.ndarray) -> dict[str, Any]:
    """Yearly and monthly kWh at 25 °C and per mounting, losses in %, mean cell temperatures."""
    cases = {"25C": frame["p_25_w"], **{m: frame[f"p_{m}_w"] for m in MOUNTINGS}}
    yearly = {k: weighted_kwh(w, v) for k, v in cases.items()}
    monthly = pd.DataFrame({k: monthly_kwh(w, month, v) for k, v in cases.items()})
    p25 = np.nan_to_num(frame["p_25_w"].to_numpy(dtype=float))
    t_mean = {}
    for m in MOUNTINGS:
        t = frame[f"t_cell_{m}"].to_numpy(dtype=float)
        ok = ~np.isnan(t) & (p25 > 0)
        t_mean[m] = {
            "energy_weighted_c": float((w * p25 * np.where(ok, t, 0)).sum() / (w * p25 * ok).sum()),
            "max_c": float(np.nanmax(t)),
        }
    return {
        "yearly_kwh": yearly,
        "loss_pct": {m: 100 * (yearly[m] / yearly["25C"] - 1) for m in MOUNTINGS},
        "monthly_kwh": monthly,
        "monthly_loss_pct": pd.DataFrame({m: 100 * (monthly[m] / monthly["25C"] - 1) for m in MOUNTINGS}),
        "cell_temperature": t_mean,
    }


# --- 3. Sensitivity -----------------------------------------------------------------------------


def model_comparison(hourly: pd.DataFrame, frame: pd.DataFrame, w: np.ndarray) -> pd.DataFrame:
    """Yearly kWh and loss for other temperature models, inputs and γ (free-standing unless named)."""
    g = frame["poa"]
    ta, ws = frame["temp_air"], frame["wind"]
    t_free = frame["t_cell_free_standing"]
    rows: dict[str, Any] = {
        "faiman_free_standing": t_free,
        "faiman_roof_mounted": frame["t_cell_roof_mounted"],
        "faiman_free_openmeteo": cell_temperature(g, hourly["temp_era5"], hourly["wind_era5"]),
        "ross_noct45": pvlib.temperature.ross(g, ta, noct=45.0),
        "sapm_open_rack_glass_polymer": pvlib.temperature.sapm_cell(
            g, ta, ws, **pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_polymer"]),
        "pvsyst_freestanding": pvlib.temperature.pvsyst_cell(
            g, ta, cast(Any, ws), **pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["pvsyst"]["freestanding"]),
    }
    e25 = weighted_kwh(w, frame["p_25_w"])
    out = {k: weighted_kwh(w, power.pv_power(g, temp_cell=t)) for k, t in rows.items()}
    out.update({f"gamma_{k}": weighted_kwh(w, power.pv_power(g, temp_cell=t_free, gamma_pdc=v)) for k, v in GAMMAS.items()})
    df = pd.DataFrame({"kwh": out})
    df["loss_pct"] = 100 * (df["kwh"] / e25 - 1)
    return df


def climate_sensitivity(frame: pd.DataFrame, w: np.ndarray, dt: float = 1.0,
                        mounting: str = "free_standing") -> dict[str, float]:
    """dE for the air dt °C warmer: numeric E(T_air + dt) − E(T_air) vs the differential (∂E/∂T_air)·dt."""
    g = frame["poa"]
    e0 = weighted_kwh(w, power.pv_power(g, temp_cell=cell_temperature(g, frame["temp_air"], frame["wind"], mounting)))
    e1 = weighted_kwh(w, power.pv_power(g, temp_cell=cell_temperature(g, frame["temp_air"] + dt, frame["wind"], mounting)))
    de_dt = weighted_kwh(w, K_W * g * cfg.GAMMA_PDC)  # ∂E/∂T_air = Σ w·k·G·γ [kWh per °C]
    return {"dt_c": dt, "numeric_kwh": e1 - e0, "differential_kwh": de_dt * dt, "de_dt_kwh_per_c": de_dt,
            "pct_per_c": 100 * de_dt / e0}


# --- 4. Validation against PVGIS ------------------------------------------------------------------


def validation(hourly: pd.DataFrame, frame: pd.DataFrame, w: np.ndarray, month: np.ndarray) -> dict[str, Any]:
    """Waterfall own 25 °C → PVcalc with temperature, and the monthly shape of PVGIS's extra losses.

    On PVGIS's own 35° POA, P35 / P(25 °C) holds all PVGIS losses we do not model
    (temperature, AOI, low irradiance, spectral). Dividing out our temperature
    factor should leave a residual without a seasonal shape if the model is right.
    """
    poa35 = hourly["poa35"]
    p25_pv = power.pv_power(poa35)
    pt_pv = power.pv_power(poa35, temp_cell=cell_temperature(poa35, frame["temp_air"], frame["wind"]))
    m25, mt, mp = (monthly_kwh(w, month, x) for x in (p25_pv, pt_pv, hourly["p35_w"]))
    monthly = pd.DataFrame({
        "pvgis_extra_loss_pct": 100 * (mp / m25 - 1),
        "own_temperature_loss_pct": 100 * (mt / m25 - 1),
        "residual_pct": 100 * (mp / mt - 1),
    })
    own25 = weighted_kwh(w, frame["p_25_w"])
    own_t = weighted_kwh(w, frame["p_free_standing_w"])
    on_pvgis_t = weighted_kwh(w, pt_pv)
    p35 = weighted_kwh(w, hourly["p35_w"])
    pvc = data.load_pvcalc()
    pvcalc = float(pvc["E_y"])
    return {
        "waterfall_kwh": {
            "own_25c": own25,
            "temperature_free_standing": own_t - own25,
            "own_with_temperature": own_t,
            "transposition_isotropic_vs_pvgis": on_pvgis_t - own_t,
            "pvgis_remaining_losses_aoi_lowirr_spectral": p35 - on_pvgis_t,
            "pvgis_p35": p35,
            "pvcalc_vs_seriescalc": pvcalc - p35,
            "pvcalc": pvcalc,
        },
        "own_vs_pvcalc_pct": {"25c": 100 * (own25 / pvcalc - 1), "with_temperature": 100 * (own_t / pvcalc - 1)},
        "monthly": monthly,
        "residual_range_pct": [float(monthly["residual_pct"].min()), float(monthly["residual_pct"].max())],
        "pvcalc_losses_pct": {k: float(pvc[k]) for k in ("l_aoi", "l_spec", "l_tg", "l_total")},
    }


def worst_day(frame: pd.DataFrame, complete: pd.Series, mounting: str = "free_standing") -> pd.Timestamp:
    """Complete local day with the largest temperature loss in kWh (for the figure)."""
    loss = energy.daily_kwh(frame, "p_25_w") - energy.daily_kwh(frame, f"p_{mounting}_w")
    loss = loss[complete.reindex(loss.index).fillna(False).astype(bool)]
    return pd.Timestamp(data.argmax_date(loss))


# --- 5. Tilt with temperature ---------------------------------------------------------------------


def tilt_curves(inp: dict[str, np.ndarray], tilts: np.ndarray = optimize.TILTS) -> dict[str, Any]:
    """E(β) per mounting with the Faiman cell temperature, best tilt and gain vs flat."""
    out: dict[str, Any] = {}
    for m in (None, *MOUNTINGS):
        e = optimize.monthly_kwh(inp, tilts, mounting=m).sum(axis=0)
        i = int(np.argmax(e))
        out["25C" if m is None else m] = {
            "best_tilt": float(tilts[i]), "best_kwh": float(e[i]), "flat_kwh": float(e[0]),
            "gain_vs_flat_pct": 100 * (float(e[i]) / float(e[0]) - 1), "kwh": np.round(e, 3).tolist(),
        }
    return out


# --- Summary / CLI ------------------------------------------------------------------------------------


def build_summary(hourly: pd.DataFrame | None = None, daily: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M4 step 1 reports, JSON-ready (E(β) grids per mounting for the app)."""
    hourly = clean.load_hourly() if hourly is None else hourly
    daily = clean.load_daily() if daily is None else daily
    angles = power.sun_angles(data.time_index(hourly))
    inp = optimize.prepare(hourly, daily, angles)
    w, month = inp["w"], inp["month"]
    frame = hourly_frame(hourly, angles)
    res = yearly_and_monthly(frame, w, month)
    return energy._jsonable({
        "system": {"peak_kwp": cfg.PEAK_KWP, "loss_pct": cfg.LOSS_PCT, "tilt": cfg.REF_TILT,
                   "gamma_pdc": cfg.GAMMA_PDC, "faiman": {k: {"u0": v[0], "u1": v[1]} for k, v in FAIMAN.items()},
                   "inputs": "PVGIS t2m + ws10m"},
        **res,
        "model_comparison": model_comparison(hourly, frame, w),
        "climate_plus_1c": climate_sensitivity(frame, w),
        "validation": validation(hourly, frame, w, month),
        "worst_day": f"{worst_day(frame, daily['complete']):%Y-%m-%d}",
        "tilt": {"tilts": optimize.TILTS.tolist(), **tilt_curves(inp)},
    }, nd=4)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M4: cell temperature and temperature derating (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    y, v = s["yearly_kwh"], s["validation"]
    print(f"yearly kWh at 35°: 25 °C {y['25C']:.0f}, free-standing {y['free_standing']:.0f}, roof {y['roof_mounted']:.0f}; "
          f"loss {s['loss_pct']}")
    print(f"cell temperature: {s['cell_temperature']}")
    print(f"own vs PVcalc: {v['own_vs_pvcalc_pct']}; residual PVGIS loss per month {v['residual_range_pct']} %")
    print(f"waterfall: {v['waterfall_kwh']}")
    print(f"+1 °C air: {s['climate_plus_1c']}")
    print("models:\n" + pd.DataFrame(s["model_comparison"]).round(2).to_string())
    print("tilt: " + ", ".join(f"{k} {t['best_tilt']:.0f}° {t['best_kwh']:.0f} kWh (+{t['gain_vs_flat_pct']:.1f} % vs flat)"
                               for k, t in s["tilt"].items() if isinstance(t, dict)))
    print(f"worst day: {s['worst_day']}")
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
