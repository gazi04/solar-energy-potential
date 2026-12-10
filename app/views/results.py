"""Results page: the practical answer for a house in Gjilan (live from the package, cached inputs)."""

import numpy as np
import streamlit as st

from common import MOUNTINGS, TARIFFS, compass, load_summary, mounting_label, show, sweep_inputs, tariff_label, years
from i18n import month as month_label
from i18n import labels, tr
from solar_gjilan import config as cfg
from solar_gjilan import optimize, payback, plots

orientation = load_summary("orientation")
probability = load_summary("probability")

st.title(tr("Results", "Rezultatet"))
st.write(tr("How much electricity would solar panels produce on a house in Gjilan, and is it worth it?",
            "Sa energji elektrike do të prodhonin panelet diellore në një shtëpi në Gjilan, dhe a ia vlen?"))

# --- 1. Panels → energy -------------------------------------------------------------------------
st.header(tr("1. Panels → energy", "1. Panelet → energjia"), divider="gray")
c_in, c_map, c_month = st.columns([1, 1.1, 1.3])
with c_in:
    mounting_key = st.radio(tr("Mounting", "Montimi"), list(MOUNTINGS), horizontal=True, key="res_mounting",
                            format_func=labels(MOUNTINGS, mounting_label),
                            help=tr("Roof-mounted panels run hotter (less air behind them), so they make a bit less.",
                                    "Panelet në çati nxehen më shumë (më pak ajër pas tyre), prandaj prodhojnë pak "
                                    "më pak."))
    mounting = MOUNTINGS[mounting_key]
    tilt = st.slider(tr("Tilt (°)", "Pjerrësia (°)"), 0, 90, 30, key="res_tilt",
                     help=tr("0° = flat, 90° = vertical wall.", "0° = horizontal, 90° = mur vertikal."))
    azimuth = st.slider(tr("Facing / azimuth (°)", "Drejtimi / azimuti (°)"), 0, 355, 180, step=5, key="res_azimuth",
                        help=tr("Compass direction the panels face: 90° = east, 180° = south, 270° = west.",
                                "Drejtimi në të cilin janë kthyer panelet: 90° = lindje, 180° = jug, "
                                "270° = perëndim."))
    st.caption(tr(f"Facing **{compass(azimuth)}**", f"Drejtimi **{compass(azimuth)}**"))
    tariff = st.radio(tr("Electricity tariff block", "Blloku i tarifës së energjisë"), list(TARIFFS), horizontal=True,
                      key="res_tariff", format_func=labels(TARIFFS, tariff_label),
                      help=tr("Household price per month of use (ERO 2025). Day / night c/kWh excl. 8 % VAT: ",
                              "Çmimi për ekonomitë familjare sipas konsumit mujor (ZRrE 2025). Ditë / natë c/kWh "
                              "pa TVSH 8 %: ")
                           + ", ".join(f"{tariff_label(k)}: {100 * d:.2f} / {100 * n:.2f}"
                                       for k, (d, n) in TARIFFS.items()))

inp, money = sweep_inputs(tariff)
monthly = optimize.monthly_kwh(inp, [float(tilt), 0.0], [float(azimuth), 180.0], mounting=mounting)
kwh, flat_kwh = monthly.sum(axis=0)
best = orientation["mountings"][mounting]["best"]

with c_in:
    m1, m2 = st.columns(2)
    m1.metric(tr("Yearly energy (5 kWp)", "Energjia vjetore (5 kWp)"), f"{kwh:,.0f} kWh",
              f"{100 * (kwh / flat_kwh - 1):+.1f} % {tr('vs flat', 'ndaj panelit horizontal')}",
              help=tr("Mean year 2005–2023, 5 kWp, 14 % system losses, with temperature losses.",
                      "Viti mesatar 2005–2023, 5 kWp, 14 % humbje të sistemit, me humbjet nga temperatura."))
    m2.metric(tr("vs best orientation", "ndaj orientimit më të mirë"), f"{100 * (kwh / best['kwh'] - 1):+.1f} %",
              help=tr(f"Best for {mounting_label(mounting_key).lower()}: ", f"Orientimi më i mirë ({mounting_label(mounting_key).lower()}): ")
                   + f"{best['tilt']:.1f}° {tr('tilt', 'pjerrësi')}, {best['azimuth']:.1f}° ({best['kwh']:,.0f} kWh).")
with c_map:
    grid = np.asarray(orientation["mountings"][mounting]["grid_kwh"], dtype=float)
    show(plots.app_orientation_map(grid, np.asarray(orientation["tilts"]), np.asarray(orientation["azimuths"]),
                                   (tilt, azimuth), (best["tilt"], best["azimuth"])))
with c_month:
    show(plots.app_monthly(monthly[:, 0], monthly[:, 1]))

# --- 2. Money → payback -------------------------------------------------------------------------
st.header(tr("2. Money → payback", "2. Paratë → kthimi i investimit"), divider="gray")
c_in2, c_out2, c_cf = st.columns([1, 1.1, 1.3])
with c_in2:
    kwp = st.slider(tr("System size (kWp)", "Madhësia e sistemit (kWp)"), 1.0, cfg.MAX_HOUSEHOLD_KW, cfg.PEAK_KWP,
                    step=0.5, key="res_kwp",
                    help=tr(f"Up to {cfg.MAX_HOUSEHOLD_KW:g} kW on a roof without a building permit.",
                            f"Deri në {cfg.MAX_HOUSEHOLD_KW:g} kW në çati pa leje ndërtimi."))
    cost_per_kwp = st.slider(tr("System price (€/kWp)", "Çmimi i sistemit (€/kWp)"), 400, 1200, int(cfg.COST_PER_KWP),
                             step=20, key="res_cost",
                             help=tr("Installed price incl. inverter and mounting (quote 2025: ~€860/kWp).",
                                     "Çmimi me instalim, përfshirë invertorin dhe montimin (ofertë 2025: ~€860/kWp)."))
    with st.expander(tr("Assumptions", "Supozimet")):
        discount = st.slider(tr("Discount rate (%/yr)", "Norma e skontimit (%/vit)"), 0.0, 10.0,
                             100 * cfg.DISCOUNT_RATE, step=0.5, key="res_discount") / 100
        escalation = st.slider(tr("Electricity price change (%/yr)", "Ndryshimi i çmimit të energjisë (%/vit)"),
                               0.0, 5.0, 0.0, step=0.5, key="res_escalation") / 100
        st.caption(tr(f"Net metering (every kWh replaces a bought kWh at its hour's price); panels lose "
                      f"{100 * cfg.DEGRADATION:g} %/yr; lifetime {cfg.LIFETIME_YEARS} years.",
                      f"Matja neto (çdo kWh zëvendëson një kWh të blerë me çmimin e asaj ore); panelet humbin "
                      f"{100 * cfg.DEGRADATION:g} %/vit; jetëgjatësia {cfg.LIFETIME_YEARS} vjet."))

ec = payback.economics_for(inp, money, tilt, azimuth, mounting, kwp=kwp, cost_per_kwp=float(cost_per_kwp),
                           discount=discount, escalation=escalation)
res = payback.measures(ec)
with c_out2:
    a, b = st.columns(2)
    a.metric(tr("System cost", "Kostoja e sistemit"), f"€{res['cost_eur']:,.0f}")
    b.metric(tr("Savings per year", "Kursimi në vit"), f"€{res['savings_eur']:,.0f}",
             f"{100 * res['value_eur_per_kwh']:.2f} c/kWh", delta_color="off",
             help=tr("First year; value of a kWh = tariff of the hour it is produced, incl. VAT.",
                     "Viti i parë; vlera e një kWh = tarifa e orës kur prodhohet, me TVSH."))
    a.metric(tr("Simple payback", "Periudha e thjeshtë e kthimit"), years(res["simple_years"]),
             help=tr("Cost ÷ yearly savings.", "Kostoja ÷ kursimi vjetor."))
    b.metric(tr("Discounted payback", "Periudha e skontuar e kthimit"), years(res["discounted_years"]),
             help=tr(f"With degradation and {100 * discount:g} % discount rate; 'never' = not within "
                     f"{cfg.LIFETIME_YEARS} years.",
                     f"Me degradim dhe normë skontimi {100 * discount:g} %; 'kurrë' = jo brenda "
                     f"{cfg.LIFETIME_YEARS} vjetëve."))
    a.metric(tr("Net present value", "Vlera aktuale neto"), f"€{res['npv_eur']:,.0f}",
             help=tr(f"Over {cfg.LIFETIME_YEARS} years.", f"Për {cfg.LIFETIME_YEARS} vjet (NPV)."))
    b.metric(tr("Internal rate of return", "Norma e brendshme e kthimit"),
             "—" if res["irr"] is None else f"{100 * res['irr']:.1f} %")
    st.caption(tr(f"Size cancels in payback = cost ÷ savings (both grow with kWp), so only the money in € changes "
                  f"with size. Production cost (LCOE): {100 * res['lcoe_eur_per_kwh']:.2f} c/kWh.",
                  f"Te periudha e kthimit = kostoja ÷ kursimi madhësia thjeshtohet (të dyja rriten me kWp), prandaj me "
                  f"madhësinë ndryshojnë vetëm shumat në €. Kostoja e prodhimit (LCOE): "
                  f"{100 * res['lcoe_eur_per_kwh']:.2f} c/kWh."))
with c_cf:
    show(plots.app_cash_flow(payback.cash_flows(ec)["cumulative"].to_numpy(), res["discounted_years"]))

# --- 3. Bad days --------------------------------------------------------------------------------
st.header(tr("3. Bad days", "3. Ditët e këqija"), divider="gray")
by_month = probability["p_bad_by_month"]
p_bad = np.array([by_month["p_bad"][str(m)] for m in range(1, 13)])
c_in3, c_bad, _ = st.columns([1, 1.1, 1.3])
with c_in3:
    month_name = st.select_slider(tr("Month", "Muaji"), plots.MONTHS, value="Jan", key="res_month",
                                  format_func=labels(plots.MONTHS, month_label))
    month = plots.MONTHS.index(month_name) + 1
    k = str(month)
    a, b = st.columns(2)
    a.metric(tr("Chance of a bad day", "Gjasa për një ditë të keqe"), f"{100 * by_month['p_bad'][k]:.0f} %",
             help=tr("Bad day = less than 30 % of the clear-sky energy for that date (same for any orientation).",
                     "Ditë e keqe = më pak se 30 % e energjisë me qiell të kthjellët për atë datë (njësoj për çdo "
                     "orientim)."))
    b.metric(tr("Bad days that month", "Ditë të këqija në atë muaj"), f"{by_month['bad_days_per_month'][k]:.1f}",
             help=tr("Mean over 2005–2023.", "Mesatarja 2005–2023."))
    a.metric(tr("Range over the years", "Shtrirja ndër vite"),
             f"{100 * by_month['year_min'][k]:.0f}–{100 * by_month['year_max'][k]:.0f} %")
    b.metric(tr(f"Mean kWh in {month_name} (5 kWp)", f"kWh mesatare në {month_label(month_name)} (5 kWp)"),
             f"{monthly[month - 1, 0]:,.0f} kWh",
             help=tr("Panels from section 1; flat panels would give ", "Panelet nga pjesa 1; panelet horizontale do "
                     "të jepnin ") + f"{monthly[month - 1, 1]:,.0f} kWh.")
with c_bad:
    show(plots.app_bad_days(p_bad, month))
