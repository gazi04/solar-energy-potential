"""Sun position for Gjilan, a thin layer over pvlib.

pvlib supplies the astronomy (NREL SPA for elevation/azimuth, Spencer 1971 for
declination and equation of time). The formulas behind them are explained in
the M1 notebook. Interface: degrees, timestamps are UTC.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike
from pvlib import solarposition
from scipy.optimize import newton

from solar_gjilan import config as cfg

PHI = np.deg2rad(cfg.LAT)
# Start values t0 [solar h] from which Newton finds today's sunrise on every day of the year (geometric and
# apparent, checked in 0.5 h steps). Outside, f'(t0) is close to 0 (flat near midnight and noon): the first step
# is huge and Newton converges to the sunrise or sunset of another day.
NEWTON_T0_RANGE = (2.5, 9.5)


def sun_position(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Sun position at each UTC timestamp for Gjilan.

    Columns:
        declination        degrees, Spencer 1971
        equation_of_time   minutes, Spencer 1971
        hour_angle         degrees, 0 at solar noon, negative in the morning
        solar_time         hours, 12 at solar noon
        elevation          degrees above the horizon, no refraction (geometric)
        apparent_elevation degrees, with atmospheric refraction
        azimuth            degrees clockwise from north
    """
    if index.tz is None:
        raise ValueError("index must be timezone-aware (UTC)")
    index = index.tz_convert("UTC")

    day = index.day_of_year
    declination = solarposition.declination_spencer71(day)
    eot = solarposition.equation_of_time_spencer71(day)
    hour_angle = solarposition.hour_angle(index, cfg.LON, eot)
    spa = solarposition.get_solarposition(index, cfg.LAT, cfg.LON)

    return pd.DataFrame(
        {
            "declination": np.rad2deg(declination),
            "equation_of_time": eot,
            "hour_angle": hour_angle,
            "solar_time": 12 + hour_angle / 15,
            "elevation": spa["elevation"],
            "apparent_elevation": spa["apparent_elevation"],
            "azimuth": spa["azimuth"],
        },
        index=index,
    )


def elevation_course(index: pd.DatetimeIndex, declination: str = "cooper", eot: str = "milne") -> np.ndarray:
    """Sun elevation [deg] from the course formulas, to measure their error against SPA.

    sin(alpha) = sin(phi) sin(delta) + cos(phi) cos(delta) cos(h), with
    delta from Cooper 1969 (or Spencer 1971), EoT from Milne 1921 / pvlib "pvcdrom"
    (or Spencer 1971), h from UTC + longitude + EoT (pvlib ``hour_angle``).
    delta and EoT are evaluated once per day (day of year), as in the course.
    """
    if index.tz is None:
        raise ValueError("index must be timezone-aware (UTC)")
    n = index.day_of_year.to_numpy()
    delta = {"cooper": solarposition.declination_cooper69, "spencer": solarposition.declination_spencer71}[declination](n)
    eq = {"milne": solarposition.equation_of_time_pvcdrom, "spencer": solarposition.equation_of_time_spencer71}[eot](n)
    h = np.deg2rad(np.asarray(solarposition.hour_angle(index, cfg.LON, eq)))
    zenith = np.asarray(solarposition.solar_zenith_analytical(PHI, h, delta))
    return 90.0 - np.rad2deg(zenith)


def horizon_f(t: ArrayLike, delta: ArrayLike, alpha0: float = 0.0) -> Any:
    """
    f(t) = sin(alpha(t)) - sin(alpha0); root = sun crosses alpha0.
    t: solar time [h]
    delta: declination [rad]
    alpha0: horizon angle [deg]
    (0 = geometric, -0.8333 = apparent sunrise).
    """
    h = np.deg2rad(15.0 * (np.asarray(t) - 12.0))
    return (
        np.sin(PHI) * np.sin(delta)
        + np.cos(PHI) * np.cos(delta) * np.cos(h)
        - np.sin(np.deg2rad(alpha0))
    )


def horizon_fprime(t: ArrayLike, delta: ArrayLike, _alpha0: float = 0.0) -> Any:
    """
    df/dt = -cos(phi) cos(delta) sin(h) * pi/12

    _alpha0 is unused (d/dt of the constant sin(alpha0) is 0) but must be
    accepted because scipy.optimize.newton passes the same args to f and fprime.
    """
    h = np.deg2rad(15.0 * (np.asarray(t) - 12.0))
    return -np.cos(PHI) * np.cos(delta) * np.sin(h) * np.pi / 12.0


def elevation_formula(n: ArrayLike, t: ArrayLike) -> Any:
    """Sun elevation alpha [deg] from the course formula (geometric, no refraction).

    sin(alpha) = sin(phi) sin(delta) + cos(phi) cos(delta) cos(h),  h = 15 deg * (t - 12)

    n: day of year, t: solar time [h]. Declination from Spencer 1971 (pvlib).
    Used for the derivative study, where analytic and numerical dalpha/dt must
    differentiate the same function.
    """
    delta = solarposition.declination_spencer71(n)
    return np.rad2deg(np.arcsin(horizon_f(t, delta)))


def elevation_rate(n: ArrayLike, t: ArrayLike) -> Any:
    """Analytic d(alpha)/dt [deg/h] of ``elevation_formula`` (chain rule).

    Differentiate both sides of sin(alpha) = sin(phi) sin(delta) + cos(phi) cos(delta) cos(h):

        cos(alpha) * dalpha/dt = -cos(phi) cos(delta) sin(h) * dh/dt,   dh/dt = pi/12 rad/h
        dalpha/dt = -cos(phi) cos(delta) sin(h) * (pi/12) / cos(alpha)   [rad/h]

    The right-hand numerator is ``horizon_fprime``. Zero at solar noon (h = 0),
    positive in the morning, negative in the afternoon. Undefined only at alpha = 90 deg,
    which never happens at 42.5 deg N.
    """
    delta = solarposition.declination_spencer71(n)
    cos_alpha = np.cos(np.deg2rad(elevation_formula(n, t)))
    return np.rad2deg(horizon_fprime(t, delta) / cos_alpha)


def newton_table(n: int, t0: float = 6.0, alpha0: float = 0.0) -> tuple[Any, pd.DataFrame]:
    delta = solarposition.declination_spencer71(n)
    path: list[float] = []

    def f_log(t: float, d: float, a0: float) -> Any:
        path.append(t)
        return horizon_f(t, d, a0)

    root = newton(f_log, t0, fprime=horizon_fprime, args=(delta, alpha0), tol=1e-12)
    table = pd.DataFrame({"k": range(len(path)), "t_k": path})
    table["error"] = (table["t_k"] - root).abs()
    return root, table


def newton_steps(n: int, t0: float = 6.0, alpha0: float = 0.0) -> tuple[float, pd.DataFrame]:
    """``newton_table`` plus every quantity of each Newton step, for a step-by-step display.

    Columns: k, t_k [h], h_deg (hour angle), f = f(t_k), fprime = f'(t_k) [1/h],
    step = -f/f' [h] (so t_{k+1} = t_k + step), error = |t_k - root| (root = converged value),
    ratio = e_{k+1} / e_k^2 [1/h] (tends to |f''/(2f')| for quadratic convergence; NaN on the last row
    and where e_{k+1} < 1e-12 h, i.e. at rounding level).
    """
    delta = float(np.asarray(solarposition.declination_spencer71(n)))
    root, table = newton_table(n, t0, alpha0)
    t = table["t_k"].to_numpy(dtype=float)
    table["h_deg"] = 15.0 * (t - 12.0)
    table["f"] = np.asarray(horizon_f(t, delta, alpha0), dtype=float)
    table["fprime"] = np.asarray(horizon_fprime(t, delta), dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        table["step"] = -table["f"] / table["fprime"]
        e = table["error"].to_numpy(dtype=float)
        ratio = np.full(e.shape, np.nan)
        ratio[:-1] = e[1:] / e[:-1] ** 2
    # e_{k+1} below 1e-12 h is floating-point noise around the root, not a Newton error any more
    ratio[~np.isfinite(ratio) | (np.append(e[1:], 0.0) < 1e-12)] = np.nan
    table["ratio"] = ratio
    table = table[["k", "t_k", "h_deg", "f", "fprime", "step", "error", "ratio"]]
    return float(root), table


def sunrise_terms(n: int, alpha0: float = 0.0) -> dict[str, float]:
    """Constants of f(t) = A + B cos h - sin(alpha0) and of the exact solution, for day n.

    A = sin(phi) sin(delta), B = cos(phi) cos(delta); exact root cos h0 = (sin(alpha0) - A) / B,
    t = 12 + h0/15 (h0 < 0, morning). C = |f''/(2 f')| at the root, with
    f'' = -B cos h (pi/12)^2: the constant of quadratic convergence, e_{k+1} ~ C e_k^2.
    """
    delta = float(np.asarray(solarposition.declination_spencer71(n)))
    a = float(np.sin(PHI) * np.sin(delta))
    b = float(np.cos(PHI) * np.cos(delta))
    sin_a0 = float(np.sin(np.deg2rad(alpha0)))
    cos_h0 = (sin_a0 - a) / b
    h0 = -float(np.rad2deg(np.arccos(cos_h0)))
    t_exact = float(sunrise_exact(n, alpha0))
    f2 = -b * np.cos(np.deg2rad(h0)) * (np.pi / 12.0) ** 2
    f1 = float(horizon_fprime(t_exact, delta))
    return {
        "delta_deg": float(np.rad2deg(delta)),
        "A": a,
        "B": b,
        "sin_a0": sin_a0,
        "cos_h0": float(cos_h0),
        "h0_deg": h0,
        "t_exact": t_exact,
        "C": float(abs(f2 / (2.0 * f1))),
    }


def classify_root(root: float, t_sunrise: float) -> tuple[str, int]:
    """Which root of the 24 h periodic f(t) Newton found: ("sunrise" | "sunset", day offset).

    The roots are t_sr + 24 k and (24 - t_sr) + 24 k. Example: root -28.44 h on 21 June
    (t_sr 4.44 h) is the sunset 19.56 h two days earlier: ("sunset", -2).
    """
    for kind, base in (("sunrise", t_sunrise), ("sunset", 24.0 - t_sunrise)):
        k = round((root - base) / 24.0)
        if abs(root - base - 24.0 * k) < 1e-6:
            return kind, int(k)
    raise ValueError(f"{root} is not a root (sunrise {t_sunrise})")


def sunrise_exact(n: ArrayLike, alpha0: float = 0.0) -> Any:
    delta = solarposition.declination_spencer71(n)
    cos_h0 = (np.sin(np.deg2rad(alpha0)) - np.sin(PHI) * np.sin(delta)) / (
        np.cos(PHI) * np.cos(delta)
    )

    return 12.0 - np.rad2deg(np.arccos(cos_h0)) / 15.0


def sunrise_sunset(n: ArrayLike, alpha0: float = 0.0) -> pd.DataFrame:
    """
    Sunrise sunset [solar h] and day length [h] for day(s) of year n, via Newton.
    """
    n = np.atleast_1d(np.asarray(n))
    delta = solarposition.declination_spencer71(n)
    t0 = np.full(n.shape, 6.0)
    sunrise = newton(
        horizon_f, t0, fprime=horizon_fprime, args=(delta, alpha0), tol=1e-12
    )
    sunset = 24.0 - sunrise
    return pd.DataFrame(
        {"sunrise": sunrise, "sunset": sunset, "day_length": sunset - sunrise},
        index=pd.Index(n, name="n"),
    )


def to_clock(t_solar: ArrayLike, date: Any) -> pd.DatetimeIndex:
    """Solar time [h] on given date(s) -> Europe/Belgrade clock time.

    UTC = t_solar - LON/15 - EoT/60.
    """
    date = pd.DatetimeIndex(pd.to_datetime(date))
    eot = solarposition.equation_of_time_spencer71(date.day_of_year)
    utc_hours = np.asarray(t_solar) - cfg.LON / 15.0 - eot / 60.0
    utc = date.tz_localize("UTC") + pd.to_timedelta(utc_hours, unit="h")
    return utc.tz_convert(cfg.TZ)
