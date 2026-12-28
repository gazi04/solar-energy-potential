"""Presentation page: the final talk (M6) as 12 steps with Next / Back, same storyline as the backup
slides `reports/slides/final.md` (step n = slide n, see docs/plans/M6_PLAN.md).

Steps without a slider show the same PNG as the slides (`reports/figures/`); the four live steps call
the package (`sun`, `optimize`, `payback`) and `plots.math_*` / `plots.app_*`, like the other pages.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import streamlit as st

from common import TARIFFS, day_label, load_summary, mmss, rehearsal_times, show, sign_table, sweep_inputs, years
from i18n import month as month_label
from i18n import labels, tr
from solar_gjilan import config as cfg
from solar_gjilan import optimize, payback, plots, sun

KEY = "p_step"  # session-state key of the current step (0-based); also the sidebar "Go to step" widget
TIMER = "p_timer"  # rehearsal timer on/off (sidebar toggle)
LOG = "p_log"  # rehearsal log: [(step index, time.monotonic() when entered), ...]

# Larger type for a projector; injected on this page only (Streamlit drops it when the page changes).
CSS = """
<style>
.stMainBlockContainer p, .stMainBlockContainer li { font-size: 1.35rem; line-height: 1.5; }
.stMainBlockContainer h1 { font-size: 2.6rem; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { font-size: 2.2rem !important; line-height: 1.2 !important; }
[data-testid="stMetricLabel"] p { font-size: 1.1rem; }
.p-number { font-size: 1.5rem; font-weight: 600; color: #2a78d6; }
.p-week { color: #52514e; font-size: 1.05rem; }
.stMainBlockContainer table td, .stMainBlockContainer table th { font-size: 1.25rem; padding: 0.5rem 0.8rem; }
.stMainBlockContainer .katex-display .katex { font-size: 1.6rem; }
</style>
"""


@dataclass(frozen=True)
class Step:
    title: str
    text: str  # plain-words explanation (markdown)
    number: str = ""  # the number to say, shown highlighted
    formula: str = ""  # LaTeX
    figure: str = ""  # PNG in reports/figures/ (static steps)
    week: str = ""  # syllabus label
    seconds: int = 60  # time budget (M6_PLAN storyline, total 12:00)
    live: Callable[[], None] | None = None  # interactive part (slider + live figure + metrics)


# --- live steps (package calls only) -------------------------------------------------------------


def live_sun() -> None:
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        days = list(range(1, 366))
        n = st.select_slider(tr("Day of the year", "Dita e vitit"), options=days, value=172,
                             key="p_day", format_func=labels(days, day_label))
        st.metric(tr("Sun height at noon", "Lartësia e diellit në mesditë"),
                  f"{float(sun.elevation_formula(n, 12.0)):.1f}°")
        st.caption(tr("Planned move: 21 Jun → 21 Dec.", "Lëvizja e planifikuar: 21 qer → 21 dhj."))
    with c_fig:
        show(plots.math_elevation(n, 12.0))


def live_tilt() -> None:
    opt = load_summary("optimize")
    tilts, kwh = np.asarray(opt["grid"]["tilt"], dtype=float), np.asarray(opt["grid"]["kwh"], dtype=float)
    abc = opt["closed_form_year"]
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        beta = st.slider(tr("Tilt β (°)", "Pjerrësia β (°)"), 0, 90, 0, key="p_tilt",
                         help=tr("0° = flat roof, 90° = wall.", "0° = çati e sheshtë, 90° = mur."))
        d = optimize.tilt_steps(abc, tilts, kwh, beta)
        best = opt["best"]
        st.metric(tr("Yearly energy E(β)", "Energjia vjetore E(β)"), f"{d['e_grid']:,.0f} kWh",
                  f"{100 * (d['e_grid'] / best['grid_kwh'] - 1):+.1f} % {tr('vs best', 'ndaj më të mirës')}",
                  delta_color="off")
        st.metric(tr("Slope E′(β)", "Derivati E′(β)"), f"{d['d1_grid']:+.1f} kWh/°")
        st.caption(tr("Planned move: 0° (E′ > 0, increasing) → 60° (E′ < 0, decreasing) → 30° (E′ = 0, the top).",
                      "Lëvizja e planifikuar: 0° (E′ > 0, rritës) → 60° (E′ < 0, zbritës) → 30° (E′ = 0, maja)."))
    with c_fig:
        show(plots.math_tilt(tilts, kwh, abc, beta))
        study = optimize.function_study(abc)
        st.table(sign_table(study))  # under the graphs, so it is on screen together with the slider
    st.caption(tr(f"Table: the formula, top at {study['beta_star']:.1f}°. Slider: the hourly data, top at "
                  f"{best['grid_tilt']:.0f}° (the formula ignores the hours with the sun behind the panel).",
                  f"Tabela: formula, maja në {study['beta_star']:.1f}°. Rrëshqitësi: të dhënat orë pas ore, maja në "
                  f"{best['grid_tilt']:.0f}° (formula nuk i merr parasysh orët me diellin pas panelit)."))


def live_bad_days() -> None:
    by_month = load_summary("probability")["p_bad_by_month"]
    p_bad = np.array([by_month["p_bad"][str(m)] for m in range(1, 13)])
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        name = st.select_slider(tr("Month", "Muaji"), plots.MONTHS, value="Jul", key="p_month",
                                format_func=labels(plots.MONTHS, month_label))
        month = plots.MONTHS.index(name) + 1
        st.metric(tr("Chance of a bad day", "Gjasa për një ditë të keqe"), f"{100 * p_bad[month - 1]:.0f} %")
        st.metric(tr("Bad days that month", "Ditë të këqija në atë muaj"),
                  f"{by_month['bad_days_per_month'][str(month)]:.1f}")
        st.caption(tr("Planned move: July → January.", "Lëvizja e planifikuar: korrik → janar."))
    with c_fig:
        show(plots.app_bad_days(p_bad, month))


def live_payback() -> None:
    base = load_summary("payback")["base"]
    inp, money = sweep_inputs(next(iter(TARIFFS)))  # ≤ 800 kWh/month block, the household default
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        price = st.slider(tr("System price (€ per kWp)", "Çmimi i sistemit (€ për kWp)"), 400, 1200,
                          int(cfg.COST_PER_KWP), step=20, key="p_price")
        ec = payback.economics_for(inp, money, 30.0, 180.0, payback.MOUNTING, cost_per_kwp=float(price))
        res = payback.measures(ec)
        a, b = st.columns(2)
        a.metric(tr("System cost", "Kostoja e sistemit"), f"€{res['cost_eur']:,.0f}")
        b.metric(tr("Saved per year", "Kursimi në vit"), f"€{res['savings_eur']:,.0f}")
        a.metric(tr("Pays back in", "Kthehet për"), years(res["simple_years"]))
        b.metric(tr("Discounted (5 %)", "I skontuar (5 %)"), years(res["discounted_years"]))
        st.caption(tr(f"5 kWp on a south roof at 30°, {100 * base['value_eur_per_kwh']:.2f} c/kWh. "
                      "Planned move: €860 → €1,200 per kWp.",
                      f"5 kWp në një çati nga jugu në 30°, {100 * base['value_eur_per_kwh']:.2f} c/kWh. "
                      "Lëvizja e planifikuar: €860 → €1,200 për kWp."))
    with c_fig:
        show(plots.app_cash_flow(payback.cash_flows(ec)["cumulative"].to_numpy(), res["discounted_years"]))


def live_answer() -> None:
    st.table({
        tr("Question", "Pyetja"): [tr("How much electricity?", "Sa energji elektrike?"),
                                   tr("Best installation?", "Instalimi më i mirë?"),
                                   tr("Is it worth it?", "A ia vlen?"),
                                   tr("How reliable?", "Sa e besueshme?")],
        tr("Answer (5 kWp on a roof)", "Përgjigjja (5 kWp në çati)"): [
            tr("about 6,500 kWh per year", "rreth 6,500 kWh në vit"),
            tr("30° facing south; any south roof 22°–40° is within 1 %",
               "30° nga jugu; çdo çati nga jugu 22°–40° është brenda 1 %"),
            tr("pays back in 6.9 years, then ~18 more years of savings",
               "kthehet për 6.9 vjet, pastaj ~18 vjet të tjera kursime"),
            tr("1 day in 5 is bad, mostly in winter", "1 ditë në 5 është e keqe, kryesisht në dimër")],
    })


def live_checks() -> None:
    st.table({
        tr("Check", "Kontrolli"): [tr("Sun height, all daylight hours", "Lartësia e diellit, të gjitha orët me diell"),
                                   tr("Sunrise 21 June (Newton)", "Lindja e diellit 21 qershor (Njutoni)"),
                                   tr("Daily energy above the atmosphere", "Energjia ditore mbi atmosferë"),
                                   tr("Yearly energy at 35°", "Energjia vjetore në 35°"),
                                   tr("Least squares", "Katrorët më të vegjël")],
        tr("Ours", "Rezultati ynë"): [tr("course formula", "formula e lëndës"), "4.441 h",
                             tr("Fundamental Theorem", "Teorema themelore"), "6,700 kWh",
                             tr("normal equations", "ekuacionet normale")],
        tr("Reference", "Referenca"): ["pvlib SPA", tr("exact formula", "formula e saktë"),
                                       tr("SciPy quadrature", "kuadratura SciPy"), "PVGIS 6,554 kWh", "scikit-learn"],
        tr("Agreement", "Përputhja"): [tr("within 0.32°", "brenda 0.32°"), "< 10⁻⁹ h",
                                       tr("all digits", "të gjitha shifrat"), "+2.2 %", "10⁻¹²"],
    })


# --- the storyline (docs/plans/M6_PLAN.md; numbers as in the report, checked by tests/test_report.py) -----

STEPS: list[Step] = [
    Step(tr("How much electricity can a house in Gjilan make?", "Sa energji elektrike mund të prodhojë një shtëpi në Gjilan?"),
         tr("A **5 kWp system** is about 12 solar panels on a family roof.\n\n"
            "**Two questions:** how many kWh per year, and how should the panels be installed?\n\n"
            "Answered with the math of this course on 19 years of real data.",
            "Një **sistem 5 kWp** ka rreth 12 panele diellore në çatinë e një shtëpie familjare.\n\n"
            "**Dy pyetje:** sa kWh në vit, dhe si duhet të instalohen panelet?\n\n"
            "Përgjigjen e japim me matematikën e kësaj lënde, mbi 19 vite të dhëna reale."),
         week=tr("Gazmend Halili · Mathematics for Machine Learning · Dr. Sc. Ekrem Alimi · "
                 "Public University \"Kadri Zeka\", Gjilan",
                 "Gazmend Halili · Matematika për mësimin e makinave · Dr. Sc. Ekrem Alimi · "
                 "Universiteti Publik \"Kadri Zeka\", Gjilan"), seconds=45),
    Step(tr("19 years of real data", "19 vite të dhëna reale"),
         tr("Every hour 2005–2023 for Gjilan (42.46° N, 21.47° E): sunlight from EU satellites (PVGIS), "
            "weather from ERA5 (Open-Meteo). Bright = sunny day.",
            "Çdo orë 2005–2023 për Gjilanin (42.46° V, 21.47° L): rrezatimi diellor nga satelitët e BE-së (PVGIS), "
            "moti nga ERA5 (Open-Meteo). E ndritshme = ditë me diell."),
         number=tr("166,536 hours · 437 missing daylight hours found and repaired",
                   "166,536 orë · 437 orë ditore që mungonin u gjetën dhe u riparuan"),
         figure="fig03_irradiation_heatmap.png", week=tr("data", "të dhënat"), seconds=45),
    Step(tr("Where is the sun?", "Ku është dielli?"),
         tr("One trigonometric formula gives the sun's height α for every hour. Its derivative is zero at noon: "
            "the sun stops rising.",
            "Një formulë trigonometrike jep lartësinë α të diellit për çdo orë. Derivati i saj është zero në "
            "mesditë: dielli ndalon së ngjituri."),
         number=tr("Noon height 71° on 21 June, 24° on 21 December",
                   "Lartësia në mesditë 71° më 21 qershor, 24° më 21 dhjetor"),
         formula=r"\sin\alpha = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos h \qquad "
                 r"\frac{d\alpha}{dt} = 0 \text{ " + tr("at noon", "në mesditë") + "}",
         week=tr("weeks 1, 4–5: trigonometric functions, derivatives (chain rule)",
                 "javët 1, 4–5: funksionet trigonometrike, derivatet (rregulli i zinxhirit)"),
         live=live_sun, seconds=75),
    Step(tr("When does the sun rise? Newton's method", "Kur lind dielli? Metoda e Njutonit"),
         tr("Sunrise is the zero of f(t) = sin α(t). Guess, follow the tangent to zero, repeat.",
            "Lindja e diellit është zeroja e f(t) = sin α(t). Merr një vlerë fillestare, ndiq tangjenten deri te "
            "zeroja, përsërit."),
         number=tr("From t₀ = 6 h: sunrise 4.441 h solar time in 3 steps; correct digits double each step "
                   "(bisection: about 32 steps)",
                   "Nga t₀ = 6 h: lindja 4.441 h kohë diellore në 3 hapa; shifrat e sakta dyfishohen në çdo hap "
                   "(përgjysmimi: rreth 32 hapa)"),
         formula=r"t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)}",
         figure="fig06_newton_convergence.png", week=tr("week 6: Newton's method", "java 6: metoda e Njutonit"),
         seconds=60),
    Step(tr("How much sunlight hits the panel?", "Sa rrezatim diellor bie mbi panel?"),
         tr("The light on a panel depends on the angle θ between the sunlight and the panel: a dot product of "
            "the unit vector to the sun S and the panel normal N. All 166,536 hours in one matrix product.",
            "Drita mbi panel varet nga këndi θ midis rrezeve të diellit dhe panelit: prodhimi skalar i vektorit "
            "njësi drejt diellit S dhe normales së panelit N. Të gjitha 166,536 orët me një shumëzim matricash."),
         number=tr("35° tilt vs flat: +70–79 % in Dec/Jan, −2 to −6 % in May–July",
                   "Pjerrësia 35° ndaj panelit horizontal: +70–79 % në dhj/jan, −2 deri −6 % në maj–korrik"),
         formula=r"\cos\theta = S \cdot N",
         figure="fig10_incidence_poa.png", week=tr("first lecture: vectors", "ligjërata e parë: vektorët"),
         seconds=60),
    Step(tr("From power to energy: integrals", "Nga fuqia te energjia: integralet"),
         tr("Energy is the area under the power curve. Tested on an exact integral (Fundamental Theorem): "
            "trapezoid and Simpson errors fall with orders 2 and 4. On real power curves sunrise makes kinks "
            "and Simpson loses its advantage, so the hourly trapezoid is enough.",
            "Energjia është sipërfaqja nën lakoren e fuqisë. E testuar në një integral të saktë (Teorema "
            "themelore): gabimet e trapezit dhe Simpsonit bien me rend 2 dhe 4. Në lakoret reale të fuqisë lindja "
            "e diellit krijon thyerje dhe Simpsoni e humb përparësinë, prandaj trapezi me hap një orë mjafton."),
         number=tr("6,700 kWh per year (5 kWp at 35°), 2.2 % from the official PVGIS estimate",
                   "6,700 kWh në vit (5 kWp në 35°), 2.2 % mbi vlerësimin zyrtar të PVGIS"),
         formula=r"E = \int P(t)\,dt \qquad \text{" + tr("trapezoid", "trapezi") + r"} \propto h^2 \qquad \text{"
                 + tr("Simpson", "Simpsoni") + r"} \propto h^4",
         figure="fig12_integration_error.png",
         week=tr("weeks 8–9: integrals, numerical integration", "javët 8–9: integralet, integrimi numerik"),
         seconds=75),
    Step(tr("What is the best angle?", "Cili është këndi më i mirë?"),
         tr("The yearly energy is a function of the tilt, and its derivative describes all of it. **E′ > 0: increasing. "
            "E′ < 0: decreasing.** The sign changes once, so there is one maximum. E″ < 0: concave, no inflection.",
            "Energjia vjetore është funksion i pjerrësisë dhe derivati i saj e përshkruan të gjithën. **E′ > 0: rritës. "
            "E′ < 0: zbritës.** Shenja ndryshon vetëm një herë, pra ka një maksimum. E″ < 0: konkav, pa infleksion."),
         number=tr("Best: 30° facing south, +10.4 % vs flat; any south roof 22°–40° loses < 1 %. "
                   "Direction matters more: SE/SW −4 %, east/west −11 to −15 %",
                   "Më i miri: 30° nga jugu, +10.4 % ndaj panelit horizontal; çdo çati nga jugu 22°–40° humb < 1 %. "
                   "Drejtimi ka më shumë rëndësi: JL/JP −4 %, lindje/perëndim −11 deri −15 %"),
         formula=r"E(\beta) = A\cos\beta + B\sin\beta + C \qquad E'(\beta) = 0 \iff \tan\beta^* = \frac{B}{A} "
                 r"\qquad E''(\beta) < 0",
         week=tr("weeks 4–7: monotonicity, critical points, concavity, optimization",
                 "javët 4–7: monotonia, pikat kritike, konkaviteti, optimizimi"), live=live_tilt, seconds=150),
    Step(tr("Can we predict a day? How often is it bad?", "A mund ta parashikojmë një ditë? Sa shpesh është e keqe?"),
         tr("Least squares on the weather (cloud, temperature, humidity, wind; no sunlight data) predicts daily "
            "energy on a year the model never saw. Bad day = less than 30 % of a clear day; bad days come in "
            "streaks (a Markov chain).",
            "Katrorët më të vegjël mbi motin (retë, temperatura, lagështia, era; pa të dhëna për rrezatimin) "
            "parashikojnë energjinë ditore për një vit që modeli nuk e ka parë kurrë. Ditë e keqe = më pak se 30 % "
            "e një dite të kthjellët; ditët e këqija vijnë në seri (zinxhir i Markovit)."),
         number=tr("R² 0.83 · 21 % of all days are bad: 47 % in January, 2 % in July",
                   "R² 0.83 · 21 % e të gjitha ditëve janë të këqija: 47 % në janar, 2 % në korrik"),
         formula=r"\min_b \sum (y - Xb)^2 \qquad P(\text{" + tr("bad", "e keqe") + r"}) = \frac{\text{"
                 + tr("bad days", "ditë të këqija") + r"}}{\text{" + tr("all days", "të gjitha ditët") + "}}",
         week=tr("first lecture: regression, probability", "ligjërata e parë: regresioni, probabiliteti"),
         live=live_bad_days, seconds=90),
    Step(tr("Is it worth the money?", "A ia vlen investimi?"),
         tr("Each year saves a bit less: panels age (d = 0.5 %/yr) and future money is worth less (r = 5 %). "
            "The savings form a geometric series.",
            "Çdo vit kursen pak më pak: panelet plaken (d = 0.5 %/vit) dhe paratë e ardhshme vlejnë më pak "
            "(r = 5 %). Kursimet formojnë një seri gjeometrike."),
         number=tr("At €860 per kWp: €4,300 system, €627 saved per year, pays back in 6.85 years (8.79 discounted), "
                   "NPV €4,135",
                   "Me €860 për kWp: sistemi €4,300, kursim €627 në vit, kthehet për 6.85 vjet (8.79 i skontuar), "
                   "NPV €4,135"),
         formula=r"F(n) = \frac{S}{1+r}\cdot\frac{1-q^n}{1-q}, \qquad q = \frac{1-d}{1+r}",
         week=tr("weeks 8–9: geometric series", "javët 8–9: seritë gjeometrike"), live=live_payback, seconds=75),
    Step(tr("Can we trust it?", "A mund t'i besojmë?"),
         tr("**Limits:** satellite-modelled data, not a meter on a roof · simple sky model · no shading by trees "
            "or neighbours · system cost from one news article.",
            "**Kufizimet:** të dhëna të modeluara nga sateliti, jo nga një matës në çati · model i thjeshtë i "
            "qiellit · pa hije nga pemët apo fqinjët · kostoja e sistemit nga një artikull lajmesh."),
         week=tr("validation", "validimi"), live=live_checks, seconds=45),
    Step(tr("The answer for a house in Gjilan", "Përgjigjja për një shtëpi në Gjilan"),
         tr("The sign of the derivative showed where the energy rises and falls, its zero gave the best angle, the "
            "second derivative proved the maximum. The flat top means facing south matters more than the exact angle.",
            "Shenja e derivatit tregoi ku rritet dhe ku bie energjia, zeroja e tij dha këndin më të mirë, derivati i "
            "dytë e vërtetoi maksimumin. Maja e sheshtë do të thotë se drejtimi nga jugu ka më shumë rëndësi se këndi i "
            "saktë."),
         live=live_answer, seconds=45),
    Step(tr("Thank you", "Faleminderit"),
         tr("**Questions?** Any step can be shown live in the Results and Math pages.",
            "**Pyetje?** Çdo hap mund të tregohet drejtpërdrejt në faqet Rezultatet dhe Matematika."), seconds=15),
]


def log_step() -> None:
    """Record entering the current step (only while the rehearsal timer runs)."""
    if st.session_state.get(TIMER):
        st.session_state[LOG].append((st.session_state[KEY], time.monotonic()))


def go(delta: int) -> None:
    st.session_state[KEY] = min(max(st.session_state[KEY] + delta, 0), len(STEPS) - 1)
    log_step()


def start_timer() -> None:
    st.session_state[LOG] = []
    log_step()


@st.fragment(run_every=1)
def clock() -> None:
    """Live rehearsal clock: total vs plan, time on this step vs its budget."""
    log = st.session_state.get(LOG) or []
    if not log:
        return
    now, i = time.monotonic(), st.session_state[KEY]
    plan_end = sum(s.seconds for s in STEPS[log[0][0] : i + 1])  # plan counted from the step the timer started on
    total, here = now - log[0][1], now - log[-1][1]
    st.metric(tr("Total", "Gjithsej"), mmss(total),
              tr(f"{mmss(total - plan_end)} vs plan {mmss(plan_end)} at end of step",
                 f"{mmss(total - plan_end)} ndaj planit {mmss(plan_end)} në fund të hapit"),
              delta_color="inverse")
    st.metric(tr(f"Step {i + 1}", f"Hapi {i + 1}"), mmss(here),
              tr(f"{mmss(here - STEPS[i].seconds)} vs budget {mmss(STEPS[i].seconds)}",
                 f"{mmss(here - STEPS[i].seconds)} ndaj kohës së planifikuar {mmss(STEPS[i].seconds)}"),
              delta_color="inverse")


def rehearsal_results() -> None:
    """Planned vs actual time per step (revisits add up); shown under the clock."""
    log = st.session_state.get(LOG) or []
    if not log:
        return
    spent = rehearsal_times(log, time.monotonic(), len(STEPS))
    with st.expander(tr("Rehearsal results", "Rezultatet e provës"), expanded=st.session_state[KEY] == len(STEPS) - 1):
        st.dataframe({tr("Step", "Hapi"): [f"{k + 1}. {s.title}" for k, s in enumerate(STEPS)],
                      tr("Plan", "Plani"): [mmss(s.seconds) for s in STEPS],
                      tr("Actual", "Reale"): [mmss(x) for x in spent],
                      tr("Over", "Tejkalimi"): [mmss(x - s.seconds) for x, s in zip(spent, STEPS)]},
                     hide_index=True, key="p_results")
        st.caption(tr(f"Total {mmss(sum(spent))} of {mmss(sum(s.seconds for s in STEPS))} planned. "
                      "Over on a step: cut a sentence there, do not speak faster.",
                      f"Gjithsej {mmss(sum(spent))} nga {mmss(sum(s.seconds for s in STEPS))} të planifikuara. "
                      "Tejkalim në një hap: hiq një fjali aty, mos fol më shpejt."))


st.markdown(CSS, unsafe_allow_html=True)
sweep_inputs(next(iter(TARIFFS)))  # warm the ~3 s cache on opening the page, not live at step 9
if KEY not in st.session_state:  # first load: ?step=7 in the URL resumes at step 7 (e.g. after a restart)
    wanted = st.query_params.get("step", "1")
    st.session_state[KEY] = min(max(int(wanted) - 1, 0), len(STEPS) - 1) if wanted.isdigit() else 0
with st.sidebar:
    st.selectbox(tr("Go to step", "Shko te hapi"), range(len(STEPS)), key=KEY,
                 format_func=lambda i: f"{i + 1}. {STEPS[i].title}", on_change=log_step)
    if st.toggle(tr("Rehearsal timer", "Kronometri i provës"), key=TIMER, on_change=start_timer,
                 help=tr("Starts the clock at the current step. Off for the real talk (or collapse the sidebar).",
                         "Nis orën te hapi aktual. Fike për prezantimin e vërtetë (ose mbyll shiritin anësor).")):
        clock()
        rehearsal_results()
        st.button(tr("Restart timer", "Rinis kronometrin"), on_click=start_timer, key="p_restart")

i = st.session_state[KEY]
step = STEPS[i]
back, bar, nxt = st.columns([1, 6, 1], vertical_alignment="bottom")  # on top: never below the fold
back.button(tr("← Back", "← Prapa"), on_click=go, args=(-1,), disabled=i == 0, width="stretch", key="p_back")
bar.progress((i + 1) / len(STEPS), text=tr(f"Step {i + 1} of {len(STEPS)}", f"Hapi {i + 1} nga {len(STEPS)}"))
nxt.button(tr("Next →", "Përpara →"), on_click=go, args=(1,), disabled=i == len(STEPS) - 1, width="stretch", key="p_next",
           type="primary")
st.title(step.title)
if step.formula:
    st.latex(step.formula)
if step.figure:
    c_txt, c_fig = st.columns([1, 2.4])
    with c_txt:
        st.markdown(step.text)
    with c_fig:
        st.image(str(cfg.FIG_DIR / step.figure), width="stretch")
else:
    st.markdown(step.text)
if step.live is not None:
    step.live()
if step.number:
    st.markdown(f'<p class="p-number">{step.number}</p>', unsafe_allow_html=True)
if step.week:
    st.markdown(f'<p class="p-week">{step.week}</p>', unsafe_allow_html=True)
