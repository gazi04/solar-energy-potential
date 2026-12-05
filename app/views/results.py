"""Results page: the practical answer for a house in Gjilan (live from the package, cached inputs)."""

import numpy as np
import streamlit as st

from common import MOUNTINGS, TARIFFS, compass, load_summary, show, sweep_inputs, years
from solar_gjilan import config as cfg
from solar_gjilan import optimize, payback, plots

orientation = load_summary("orientation")
probability = load_summary("probability")

st.title("Results")
st.write("How much electricity would solar panels produce on a house in Gjilan, and is it worth it?")

# --- 1. Panels → energy -------------------------------------------------------------------------
st.header("1. Panels → energy", divider="gray")
c_in, c_map, c_month = st.columns([1, 1.1, 1.3])
with c_in:
    mounting_label = st.radio("Mounting", list(MOUNTINGS), horizontal=True,
                              help="Roof-mounted panels run hotter (less air behind them), so they make a bit less.")
    mounting = MOUNTINGS[mounting_label]
    tilt = st.slider("Tilt (°)", 0, 90, 30, help="0° = flat, 90° = vertical wall.")
    azimuth = st.slider("Facing / azimuth (°)", 0, 355, 180, step=5,
                        help="Compass direction the panels face: 90° = east, 180° = south, 270° = west.")
    st.caption(f"Facing **{compass(azimuth)}**")
    tariff = st.radio("Electricity tariff block", list(TARIFFS), horizontal=True,
                      help="Household price per month of use (ERO 2025). Day / night c/kWh excl. 8 % VAT: "
                           + ", ".join(f"{k}: {100 * d:.2f} / {100 * n:.2f}" for k, (d, n) in TARIFFS.items()))

inp, money = sweep_inputs(tariff)
monthly = optimize.monthly_kwh(inp, [float(tilt), 0.0], [float(azimuth), 180.0], mounting=mounting)
kwh, flat_kwh = monthly.sum(axis=0)
best = orientation["mountings"][mounting]["best"]

with c_in:
    m1, m2 = st.columns(2)
    m1.metric("Yearly energy (5 kWp)", f"{kwh:,.0f} kWh", f"{100 * (kwh / flat_kwh - 1):+.1f} % vs flat",
              help="Mean year 2005–2023, 5 kWp, 14 % system losses, with temperature losses.")
    m2.metric("vs best orientation", f"{100 * (kwh / best['kwh'] - 1):+.1f} %",
              help=f"Best for {mounting_label.lower()}: {best['tilt']:.1f}° tilt, {best['azimuth']:.1f}° "
                   f"({best['kwh']:,.0f} kWh).")
with c_map:
    grid = np.asarray(orientation["mountings"][mounting]["grid_kwh"], dtype=float)
    show(plots.app_orientation_map(grid, np.asarray(orientation["tilts"]), np.asarray(orientation["azimuths"]),
                                   (tilt, azimuth), (best["tilt"], best["azimuth"])))
with c_month:
    show(plots.app_monthly(monthly[:, 0], monthly[:, 1]))

# --- 2. Money → payback -------------------------------------------------------------------------
st.header("2. Money → payback", divider="gray")
c_in2, c_out2, c_cf = st.columns([1, 1.1, 1.3])
with c_in2:
    kwp = st.slider("System size (kWp)", 1.0, cfg.MAX_HOUSEHOLD_KW, cfg.PEAK_KWP, step=0.5,
                    help=f"Up to {cfg.MAX_HOUSEHOLD_KW:g} kW on a roof without a building permit.")
    cost_per_kwp = st.slider("System price (€/kWp)", 400, 1200, int(cfg.COST_PER_KWP), step=20,
                             help="Installed price incl. inverter and mounting (quote 2025: ~€860/kWp).")
    with st.expander("Assumptions"):
        discount = st.slider("Discount rate (%/yr)", 0.0, 10.0, 100 * cfg.DISCOUNT_RATE, step=0.5) / 100
        escalation = st.slider("Electricity price change (%/yr)", 0.0, 5.0, 0.0, step=0.5) / 100
        st.caption(f"Net metering (every kWh replaces a bought kWh at its hour's price); panels lose "
                   f"{100 * cfg.DEGRADATION:g} %/yr; lifetime {cfg.LIFETIME_YEARS} years.")

ec = payback.economics_for(inp, money, tilt, azimuth, mounting, kwp=kwp, cost_per_kwp=float(cost_per_kwp),
                           discount=discount, escalation=escalation)
res = payback.measures(ec)
with c_out2:
    a, b = st.columns(2)
    a.metric("System cost", f"€{res['cost_eur']:,.0f}")
    b.metric("Savings per year", f"€{res['savings_eur']:,.0f}", f"{100 * res['value_eur_per_kwh']:.2f} c/kWh",
             delta_color="off", help="First year; value of a kWh = tariff of the hour it is produced, incl. VAT.")
    a.metric("Simple payback", years(res["simple_years"]), help="Cost ÷ yearly savings.")
    b.metric("Discounted payback", years(res["discounted_years"]),
             help=f"With degradation and {100 * discount:g} % discount rate; 'never' = not within "
                  f"{cfg.LIFETIME_YEARS} years.")
    a.metric("Net present value", f"€{res['npv_eur']:,.0f}", help=f"Over {cfg.LIFETIME_YEARS} years.")
    b.metric("Internal rate of return", "—" if res["irr"] is None else f"{100 * res['irr']:.1f} %")
    st.caption(f"Size cancels in payback = cost ÷ savings (both grow with kWp), so only the money in € changes "
               f"with size. Production cost (LCOE): {100 * res['lcoe_eur_per_kwh']:.2f} c/kWh.")
with c_cf:
    show(plots.app_cash_flow(payback.cash_flows(ec)["cumulative"].to_numpy(), res["discounted_years"]))

# --- 3. Bad days --------------------------------------------------------------------------------
st.header("3. Bad days", divider="gray")
by_month = probability["p_bad_by_month"]
p_bad = np.array([by_month["p_bad"][str(m)] for m in range(1, 13)])
c_in3, c_bad, _ = st.columns([1, 1.1, 1.3])
with c_in3:
    month_name = st.select_slider("Month", plots.MONTHS, value="Jan")
    month = plots.MONTHS.index(month_name) + 1
    k = str(month)
    a, b = st.columns(2)
    a.metric("Chance of a bad day", f"{100 * by_month['p_bad'][k]:.0f} %",
             help="Bad day = less than 30 % of the clear-sky energy for that date (same for any orientation).")
    b.metric("Bad days that month", f"{by_month['bad_days_per_month'][k]:.1f}",
             help="Mean over 2005–2023.")
    a.metric("Range over the years", f"{100 * by_month['year_min'][k]:.0f}–{100 * by_month['year_max'][k]:.0f} %")
    b.metric(f"Mean kWh in {month_name} (5 kWp)", f"{monthly[month - 1, 0]:,.0f} kWh",
             help="Panels from section 1; flat panels would give "
                  f"{monthly[month - 1, 1]:,.0f} kWh.")
with c_bad:
    show(plots.app_bad_days(p_bad, month))
