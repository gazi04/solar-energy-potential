"""Panel geometry, irradiance on the panel and PV power (milestone M2, step 1).

Course math: vectors and the dot product (linear algebra).

1. **Incidence angle.** The sun direction and the panel normal are unit vectors in
   a local (East, North, Up) frame. The cosine of the angle θ between them is
   their dot product, ``cos θ = s · n``. For many hours (rows of S) and many
   panel orientations (rows of N) this is one matrix product ``S @ Nᵀ``.
2. **Transposition** (horizontal → tilted plane), isotropic sky (Liu & Jordan 1963)::

       POA = DNI·cos θ  +  DHI·(1 + cos β)/2  +  GHI·ρ·(1 − cos β)/2
             beam          sky diffuse           ground-reflected

   with DNI = BHI / sin α (beam per m² facing the sun). The sky and ground terms
   come from ``pvlib.irradiance.isotropic`` and ``get_ground_diffuse``; the beam
   term uses our own cos θ. Hay & Davies (1980) adds circumsolar light and is
   used only to explain why isotropic is about 4 % below PVGIS.
3. **Power.** ``pvlib.pvsystem.pvwatts_dc`` (Dobos 2014, PVWatts) at 25 °C cell
   temperature is exactly P = P_peak · POA / 1000; system losses (14 %) multiply
   it. M4 passes the real cell temperature (``temperature.py``, Faiman model).
4. **Clear sky.** Ineichen & Perez (2002) via pvlib, with the Linke turbidity
   climatology bundled with pvlib (Remund et al. 2003). Fine-resolution
   reference for the integration study and the "bad day" threshold in M3.

Conventions: degrees at the interface; azimuths clockwise from north (pvlib,
south = 180°); PVGIS hourly values are instantaneous samples at HH:10 (M2
decision E4), so the sun is evaluated at the hour key + 10 min. Geometry uses the
geometric elevation (no refraction); the clear-sky air mass uses the apparent one.
"""

from __future__ import annotations

import warnings
from typing import Any, cast

import numpy as np
import pandas as pd
import pvlib
from numpy.typing import ArrayLike

from solar_gjilan import config as cfg
from solar_gjilan import data, sun

STAMP_OFFSET = pd.Timedelta(minutes=10)  # PVGIS samples at HH:10


# --- 1. Vectors and the dot product -----------------------------------------


def sun_vectors(elevation: ArrayLike, azimuth: ArrayLike) -> np.ndarray:
    """Unit vectors toward the sun, shape (N, 3), components (East, North, Up).

    s = (cos α · sin A,  cos α · cos A,  sin α), α = elevation, A = azimuth
    clockwise from north. Same vector as the course's form in δ, h, φ:
    E = −cos δ sin h, N = sin δ cos φ − cos δ cos h sin φ, U = sin α.
    """
    a = np.deg2rad(np.asarray(elevation, dtype=float)).ravel()
    az = np.deg2rad(np.asarray(azimuth, dtype=float)).ravel()
    return np.column_stack([np.cos(a) * np.sin(az), np.cos(a) * np.cos(az), np.sin(a)])


def panel_normals(tilt: ArrayLike, azimuth: ArrayLike = cfg.PVLIB_AZIMUTH) -> np.ndarray:
    """Unit normals of panels, shape (k, 3), components (East, North, Up).

    n = (sin β · sin A_p,  sin β · cos A_p,  cos β). A flat panel (β = 0) points
    straight up (0, 0, 1); a south-facing panel (A_p = 180°) gives (0, −sin β, cos β).
    ``tilt`` and ``azimuth`` broadcast against each other (e.g. a grid of both).
    """
    b, ap = np.broadcast_arrays(np.deg2rad(np.asarray(tilt, dtype=float)), np.deg2rad(np.asarray(azimuth, dtype=float)))
    b, ap = b.ravel(), ap.ravel()
    return np.column_stack([np.sin(b) * np.sin(ap), np.sin(b) * np.cos(ap), np.cos(b)])


def cos_incidence(s: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """cos θ for every (hour, panel) pair: the matrix of dot products S @ Nᵀ, shape (N, k).

    Clipped at 0: a negative dot product means the sun is behind the panel and no
    beam light reaches its front.
    """
    return np.clip(s @ normals.T, 0.0, None)


# --- 2. Sun angles at the PVGIS sample time -----------------------------------


def sun_angles(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Sun elevation, apparent elevation and azimuth [deg] at hour key + 10 min.

    ``index`` is the hourly UTC key of ``clean.load_hourly`` (HH:00); the result has
    the same index. Computing this once (SPA, ~2 s for 19 years) and passing it to
    ``poa`` avoids repeating it.
    """
    pos = sun.sun_position(index + STAMP_OFFSET)
    return pd.DataFrame(
        {
            "elevation": pos["elevation"].to_numpy(),
            "apparent_elevation": pos["apparent_elevation"].to_numpy(),
            "azimuth": pos["azimuth"].to_numpy(),
        },
        index=index,
    )


# --- 3. Irradiance on the panel ------------------------------------------------


def beam_normal(bhi: ArrayLike, elevation: ArrayLike) -> np.ndarray:
    """DNI = BHI / sin α while the sun is up, 0 otherwise; NaN only where BHI is NaN (data gap).

    Dividing by sin α turns "beam per m² of ground" into "beam per m² facing the
    sun". It would blow up near the horizon, but this data has no beam below 2°.
    """
    bhi = np.asarray(bhi, dtype=float)
    sin_a = np.sin(np.deg2rad(np.asarray(elevation, dtype=float)))
    up = sin_a > 0
    dni = np.zeros_like(bhi)
    np.divide(bhi, sin_a, out=dni, where=up)
    return np.where(np.isnan(bhi), np.nan, dni)


def poa_arrays(
    ghi: ArrayLike,
    bhi: ArrayLike,
    dhi: ArrayLike,
    elevation: ArrayLike,
    azimuth: ArrayLike,
    tilt: ArrayLike = cfg.REF_TILT,
    surface_azimuth: ArrayLike = cfg.PVLIB_AZIMUTH,
    albedo: float = cfg.ALBEDO,
) -> dict[str, np.ndarray]:
    """Isotropic plane-of-array irradiance [W/m²] for N hours × k panel orientations.

    Returns ``beam``, ``sky``, ``ground``, ``global`` (each shape (N, k)) and
    ``cos_theta``. ``tilt``/``surface_azimuth`` may be arrays (M3 tilt sweep, M4
    tilt × azimuth grid); they broadcast like in ``panel_normals``.
    """
    ghi = np.asarray(ghi, dtype=float)[:, None]
    dhi = np.asarray(dhi, dtype=float)[:, None]
    normals = panel_normals(tilt, surface_azimuth)
    beta = np.rad2deg(np.arccos(np.clip(normals[:, 2], -1, 1)))  # tilt of each normal, shape (k,)
    cos_t = cos_incidence(sun_vectors(elevation, azimuth), normals)
    beam = beam_normal(bhi, elevation)[:, None] * cos_t
    sky = np.asarray(pvlib.irradiance.isotropic(beta, dhi), dtype=float)
    ground = np.asarray(pvlib.irradiance.get_ground_diffuse(beta, ghi, albedo=albedo), dtype=float)
    return {"beam": beam, "sky": sky, "ground": ground, "global": beam + sky + ground, "cos_theta": cos_t}


def poa(
    hourly: pd.DataFrame,
    tilt: float = cfg.REF_TILT,
    surface_azimuth: float = cfg.PVLIB_AZIMUTH,
    albedo: float = cfg.ALBEDO,
    angles: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Isotropic POA for one panel orientation, as a frame with the hourly index.

    Columns ``poa_beam``, ``poa_sky``, ``poa_ground``, ``poa_global`` [W/m²], ``cos_theta``.
    ``hourly`` needs ``ghi``, ``bhi``, ``dhi`` (``clean.load_hourly``).
    """
    angles = sun_angles(data.time_index(hourly)) if angles is None else angles
    arr = poa_arrays(
        hourly["ghi"], hourly["bhi"], hourly["dhi"], angles["elevation"], angles["azimuth"],
        tilt, surface_azimuth, albedo,
    )
    return pd.DataFrame(
        {
            "poa_beam": arr["beam"][:, 0],
            "poa_sky": arr["sky"][:, 0],
            "poa_ground": arr["ground"][:, 0],
            "poa_global": arr["global"][:, 0],
            "cos_theta": arr["cos_theta"][:, 0],
        },
        index=hourly.index,
    )


def poa_model(
    hourly: pd.DataFrame,
    model: str,
    tilt: float = cfg.REF_TILT,
    surface_azimuth: float = cfg.PVLIB_AZIMUTH,
    albedo: float = cfg.ALBEDO,
    angles: pd.DataFrame | None = None,
) -> pd.Series:
    """Global POA [W/m²] from pvlib's ``get_total_irradiance`` with another sky model.

    For comparison only: ``"isotropic"`` (must equal ``poa``), ``"haydavies"``
    (circumsolar part weighted by the anisotropy index A = DNI / I0), ``"perez"``.
    """
    idx = data.time_index(hourly)
    angles = sun_angles(idx) if angles is None else angles
    zenith = 90.0 - angles["elevation"].to_numpy()
    dni = beam_normal(hourly["bhi"], angles["elevation"])
    kw: dict[str, Any] = {}
    if model in ("haydavies", "perez"):
        kw["dni_extra"] = np.asarray(pvlib.irradiance.get_extra_radiation((idx + STAMP_OFFSET).day_of_year.to_numpy()), dtype=float)
    if model == "perez":
        kw["airmass"] = np.asarray(pvlib.atmosphere.get_relative_airmass(zenith), dtype=float)
    out = pvlib.irradiance.get_total_irradiance(
        tilt, surface_azimuth, zenith, angles["azimuth"].to_numpy(), dni,
        hourly["ghi"].to_numpy(), hourly["dhi"].to_numpy(), albedo=albedo, model=model, **kw,
    )
    glob = np.asarray(out["poa_global"], dtype=float)
    # pvlib returns NaN for the sky term at night for some models; night is 0 W/m², a data gap stays NaN.
    glob = np.where(hourly["ghi"].isna().to_numpy(), np.nan, np.nan_to_num(glob))
    return pd.Series(glob, index=hourly.index, name=f"poa_{model}")


# --- 4. Power --------------------------------------------------------------------


def pv_power(
    poa_global: Any,
    peak_kwp: float = cfg.PEAK_KWP,
    loss_pct: float = cfg.LOSS_PCT,
    temp_cell: Any = 25.0,
    gamma_pdc: float = cfg.GAMMA_PDC,
) -> Any:
    """PV power [W] = P_peak · POA/1000 · (1 + γ·(T_cell − 25 °C)) · (1 − losses).

    ``pvlib.pvsystem.pvwatts_dc`` gives the first part; at the default 25 °C the
    temperature factor is exactly 1, so this is the course formula
    P = P_peak · POA / 1000 · (1 − losses). Example: 1000 W/m² → 5000 · 0.86 = 4300 W.
    """
    dc = pvlib.pvsystem.pvwatts_dc(poa_global, temp_cell, peak_kwp * 1000.0, gamma_pdc)
    return dc * (1.0 - loss_pct / 100.0)


# --- 5. Clear sky --------------------------------------------------------------------


def clearsky(
    times: pd.DatetimeIndex,
    tilt: float = cfg.REF_TILT,
    surface_azimuth: float = cfg.PVLIB_AZIMUTH,
    albedo: float = cfg.ALBEDO,
) -> pd.DataFrame:
    """Cloud-free irradiance, POA and power at the given instants (any resolution).

    Ineichen & Perez (2002): ``pvlib.clearsky.ineichen`` with absolute air mass
    from the apparent zenith (Kasten & Young 1989, pressure from the 515 m altitude)
    and the monthly Linke turbidity climatology (haze/water vapour), interpolated
    to the day. Transposition and power as for the measured data.

    Columns: ``ghi``, ``dni``, ``dhi``, ``elevation``, ``azimuth``, ``poa_global``, ``power_w``.
    """
    if times.tz is None:
        raise ValueError("times must be timezone-aware")
    pos = sun.sun_position(times)
    elev = pos["elevation"].to_numpy()
    app_zenith = 90.0 - pos["apparent_elevation"].to_numpy()
    am_rel = pvlib.atmosphere.get_relative_airmass(app_zenith)
    am_abs = pvlib.atmosphere.get_absolute_airmass(am_rel, pvlib.atmosphere.alt2pres(cfg.ALTITUDE_M))
    with warnings.catch_warnings():  # pvlib uses the deprecated pandas ``dayofyear`` internally
        warnings.filterwarnings("ignore", message=".*dayofyear is deprecated")
        linke = pvlib.clearsky.lookup_linke_turbidity(times, cfg.LAT, cfg.LON)
    with np.errstate(divide="ignore", invalid="ignore"):  # air mass is NaN at night → NaN, set to 0 below
        cs = pvlib.clearsky.ineichen(
            app_zenith, am_abs, np.asarray(linke, dtype=float), altitude=cfg.ALTITUDE_M,
            dni_extra=cast(Any, np.asarray(pvlib.irradiance.get_extra_radiation(times.day_of_year.to_numpy()), dtype=float)),  # stub says float; arrays work
        )
    ghi = np.nan_to_num(np.asarray(cs["ghi"], dtype=float))
    dni = np.nan_to_num(np.asarray(cs["dni"], dtype=float))
    dhi = np.nan_to_num(np.asarray(cs["dhi"], dtype=float))
    bhi = dni * np.clip(np.sin(np.deg2rad(elev)), 0, None)  # beam on the horizontal
    p = poa_arrays(ghi, bhi, dhi, elev, pos["azimuth"].to_numpy(), tilt, surface_azimuth, albedo)
    glob = p["global"][:, 0]
    return pd.DataFrame(
        {"ghi": ghi, "dni": dni, "dhi": dhi, "elevation": elev, "azimuth": pos["azimuth"].to_numpy(),
         "poa_global": glob, "power_w": pv_power(glob)},
        index=times,
    )
