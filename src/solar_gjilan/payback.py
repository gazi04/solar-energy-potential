"""Economic payback of a household PV system (milestone M4, step 3).

Course math: rational, exponential and log functions (wk 1), limits (wk 2–3),
derivatives (wk 4–5), L'Hôpital and Newton's method (wk 6), sums and the
geometric series (wk 8–9), differentials (learning outcome).

1. **Value of a kWh.** Kosovo households pay a time-of-use tariff: high tariff
   07–22 h (Oct–Mar) and 08–23 h (Apr–Sep), low tariff otherwise (KESCO). Under net
   metering every kWh the panels produce replaces a bought kWh at the price of
   *its* hour (decision J2), so the yearly saving is the M3 weighted sum with
   tariff-weighted weights: S = Σ w·price(t)·P(t) / 1000. Prices × (1 + VAT).
2. **Simple payback** T = C / S (C = cost per kWp × kWp). For fixed E it is a
   rational function of the value v = S/E: T = C/(E v); lines of equal T in the
   (v, C) plane are rays C = T·E·v. ∂T/∂v = −C/(E v²), ∂T/∂C = 1/(E v).
3. **Degradation, price change, discounting.** Savings in year t are
   S·g^(t−1) with g = (1 + e)(1 − d), worth S·g^(t−1)/(1 + r)^t today. The sum is a
   geometric series with ratio q = g/(1 + r)::

       F(n) = Σ_{t=1}^{n} S g^(t−1)/(1+r)^t = S/(1+r) · (1 − qⁿ)/(1 − q)

   * n → ∞ (q < 1): F → S/(1 + r − g). Payback exists only if C is below this limit.
   * q → 1: (1 − qⁿ)/(1 − q) → n (L'Hôpital), so F = n·S/(1+r) and, with r = 0, T = C/S.
   * Payback (n continuous): F(n*) = C ⇒ n* = ln(1 − C(1 − q)(1 + r)/S) / ln q.
     Cross-check: Newton's method on F(n) − C with F′(n) = −S/(1+r)·qⁿ ln q/(1 − q).
4. **NPV, IRR, LCOE.** NPV(r) = F(N) − C over the lifetime N; IRR is the r with
   NPV = 0 (``scipy.optimize.brentq``). LCOE = C / Σ E(1−d)^(t−1)/(1+r)^t.

Run ``uv run python -m solar_gjilan.payback`` to print the summary and write
``data/processed/payback_summary.json``.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import pandas as pd
from scipy import optimize as sopt

from solar_gjilan import clean, data, energy, optimize, power
from solar_gjilan import config as cfg

SUMMARY_PATH = cfg.PROCESSED_DIR / "payback_summary.json"
MOUNTING = "roof_mounted"  # household default (M4 decision G3)
BASE_TILT, BASE_AZIMUTH = 30.0, 180.0  # M4 step 2 optimum
COMPASS = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0, "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}
ROOF_TILTS = (0.0, 15.0, 30.0, 45.0, 60.0)
SELF_CONSUMPTION = 0.4  # net-billing scenarios (assumption, no load data)
NET_BILLING_FACTOR = 0.85  # surplus x retail (ERO concept document 2025: 0.80-0.90)
INVERTER_YEAR, INVERTER_SHARE = 12, 0.15  # assumption (J9)
PRICES = np.arange(0.04, 0.1801, 0.0025)  # value per kWh incl. VAT for the contour
COSTS = np.arange(400.0, 1201.0, 20.0)  # EUR/kWp


# --- 1. Value of a kWh ------------------------------------------------------------------------------


def high_tariff(index: pd.DatetimeIndex) -> np.ndarray:
    """True where the hour (local clock time of the hourly key) is in the high-tariff window."""
    local = index.tz_convert(cfg.TZ)
    hour, month = local.hour.to_numpy(), local.month.to_numpy()
    summer = (month >= 4) & (month <= 9)
    (ws, we), (ss, se) = cfg.HIGH_TARIFF_WINTER, cfg.HIGH_TARIFF_SUMMER
    return np.where(summer, (hour >= ss) & (hour < se), (hour >= ws) & (hour < we))


def tariff_prices(index: pd.DatetimeIndex, day: float = cfg.TARIFF_DAY, night: float = cfg.TARIFF_NIGHT,
                  vat: float = cfg.VAT) -> np.ndarray:
    """Price [EUR/kWh incl. VAT] of each hourly row."""
    return np.where(high_tariff(index), day, night) * (1 + vat)


def value_inputs(hourly: pd.DataFrame, daily: pd.DataFrame, day: float = cfg.TARIFF_DAY,
                 night: float = cfg.TARIFF_NIGHT) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Sweep inputs for energy (weights w) and for money (weights w·price), active rows only.

    ``optimize.monthly_kwh`` on the second gives EUR per year instead of kWh per year.
    """
    inp = optimize.prepare(hourly, daily, power.sun_angles(data.time_index(hourly)))
    inp["price"] = tariff_prices(data.time_index(hourly), day, night)
    inp = optimize.active_rows(inp)
    money = dict(inp)
    money["w"] = inp["w"] * inp["price"]
    return inp, money


def yearly(inp: dict[str, np.ndarray], tilts: Any, azimuths: Any, mounting: str | None = MOUNTING) -> np.ndarray:
    """Yearly total (kWh, or EUR with the money weights) for each orientation."""
    return optimize.monthly_kwh(inp, np.atleast_1d(np.asarray(tilts, dtype=float)),
                                np.atleast_1d(np.asarray(azimuths, dtype=float)), mounting=mounting).sum(axis=0)


# --- 2. Payback formulas ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Economics:
    """One system and its money assumptions. ``savings`` = first-year saving S [EUR], ``kwh`` = first-year energy."""

    kwh: float
    savings: float
    kwp: float = cfg.PEAK_KWP
    cost_per_kwp: float = cfg.COST_PER_KWP
    subsidy_per_kwp: float = 0.0
    degradation: float = cfg.DEGRADATION
    escalation: float = 0.0
    discount: float = cfg.DISCOUNT_RATE
    lifetime: int = cfg.LIFETIME_YEARS
    extra_costs: tuple[tuple[int, float], ...] = ()  # (year, EUR), e.g. inverter replacement

    @property
    def cost(self) -> float:
        return (self.cost_per_kwp - self.subsidy_per_kwp) * self.kwp

    @property
    def value_per_kwh(self) -> float:
        return self.savings / self.kwh


def economics_for(inp: dict[str, np.ndarray], money: dict[str, np.ndarray], tilt: float, azimuth: float,
                  mounting: str | None = MOUNTING, kwp: float = cfg.PEAK_KWP, **econ: Any) -> Economics:
    """``Economics`` for one orientation and system size (used by the app).

    The sweep is computed for ``cfg.PEAK_KWP``. Power is linear in P_peak (``pv_power``, no inverter
    clipping), so kWh, the saving S and the cost C all scale with kWp: E(k) = E₅·k/5, S(k) = S₅·k/5,
    C(k) = c·k. The size cancels in T = C/S, so the simple payback does not depend on the size.
    Extra keyword arguments go to ``Economics`` (cost_per_kwp, discount, escalation, …).
    """
    scale = kwp / cfg.PEAK_KWP
    kwh = float(yearly(inp, tilt, azimuth, mounting)[0]) * scale
    eur = float(yearly(money, tilt, azimuth, mounting)[0]) * scale
    return Economics(kwh=kwh, savings=eur, kwp=kwp, **econ)


def simple_payback(cost: float, savings: float) -> float:
    """T = C / S [years]."""
    return cost / savings


def ratio_q(degradation: float, escalation: float, discount: float) -> float:
    """q = (1 + e)(1 − d)/(1 + r): ratio of the geometric series of discounted savings."""
    return (1 + escalation) * (1 - degradation) / (1 + discount)


def discounted_savings(n: Any, savings: float, degradation: float, escalation: float, discount: float) -> Any:
    """F(n) = S/(1+r) · (1 − qⁿ)/(1 − q), n may be fractional; q = 1 → n·S/(1+r) (L'Hôpital)."""
    q = ratio_q(degradation, escalation, discount)
    n = np.asarray(n, dtype=float)
    if abs(1 - q) < 1e-12:
        return n * savings / (1 + discount)
    return savings / (1 + discount) * (1 - q**n) / (1 - q)


def savings_limit(savings: float, degradation: float, escalation: float, discount: float) -> float:
    """lim_{n→∞} F(n) = S/(1 + r − g) for q < 1; ∞ otherwise."""
    q = ratio_q(degradation, escalation, discount)
    return float(savings / (1 + discount) / (1 - q)) if q < 1 else np.inf


def payback_closed(cost: float, savings: float, degradation: float = 0.0, escalation: float = 0.0,
                   discount: float = 0.0) -> float:
    """n* with F(n*) = C (closed form with logarithms); ∞ if the savings never reach C."""
    q = ratio_q(degradation, escalation, discount)
    if abs(1 - q) < 1e-12:
        return cost * (1 + discount) / savings
    arg = 1 - cost * (1 - q) * (1 + discount) / savings
    return float(np.log(arg) / np.log(q)) if arg > 0 else np.inf


def payback_newton(cost: float, savings: float, degradation: float = 0.0, escalation: float = 0.0,
                   discount: float = 0.0) -> dict[str, Any]:
    """Same n* by Newton's method (``scipy.optimize.newton`` with the analytic F′), start at the simple payback."""
    q = ratio_q(degradation, escalation, discount)
    k = savings / (1 + discount)
    res = sopt.newton(lambda n: discounted_savings(n, savings, degradation, escalation, discount) - cost,
                      cost / savings, fprime=lambda n: -k * q**n * np.log(q) / (1 - q), full_output=True)
    root, info = res[0], res[1]
    return {"n": float(root), "iterations": int(info.iterations), "converged": bool(info.converged)}


def cash_flows(ec: Economics) -> pd.DataFrame:
    """Year-by-year saving, discounted saving and cumulative discounted cash flow (year 0 = −C)."""
    t = np.arange(0, ec.lifetime + 1)
    g = (1 + ec.escalation) * (1 - ec.degradation)
    saving = np.where(t > 0, ec.savings * g ** (t - 1.0), 0.0)
    extra = np.zeros(t.size)
    for year, amount in ec.extra_costs:
        extra[year] += amount
    flow = saving - extra
    flow[0] = -ec.cost
    disc = flow / (1 + ec.discount) ** t
    return pd.DataFrame({"year": t, "saving": saving, "flow": flow, "discounted": disc, "cumulative": np.cumsum(disc)})


def npv(ec: Economics, discount: float | None = None) -> float:
    """Net present value over the lifetime."""
    r = ec.discount if discount is None else discount
    return float(cash_flows(replace(ec, discount=r))["discounted"].sum())


def irr(ec: Economics) -> float | None:
    """Internal rate of return: NPV(r) = 0 (``brentq``); None if NPV has no sign change on (−0.9, 1)."""
    lo, hi = -0.9, 1.0
    if np.sign(npv(ec, lo)) == np.sign(npv(ec, hi)):
        return None
    return float(sopt.brentq(lambda r: npv(ec, r), lo, hi, xtol=1e-10))


def lcoe(ec: Economics) -> float:
    """Levelized cost of electricity [EUR/kWh] = C / Σ E(1−d)^(t−1)/(1+r)^t."""
    t = np.arange(1, ec.lifetime + 1)
    return ec.cost / float(np.sum(ec.kwh * (1 - ec.degradation) ** (t - 1) / (1 + ec.discount) ** t))


def payback_from_flows(ec: Economics) -> float:
    """Fractional year where the cumulative discounted cash flow turns positive (handles extra costs); ∞ if never."""
    c = cash_flows(ec)["cumulative"].to_numpy()
    k = np.nonzero(c >= 0)[0]
    if k.size == 0:
        return np.inf
    i = int(k[0])
    return float(i - 1 + (-c[i - 1]) / (c[i] - c[i - 1])) if i > 0 else 0.0


def measures(ec: Economics) -> dict[str, Any]:
    """The three payback measures plus NPV, IRR, LCOE for one case."""
    c, s = ec.cost, ec.savings
    out: dict[str, Any] = {
        "cost_eur": c, "kwh": ec.kwh, "savings_eur": s, "value_eur_per_kwh": ec.value_per_kwh,
        "simple_years": simple_payback(c, s),
        "degradation_years": payback_closed(c, s, ec.degradation, ec.escalation, 0.0),
        "discounted_years": payback_closed(c, s, ec.degradation, ec.escalation, ec.discount),
        "npv_eur": npv(ec), "irr": irr(ec), "lcoe_eur_per_kwh": lcoe(ec),
    }
    if ec.extra_costs:  # the closed form has no one-off costs: use the cash-flow table
        out["discounted_years"] = payback_from_flows(ec)
        out["degradation_years"] = payback_from_flows(replace(ec, discount=0.0))
    for k in ("degradation_years", "discounted_years"):
        if out[k] > ec.lifetime:
            out[k] = np.inf
    return out


# --- 3. Sensitivity --------------------------------------------------------------------------------


def sensitivity_grid(kwh: float, prices: np.ndarray = PRICES, costs: np.ndarray = COSTS,
                     kwp: float = cfg.PEAK_KWP) -> dict[str, np.ndarray]:
    """Simple and discounted payback over value per kWh (incl. VAT) × cost per kWp."""
    vv, cc = np.meshgrid(prices, costs, indexing="ij")
    s, c = kwh * vv, cc * kwp
    simple = c / s
    q = ratio_q(cfg.DEGRADATION, 0.0, cfg.DISCOUNT_RATE)
    arg = 1 - c * (1 - q) * (1 + cfg.DISCOUNT_RATE) / s
    with np.errstate(invalid="ignore", divide="ignore"):
        disc = np.where(arg > 0, np.log(np.where(arg > 0, arg, 1.0)) / np.log(q), np.inf)
    disc = np.where(disc > cfg.LIFETIME_YEARS, np.inf, disc)
    return {"prices": prices, "costs": costs, "simple": simple, "discounted": disc}


def differentials(ec: Economics, dv: float = 0.01, dc_per_kwp: float = 100.0) -> dict[str, float]:
    """∂T/∂v, ∂T/∂C of the simple payback and the first-order dT for a 1 c price and EUR 100/kWp cost change."""
    v, c, e = ec.value_per_kwh, ec.cost, ec.kwh
    dT_dv = -c / (e * v**2)  # years per (EUR/kWh)
    dT_dC = 1 / (e * v)  # years per EUR
    dc = dc_per_kwp * ec.kwp
    return {
        "dT_dv_years_per_cent": dT_dv / 100, "dT_dC_years_per_100eur_kwp": dT_dC * dc,
        "dT_linear_minus_1c": dT_dv * (-dv), "dT_exact_minus_1c": c / (e * (v - dv)) - c / (e * v),
        "dT_linear_plus_100": dT_dC * dc, "dT_exact_plus_100": (c + dc) / (e * v) - c / (e * v),
        "elasticity_price": -1.0, "elasticity_cost": 1.0,
    }


def scenarios(base: Economics, kwh_free: float, value_above_800: float) -> dict[str, Economics]:
    """Scenarios of decision J5 (each changes one thing in the base case)."""
    v, e = base.value_per_kwh, base.kwh
    night = cfg.TARIFF_NIGHT * (1 + cfg.VAT)
    sv = lambda val: replace(base, savings=e * val)  # noqa: E731
    return {
        "base": base,
        "ero_average_8.82c": sv(cfg.TARIFF_AVG_2025 * (1 + cfg.VAT)),
        "price_2023_6c": sv(cfg.TARIFF_2023 * (1 + cfg.VAT)),
        "block_above_800": sv(value_above_800),
        "cost_600_per_kwp": replace(base, cost_per_kwp=cfg.COST_PER_KWP_LOW),
        "subsidy_250_per_kwp": replace(base, subsidy_per_kwp=cfg.SUBSIDY_PER_KWP),
        "net_billing": sv(v * (SELF_CONSUMPTION + (1 - SELF_CONSUMPTION) * NET_BILLING_FACTOR)),
        "surplus_at_night_price": sv(SELF_CONSUMPTION * v + (1 - SELF_CONSUMPTION) * night),
        "price_rise_2pct": replace(base, escalation=0.02),
        "free_standing": replace(base, kwh=kwh_free, savings=kwh_free * v),
        "inverter_year12": replace(base, extra_costs=((INVERTER_YEAR, INVERTER_SHARE * base.cost),)),
    }


# --- 4. Roofs ------------------------------------------------------------------------------------------


def roof_values(inp: dict[str, np.ndarray], money: dict[str, np.ndarray], base: Economics) -> dict[str, pd.DataFrame]:
    """kWh, EUR, c/kWh and payback for 8 directions × 5 pitches (roof-mounted, base economics)."""
    names = list(COMPASS)
    tt, aa = np.meshgrid(ROOF_TILTS, [COMPASS[n] for n in names])
    kwh = yearly(inp, tt.ravel(), aa.ravel()).reshape(tt.shape)
    eur = yearly(money, tt.ravel(), aa.ravel()).reshape(tt.shape)
    cols = [f"{t:g}" for t in ROOF_TILTS]
    frame = lambda a: pd.DataFrame(a, index=names, columns=cols)  # noqa: E731
    simple = base.cost / eur
    disc = np.vectorize(lambda s: payback_closed(base.cost, s, base.degradation, 0.0, base.discount))(eur)
    disc = np.where(disc > base.lifetime, np.inf, disc)
    return {"kwh": frame(kwh), "eur": frame(eur), "cent_per_kwh": frame(100 * eur / kwh),
            "simple_years": frame(simple), "discounted_years": frame(disc)}


# --- Summary / CLI ----------------------------------------------------------------------------------------


def build_summary(hourly: pd.DataFrame | None = None, daily: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M4 step 3 reports, JSON-ready."""
    hourly = clean.load_hourly() if hourly is None else hourly
    daily = clean.load_daily() if daily is None else daily
    inp, money = value_inputs(hourly, daily)
    kwh = float(yearly(inp, BASE_TILT, BASE_AZIMUTH)[0])
    eur = float(yearly(money, BASE_TILT, BASE_AZIMUTH)[0])
    kwh_free = float(yearly(inp, BASE_TILT, BASE_AZIMUTH, "free_standing")[0])
    _, money800 = value_inputs(hourly, daily, cfg.TARIFF_DAY_ABOVE_800, cfg.TARIFF_NIGHT_ABOVE_800)
    eur800 = float(yearly(money800, BASE_TILT, BASE_AZIMUTH)[0])
    base = Economics(kwh=kwh, savings=eur)
    sc = scenarios(base, kwh_free, eur800 / kwh)
    grid = sensitivity_grid(kwh)
    flows = {k: cash_flows(sc[k])["cumulative"] for k in ("base", "cost_600_per_kwp", "surplus_at_night_price",
                                                         "block_above_800", "inverter_year12")}
    nb = payback_newton(base.cost, base.savings, base.degradation, base.escalation, base.discount)
    return _finite(energy._jsonable({
        "inputs": {"tariff_day": cfg.TARIFF_DAY, "tariff_night": cfg.TARIFF_NIGHT, "vat": cfg.VAT,
                   "high_tariff_winter": list(cfg.HIGH_TARIFF_WINTER), "high_tariff_summer": list(cfg.HIGH_TARIFF_SUMMER),
                   "kwp": cfg.PEAK_KWP, "cost_per_kwp": cfg.COST_PER_KWP, "degradation": cfg.DEGRADATION,
                   "discount": cfg.DISCOUNT_RATE, "lifetime": cfg.LIFETIME_YEARS, "mounting": MOUNTING,
                   "tilt": BASE_TILT, "azimuth": BASE_AZIMUTH},
        "low_tariff_share": low_tariff_share(inp, BASE_TILT, BASE_AZIMUTH),
        "base": measures(base),
        "newton": nb,
        "savings_limit_eur": savings_limit(base.savings, base.degradation, base.escalation, base.discount),
        "scenarios": {k: measures(v) for k, v in sc.items()},
        "differentials": differentials(base),
        "roofs": roof_values(inp, money, base),
        "cash_flows": pd.DataFrame(flows),
        "sensitivity": grid,
    }, nd=4))


def _finite(obj: Any) -> Any:
    """Infinite or NaN numbers (no payback within the lifetime) → None, so the file is strict JSON."""
    if isinstance(obj, dict):
        return {k: _finite(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_finite(v) for v in obj]
    if isinstance(obj, float) and not np.isfinite(obj):
        return None
    return obj


def low_tariff_share(inp: dict[str, np.ndarray], tilt: float, azimuth: float) -> float:
    """Share of the yearly energy produced in low-tariff hours (from the active-row prices)."""
    low = dict(inp)
    low["w"] = inp["w"] * (inp["price"] < cfg.TARIFF_DAY * (1 + cfg.VAT) - 1e-12)
    return float(yearly(low, tilt, azimuth)[0] / yearly(inp, tilt, azimuth)[0])


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M4: payback of a household PV system (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    b = s["base"]
    print(f"base: {b['kwh']:.0f} kWh, value {100 * b['value_eur_per_kwh']:.2f} c/kWh incl. VAT "
          f"(low-tariff share {100 * s['low_tariff_share']:.2f} %), saving €{b['savings_eur']:.0f}/yr, cost €{b['cost_eur']:.0f}")
    print(f"payback: simple {b['simple_years']:.2f} yr, with degradation {b['degradation_years']:.2f}, discounted "
          f"{b['discounted_years']:.2f} (Newton {s['newton']['n']:.2f} in {s['newton']['iterations']} it.); "
          f"NPV €{b['npv_eur']:.0f}, IRR {100 * b['irr']:.1f} %, LCOE {100 * b['lcoe_eur_per_kwh']:.2f} c/kWh")
    print("scenarios:\n" + pd.DataFrame(s["scenarios"]).T[["value_eur_per_kwh", "cost_eur", "simple_years",
                                                          "degradation_years", "discounted_years", "npv_eur", "irr"]]
          .astype(float).round(3).to_string())
    print(f"differentials: {s['differentials']}")
    print("roof simple payback (years):\n" + pd.DataFrame(s["roofs"]["simple_years"]).astype(float).round(2).to_string())
    print("roof value (c/kWh):\n" + pd.DataFrame(s["roofs"]["cent_per_kwh"]).astype(float).round(2).to_string())
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
