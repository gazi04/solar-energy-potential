"""Shared glue for the app pages: cached loaders for the package outputs (no math here)."""

from __future__ import annotations

import json
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from matplotlib.figure import Figure

import pandas as pd

from solar_gjilan import clean, model, payback, probability
from solar_gjilan import config as cfg

# Summary files written by the package CLIs (`uv run python -m solar_gjilan.<name>`).
SUMMARIES = ("energy", "optimize", "temperature", "orientation", "payback", "probability", "model", "taylor")

# Household tariff blocks (EUR/kWh excl. VAT, day / night), from config
TARIFFS = {
    "≤ 800 kWh/month": (cfg.TARIFF_DAY, cfg.TARIFF_NIGHT),
    "> 800 kWh/month": (cfg.TARIFF_DAY_ABOVE_800, cfg.TARIFF_NIGHT_ABOVE_800),
}
MOUNTINGS = {"Roof-mounted": "roof_mounted", "Free-standing": "free_standing"}
_COMPASS16 = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


@st.cache_data
def load_summary(name: str) -> dict[str, Any]:
    """Return ``data/processed/<name>_summary.json``; stop the page with a hint if it is missing."""
    if name not in SUMMARIES:
        raise ValueError(f"unknown summary {name!r}, expected one of {SUMMARIES}")
    path = cfg.PROCESSED_DIR / f"{name}_summary.json"
    if not path.exists():
        st.error(f"Missing `{path.relative_to(cfg.ROOT)}`. Create it with `uv run python -m solar_gjilan.{name}`.")
        st.stop()
    return json.loads(path.read_text())


@st.cache_resource(show_spinner="Loading 19 years of hourly data …")
def sweep_inputs(tariff: str) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """``payback.value_inputs`` (energy and money weights) for a tariff block; computed once per block."""
    path = cfg.PROCESSED_DIR / "hourly_2005_2023.csv"
    if not path.exists():
        st.error(f"Missing `{path.relative_to(cfg.ROOT)}`. Create it with `uv run python -m solar_gjilan.clean`.")
        st.stop()
    day, night = TARIFFS[tariff]
    return payback.value_inputs(clean.load_hourly(), clean.load_daily(), day, night)


@st.cache_resource(show_spinner="Building the daily dataset (weather + clear sky, ~5 s) …")
def daily_dataset() -> pd.DataFrame:
    """``model.daily_dataset`` with the calibrated clearness ratio ``r`` (``probability.calibrate``); computed once."""
    for name in ("hourly_2005_2023.csv", "daily_2005_2023.csv"):
        if not (cfg.PROCESSED_DIR / name).exists():
            st.error(f"Missing `data/processed/{name}`. Create it with `uv run python -m solar_gjilan.clean`.")
            st.stop()
    return probability.calibrate(model.daily_dataset())


@st.cache_data
def beta_fit_season(season: str) -> dict[str, float]:
    """``probability.beta_fit`` of the clearness ratio for one season (DJF, MAM, JJA, SON)."""
    ds = daily_dataset()
    return probability.beta_fit(ds.loc[ds["season"] == season, "r"])


def day_label(n: int) -> str:
    """Day of year → date text, e.g. 172 → "21 Jun" (non-leap year)."""
    return (pd.Timestamp("2023-01-01") + pd.Timedelta(days=n - 1)).strftime("%-d %b")


def compass(azimuth: float) -> str:
    """16-point compass name of an azimuth in degrees (0 = N, 90 = E, 180 = S)."""
    return _COMPASS16[round(azimuth / 22.5) % 16]


def show(fig: Figure) -> None:
    """Draw a matplotlib figure and free it (Streamlit re-runs the script on every input change)."""
    st.pyplot(fig, width="stretch")
    plt.close(fig)


def years(value: float | None) -> str:
    """Payback years as text; ``None``/∞ means it never pays back within the lifetime."""
    return "never" if value is None or not np.isfinite(value) else f"{value:.1f} years"


def mmss(seconds: float) -> str:
    """Seconds as m:ss, with a sign when negative (e.g. -0:12)."""
    sign = "-" if seconds < 0 else ""
    s = round(abs(seconds))
    return f"{sign}{s // 60}:{s % 60:02d}"


def rehearsal_times(log: list[tuple[int, float]], now: float, n_steps: int) -> list[float]:
    """Seconds spent on each step from a log of (step index, time entered), the last step still running.

    Revisited steps add up, so going back to a step counts against that step.
    """
    spent = [0.0] * n_steps
    for (step, start), (_, end) in zip(log, [*log[1:], (0, now)]):
        spent[step] += end - start
    return spent
