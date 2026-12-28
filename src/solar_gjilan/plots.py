"""Figure functions. Each returns a matplotlib Figure; ``save`` writes it to ``reports/figures``.

Colors follow one fixed palette (categorical slots in fixed order, one-hue
sequential ramp), so every figure in the project reads as one system.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import cast

import matplotlib.dates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.projections.polar import PolarAxes

from solar_gjilan import config as cfg
from solar_gjilan import data, sun

# --- palette -----------------------------------------------------------------
SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]  # blue, orange, aqua, yellow
BLUE_RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
SEQ_CMAP = LinearSegmentedColormap.from_list("seq_blue", BLUE_RAMP)


def apply_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_2,
            "axes.titlecolor": TEXT,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": TEXT_2,
            "ytick.color": TEXT_2,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.frameon": False,
            "legend.fontsize": 8.5,
            "font.size": 9,
            "lines.linewidth": 2,
            "figure.dpi": 110,
        }
    )


def save(fig: Figure, name: str, fig_dir: Path | None = None) -> Path:
    fig_dir = fig_dir or cfg.FIG_DIR
    fig_dir.mkdir(parents=True, exist_ok=True)
    path = fig_dir / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    return path


def _clock_hours(index: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray(index.hour + index.minute / 60)


# --- figure 1 ------------------------------------------------------------------


def summer_vs_winter_day(hourly: pd.DataFrame, summer: pd.Timestamp | str, winter: pd.Timestamp | str) -> Figure:
    """Irradiance (beam + diffuse) and 5 kWp PV power for one summer and one winter day.

    Small multiples: columns = days, rows = measure; each row shares its y-scale so
    the two seasons are directly comparable.
    """
    apply_style()
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True, sharey="row",
                             gridspec_kw={"height_ratios": [1.3, 1]})
    for col, date in enumerate([summer, winter]):
        day = data.one_day(hourly, date)
        t = _clock_hours(data.time_index(day))
        e_kwh = day["P_W"].sum() / 1000
        h_kwh = day["G_poa"].sum() / 1000
        noon_sun = day["sun_height"].max()

        ax = axes[0, col]
        ax.stackplot(t, day["Gb"], day["Gd"], colors=SERIES[:2], edgecolor=SURFACE,
                     linewidth=1.5, labels=["Beam (direct)", "Diffuse"])
        ax.set_title(f"{pd.Timestamp(date):%d %B %Y}", pad=18)
        ax.text(0, 1.02, f"Daily irradiation {h_kwh:.2f} kWh/m²  ·  max sun height {noon_sun:.1f}°",
                transform=ax.transAxes, color=TEXT_2, fontsize=8.5)
        if col == 0:
            ax.set_ylabel("Horizontal irradiance (W/m²)")

        ax = axes[1, col]
        ax.fill_between(t, day["P_W"] / 1000, color=SERIES[0], alpha=0.18, linewidth=0)
        ax.plot(t, day["P_W"] / 1000, color=SERIES[0])
        ax.text(0.02, 0.88, f"{e_kwh:.1f} kWh produced", transform=ax.transAxes,
                color=TEXT, fontsize=9, fontweight="bold")
        ax.set_xlabel("Local clock time (h)")
        if col == 0:
            ax.set_ylabel(f"PV power, {cfg.PEAK_KWP:g} kWp flat (kW)")

    for ax in axes.flat:
        ax.set_xlim(0, 24)
        ax.set_xticks(range(0, 25, 3))
        ax.set_ylim(bottom=0)
    axes[0, 1].legend(loc="upper right")
    fig.suptitle("A sunny summer day vs a sunny winter day in Gjilan (PVGIS-SARAH3, horizontal plane)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    return fig


# --- figure 2 ------------------------------------------------------------------


def monthly_energy(flat: pd.DataFrame, tilted: pd.DataFrame, tilt: float) -> Figure:
    """Mean daily PV energy per month, flat vs tilted, with year-to-year range."""
    apply_style()
    fig, ax = plt.subplots(figsize=(9, 4.6))
    months = np.arange(1, 13)
    for i, (df, label) in enumerate([(flat, "Flat (0°)"), (tilted, f"Tilted {tilt:g}° south")]):
        daily = data.daily_energy(df)
        idx = pd.to_datetime(daily.index)
        per_year_month = daily.groupby([idx.year, idx.month]).mean().unstack()
        mean = per_year_month.mean()
        ax.fill_between(months, per_year_month.min(), per_year_month.max(),
                        color=SERIES[i], alpha=0.14, linewidth=0)
        ax.plot(months, mean, color=SERIES[i], marker="o", markersize=5,
                markeredgecolor=SURFACE, markeredgewidth=1.5, label=label)
        ax.annotate(f"{label}: {daily.sum() / (cfg.END_YEAR - cfg.START_YEAR + 1):,.0f} kWh/yr",
                    (12, mean.iloc[-1]), xytext=(8, 0), textcoords="offset points",
                    va="center", color=TEXT, fontsize=8.5)
    ax.set_xticks(months, ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_xlim(0.6, 12.4)
    ax.set_ylim(bottom=0)
    ax.set_ylabel(f"Mean daily energy, {cfg.PEAK_KWP:g} kWp (kWh/day)")
    ax.set_title(f"Monthly production in Gjilan, {cfg.START_YEAR}–{cfg.END_YEAR} "
                 "(line = mean of all years, band = lowest-to-highest year)", pad=10)
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


# --- figure 3 ------------------------------------------------------------------


def irradiation_heatmap(flat: pd.DataFrame) -> Figure:
    """Daily horizontal irradiation, year × day of year: completeness and cloudiness at a glance."""
    apply_style()
    daily = data.daily_energy(flat, "G_poa")
    idx = pd.to_datetime(daily.index)
    table = pd.Series(daily.values, index=[idx.year, idx.day_of_year]).unstack()
    fig, ax = plt.subplots(figsize=(10, 4.4))
    im = ax.imshow(table.values, aspect="auto", cmap=SEQ_CMAP, interpolation="nearest",
                   extent=(0.5, table.shape[1] + 0.5, table.index.max() + 0.5, table.index.min() - 0.5))
    ax.grid(False)
    month_starts = pd.date_range("2023-01-01", periods=12, freq="MS").day_of_year
    ax.set_xticks(month_starts, ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                 "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], ha="left")
    ax.set_yticks(table.index[::2])
    ax.set_xlabel("Day of year")
    cbar = fig.colorbar(im, ax=ax, pad=0.01)
    cbar.set_label("Daily irradiation (kWh/m²)", color=TEXT_2)
    cbar.outline.set_visible(False)
    ax.set_title("Every day of 19 years: daily solar irradiation on a horizontal surface in Gjilan "
                 "(dark = sunny, light = cloudy/winter)", pad=10)
    fig.tight_layout()
    return fig


# --- figure 4 ------------------------------------------------------------------


def sun_elevation_days(hourly: pd.DataFrame, dates: Sequence[str]) -> Figure:
    """Sun elevation over one day for several dates: our pvlib curve vs PVGIS sun_height.

    Line: elevation on a 1-minute grid over the local day (sun.sun_position).
    Dots: PVGIS ``sun_height`` at its real stamp HH:10 UTC (night and gap hours dropped).
    """
    apply_style()
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for color, date in zip(SERIES, dates):
        local = pd.date_range(date, periods=24 * 60, freq="min", tz=cfg.TZ)
        elev = sun.sun_position(local.tz_convert("UTC"))["elevation"].to_numpy()
        t = np.asarray(_clock_hours(local))
        ax.plot(t, elev, color=color, label=f"{pd.Timestamp(date):%d %B}")

        day = hourly.loc[local[0].tz_convert("UTC"):local[-1].tz_convert("UTC")]
        day = day[day["sun_height_pvgis"] > 0]
        stamp = (data.time_index(day) + pd.Timedelta(minutes=10)).tz_convert(cfg.TZ)
        ax.scatter(_clock_hours(stamp), day["sun_height_pvgis"], color=color, s=22,
                   edgecolor=SURFACE, linewidth=1, zorder=3)

        k = elev.argmax()
        ax.annotate(f"max {elev[k]:.1f}° at {local[k]:%H:%M}", (t[k], elev[k]),
                    xytext=(0, 6), textcoords="offset points", ha="center",
                    color=TEXT, fontsize=8.5)

    ax.axhline(0, color=TEXT_2, linewidth=1)  # horizon
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 3))
    ax.set_ylim(-5, 80)
    ax.set_xlabel("Local clock time (h)")
    ax.set_ylabel("Sun elevation α (°)")
    ax.set_title("Sun elevation in Gjilan (line = our pvlib curve, dots = PVGIS sun_height)", pad=10)
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


# --- figure 7 ------------------------------------------------------------------


def day_length_year(year: int) -> Figure:
    """Sunrise/sunset local clock time and day length for every day of ``year``.

    Geometric sunrise (alpha = 0), solved with Newton (``sun.sunrise_sunset``) in solar
    time and converted to Europe/Belgrade clock time (``sun.to_clock``), so the
    CET/CEST jumps in March and October are visible.
    """
    apply_style()
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    rs = sun.sunrise_sunset(dates.day_of_year.to_numpy())
    rise = sun.to_clock(rs["sunrise"].to_numpy(), dates)
    sset = sun.to_clock(rs["sunset"].to_numpy(), dates)
    rise_h = np.asarray(_clock_hours(rise)) + rise.second / 3600
    set_h = np.asarray(_clock_hours(sset)) + sset.second / 3600
    length = rs["day_length"].to_numpy()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6.4), sharex=True,
                                   gridspec_kw={"height_ratios": [1.3, 1]})

    ax1.fill_between(dates, rise_h, set_h, color=SERIES[3], alpha=0.18, linewidth=0)
    ax1.plot(dates, rise_h, color=SERIES[1], label="Sunrise")
    ax1.plot(dates, set_h, color=SERIES[0], label="Sunset")
    dst = dates[rise.map(lambda ts: ts.dst() != pd.Timedelta(0))]
    for switch, text in [(dst[0], "CEST starts\n(+1 h)"), (dst[-1] + pd.Timedelta(days=1), "CET returns\n(−1 h)")]:
        ax1.axvline(switch, color=TEXT_2, linewidth=1, linestyle=":")
        ax1.text(switch, 12, f" {text}", color=TEXT_2, fontsize=8, va="center")
    ax1.set_ylim(3, 22)
    ax1.set_yticks(range(3, 23, 3))
    ax1.set_ylabel("Local clock time (h)")
    ax1.set_title(f"Sunrise and sunset in Gjilan, {year} (geometric, α = 0°, Newton's method)", pad=10)
    ax1.legend(loc="upper left", ncols=2)

    ax2.fill_between(dates, length, color=SERIES[0], alpha=0.14, linewidth=0)
    ax2.plot(dates, length, color=SERIES[0])
    ax2.axhline(12, color=TEXT_2, linewidth=1, linestyle=":")
    for k, va, ha, off in [(length.argmax(), "bottom", "center", 6), (length.argmin(), "top", "right", -6)]:
        hh, mm = divmod(round(length[k] * 60), 60)
        ax2.annotate(f"{length[k]:.2f} h ({hh} h {mm:02d} min), {dates[k]:%d %b}", (dates[k], length[k]),
                     xytext=(0, off), textcoords="offset points", ha=ha, va=va,
                     color=TEXT, fontsize=8.5)
        ax2.plot(dates[k], length[k], "o", color=SERIES[0], markeredgecolor=SURFACE, markeredgewidth=1.5)
    ax2.set_ylim(6, 18)
    ax2.set_ylabel("Day length (h)")
    ax2.set_title("Day length = sunset − sunrise (dotted: 12 h at the equinoxes)", pad=8)
    ax2.xaxis.set_major_locator(matplotlib.dates.MonthLocator())
    ax2.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
    ax2.set_xlim(dates[0], dates[-1])
    fig.tight_layout()
    return fig


# --- figure 8 ------------------------------------------------------------------


def derivatives_overview(hourly: pd.DataFrame, daily: pd.DataFrame, year: int, month: int = 6,
                         n: int = 172) -> Figure:
    """Derivatives (M1 step 5), six panels.

    Row 1: sun elevation α(t) on day ``n`` and its derivative dα/dt (analytic line,
           ``np.gradient`` dots); dα/dt = 0 at solar noon = maximum of α.
    Row 2: error of forward vs central differences vs step Δt (log-log, slopes 1 and 2);
           share of daylight hours with an hour-to-hour ramp |ΔP| > 1 kW/h per season.
    Row 3: PV power P(t) and dP/dt (``np.gradient``) on the clearest and the most
           variable day of ``month``/``year``.
    """
    from solar_gjilan import derivatives

    apply_style()
    fig, axes = plt.subplots(3, 2, figsize=(11, 10.5))

    # Row 1: alpha and dalpha/dt
    curve = derivatives.elevation_curve(n)
    t = curve.index.to_numpy()
    noon = 12.0
    ax = axes[0, 0]
    ax.plot(t, curve["elevation"], color=SERIES[0])
    ax.axhline(0, color=TEXT_2, linewidth=1)
    ax.axvline(noon, color=TEXT_2, linewidth=1, linestyle=":")
    peak = curve["elevation"].max()
    ax.annotate(f"max α = {peak:.2f}° at solar noon", (noon, peak), xytext=(6, -14),
                textcoords="offset points", color=TEXT, fontsize=8.5)
    ax.set_ylim(-75, 80)
    ax.set_ylabel("Sun elevation α (°)")
    ax.set_title(f"α(t), day {n} (21 June)")

    ax = axes[0, 1]
    ax.plot(t, curve["rate_analytic"], color=SERIES[0], label="Analytic (chain rule)")
    sample = curve.iloc[::60]
    ax.scatter(sample.index, sample["rate_gradient"], color=SERIES[1], s=22, zorder=3,
               edgecolor=SURFACE, linewidth=1, label="np.gradient (1-min grid)")
    ax.axhline(0, color=TEXT_2, linewidth=1)
    ax.axvline(noon, color=TEXT_2, linewidth=1, linestyle=":")
    ax.annotate("dα/dt = 0 at noon\n→ maximum of α", (noon, 0), xytext=(8, 14),
                textcoords="offset points", color=TEXT, fontsize=8.5)
    ax.set_ylabel("dα/dt (°/h)")
    ax.set_title("dα/dt: rising fastest in the morning, 0 at noon, negative after")
    ax.legend(loc="lower left")
    for a in axes[0]:
        a.set_xlim(0, 24)
        a.set_xticks(range(0, 25, 3))
        a.set_xlabel("Solar time (h)")

    # Row 2 left: error study
    err = derivatives.step_error_study(n)
    order = derivatives.convergence_order(err)
    ax = axes[1, 0]
    for i, col in enumerate(["forward", "central"]):
        ax.loglog(err.index, err[col], color=SERIES[i], marker="o", markersize=5,
                  markeredgecolor=SURFACE, markeredgewidth=1.5,
                  label=f"{col.capitalize()} difference, slope {order[col]:.2f}")
    ax.set_xticks(err.index, [f"{m:g}" for m in err.index])
    ax.minorticks_off()
    ax.set_xlabel("Step Δt (min)")
    ax.set_ylabel("Max error vs analytic (°/h)")
    ax.set_title("Error shrinks as O(Δt) forward, O(Δt²) central")
    ax.legend(loc="lower right")

    # Row 2 right: ramp share per season
    rate = derivatives.power_rate(hourly)
    stats = derivatives.ramp_stats(rate)
    seasons = stats["per_season"]
    ax = axes[1, 1]
    bars = ax.bar(seasons.index, seasons["share_above"] * 100, color=SERIES[0], width=0.6)
    ax.bar_label(bars, fmt="%.1f %%", padding=3, color=TEXT, fontsize=8.5)
    ax.set_ylabel("Daylight hours with |ΔP| > 1 kW/h (%)")
    ax.set_ylim(0, seasons["share_above"].max() * 100 * 1.25)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"Fast power swings, {cfg.START_YEAR}–{cfg.END_YEAR} "
                 f"(all: {stats['share_above_step'] * 100:.1f} %, max {stats['max_abs_step']:.1f} kW/h)")

    # Row 3: P and dP/dt on a clear vs a variable day
    clear, variable = derivatives.pick_days(daily, rate, year, month)
    for i, (date, label) in enumerate([(clear, "clearest"), (variable, "most variable")]):
        day = derivatives.one_day(rate, date)
        th = np.asarray(_clock_hours(pd.DatetimeIndex(day.index)))
        e = daily.loc[date, "e_kwh"]
        axes[2, 0].plot(th, day["p_kw"], color=SERIES[i], label=f"{date:%d %b %Y} ({label}, {e:.1f} kWh)")
        axes[2, 1].plot(th, day["dpdt"], color=SERIES[i], marker="o", markersize=3.5)
    axes[2, 0].set_ylabel(f"PV power P, {cfg.PEAK_KWP:g} kWp flat (kW)")
    axes[2, 0].set_ylim(0, rate["p_kw"].max() * 1.35)
    axes[2, 0].set_title("P(t): smooth on a clear day, jumps when clouds pass")
    axes[2, 0].legend(loc="upper left")
    axes[2, 1].axhline(0, color=TEXT_2, linewidth=1)
    axes[2, 1].set_ylabel("dP/dt (kW/h), np.gradient")
    axes[2, 1].set_title("dP/dt: one smooth wave vs repeated sign changes")
    for a in axes[2]:
        a.set_xlim(3, 22)
        a.set_xticks(range(3, 23, 3))
        a.set_xlabel("Local clock time (h)")

    fig.suptitle("Derivatives: rate of change of sun height and PV power in Gjilan",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    return fig


# --- figure 5 ------------------------------------------------------------------


def declination_eot(year: int = 2023) -> Figure:
    """Declination δ(n) and equation of time EoT(n): course formulas vs Spencer 1971.

    Course formulas: Cooper 1969 for δ, Milne 1921 (pvlib ``equation_of_time_pvcdrom``)
    for EoT. Reference: Spencer 1971 Fourier series (used by ``sun.sun_position``).
    Two panels, no dual axis.
    """
    from pvlib import solarposition

    apply_style()
    n = np.arange(1, 366)
    dates = pd.Timestamp(f"{year}-01-01") + pd.to_timedelta(n - 1, unit="D")
    cooper = np.rad2deg(solarposition.declination_cooper69(n))
    spencer_d = np.rad2deg(solarposition.declination_spencer71(n))
    milne = solarposition.equation_of_time_pvcdrom(n)
    spencer_e = solarposition.equation_of_time_spencer71(n)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
    ax1.plot(dates, spencer_d, color=SERIES[0], label="Spencer 1971 (reference)")
    ax1.plot(dates, cooper, color=SERIES[1], linestyle="--", label="Cooper 1969 (course formula)")
    ax1.axhline(0, color=TEXT_2, linewidth=1)
    ax1.set_ylabel("Declination δ (°)")
    err_d = np.abs(cooper - spencer_d)
    ax1.set_title(f"Declination: Cooper vs Spencer, mean |Δ| {err_d.mean():.2f}°, max {err_d.max():.2f}°")
    ax1.legend(loc="lower center")

    ax2.plot(dates, spencer_e, color=SERIES[0], label="Spencer 1971 (reference)")
    ax2.plot(dates, milne, color=SERIES[1], linestyle="--", label="Milne 1921 (course formula)")
    ax2.axhline(0, color=TEXT_2, linewidth=1)
    for k, va, off in [(spencer_e.argmax(), "bottom", 6), (spencer_e.argmin(), "top", -6)]:
        ax2.annotate(f"{spencer_e[k]:+.1f} min, {dates[k]:%d %b}", (dates[k], spencer_e[k]),
                     xytext=(0, off), textcoords="offset points", ha="center", va=va,
                     color=TEXT, fontsize=8.5)
    ax2.set_ylim(-19, 21)
    ax2.set_ylabel("Equation of time (min)")
    err_e = np.abs(milne - spencer_e)
    ax2.set_title(f"Equation of time: Milne vs Spencer, mean |Δ| {err_e.mean():.2f} min")
    ax2.legend(loc="upper left")
    for ax in (ax1, ax2):
        ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=range(1, 13, 2)))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
        ax.set_xlim(dates[0], dates[-1])
    fig.tight_layout()
    return fig


# --- figure 6 ------------------------------------------------------------------


def newton_convergence(days: Sequence[tuple[int, str]] = ((172, "21 June"), (355, "21 December"))) -> Figure:
    """Newton's method for sunrise: error per iteration (log scale) vs bisection.

    Left: |t_k − t*| for Newton from t₀ = 6 h on each day (quadratic: the number of
    correct digits roughly doubles each step). Right: Newton vs bisection on [0, 12] h
    for the first day (bisection halves the interval each step: linear convergence).
    """
    from pvlib import solarposition
    from scipy.optimize import bisect

    apply_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
    for color, style, (n, label) in zip(SERIES, ["-", "--"], days):
        root, table = sun.newton_table(n, t0=6.0)
        tab = table[table["error"] > 0]
        ax1.semilogy(tab["k"], tab["error"], color=color, linestyle=style, marker="o", markersize=6,
                     markeredgecolor=SURFACE, markeredgewidth=1.5,
                     label=f"{label}: sunrise {root:.4f} h solar time")
    ax1.text(0.1, 1e-7, "both days lie on top of each other", color=TEXT_2, fontsize=8)
    ax1.axhline(1e-9, color=TEXT_2, linewidth=1, linestyle=":")
    ax1.text(2.05, 1.6e-9, "1e-9 h ≈ 4 µs", color=TEXT_2, fontsize=8)
    ax1.set_xticks(range(0, 4))
    ax1.set_xlabel("Iteration k")
    ax1.set_ylabel("Error |t_k − t*| (h)")
    ax1.set_title("Newton from t₀ = 6 h: < 1e-9 h after 3 steps")
    ax1.legend(loc="upper right")

    n0, label0 = days[0]
    delta = solarposition.declination_spencer71(n0)
    root, newton_tab = sun.newton_table(n0, t0=6.0)
    mids: list[float] = []

    def f_log(t: float) -> float:
        mids.append(t)
        return float(sun.horizon_f(t, delta))

    bisect(f_log, 0.0, 12.0, xtol=1e-12)
    bis_err = np.abs(np.array(mids[2:]) - root)  # first two calls are the end points
    bis_err = bis_err[bis_err > 0]
    ax2.semilogy(np.arange(1, len(bis_err) + 1), bis_err, color=SERIES[2], marker="o",
                 markersize=3.5, label=f"Bisection on [0, 12] h ({len(bis_err)} steps)")
    newt = newton_tab[newton_tab["error"] > 0]
    ax2.semilogy(newt["k"], newt["error"], color=SERIES[0], marker="o", markersize=6,
                 markeredgecolor=SURFACE, markeredgewidth=1.5, label=f"Newton from t₀ = 6 h ({len(newt) - 1} steps)")
    ax2.set_xlabel("Iteration k")
    ax2.set_ylabel("Error |t_k − t*| (h)")
    ax2.set_title(f"Newton (quadratic) vs bisection (linear), {label0}")
    ax2.legend(loc="upper right")
    fig.tight_layout()
    return fig


# --- figure 9 ------------------------------------------------------------------


def data_quality(hourly: pd.DataFrame, daily: pd.DataFrame, gap_day: str = "2008-05-18") -> Figure:
    """PVGIS zero-filled gaps: how many, what one looks like, what cleaning does.

    A: gap hours per year, split into filled (≤ 2 h runs) and still NaN.
    B: a full-gap day: PVGIS reports 0 while ERA5 shows daylight and the sun is up.
    C: a short-gap day (clearest complete day with filled hours): raw zeros vs filled values.
    """
    apply_style()
    fig = plt.figure(figsize=(11, 8.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.1])
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1], sharey=ax_b)

    gap = hourly["pvgis_gap"]
    year = data.time_index(hourly).year
    filled = (gap & hourly["filled"]).groupby(year).sum()
    nan = (gap & ~hourly["filled"]).groupby(year).sum()
    years = filled.index.to_numpy()
    ax_a.bar(years, filled, color=SERIES[0], width=0.7, label=f"Filled (≤ 2 h runs): {filled.sum()} h")
    ax_a.bar(years, nan, bottom=filled, color=SERIES[1], width=0.7, label=f"Left as NaN (longer runs): {nan.sum()} h")
    ax_a.set_xticks(years, [str(y) for y in years])
    ax_a.grid(axis="x", visible=False)
    ax_a.set_ylabel("Gap hours")
    ax_a.set_title(f"PVGIS daylight hours stored as 0 (sun > 5° but sun_height = 0): {int(gap.sum())} h in "
                   f"{cfg.START_YEAR}–{cfg.END_YEAR}")
    ax_a.legend(loc="upper right")

    def raw_ghi(day: pd.DataFrame) -> pd.Series:
        """PVGIS GHI as delivered: gap hours were 0."""
        return day["ghi"].where(~day["pvgis_gap"], 0.0)

    def draw(ax: Axes, date: str, title: str) -> None:
        day = data.one_day(hourly, date)
        t = np.asarray(_clock_hours(pd.DatetimeIndex(day.index))) + 0.5  # centre of the hour
        up = day["elevation"] > 5
        ax.fill_between(t, 0, 1, where=up.to_numpy(), transform=ax.get_xaxis_transform(),
                        color=SERIES[3], alpha=0.12, linewidth=0, step="mid", label="Sun > 5°")
        ax.plot(t, day["ghi_era5"], color=SERIES[2], label="ERA5 GHI (Open-Meteo)")
        ax.plot(t, raw_ghi(day), color=SERIES[1], marker="o", markersize=3.5, label="PVGIS GHI, raw")
        g = day["pvgis_gap"].to_numpy()
        if day.loc[day["pvgis_gap"], "ghi"].notna().any():
            ax.plot(t, day["ghi"], color=SERIES[0], label="PVGIS GHI, cleaned")
            ax.scatter(t[g], day["ghi"].to_numpy()[g], color=SERIES[0], s=40, zorder=4,
                       edgecolor=SURFACE, linewidth=1.2, label="Filled hours")
        ax.set_xlim(3, 22)
        ax.set_xticks(range(3, 23, 3))
        ax.set_xlabel("Local clock time (h)")
        ax.set_title(title)
        ax.legend(loc="upper left", fontsize=8)

    draw(ax_b, gap_day, f"Full-gap day {pd.Timestamp(gap_day):%d %b %Y}: stays NaN")
    short = data.argmax_date(daily[(daily["n_filled_hours"] > 0) & daily["complete"]]["kt_daily"])
    n_fill = int(daily.loc[[short], "n_filled_hours"].to_numpy()[0])
    draw(ax_c, f"{short:%Y-%m-%d}", f"Short gap {short:%d %b %Y}: {n_fill} h filled with k·g0")
    ax_b.set_ylabel("Horizontal irradiance (W/m²)")
    ax_b.set_ylim(0, 1150)
    plt.setp(ax_c.get_yticklabels(), visible=False)
    fig.tight_layout()
    return fig


# --- M2 figures -------------------------------------------------------------------


def _clear_day(date: str, tilt: float, step_min: int = 5) -> tuple[np.ndarray, pd.DataFrame, dict[str, np.ndarray]]:
    """Clear-sky frame for one local day, clock hours, and the POA components at ``tilt``."""
    from solar_gjilan import power

    start = pd.Timestamp(date, tz=cfg.TZ)
    times = pd.date_range(start, start + pd.Timedelta(days=1), freq=f"{step_min}min")
    cs = power.clearsky(times.tz_convert("UTC"), tilt=tilt)
    bhi = cs["dni"].to_numpy() * np.clip(np.sin(np.deg2rad(cs["elevation"].to_numpy())), 0, None)
    comp = power.poa_arrays(cs["ghi"], bhi, cs["dhi"], cs["elevation"], cs["azimuth"], tilt)
    hours = (times - start).total_seconds().to_numpy() / 3600
    return hours, cs, {k: v[:, 0] for k, v in comp.items()}


def incidence_poa(dates: Sequence[tuple[str, str]] = (("2023-06-21", "21 June"), ("2023-12-21", "21 December")),
                  tilt: float = cfg.REF_TILT) -> Figure:
    """Figure 10: cos θ (dot product) and clear-sky POA components on a summer and a winter day.

    Top: cos θ for a flat and a 35° south panel. In June the morning and evening sun
    is north of east/west, behind the tilted panel (cos θ = 0). In December the
    tilted panel faces the low sun much better than the flat one.
    Bottom: POA = beam + sky diffuse + ground-reflected at 35°, with flat GHI as a line.
    """
    from solar_gjilan import power

    apply_style()
    fig, axes = plt.subplots(2, len(dates), figsize=(11, 7.2), sharex=True, sharey="row")
    for j, (date, label) in enumerate(dates):
        hours, cs, comp = _clear_day(date, tilt)
        s = power.sun_vectors(cs["elevation"], cs["azimuth"])
        cos_t = power.cos_incidence(s, power.panel_normals([0.0, tilt]))
        up = cs["elevation"].to_numpy() > 0
        ax = axes[0, j]
        ax.plot(hours, np.where(up, cos_t[:, 0], np.nan), color=SERIES[1], label="Flat panel: cos θ = sin α")
        ax.plot(hours, np.where(up, cos_t[:, 1], np.nan), color=SERIES[0], label=f"{tilt:.0f}° south panel")
        ax.set_title(f"{label}: cos θ = s · n")
        ax.set_ylim(0, 1.05)
        ax.legend(loc="upper left", fontsize=8)

        ax = axes[1, j]
        ax.stackplot(hours, comp["beam"], comp["sky"], comp["ground"], colors=[SERIES[3], SERIES[0], SERIES[2]],
                     labels=["Beam DNI·cos θ", "Sky diffuse DHI·(1+cos β)/2", "Ground GHI·ρ·(1−cos β)/2"], alpha=0.85)
        ax.plot(hours, cs["ghi"], color=TEXT, linewidth=1.4, linestyle="--", label="Flat panel (GHI)")
        e_t = np.trapezoid(power.pv_power(comp["global"]), hours) / 1000
        e_f = np.trapezoid(power.pv_power(cs["ghi"].to_numpy()), hours) / 1000
        ax.set_title(f"Clear-sky POA at {tilt:.0f}°: {e_t:.1f} kWh vs flat {e_f:.1f} kWh")
        ax.set_xlabel("Local clock time (h)")
        ax.set_xlim(3, 22)
        ax.set_xticks(range(3, 23, 3))
        ax.legend(loc="upper left", fontsize=7.5)
    axes[0, 0].set_ylabel("cos θ")
    axes[1, 0].set_ylabel("Irradiance (W/m²)")
    fig.tight_layout()
    return fig


def poa_validation(hourly: pd.DataFrame) -> Figure:
    """Figure 11: own isotropic POA vs PVGIS at 35°, hour by hour, and bias per month."""
    from solar_gjilan import energy, power

    apply_style()
    angles = power.sun_angles(data.time_index(hourly))
    own = power.poa(hourly, angles=angles)["poa_global"]
    hd = power.poa_model(hourly, "haydavies", angles=angles)
    ref = hourly["poa35"]
    st = energy._stats(own, ref)
    m = own.notna() & ref.notna() & ((own > 0) | (ref > 0))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1, 1.25]})
    hb = ax1.hexbin(ref[m], own[m], gridsize=60, cmap=SEQ_CMAP, bins="log", mincnt=1, linewidths=0)
    lim = float(max(ref[m].max(), own[m].max())) * 1.02
    ax1.plot([0, lim], [0, lim], color=TEXT, linewidth=1, linestyle="--", label="1:1")
    ax1.set_xlim(0, lim)
    ax1.set_ylim(0, lim)
    ax1.set_xlabel("PVGIS POA at 35° (W/m²)")
    ax1.set_ylabel("Own isotropic POA (W/m²)")
    ax1.set_title("Hourly POA, 2005–2023")
    ax1.text(0.04, 0.96, f"bias {st['bias_pct']:+.1f} %\nRMSE {st['rmse_w_m2']:.0f} W/m²\nr = {st['r']:.4f}",
             transform=ax1.transAxes, va="top", fontsize=9, color=TEXT)
    ax1.legend(loc="lower right")
    fig.colorbar(hb, ax=ax1, label="Hours (log)")

    bias = pd.DataFrame({"Isotropic (used)": energy.monthly_bias(own, ref), "Hay-Davies": energy.monthly_bias(hd, ref)})
    x = np.arange(1, 13)
    ax2.bar(x - 0.2, bias.iloc[:, 0], width=0.4, color=SERIES[0], label=bias.columns[0])
    ax2.bar(x + 0.2, bias.iloc[:, 1], width=0.4, color=SERIES[2], label=bias.columns[1])
    ax2.axhline(0, color=TEXT_2, linewidth=1)
    ax2.set_xticks(x, ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    ax2.grid(axis="x", visible=False)
    ax2.set_ylabel("Own − PVGIS (% of PVGIS)")
    ax2.set_title("Bias per month: isotropic misses circumsolar light at low sun")
    ax2.set_ylim(float(bias.to_numpy().min()) - 2.2, 0.5)
    ax2.legend(loc="lower center", ncols=2)
    fig.tight_layout()
    return fig


def integration_error() -> Figure:
    """Figure 12: integration error vs step size (log-log).

    Left: exact case, g0 = I0·sin α from sunrise to solar noon (FTC gives the exact
    value): slopes 1 (Riemann), 2 (trapezoid), 4 (Simpson).
    Right: clear-sky power at 35°: the curve has kinks, so the clean orders are lost.
    """
    from solar_gjilan import energy

    apply_style()
    h0 = energy.h0_study()
    cs = energy.clearsky_step_study()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
    half, o = h0["half_day"], h0["orders_half_day"]
    names = {"riemann": "Left Riemann", "trapezoid": "Trapezoid", "simpson": "Simpson"}
    for color, col in zip(SERIES, ["riemann", "trapezoid", "simpson"]):
        ax1.loglog(half.index, half[col], color=color, marker="o", markersize=5,
                   markeredgecolor=SURFACE, markeredgewidth=1.2, label=f"{names[col]}: slope {o[col]:.2f}")
    ax1.set_xlabel("Step h (min)")
    ax1.set_ylabel("|numeric − exact| (Wh/m²)")
    ax1.set_title(f"Exact case: ∫ g0 dt, sunrise → noon, 21 June ({h0['h0_exact_wh_m2'] / 2:,.0f} Wh/m²)")
    ax1.legend(loc="lower right")

    err, o2 = cs["errors_kwh"], cs["orders"]
    for color, col in zip([SERIES[1], SERIES[2]], ["trapezoid", "simpson"]):
        ax2.loglog(err.index, err[col] * 1000, color=color, marker="o", markersize=5,
                   markeredgecolor=SURFACE, markeredgewidth=1.2, label=f"{names[col]}: slope {o2[col]:.2f}")
    ax2.set_xlabel("Step h (min)")
    ax2.set_ylabel("|numeric − reference| (Wh)")
    ax2.set_title(f"Clear-sky power, 35°, 21 June 2023 ({cs['reference_kwh']:.2f} kWh)")
    ax2.legend(loc="lower right")
    from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter

    for ax, ticks in ((ax1, [2, 5, 10, 20, 50]), (ax2, [1, 5, 15, 30, 60])):
        ax.grid(which="minor", visible=False)
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.xaxis.set_minor_formatter(NullFormatter())
    fig.tight_layout()
    return fig


def yearly_energy(val: dict) -> Figure:
    """Figure 13: yearly kWh (own vs PVGIS) and a waterfall from own to PVcalc.

    ``val`` is ``energy.validation(hourly, daily)``.
    """
    apply_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.5, 1]})
    py = val["per_year"]
    years = py.index.to_numpy()
    e_y = val["yearly_kwh"]["pvcalc"]["E_y"]
    ax1.bar(years - 0.2, py["own"], width=0.4, color=SERIES[0], label="Own model (isotropic, 0.86)")
    ax1.bar(years + 0.2, py["pvgis_p35"], width=0.4, color=SERIES[1], label="PVGIS hourly P at 35°")
    ax1.axhline(e_y, color=TEXT, linewidth=1.2, linestyle="--", label=f"PVGIS PVcalc {e_y:,.0f} kWh")
    ax1.set_ylim(5000, float(py.to_numpy().max()) * 1.06)
    ax1.set_xticks(years[::2], [str(y) for y in years[::2]])
    ax1.grid(axis="x", visible=False)
    ax1.set_ylabel("kWh per year (5 kWp, 35° south)")
    ax1.set_title(f"Yearly energy: own {val['yearly_kwh']['own']['complete_day_mean']:,.0f} kWh, "
                  f"{val['own_vs_pvcalc_pct']:+.1f} % vs PVcalc")
    ax1.legend(loc="upper left", fontsize=8, ncols=2)

    w = val["waterfall_kwh"]
    steps = [
        ("Own", w["own"], True),
        ("Sky\nmodel", w["transposition_isotropic_vs_pvgis"], False),
        ("PVGIS\nlosses", w["pvgis_extra_losses_aoi_temp_spectral"], False),
        ("PVcalc vs\nhourly", w["pvcalc_vs_seriescalc"], False),
        ("PVcalc", w["pvcalc"], True),
    ]
    level = 0.0
    for i, (label, value, total) in enumerate(steps):
        if total:
            bottom, height, color = 0.0, value, SERIES[0] if i == 0 else TEXT_2
            level = value
        else:
            bottom, height = (level, value) if value >= 0 else (level + value, -value)
            color = SERIES[2] if value >= 0 else SERIES[1]
            level += value
        ax2.bar(i, height, bottom=bottom, color=color, width=0.6)
        ax2.text(i, bottom + height + 40, f"{value:+,.0f}" if not total else f"{value:,.0f}",
                 ha="center", fontsize=8.5, color=TEXT)
    ax2.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=8.5)
    ax2.set_ylim(5000, max(w["own"], w["own"] + w["transposition_isotropic_vs_pvgis"]) * 1.06)
    ax2.grid(axis="x", visible=False)
    ax2.set_ylabel("kWh per year")
    ax2.set_title("Why own ≠ PVcalc")
    ax2.text(0.02, -0.2, "Sky model: isotropic → PVGIS's anisotropic POA. PVGIS losses: reflection (AOI),\n"
             "temperature/low light, spectrum; our model has only the flat 14 %.",
             transform=ax2.transAxes, fontsize=7.5, color=TEXT_2, va="top")
    fig.tight_layout()
    return fig


# --- M3: optimization, regression, probability ------------------------------------------

MONTH_ABBR = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]


def tilt_optimization(opt: dict) -> Figure:
    """Figure 14: E(β) with its maximum, E′ and E″, and the best tilt per month.

    ``opt`` is ``optimize.build_summary()`` (or the loaded ``optimize_summary.json``).
    """
    from solar_gjilan import optimize

    apply_style()
    tilts = np.asarray(opt["grid"]["tilt"], dtype=float)
    e = np.asarray(opt["grid"]["kwh"], dtype=float)
    best = opt["best"]
    abc = opt["closed_form_year"]
    d = optimize.derivatives(e, tilts)
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13, 4.3), gridspec_kw={"width_ratios": [1.35, 1, 1]})

    lo, hi = best["band_within"]["1pct"]
    ax1.axvspan(lo, hi, color=BLUE_RAMP[0], alpha=0.6, linewidth=0, label=f"within 1 % ({lo:.0f}–{hi:.0f}°)")
    ax1.plot(tilts, optimize.closed_form_curve(abc, tilts), color=TEXT_2, linewidth=1.2, linestyle="--",
             label=f"A cos β + B sin β + C (no clip), β* = {abc['beta_star']:.1f}°")
    ax1.plot(tilts, e, color=SERIES[0], label="E(β), 19 years of data")
    bt, bk = best["grid_tilt"], best["grid_kwh"]
    ax1.plot([bt], [bk], "o", color=SERIES[1], markersize=7, markeredgecolor=SURFACE, zorder=5)
    ax1.annotate(f"max {bt:.0f}°: {bk:,.0f} kWh\n+{best['gain_vs_flat_pct']:.1f} % vs flat",
                 (bt, bk), xytext=(48, bk - 250), fontsize=8.5, color=TEXT,
                 arrowprops={"arrowstyle": "-", "color": TEXT_2, "linewidth": 0.8})
    ax1.plot([0], [best["flat_kwh"]], "o", color=TEXT_2, markersize=5)
    ax1.set_xlim(0, 90)
    ax1.set_ylim(4400, bk * 1.03)
    ax1.set_xlabel("Tilt β (°), south-facing")
    ax1.set_ylabel("kWh per year (5 kWp)")
    ax1.set_title("Yearly energy vs tilt")
    ax1.legend(loc="lower left", fontsize=7.8)

    ax2.axhline(0, color=TEXT_2, linewidth=0.8)
    ax2.plot(tilts, d["d1"], color=SERIES[0], label="E′(β) (kWh per °)")
    ax2.plot(tilts, d["d2"] * 10, color=SERIES[2], label="10 · E″(β) (kWh per °²)")
    ax2.axvline(bt, color=SERIES[1], linewidth=1, linestyle=":")
    ax2.set_xlim(0, 90)
    ax2.set_xlabel("Tilt β (°)")
    ax2.set_title("E′ = 0 at the max, E″ < 0")
    ax2.legend(loc="upper right", fontsize=7.8)

    months = np.arange(1, 13)
    mt = [opt["seasonal"]["best_tilt_by_month"][str(m)] if str(m) in opt["seasonal"]["best_tilt_by_month"]
          else opt["seasonal"]["best_tilt_by_month"][m] for m in months]
    ax3.bar(months, mt, color=SERIES[0], width=0.65)
    ax3.axhline(bt, color=SERIES[1], linewidth=1.2, linestyle="--", label=f"best fixed {bt:.0f}°")
    for m, v in zip(months, mt):
        ax3.text(m, v + 1, f"{v:.0f}", ha="center", fontsize=7.5, color=TEXT)
    ax3.set_xticks(months, MONTH_ABBR)
    ax3.grid(axis="x", visible=False)
    ax3.set_ylim(0, 70)
    ax3.set_ylabel("Best tilt (°)")
    s = opt["seasonal"]
    ax3.set_title("Best tilt per month")
    ax3.legend(loc="upper center", fontsize=7.8)
    ax3.text(0.02, -0.17, f"Re-tilt monthly +{s['monthly_retilt_gain_pct']:.1f} %, twice a year "
             f"({s['summer_tilt']:.0f}° Apr–Sep, {s['winter_tilt']:.0f}° Oct–Mar) +{s['two_season_gain_pct']:.1f} %",
             transform=ax3.transAxes, fontsize=7.5, color=TEXT_2, va="top")
    fig.tight_layout()
    return fig


def function_study(opt: dict, beta: float | None = None) -> Figure:
    """Figure 23: E(β), E′(β) and E″(β) under each other: where E rises, peaks, falls and how it bends.

    ``opt`` is ``optimize.build_summary()`` (or the loaded ``optimize_summary.json``). Solid = closed form
    (no clip), dashed = hourly data (steps and second differences of the 1° grid). With ``beta`` (the app's
    slider) that tilt is marked in all three panels, with the tangent on E, and the figure is lower.
    """
    from solar_gjilan import optimize

    apply_style()
    abc = opt["closed_form_year"]
    st = optimize.function_study(abc)
    tilts = np.asarray(opt["grid"]["tilt"], dtype=float)
    kwh = np.asarray(opt["grid"]["kwh"], dtype=float)
    d1, d2 = optimize.closed_form_derivatives(abc, tilts)
    star, (lo, hi) = st["beta_star"], st["domain"]
    pt = st["points"]

    fig, axes = plt.subplots(3, 1, figsize=(8, 8.6 if beta is None else 6.8), sharex=True, gridspec_kw={"height_ratios": [1.5, 1, 1]})
    for ax in axes:
        ax.axvspan(lo, star, color=BLUE_RAMP[0], alpha=0.45, linewidth=0)
        ax.axvline(star, color=SERIES[1], linewidth=1.2, linestyle=":")
    ax1, ax2, ax3 = axes
    dash = {"color": TEXT_2, "linestyle": "--", "linewidth": 1.2, "label": "hourly data"}

    ax1.plot(tilts, optimize.closed_form_curve(abc, tilts), color=SERIES[0], label="A cos β + B sin β + C")
    ax1.plot(tilts, kwh, **dash)
    ax1.plot([star], [pt["e"][1]], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=5)
    ax1.plot([lo, hi], [pt["e"][0], pt["e"][2]], "o", color=TEXT, markersize=6, markeredgecolor=SURFACE, zorder=5,
             clip_on=False)
    ax1.annotate(f"maximum {star:.1f}°: {pt['e'][1]:,.0f} kWh", (star, pt["e"][1]), xytext=(8, 9),
                 textcoords="offset points", fontsize=8.5, color=TEXT)
    ax1.annotate(f"E(0°) = {pt['e'][0]:,.0f}", (lo, pt["e"][0]), xytext=(8, -14), textcoords="offset points",
                 fontsize=8.5, color=TEXT)
    ax1.annotate(f"E(90°) = {pt['e'][2]:,.0f}", (hi, pt["e"][2]), xytext=(-12, -4), textcoords="offset points",
                 ha="right", fontsize=8.5, color=TEXT)
    ax1.set_ylim(4100, 7450)
    ax1.text((lo + star) / 2, 5150, "increasing", ha="center", fontsize=10, color=TEXT_2)
    ax1.text((star + hi) / 2, 5150, "decreasing", ha="center", fontsize=10, color=TEXT_2)
    ax1.set_ylabel("E (kWh per year)")
    ax1.set_title("E(β): rises to β*, then falls")
    ax1.legend(loc="lower left", fontsize=8)

    ax2.axhline(0, color=TEXT_2, linewidth=0.8)
    ax2.plot(tilts, d1, color=SERIES[0])
    ax2.plot((tilts[1:] + tilts[:-1]) / 2, np.diff(kwh) / np.diff(tilts), **dash)
    ax2.plot([star], [0], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=5)
    ax2.text(star / 2, -45, "E′ > 0", ha="center", fontsize=10, color=TEXT_2)
    ax2.text((star + hi) / 2, 22, "E′ < 0", ha="center", fontsize=10, color=TEXT_2)
    ax2.set_ylabel("E′ (kWh per °)")
    ax2.set_title("E′(β): + before β*, 0 at β*, − after")

    ax3.axhline(0, color=TEXT_2, linewidth=0.8)
    ax3.plot(tilts, d2, color=SERIES[0])
    ax3.plot(tilts[1:-1], np.diff(kwh, 2) / np.diff(tilts)[0] ** 2, **dash)
    ax3.set_ylim(-1.8, 0.25)
    ax3.set_xlim(lo, hi)
    ax3.set_ylabel("E″ (kWh per °²)")
    ax3.set_xlabel("Tilt β (°), south-facing")
    ax3.set_title("E″(β) < 0 everywhere: concave, no inflection")
    if beta is not None:
        e_b = float(optimize.closed_form_curve(abc, beta))
        s_b, c_b = (float(v) for v in optimize.closed_form_derivatives(abc, beta))
        w = np.clip([beta - 14, beta + 14], lo, hi)
        ax1.plot(w, e_b + s_b * (w - beta), color=SERIES[2], linewidth=2, label=f"tangent, slope {s_b:+.1f} kWh/°")
        for ax, y in zip(axes, (e_b, s_b, c_b)):
            ax.axvline(beta, color=SERIES[2], linewidth=1)
            ax.plot([beta], [y], "o", color=SERIES[2], markersize=9, markeredgecolor=SURFACE, zorder=6, clip_on=False)
        ax1.legend(loc="lower left", fontsize=8)
    fig.align_ylabels(axes)
    fig.tight_layout()
    return fig


def regression(pred: pd.DataFrame, ablation: pd.DataFrame) -> Figure:
    """Figure 15: predicted vs actual daily kWh (test 2023), residuals, and what each feature adds."""
    apply_style()
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13, 4.3), gridspec_kw={"width_ratios": [1, 1, 1.25]})
    top = float(pred.to_numpy().max()) * 1.05
    ax1.plot([0, top], [0, top], color=TEXT_2, linewidth=0.8)
    for color, col, name in ((SERIES[0], "linear", "Linear"), (SERIES[1], "forest", "Random forest")):
        r = pred["actual"] - pred[col]
        ax1.scatter(pred["actual"], pred[col], s=9, color=color, alpha=0.55, linewidths=0,
                    label=f"{name}: RMSE {np.sqrt((r ** 2).mean()):.2f} kWh")
    ax1.set_xlim(0, top)
    ax1.set_ylim(0, top)
    ax1.set_xlabel("Actual kWh (2023)")
    ax1.set_ylabel("Predicted kWh")
    ax1.set_title("Test year 2023: predicted vs actual")
    ax1.legend(loc="upper left", fontsize=7.8)

    ax2.axhline(0, color=TEXT_2, linewidth=0.8)
    ax2.scatter(pred["linear"], pred["actual"] - pred["linear"], s=9, color=SERIES[0], alpha=0.55, linewidths=0)
    ax2.set_xlabel("Predicted kWh (linear)")
    ax2.set_ylabel("Residual = actual − predicted (kWh)")
    ax2.set_title("Residuals of the linear model")

    ab = ablation.copy()
    labels = [m.replace("linear: ", "").replace("random forest: all 7", "forest (all 7)") for m in ab.index]
    y = np.arange(len(ab))[::-1]
    colors = [TEXT_2 if "climatology" in m else (SERIES[1] if "forest" in m else SERIES[0]) for m in ab.index]
    ax3.barh(y, ab["rmse"], color=colors, height=0.6)
    if "loyo_rmse_min" in ab:
        has = ab["loyo_rmse_min"].notna().to_numpy()
        ax3.hlines(y[has], ab["loyo_rmse_min"][has], ab["loyo_rmse_max"][has], color=TEXT, linewidth=1.4,
                   label="range: each year 2005–22 as test year")
    for yi, v, r2 in zip(y, ab["rmse"], ab["r2"]):
        ax3.text(0.15, yi, f"R² {r2:.2f}", va="center", fontsize=7.5, color=SURFACE, fontweight="bold")
        ax3.text(v + 0.12, yi + 0.22, f"{v:.1f}", fontsize=7.5, color=TEXT)
    ax3.set_yticks(y, labels, fontsize=8)
    ax3.grid(axis="y", visible=False)
    ax3.set_xlabel("RMSE on 2023 (kWh per day)")
    ax3.set_title("What each feature adds")
    ax3.legend(loc="upper center", bbox_to_anchor=(0.45, -0.13), fontsize=7.3)
    fig.tight_layout()
    return fig


def clearsky_reference(ds: pd.DataFrame) -> Figure:
    """Figure 16: measured / clear-sky ratio over the year, before and after the monthly envelope."""
    from solar_gjilan import probability as prob

    apply_style()
    k = prob.clearsky_factor(ds)
    cal = prob.calibrate(ds)
    doy = data.time_index(ds).day_of_year.to_numpy()
    raw = (ds["kwh"] / ds["clear_kwh"]).to_numpy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3), sharey=True)
    x = np.arange(1, 366)
    for ax, r, title in ((ax1, raw, f"Raw Ineichen clear sky: {100 * (raw > 1).mean():.0f} % of days above 1"),
                         (ax2, cal["r"].to_numpy(), f"Calibrated: {100 * (cal['r'] > 1).mean():.0f} % above 1")):
        ax.scatter(doy, r, s=3, color=SERIES[0], alpha=0.25, linewidths=0)
        ax.axhline(1, color=TEXT, linewidth=1)
        ax.axhline(prob.BAD_THRESHOLD, color=SERIES[1], linewidth=1.2, linestyle="--")
        ax.text(5, prob.BAD_THRESHOLD + 0.02, "bad day < 0.30", color=SERIES[1], fontsize=8)
        ax.set_xlim(1, 365)
        ax.set_xlabel("Day of year")
        ax.set_title(title)
    ax1.plot(x, prob.factor_by_doy(k, x), color=SERIES[1], linewidth=2, label="k(doy): 95th pct per month, interpolated")
    ax1.plot(prob.MID_MONTH_DOY, k.to_numpy(), "o", color=SERIES[1], markersize=4)
    ax1.legend(loc="lower center", fontsize=7.8)
    ax1.set_ylabel("Measured kWh / clear-sky kWh")
    ax1.set_ylim(0, 1.25)
    fig.tight_layout()
    return fig


def daily_distribution(cal: pd.DataFrame, fits: pd.DataFrame) -> Figure:
    """Figure 17: daily kWh per season and the clearness ratio with its beta (MLE) fit."""
    from scipy import stats

    from solar_gjilan import probability as prob

    apply_style()
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), gridspec_kw={"width_ratios": [1.2, 1, 1]})
    ax1 = axes[0]
    bins = np.arange(0, 40, 1.5)
    names = {"DJF": "Winter (DJF)", "MAM": "Spring (MAM)", "JJA": "Summer (JJA)", "SON": "Autumn (SON)"}
    colors = {"DJF": SERIES[0], "MAM": SERIES[2], "JJA": SERIES[3], "SON": SERIES[1]}
    for s in prob.SEASON_ORDER:
        v = cal.loc[cal["season"] == s, "kwh"]
        ax1.hist(v, bins=bins, histtype="step", linewidth=1.8, density=True, color=colors[s],
                 label=f"{names[s]}: mean {v.mean():.1f}")
    ax1.set_xlabel("Daily kWh (5 kWp, 35°)")
    ax1.set_ylabel("Density")
    ax1.set_title("Daily energy per season")
    ax1.legend(loc="upper left", fontsize=7.8)

    x = np.linspace(0.005, 0.995, 300)
    for ax, s in zip(axes[1:], ("DJF", "JJA")):
        r = cal.loc[cal["season"] == s, "r"].clip(*prob.CLIP)
        f = fits.loc[s]
        ax.hist(r, bins=np.linspace(0, 1, 26), density=True, color=BLUE_RAMP[1], edgecolor=SURFACE)
        ax.plot(x, stats.beta.pdf(x, f["a"], f["b"]), color=SERIES[1],
                label=f"beta a={f['a']:.2f}, b={f['b']:.2f}\nKS D = {f['ks_d']:.3f}")
        ax.axvline(prob.BAD_THRESHOLD, color=TEXT, linewidth=1, linestyle="--")
        ax.set_xlabel("Clearness ratio r = kWh / clear-sky kWh")
        ax.set_title(f"{names[s]}: P(bad) {f['p_bad_empirical']:.2f} data, {f['p_bad_fit']:.2f} beta")
        ax.legend(loc="upper left" if s == "DJF" else "upper center", fontsize=7.8)
        ax.set_xlim(0, 1)
    fig.tight_layout()
    return fig


def bad_days(cal: pd.DataFrame) -> Figure:
    """Figure 18: P(bad day) per month with the year-to-year spread; bad-streak lengths vs two models."""
    from solar_gjilan import probability as prob

    apply_style()
    pm = prob.p_bad_by_month(cal)
    bad = prob.bad_series(cal)
    rt = prob.runs(bad)
    mk = prob.markov(bad, prob.WINTER_MONTHS)
    wr = rt[rt["start"].dt.month.isin(prob.WINTER_MONTHS)]
    surv = prob.run_survival(wr["length"], mk["p11"], mk["p_bad"], kmax=14)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3))
    m = pm.index.to_numpy()
    ax1.bar(m, 100 * pm["p_bad"], color=SERIES[0], width=0.65, label="all 19 years")
    ax1.vlines(m, 100 * pm["year_min"], 100 * pm["year_max"], color=TEXT, linewidth=1.2, label="range of single years")
    for mi, p, n in zip(m, pm["p_bad"], pm["bad_days_per_month"]):
        ax1.text(mi + 0.12, 100 * p + 1.2, f"{n:.0f}", ha="left", fontsize=7.5, color=TEXT)
    ax1.set_xticks(m, MONTH_ABBR)
    ax1.grid(axis="x", visible=False)
    ax1.set_ylabel("P(bad day) (%)")
    ax1.set_title(f"Bad days (< 30 % of clear sky): {100 * cal['bad'].mean():.0f} % of all days")
    ax1.legend(loc="upper center", fontsize=7.8, facecolor=SURFACE, frameon=True, edgecolor=SURFACE)
    ax1.text(0.02, -0.12, "Numbers next to bars: expected bad days per month", transform=ax1.transAxes,
             fontsize=7.5, color=TEXT_2, va="top")

    k = surv.index.to_numpy()
    ax2.semilogy(k, surv["empirical"], "o-", color=SERIES[0], markersize=4, label="data (Oct–Mar)")
    ax2.semilogy(k, surv["markov"], color=SERIES[1], linestyle="--",
                 label=f"Markov chain: p11^(k−1), p11 = {mk['p11']:.2f}")
    ax2.semilogy(k, surv["independent"], color=TEXT_2, linestyle=":",
                 label=f"independent days: P(bad)^(k−1), P = {mk['p_bad']:.2f}")
    ax2.set_xlabel("Streak length k (days)")
    ax2.set_ylabel("P(streak ≥ k)")
    ax2.set_ylim(1e-4, 1.5)
    ax2.set_title("How long do bad streaks last? (winter)")
    ax2.legend(loc="lower left", fontsize=7.8)
    fig.tight_layout()
    return fig


def temperature_derating(summary: dict, frame: pd.DataFrame) -> Figure:
    """Figure 19: worst day (cell vs air temperature, power with and without derating),
    the Faiman model as a rational function of wind, and the monthly loss vs PVGIS.

    ``summary`` is ``temperature.build_summary()`` (or the loaded JSON), ``frame`` is
    ``temperature.hourly_frame(hourly)``.
    """
    from solar_gjilan import temperature as temp

    apply_style()
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14, 4.3), gridspec_kw={"width_ratios": [1.2, 1, 1.15]})

    # (a) worst day
    day = pd.Timestamp(summary["worst_day"]).date()
    local = data.to_local(frame)
    d = local[data.time_index(local).date == day]
    t = _clock_hours(data.time_index(d)) + 10 / 60  # PVGIS samples at HH:10
    ax1.plot(t, d["temp_air"], color=TEXT_2, linewidth=1.4, label="air")
    ax1.plot(t, d["t_cell_free_standing"], color=SERIES[1], label="cell, free-standing")
    ax1.plot(t, d["t_cell_roof_mounted"], color=SERIES[3], label="cell, roof-mounted")
    ax1.axhline(25, color=TEXT_2, linewidth=0.8, linestyle=":")
    ax1.set_ylabel("Temperature (°C)")
    ax1.set_xlabel("Local clock time (h)")
    ax1.set_xlim(4, 21)
    ax1b = ax1.twinx()
    ax1b.fill_between(t, d["p_free_standing_w"] / 1000, d["p_25_w"] / 1000, color=SERIES[0], alpha=0.25,
                      linewidth=0, label="lost to heat (free)")
    ax1b.plot(t, d["p_25_w"] / 1000, color=SERIES[0], linewidth=1.2, linestyle="--", label="power at 25 °C")
    ax1b.plot(t, d["p_free_standing_w"] / 1000, color=SERIES[0], linewidth=1.6, label="power, free-standing")
    ax1b.set_ylabel("Power (kW)")
    ax1b.set_ylim(0, 5)
    ax1b.grid(False)
    ax1b.spines["right"].set_visible(True)
    e25 = float(np.nansum(d["p_25_w"])) / 1000
    ef = float(np.nansum(d["p_free_standing_w"])) / 1000
    ax1.set_title(f"Hot day {day:%d %b %Y}: {e25:.1f} → {ef:.1f} kWh ({100 * (ef / e25 - 1):+.1f} %)")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1b.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.2)
    ax1.set_ylim(0, max(80.0, float(d["t_cell_roof_mounted"].max()) * 1.35))

    # (b) Faiman as a function of wind
    w = np.linspace(0, 10, 201)
    for g, c in zip((400, 700, 1000), (BLUE_RAMP[2], BLUE_RAMP[4], BLUE_RAMP[6])):
        ax2.plot(w, np.asarray(temp.cell_temperature(g, 0.0, w)), color=c, label=f"G = {g} W/m²")
    u0, u1 = temp.FAIMAN["free_standing"]
    ax2.plot([0], [1000 / u0], "o", color=SERIES[1], markersize=6, zorder=5)
    ax2.annotate(f"W = 0: G/U0 = {1000 / u0:.1f} °C", (0, 1000 / u0), xytext=(1.5, 1000 / u0 + 1.5), fontsize=8,
                 color=TEXT)
    ax2.axhline(0, color=TEXT_2, linewidth=0.8, linestyle=":")
    ax2.text(3.2, 1.2, "asymptote: T_cell → T_air as W → ∞", fontsize=7.8, color=TEXT_2)
    ax2.set_xlim(0, 10)
    ax2.set_ylim(-1, 42)
    ax2.set_xlabel("Wind speed W (m/s)")
    ax2.set_ylabel("T_cell − T_air (°C)")
    ax2.set_title(f"T_cell = T_air + G / ({u0} + {u1}·W)")
    ax2.legend(loc="upper right", fontsize=7.8)

    # (c) monthly loss vs PVGIS
    ml = pd.DataFrame(summary["monthly_loss_pct"])
    val = pd.DataFrame(summary["validation"]["monthly"])
    m = np.arange(1, 13)
    ax3.bar(m - 0.18, ml["free_standing"].to_numpy(dtype=float), width=0.36, color=SERIES[1], label="ours, free-standing")
    ax3.bar(m + 0.18, ml["roof_mounted"].to_numpy(dtype=float), width=0.36, color=SERIES[3], label="ours, roof-mounted")
    ax3.plot(m, val["pvgis_extra_loss_pct"].to_numpy(dtype=float), "o-", color=SERIES[0], markersize=4,
             label="PVGIS, all extra losses")
    ax3.plot(m, val["residual_pct"].to_numpy(dtype=float), "s--", color=TEXT_2, markersize=3.5, linewidth=1.2,
             label="PVGIS after removing our temperature loss")
    ax3.axhline(0, color=TEXT_2, linewidth=0.8)
    ax3.set_xticks(m, MONTH_ABBR)
    ax3.grid(axis="x", visible=False)
    ax3.set_ylabel("Change vs 25 °C cell (%)")
    lo = summary["loss_pct"]
    ax3.set_title(f"Yearly: {lo['free_standing']:.1f} % free, {lo['roof_mounted']:.1f} % roof")
    ax3.legend(loc="lower center", fontsize=7.2, ncol=2)
    ax3.set_ylim(-23, 6)
    fig.tight_layout()
    return fig


def orientation(summary: dict) -> Figure:
    """Figure 20: yearly energy over tilt × azimuth (polar map), the optimum with ∇E arrows and the
    Taylor ellipse, and the loss per roof direction at its best tilt.

    ``summary`` is ``orientation.build_summary()`` (or the loaded ``orientation_summary.json``).
    """
    from solar_gjilan import orientation as ori

    apply_style()
    tilts = np.asarray(summary["tilts"], dtype=float)
    az = np.asarray(summary["azimuths"], dtype=float)
    head = summary["mountings"][summary["headline"]]
    e = np.asarray(head["grid_kwh"], dtype=float)
    b = head["best"]
    pct = 100 * (e / b["kwh"] - 1)

    fig = plt.figure(figsize=(14.5, 4.9))
    ax1 = cast(PolarAxes, fig.add_subplot(1, 3, 1, projection="polar"))
    ax2 = fig.add_subplot(1, 3, 2)
    ax3 = fig.add_subplot(1, 3, 3)

    # (a) polar map, closed at 360° = 0°
    az_c = np.append(az, 360.0)
    pct_c = np.concatenate([pct, pct[:, :1]], axis=1)
    th, rr = np.meshgrid(np.deg2rad(az_c), tilts)
    levels = np.arange(-60, 0.1, 5)
    cf = ax1.contourf(th, rr, np.clip(pct_c, -60, 0), levels=levels, cmap=SEQ_CMAP)
    ax1.contour(th, rr, pct_c, levels=[-5, -2, -1], colors=[SURFACE], linewidths=[0.8, 0.8, 1.2])
    ax1.plot([np.deg2rad(b["azimuth"])], [b["tilt"]], "o", color=SERIES[1], markersize=7, markeredgecolor=SURFACE)
    ax1.set_theta_zero_location("N")
    ax1.set_theta_direction(-1)
    ax1.set_thetagrids([0, 45, 90, 135, 180, 225, 270, 315], ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax1.set_rlim(0, 90)
    ax1.set_rticks([15, 30, 45, 60, 75, 90])
    ax1.tick_params(axis="y", labelsize=7, labelcolor=TEXT_2)
    ax1.grid(color=GRID, linewidth=0.6)
    ax1.set_title("Energy vs orientation\nradius = tilt, angle = facing; rings −1/−2/−5 %", pad=14)
    cb = fig.colorbar(cf, ax=ax1, shrink=0.75, pad=0.1)
    cb.set_label("% of best orientation", color=TEXT_2)

    # (b) zoom: contour, ∇E arrows, Taylor ellipse
    tsel = (tilts >= 10) & (tilts <= 50)
    asel = (az >= 130) & (az <= 230)
    tz, az_z, pz = tilts[tsel], az[asel], pct[np.ix_(tsel, asel)]
    gg, bb = np.meshgrid(az_z, tz)
    cz = ax2.contourf(gg, bb, pz, levels=[-12, -10, -8, -6, -5, -4, -3, -2, -1, 0], cmap=SEQ_CMAP)
    c1 = ax2.contour(gg, bb, pz, levels=[-1], colors=[TEXT], linewidths=1.2)
    ax2.clabel(c1, fmt=lambda v: "true −1 %", fontsize=7.5)
    d = ori.grid_partials(e, tilts, az)
    sub_t, sub_a = slice(None, None, 3), slice(None, None, 2)
    ax2.quiver(gg[sub_t, sub_a], bb[sub_t, sub_a],
               d["dE_dgamma"][np.ix_(tsel, asel)][sub_t, sub_a], d["dE_dbeta"][np.ix_(tsel, asel)][sub_t, sub_a],
               color=TEXT_2, angles="xy", scale_units="xy", scale=8, width=0.004)
    h = np.asarray(b["hessian_kwh_per_deg2"], dtype=float)
    lam, vec = np.linalg.eigh(h)
    t = np.linspace(0, 2 * np.pi, 200)
    radii = np.sqrt(2 * 0.01 * b["kwh"] / np.abs(lam))  # ½ dxᵀ H dx = −1 % of E*
    ell = vec @ (radii[:, None] * np.vstack([np.cos(t), np.sin(t)]))  # rows: (dβ, dγ)
    ax2.plot(b["azimuth"] + ell[1], b["tilt"] + ell[0], color=SERIES[1], linestyle="--", linewidth=1.6,
             label="Taylor: ½ dxᵀ H dx = −1 %")
    ax2.plot([b["azimuth"]], [b["tilt"]], "o", color=SERIES[1], markersize=7, markeredgecolor=SURFACE,
             label=f"max {b['tilt']:.1f}°, {b['azimuth']:.1f}° (∇E = 0)")
    ax2.set_xlabel("Azimuth γ (°, 180 = south)")
    ax2.set_ylabel("Tilt β (°)")
    ax2.grid(False)
    ax2.set_title("Near the optimum: ∇E arrows point uphill")
    ax2.legend(loc="lower left", fontsize=7.5, facecolor=SURFACE, frameon=True, edgecolor=SURFACE)

    # (c) best tilt per direction and its loss
    names = {"free_standing": ("free-standing", SERIES[1]), "25C": ("25 °C cell", TEXT_2),
             "roof_mounted": ("roof-mounted", SERIES[3])}
    for k, (lab, col) in names.items():
        r = summary["mountings"][k]
        ref = summary["mountings"][k]["best"]["kwh"]
        pk = 100 * (np.asarray(r["grid_kwh"], dtype=float).max(axis=0) / ref - 1)
        ax3.plot(az, pk, color=col, linewidth=1.6 if k == "free_standing" else 1.1, label=f"loss at best tilt, {lab}")
    ax3.set_xticks([0, 45, 90, 135, 180, 225, 270, 315], ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax3.set_xlim(0, 355)
    ax3.set_ylim(-10, 0.5)
    ax3.set_ylabel("% of best orientation")
    ax3.set_xlabel("Roof facing")
    ax3b = ax3.twinx()
    ax3b.step(az, np.asarray(head["by_azimuth"]["best_tilt"], dtype=float), where="mid", color=SERIES[0],
              linewidth=1.2, label="best tilt (free-standing)")
    ax3b.set_ylim(0, 60)
    ax3b.set_ylabel("Best tilt (°)")
    ax3b.grid(False)
    ax3b.spines["right"].set_visible(True)
    h1, l1 = ax3.get_legend_handles_labels()
    h2, l2 = ax3b.get_legend_handles_labels()
    ax3.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.2)
    ax3.set_title("Each direction at its own best tilt")
    fig.tight_layout()
    return fig


def payback(summary: dict) -> Figure:
    """Figure 21: cumulative discounted cash flow, payback over price × cost, payback by roof direction.

    ``summary`` is ``payback.build_summary()`` (or the loaded ``payback_summary.json``).
    """
    apply_style()
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.5, 4.6), gridspec_kw={"width_ratios": [1.1, 1.1, 1]})
    b = summary["base"]
    sc = summary["scenarios"]

    # (a) cumulative discounted cash flow
    cf = summary["cash_flows"]
    labels = {"base": ("base: 9.66 c/kWh, €860/kWp", SERIES[0], "-"),
              "cost_600_per_kwp": ("€600/kWp", SERIES[2], "-"),
              "block_above_800": ("> 800 kWh/month block", SERIES[3], "-"),
              "surplus_at_night_price": ("surplus credited at night price", SERIES[1], "-"),
              "inverter_year12": ("inverter replaced in year 12 (assumed)", TEXT_2, "--")}
    for k, (lab, col, ls) in labels.items():
        y = np.asarray(list(cf[k].values()), dtype=float)
        ax1.plot(np.arange(y.size), y / 1000, color=col, linestyle=ls, linewidth=1.8 if k == "base" else 1.3, label=lab)
        n = sc[k]["discounted_years"]
        if n is not None and np.isfinite(n):
            ax1.plot([n], [0], "o", color=col, markersize=5, markeredgecolor=SURFACE, zorder=5)
    ax1.axhline(0, color=TEXT, linewidth=0.8)
    ax1.set_xlim(0, 25)
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Cumulative discounted cash flow (k€)")
    ax1.set_title(f"Base pays back in {b['discounted_years']:.1f} yr (5 % discount)")
    ax1.legend(loc="upper left", fontsize=7.2)

    # (b) payback over value × cost
    s = summary["sensitivity"]
    pr = 100 * np.asarray(s["prices"], dtype=float)
    co = np.asarray(s["costs"], dtype=float)
    disc = np.array([[np.nan if v is None else v for v in row] for row in s["discounted"]], dtype=float)
    vv, cc = np.meshgrid(pr, co, indexing="ij")
    levels = [2, 4, 6, 8, 10, 12, 15, 20, 25]
    cs = ax2.contourf(vv, cc, np.nan_to_num(disc, nan=30.0), levels=[0] + levels + [30], cmap=SEQ_CMAP.reversed())
    ax2.contour(vv, cc, np.nan_to_num(disc, nan=30.0), levels=levels, colors=[SURFACE], linewidths=0.6)
    cb = fig.colorbar(cs, ax=ax2, shrink=0.85)
    cb.set_label("Discounted payback (years; > 25 = never)", color=TEXT_2)
    kwh = b["kwh"]
    kwp = summary["inputs"]["kwp"]
    for t in (5, 10):  # simple payback rays: C = T·E·v
        ax2.plot(pr, t * kwh * pr / 100 / kwp, color=TEXT, linestyle="--", linewidth=0.9)
        y_lab = 1150.0 if t == 10 else 1000.0
        x_lab = y_lab * kwp * 100 / (t * kwh)
        ax2.text(x_lab + 0.15, y_lab, f"simple {t} yr", fontsize=7.2, color=TEXT, ha="left", va="center",
                 bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.0, "alpha": 0.85})
    pts = {"base": ("base", (6, -12)), "ero_average_8.82c": ("ERO avg", (-6, 6)),
           "price_2023_6c": ("2023 price", (-8, 6)), "surplus_at_night_price": ("night credit", (4, -12)),
           "block_above_800": ("> 800 block", (-20, 7)), "cost_600_per_kwp": ("€600/kWp", (5, 4))}
    for k, (lab, off) in pts.items():
        x, y = 100 * sc[k]["value_eur_per_kwh"], sc[k]["cost_eur"] / kwp
        ax2.plot([x], [y], "o", color=SERIES[1] if k == "base" else SURFACE, markersize=6 if k == "base" else 4.5,
                 markeredgecolor=TEXT, zorder=5)
        ax2.annotate(lab, (x, y), xytext=off, textcoords="offset points", fontsize=7.2, color=TEXT,
                     ha="right" if off[0] < 0 else "left",
                     bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 0.8, "alpha": 0.85})
    ax2.set_xlim(pr.min(), pr.max())
    ax2.set_ylim(co.min(), co.max())
    ax2.set_xlabel("Value per kWh incl. VAT (c)")
    ax2.set_ylabel("System cost (€/kWp)")
    ax2.set_title("Payback over price × cost")
    ax2.grid(False)

    # (c) payback by roof direction, 30°
    roofs = summary["roofs"]
    names = list(roofs["simple_years"]["30"].keys())
    simple = np.array([roofs["simple_years"]["30"][n] for n in names], dtype=float)
    disc_r = np.array([np.nan if roofs["discounted_years"]["30"][n] is None else roofs["discounted_years"]["30"][n]
                       for n in names], dtype=float)
    cents = [roofs["cent_per_kwh"]["30"][n] for n in names]
    x = np.arange(len(names))
    ax3.bar(x - 0.18, simple, width=0.36, color=SERIES[0], label="simple")
    ax3.bar(x + 0.18, disc_r, width=0.36, color=BLUE_RAMP[2], label="discounted (5 %)")
    for xi, v, c in zip(x, disc_r, cents):
        ax3.text(xi, v + 0.4, f"{c:.2f}", ha="center", fontsize=7, color=TEXT_2)
    ax3.axhline(b["simple_years"], color=SERIES[1], linewidth=0.9, linestyle=":")
    ax3.set_xticks(x, names)
    ax3.grid(axis="x", visible=False)
    ax3.set_ylim(0, max(np.nanmax(disc_r) * 1.18, 10))
    ax3.set_ylabel("Payback (years)")
    ax3.set_xlabel("Roof facing (30° pitch); labels: c/kWh")
    ax3.set_title("Payback by roof direction")
    ax3.legend(loc="upper center", fontsize=7.5)
    fig.tight_layout()
    return fig


# --- app (Streamlit Results page; small figures, one message each) --------------------------------------
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def app_orientation_map(grid: np.ndarray, tilts: np.ndarray, azimuths: np.ndarray,
                        you: tuple[float, float], best: tuple[float, float]) -> Figure:
    """Yearly kWh over tilt × azimuth (polar, N up, clockwise) with the chosen and the best orientation.

    ``grid`` is ``orientation_summary.json`` ``grid_kwh`` (tilts × azimuths); points are (tilt, azimuth).
    """
    apply_style()
    pct = 100 * (grid / np.nanmax(grid) - 1)
    az_c = np.append(azimuths, 360.0)
    pct_c = np.concatenate([pct, pct[:, :1]], axis=1)
    th, rr = np.meshgrid(np.deg2rad(az_c), tilts)
    fig = plt.figure(figsize=(4.6, 4.4))
    ax = cast(PolarAxes, fig.add_subplot(projection="polar"))
    cf = ax.contourf(th, rr, np.clip(pct_c, -60, 0), levels=np.arange(-60, 0.1, 5), cmap=SEQ_CMAP)
    ax.contour(th, rr, pct_c, levels=[-10, -5, -1], colors=[SURFACE], linewidths=0.8)
    ax.plot([np.deg2rad(best[1])], [best[0]], "o", color=SURFACE, markersize=8, markeredgecolor=TEXT, label="best")
    ax.plot([np.deg2rad(you[1])], [you[0]], "o", color=SERIES[1], markersize=9, markeredgecolor=SURFACE,
            markeredgewidth=2, label="your panels")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_thetagrids([0, 45, 90, 135, 180, 225, 270, 315], ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax.set_rlim(0, 90)
    ax.set_rticks([30, 60, 90])
    ax.set_yticklabels([])
    cb = fig.colorbar(cf, ax=ax, shrink=0.7, pad=0.1)
    cb.set_label("% vs best · center flat, edge vertical", color=TEXT_2)
    ax.set_title("Yearly energy by direction and tilt", pad=14)
    fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncol=2)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    return fig


def app_monthly(kwh: np.ndarray, flat: np.ndarray, month: int | None = None) -> Figure:
    """Mean kWh per month for the chosen panels (bars) and for flat panels (line); ``month`` (1–12) is outlined."""
    apply_style()
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    x = np.arange(1, 13)
    colors = [SERIES[0] if month in (None, m) else BLUE_RAMP[1] for m in x]
    ax.bar(x, kwh, width=0.72, color=colors, edgecolor=SURFACE, linewidth=2, label="your panels")
    ax.plot(x, flat, color=TEXT_2, linestyle="--", marker="o", markersize=4, markeredgecolor=SURFACE,
            linewidth=1.2, label="flat panels")
    if month is not None:
        ax.text(month, kwh[month - 1], f"{kwh[month - 1]:.0f}", ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(x, MONTHS)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("kWh per month (5 kWp)")
    ax.set_title("Energy per month")
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


def app_cash_flow(cumulative: np.ndarray, payback_year: float | None) -> Figure:
    """Cumulative discounted cash flow per year (year 0 = −cost) with the payback year marked."""
    apply_style()
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    years = np.arange(cumulative.size)
    ax.axhline(0, color=TEXT, linewidth=0.8)
    ax.fill_between(years, cumulative, 0, where=cumulative < 0, color=SERIES[1], alpha=0.12, interpolate=True, linewidth=0)
    ax.fill_between(years, cumulative, 0, where=cumulative >= 0, color=SERIES[0], alpha=0.12, interpolate=True, linewidth=0)
    ax.plot(years, cumulative, color=SERIES[0])
    if payback_year is not None and np.isfinite(payback_year):
        ax.plot([payback_year], [0], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=5)
        ax.annotate(f"paid back after {payback_year:.1f} yr", (payback_year, 0), xytext=(8, -16),
                    textcoords="offset points", fontsize=8, color=TEXT)
    ax.set_xlim(0, years[-1])
    ax.set_xlabel("Year")
    ax.set_ylabel("Cumulative discounted cash flow (€)")
    ax.set_title("Money over the lifetime")
    fig.tight_layout()
    return fig


def app_bad_days(p_bad: np.ndarray, month: int) -> Figure:
    """Chance of a bad day for each month (12 values, 0–1), chosen ``month`` (1–12) highlighted and labelled."""
    apply_style()
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    x = np.arange(1, 13)
    ax.bar(x, 100 * p_bad, width=0.72, color=[SERIES[0] if m == month else BLUE_RAMP[1] for m in x],
           edgecolor=SURFACE, linewidth=2)
    ax.text(month, 100 * p_bad[month - 1], f"{100 * p_bad[month - 1]:.0f} %", ha="center", va="bottom",
            fontsize=8, color=TEXT)
    ax.set_xticks(x, MONTHS)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Chance of a bad day (%)")
    ax.set_title("Bad days by month")
    fig.tight_layout()
    return fig


# --- app Math page (one figure per course topic; inputs come from the sliders) -------------------------


def _day_label(n: int) -> str:
    return (pd.Timestamp("2023-01-01") + pd.Timedelta(days=n - 1)).strftime("%-d %b")


def math_elevation(n: int, t: float) -> Figure:
    """Sun elevation α(t) over one day (course formula) with the tangent line at solar time ``t``."""
    apply_style()
    tt = np.linspace(0, 24, 481)
    alpha = sun.elevation_formula(n, tt)
    a_t, slope = float(sun.elevation_formula(n, t)), float(sun.elevation_rate(n, t))
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.axhline(0, color=TEXT_2, linewidth=0.8)
    ax.plot(tt, alpha, color=SERIES[0], label="α(t)")
    w = np.linspace(t - 2.5, t + 2.5, 2)
    ax.plot(w, a_t + slope * (w - t), color=SERIES[1], linewidth=1.6, label=f"tangent, slope {slope:+.1f} °/h")
    ax.plot([t], [a_t], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=5)
    ax.set_xlim(0, 24)
    ax.set_ylim(min(-30.0, float(alpha.min()) - 5), 90)
    ax.set_xticks(range(0, 25, 3))
    ax.set_xlabel("Solar time t (h)")
    ax.set_ylabel("Sun elevation α (°)")
    ax.set_title(f"{_day_label(n)}: elevation and its rate of change")
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


def math_differences(n: int, t: float, dt_min: float) -> Figure:
    """(a) forward and central secants vs the tangent at ``t``; (b) max error vs Δt on log-log axes."""
    from solar_gjilan import derivatives

    apply_style()
    dt = dt_min / 60

    def f(x: np.ndarray) -> np.ndarray:
        return np.asarray(sun.elevation_formula(n, x), dtype=float)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.7))
    half = max(2.2 * dt, 0.4)
    tt = np.linspace(t - half, t + half, 200)
    ft = float(f(np.array(t)))
    exact = float(sun.elevation_rate(n, t))
    ax1.plot(tt, f(tt), color=TEXT_2, linewidth=1.2, label="α(t)")
    ax1.plot(tt, ft + exact * (tt - t), color=TEXT, linestyle=":", linewidth=1.3, label="tangent (exact)")
    fwd_pts = np.array([t, t + dt])
    cen_pts = np.array([t - dt, t + dt])
    s_f = float((f(fwd_pts)[1] - f(fwd_pts)[0]) / dt)
    s_c = float((f(cen_pts)[1] - f(cen_pts)[0]) / (2 * dt))
    ax1.plot(tt, ft + s_f * (tt - t), color=SERIES[1], linewidth=1.4, label="forward secant")
    ax1.plot(tt, float(f(cen_pts)[0]) + s_c * (tt - (t - dt)), color=SERIES[0], linewidth=1.4, label="central secant")
    ax1.plot(fwd_pts, f(fwd_pts), "o", color=SERIES[1], markersize=6, markeredgecolor=SURFACE, zorder=5)
    ax1.plot(cen_pts, f(cen_pts), "s", color=SERIES[0], markersize=6, markeredgecolor=SURFACE, zorder=5)
    ax1.set_xlabel("Solar time t (h)")
    ax1.set_ylabel("Sun elevation α (°)")
    ax1.set_title(f"Secants with Δt = {dt_min:g} min")
    ax1.legend(loc="best", fontsize=7.5)

    steps = sorted({60.0, 30.0, 15.0, 5.0, 1.0, float(dt_min)}, reverse=True)
    err = derivatives.step_error_study(n, steps)
    order = derivatives.convergence_order(err)
    ax2.loglog(err.index, err["forward"], "o-", color=SERIES[1], label=f"forward, slope {order['forward']:.2f}")
    ax2.loglog(err.index, err["central"], "s-", color=SERIES[0], label=f"central, slope {order['central']:.2f}")
    for col, mk in (("forward", "o"), ("central", "s")):
        ax2.plot([dt_min], [float(err[col].iloc[steps.index(float(dt_min))])], mk, color=TEXT, markersize=9, markerfacecolor="none", zorder=5)
    ax2.set_xlabel("Step Δt (min)")
    ax2.set_ylabel("Max error of dα/dt (°/h)")
    ax2.set_title("Error shrinks like Δt vs Δt²")
    ax2.legend(loc="lower right")
    fig.tight_layout()
    return fig


def math_newton(n: int, table: pd.DataFrame, alpha0: float = 0.0) -> Figure:
    """f(t) = sin α(t) − sin α₀ with Newton's tangent steps from ``sun.newton_table`` (columns k, t_k)."""
    from pvlib import solarposition

    apply_style()
    delta = float(np.asarray(solarposition.declination_spencer71(n)))
    path = table["t_k"].to_numpy(dtype=float)
    lo = max(min(0.0, float(path.min()) - 1), -36.0)
    hi = min(max(12.0, float(path.max()) + 1), 36.0)
    tt = np.linspace(lo, hi, 800)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.axhline(0, color=TEXT_2, linewidth=0.8)
    ax.plot(tt, sun.horizon_f(tt, delta, alpha0), color=SERIES[0], label="f(t) = sin α − sin α₀")
    last_label = np.inf
    for k in range(len(path) - 1):
        t0, t1 = path[k], path[k + 1]
        if not (lo <= t0 <= hi and lo <= t1 <= hi):
            continue
        f0 = float(sun.horizon_f(t0, delta, alpha0))
        ax.plot([t0, t1], [f0, 0.0], color=SERIES[1], linewidth=1.2, label="tangent steps" if k == 0 else None)
        ax.plot([t1, t1], [0.0, float(sun.horizon_f(t1, delta, alpha0))], color=TEXT_2, linestyle=":", linewidth=1)
        ax.plot([t0], [f0], "o", color=SERIES[1], markersize=6, markeredgecolor=SURFACE, zorder=5)
        if abs(t0 - last_label) > 0.04 * (hi - lo):  # skip labels that would pile up near the root
            ax.annotate(f"t{k}", (t0, f0), xytext=(4, 5), textcoords="offset points", fontsize=7.5, color=TEXT)
            last_label = t0
    ax.plot([path[-1]], [0], "o", color=TEXT, markersize=7, markeredgecolor=SURFACE, zorder=6, label="root")
    ax.set_xlim(lo, hi)
    ax.set_xlabel("Solar time t (h)")
    ax.set_ylabel("f(t)")
    ax.set_title(f"{_day_label(n)}: Newton's method for sunrise")
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


def math_ftc(n: int) -> Figure:
    """Extraterrestrial irradiance g0(t) = I0 sin α(t) with the area between sunrise and sunset shaded."""
    from solar_gjilan import energy

    apply_style()
    sr = float(sun.sunrise_exact(n))
    tt = np.linspace(0, 24, 481)
    g = energy.g0_curve(n, tt)
    day = (tt >= sr) & (tt <= 24 - sr)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.axhline(0, color=TEXT_2, linewidth=0.8)
    ax.fill_between(tt, g, 0, where=day, color=SERIES[0], alpha=0.18, linewidth=0, label="area = H0")
    ax.plot(tt, g, color=SERIES[0], label="g0(t) = I0 sin α(t)")
    for x in (sr, 24 - sr):
        ax.axvline(x, color=TEXT_2, linestyle=":", linewidth=1)
    ax.set_xlim(0, 24)
    ax.set_ylim(-600, 1450)
    ax.set_xticks(range(0, 25, 3))
    ax.set_xlabel("Solar time t (h)")
    ax.set_ylabel("Irradiance above the atmosphere (W/m²)")
    ax.set_title(f"{_day_label(n)}: H0 = {energy.h0_exact(n) / 1000:.2f} kWh/m² (area from sunrise to sunset)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


def math_rules(n: int, intervals: int, half_day: bool = False) -> Figure:
    """(a) trapezoids and Simpson parabolas for ``intervals`` steps; (b) errors of the three rules vs step."""
    from solar_gjilan import energy

    apply_style()
    sr = float(sun.sunrise_exact(n))
    a, b = sr, (12.0 if half_day else 24.0 - sr)
    exact = energy.h0_exact(n) / (2 if half_day else 1)

    def f(t: np.ndarray) -> np.ndarray:
        return np.asarray(energy.g0_curve(n, t), dtype=float)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.7))
    tt = np.linspace(a, b, 400)
    x = np.linspace(a, b, intervals + 1)
    y = f(x)
    ax1.fill_between(x, y, 0, color=SERIES[0], alpha=0.15, linewidth=0, label="trapezoids")
    ax1.plot(x, y, color=SERIES[0], linewidth=1.0)
    ax1.vlines(x, 0, y, color=SERIES[0], linewidth=0.6)
    for i in range(0, intervals, 2):  # one parabola through each pair of intervals
        xs, ys = x[i:i + 3], y[i:i + 3]
        xx = np.linspace(xs[0], xs[-1], 40)
        ax1.plot(xx, np.polyval(np.polyfit(xs, ys, 2), xx), color=SERIES[1], linewidth=1.4,
                 label="Simpson parabolas" if i == 0 else None)
    ax1.plot(tt, f(tt), color=TEXT, linestyle=":", linewidth=1.1, label="g0(t)")
    ax1.plot(x, y, "o", color=SERIES[0], markersize=4, markeredgecolor=SURFACE, zorder=5)
    ax1.set_ylim(0, 1.45 * float(np.max(y)) if np.max(y) > 0 else 1)
    ax1.set_xlabel("Solar time t (h)")
    ax1.set_ylabel("g0 (W/m²)")
    ax1.set_title(f"n = {intervals} intervals, step {60 * (b - a) / intervals:.0f} min")
    ax1.legend(loc="upper left", fontsize=7.5)

    n_list = sorted({4, 8, 16, 32, 64, 128, 256, intervals})
    err = energy.rule_errors(f, a, b, exact, n_list)
    floor = 1e-10 * exact
    order = energy.orders(err, floor=floor)
    styles = {"riemann": (TEXT_2, "^", "Riemann (left)"), "trapezoid": (SERIES[0], "o", "trapezoid"),
              "simpson": (SERIES[1], "s", "Simpson")}
    step = 60 * (b - a) / intervals
    for col, (c, mk, lab) in styles.items():
        e = err[col].clip(lower=floor)
        ax2.loglog(err.index, e, marker=mk, color=c, markersize=5, label=f"{lab}, slope {order[col]:.1f}")
        ax2.plot([step], [max(float(err[col].iloc[n_list.index(intervals)]), floor)], mk, color=TEXT, markersize=9,
                 markerfacecolor="none", zorder=5)
    ax2.set_xlabel("Step h (min)")
    ax2.set_ylabel("|error| (Wh/m²)")
    ax2.set_title("Sunrise → noon" if half_day else "Sunrise → sunset (ends are 0)")
    ax2.legend(loc="lower right", fontsize=7.5)
    fig.tight_layout()
    return fig


def math_tilt(tilts: np.ndarray, kwh: np.ndarray, abc: dict[str, float], beta: float) -> Figure:
    """(a) E(β) with the closed form and the tangent at ``beta``; (b) E′(β) crossing zero at the optimum."""
    from solar_gjilan import optimize

    apply_style()
    d1 = optimize.derivatives(kwh, tilts)["d1"]
    e_b, s_b = float(np.interp(beta, tilts, kwh)), float(np.interp(beta, tilts, d1))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.7))
    ax1.plot(tilts, kwh, color=SERIES[0], label="E(β), hourly data")
    ax1.plot(tilts, optimize.closed_form_curve(abc, tilts), color=TEXT_2, linestyle="--", linewidth=1.2,
             label="A cos β + B sin β + C")
    w = np.array([beta - 15, beta + 15])
    ax1.plot(w, e_b + s_b * (w - beta), color=SERIES[1], linewidth=1.6, label=f"tangent, slope {s_b:+.1f} kWh/°")
    ax1.plot([beta], [e_b], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=5)
    ax1.set_xlim(0, 90)
    ax1.set_xlabel("Tilt β (°)")
    ax1.set_ylabel("Yearly energy (kWh)")
    ax1.set_title("E(β): 5 kWp facing south, 25 °C (M3)")
    ax1.legend(loc="lower left", fontsize=7.5)
    ax2.axhline(0, color=TEXT_2, linewidth=0.8)
    ax2.plot(tilts, d1, color=SERIES[0], label="E′(β)")
    ax2.plot([beta], [s_b], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=5)
    ax2.set_xlim(0, 90)
    ax2.set_xlabel("Tilt β (°)")
    ax2.set_ylabel("E′(β) (kWh per °)")
    ax2.set_title("Derivative: zero at the maximum, decreasing (E″ < 0)")
    fig.tight_layout()
    return fig


def math_gradient(grid: np.ndarray, tilts: np.ndarray, azimuths: np.ndarray, point: tuple[float, float],
                  best: tuple[float, float]) -> Figure:
    """E(β, γ) contours with gradient directions (unit arrows) and the gradient at ``point`` = (tilt, azimuth)."""
    from solar_gjilan import orientation

    apply_style()
    part = orientation.grid_partials(grid, tilts, azimuths)
    db, dg = part["dE_dbeta"], part["dE_dgamma"]
    pct = 100 * (grid / np.nanmax(grid) - 1)
    keep_t, keep_a = tilts <= 80, (azimuths >= 60) & (azimuths <= 300)
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    gg, tt = np.meshgrid(azimuths[keep_a], tilts[keep_t])
    sub = np.ix_(keep_t, keep_a)
    cf = ax.contourf(gg, tt, np.clip(pct[sub], -40, 0), levels=np.arange(-40, 0.1, 4), cmap=SEQ_CMAP)
    ax.contour(gg, tt, pct[sub], levels=[-10, -5, -1], colors=[SURFACE], linewidths=0.8)
    cb = fig.colorbar(cf, ax=ax)
    cb.set_label("% vs best", color=TEXT_2)
    si, sj = slice(None, None, 4), slice(None, None, 3)  # arrows every 8° tilt, 15° azimuth
    u, v = dg[sub][si, sj], db[sub][si, sj]
    norm = np.hypot(u, v)
    norm[norm == 0] = 1
    ax.quiver(gg[si, sj], tt[si, sj], u / norm, v / norm, color=SURFACE, alpha=0.8, angles="xy", width=0.003)
    i = int(np.argmin(np.abs(tilts - point[0])))
    j = int(np.argmin(np.abs(azimuths - point[1])))
    gu, gv = float(dg[i, j]), float(db[i, j])
    gn = float(np.hypot(gu, gv)) or 1.0
    ax.quiver([point[1]], [point[0]], [gu / gn], [gv / gn], color=SERIES[1], angles="xy", scale=12, width=0.008,
              zorder=6)
    ax.plot([point[1]], [point[0]], "o", color=SERIES[1], markersize=8, markeredgecolor=SURFACE, zorder=7,
            label="your point, ∇E direction")
    ax.plot([best[1]], [best[0]], "o", color=SURFACE, markersize=8, markeredgecolor=TEXT, zorder=7, label="maximum")
    ax.set_xticks([90, 135, 180, 225, 270], ["E 90", "SE 135", "S 180", "SW 225", "W 270"])
    ax.set_xlabel("Azimuth γ (°)")
    ax.set_ylabel("Tilt β (°)")
    ax.set_title("E(β, γ) and its gradient (arrows: direction of steepest increase)")
    ax.grid(False)
    ax.legend(loc="upper right", fontsize=7.5)
    fig.tight_layout()
    return fig


def math_regression(x: np.ndarray, y: np.ndarray, slope: float) -> Figure:
    """(a) daily kWh vs cloud cover with the line for ``slope`` and the least-squares line; (b) MSE(b) parabola."""
    from solar_gjilan import model

    apply_style()
    ls = model.simple_regression(x, y)
    a = float(y.mean() - slope * x.mean())
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.7))
    ax1.scatter(x, y, s=4, color=BLUE_RAMP[2], alpha=0.35, linewidths=0, label="days 2005–2022")
    xx = np.array([0.0, 100.0])
    ax1.plot(xx, ls["intercept"] + ls["slope"] * xx, color=TEXT, linestyle="--", linewidth=1.2,
             label=f"least squares b* = {ls['slope']:.3f}")
    ax1.plot(xx, a + slope * xx, color=SERIES[1], linewidth=1.8, label=f"your line b = {slope:.3f}")
    ax1.set_xlim(0, 100)
    ax1.set_xlabel("Cloud cover, daylight mean (%)")
    ax1.set_ylabel("Daily energy (kWh)")
    ax1.set_title("y = a + b·x with a = ȳ − b·x̄")
    ax1.legend(loc="upper right", fontsize=7.5)
    bb = np.linspace(-0.6, 0.2, 200)
    mse = model.sse_curve(x, y, bb) / x.size
    ax2.plot(bb, mse, color=SERIES[0], label="MSE(b) = SSE(b)/n")
    ax2.plot([ls["slope"]], [float(model.sse_curve(x, y, ls["slope"])) / x.size], "o", color=SURFACE,
             markeredgecolor=TEXT, markersize=8, zorder=5, label="minimum (dSSE/db = 0)")
    ax2.plot([slope], [float(model.sse_curve(x, y, slope)) / x.size], "o", color=SERIES[1], markersize=8,
             markeredgecolor=SURFACE, zorder=6, label="your b")
    ax2.set_xlabel("Slope b (kWh per % cloud)")
    ax2.set_ylabel("Mean squared error (kWh²)")
    ax2.set_title("Least squares = bottom of a parabola")
    ax2.legend(loc="upper center", fontsize=7.5)
    fig.tight_layout()
    return fig


def math_beta(r: np.ndarray, fit: dict[str, float], threshold: float) -> Figure:
    """Histogram of the clearness ratio r with the fitted beta density; days below ``threshold`` shaded."""
    from scipy import stats

    apply_style()
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    bins = np.linspace(0, 1.2, 49).tolist()
    ax.hist(np.clip(r, 0, 1.2), bins=bins, density=True, color=BLUE_RAMP[1], edgecolor=SURFACE, linewidth=1,
            label="days (histogram)")
    xx = np.linspace(0.001, 0.999, 300)
    pdf = stats.beta.pdf(xx, fit["a"], fit["b"])
    ax.plot(xx, pdf, color=SERIES[0], label=f"beta fit a = {fit['a']:.2f}, b = {fit['b']:.2f}")
    left = xx <= threshold
    ax.fill_between(xx[left], pdf[left], 0, color=SERIES[1], alpha=0.3, linewidth=0, label="bad days (area = P)")
    ax.axvline(threshold, color=SERIES[1], linewidth=1.4)
    ax.set_xlim(0, 1.2)
    ax.set_ylim(0, max(4.0, float(np.nanmax(pdf[10:-10])) * 1.15))
    ax.set_xlabel("Clearness ratio r = daily kWh / clear-sky kWh")
    ax.set_ylabel("Density")
    ax.set_title("How cloudy are the days?")
    ax.legend(loc="upper left", fontsize=7.5)
    fig.tight_layout()
    return fig


# --- M4 step 5: Taylor approximation near noon -----------------------------------------------------


def taylor_noon(summary: dict) -> Figure:
    """Figure 22: clear-sky power vs its Taylor parabola at noon, error vs distance from noon, and the
    parabola's energy as a share of the day's energy over the year.

    ``summary`` is ``taylor.build_summary()`` (or the loaded ``taylor_summary.json``).
    """
    from solar_gjilan import taylor as ty

    apply_style()
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.5, 4.4))
    days = summary["days"]
    colors = dict(zip(days, [SERIES[2], SERIES[0], SERIES[1]]))  # March, June, December

    # (a) 21 June: power and its order-2 Taylor polynomial, validity windows shaded
    june = days["21 June"]
    s, p = ty.clear_day(june["date"])
    d = {k: june[k] for k in ("p0", "p1", "p2", "p3", "p4")}
    for tol, alpha in (("5pct", 0.08), ("1pct", 0.16)):
        w = june["window_h"][f"order2_{tol}"]
        ax1.axvspan(-w, w, color=SERIES[0], alpha=alpha, linewidth=0)
        ax1.text(w - 0.1, 4.6 if tol == "1pct" else 4.85, f"±{w:.1f} h: error < {tol[0]} %", fontsize=7.5,
                 color=TEXT_2, ha="right")
    ax1.plot(s, p / 1000, color=SERIES[0], label="clear-sky power")
    q = ty.taylor_poly(s, d, 2)
    ok = q > -500
    ax1.plot(s[ok], q[ok] / 1000, color=SERIES[1], linestyle="--", linewidth=1.6,
             label=f"P₀ + ½P″s², P″ = {june['p2']:.0f} W/h²")
    ax1.set_xlim(-8.5, 8.5)
    ax1.set_ylim(0, 5.1)
    ax1.set_xlabel("Hours from solar noon s")
    ax1.set_ylabel("Power, 5 kWp at 35° (kW)")
    ax1.set_title("21 June: a parabola near noon")
    ax1.legend(loc="lower center", fontsize=7.5)

    # (b) relative error |Taylor − P| / P₀ vs hours from noon
    for name, day in days.items():
        s, p = ty.clear_day(day["date"])
        dd = {k: day[k] for k in ("p0", "p1", "p2", "p3", "p4")}
        right = (s >= 0) & (p > 0)
        for order, ls in ((2, "-"), (4, ":")):
            err = np.abs(ty.taylor_poly(s, dd, order) - p)[right] / day["p0"]
            ax2.semilogy(s[right], np.clip(err, 1e-6, None), color=colors[name], linestyle=ls, linewidth=1.4,
                         label=f"{name}, order {order}")
    ax2.axhline(0.01, color=TEXT_2, linewidth=0.8)
    ax2.text(0.1, 0.0115, "1 %", fontsize=7.5, color=TEXT_2)
    ax2.set_xlim(0, 7.5)
    ax2.set_ylim(1e-5, 1)
    ax2.set_xlabel("Hours from solar noon s")
    ax2.set_ylabel("|Taylor − P| / P₀")
    ax2.set_title("Error vs distance from noon")
    ax2.legend(loc="lower right", fontsize=6.8, ncol=2)

    # (c) parabola area / true area over the year
    yr = summary["year"]
    ratio = np.asarray(list(yr["ratio"].values()), dtype=float)
    doy = np.asarray([int(k) for k in yr["ratio"]], dtype=int)
    ax3.plot(doy, 100 * ratio, color=SERIES[0])
    for name, day in days.items():
        n = int(pd.Timestamp(day["date"]).day_of_year)
        ax3.plot([n], [100 * day["parabola_ratio"]], "o", color=colors[name], markersize=7, markeredgecolor=SURFACE,
                 zorder=5, label=f"{name}: {100 * day['parabola_ratio']:.1f} %")
    ax3.set_xlim(1, 365)
    ax3.set_ylim(85, 101)
    ax3.set_xlabel("Day of year 2023")
    ax3.set_ylabel("Parabola kWh / true kWh (%)")
    ax3.set_title("Parabola area (4/3)·P₀·s₀ vs day")
    ax3.legend(loc="lower left", fontsize=7.5)
    fig.tight_layout()
    return fig


def math_taylor(date: str, order: int, half_width: float) -> Figure:
    """Clear-sky power of ``date`` with its Taylor polynomial at solar noon; ±``half_width`` h shaded."""
    from solar_gjilan import taylor as ty

    apply_style()
    s, p = ty.clear_day(date)
    d = ty.noon_derivatives(s, p)
    q = ty.taylor_poly(s, d, order)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.axvspan(-half_width, half_width, color=SERIES[0], alpha=0.1, linewidth=0)
    ax.plot(s, p / 1000, color=SERIES[0], label="clear-sky power")
    ok = q > -500
    ax.plot(s[ok], q[ok] / 1000, color=SERIES[1], linestyle="--", linewidth=1.6, label=f"Taylor, order {order}")
    ax.set_xlim(-9, 9)
    ax.set_ylim(0, 5.2)
    ax.set_xlabel("Hours from solar noon s")
    ax.set_ylabel("Power, 5 kWp at 35° (kW)")
    ax.set_title("Power near noon and its Taylor polynomial")
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig
