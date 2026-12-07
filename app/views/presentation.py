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

from common import TARIFFS, day_label, load_summary, mmss, rehearsal_times, show, sweep_inputs, years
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
        n = st.select_slider("Day of the year", options=list(range(1, 366)), value=172, key="p_day",
                             format_func=day_label)
        st.metric("Sun height at noon", f"{float(sun.elevation_formula(n, 12.0)):.1f}°")
        st.caption("Planned move: 21 Jun → 21 Dec.")
    with c_fig:
        show(plots.math_elevation(n, 12.0))


def live_tilt() -> None:
    opt = load_summary("optimize")
    tilts, kwh = np.asarray(opt["grid"]["tilt"], dtype=float), np.asarray(opt["grid"]["kwh"], dtype=float)
    abc = opt["closed_form_year"]
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        beta = st.slider("Tilt β (°)", 0, 90, 0, key="p_tilt", help="0° = flat roof, 90° = wall.")
        d = optimize.tilt_steps(abc, tilts, kwh, beta)
        best = opt["best"]
        st.metric("Yearly energy E(β)", f"{d['e_grid']:,.0f} kWh",
                  f"{100 * (d['e_grid'] / best['grid_kwh'] - 1):+.1f} % vs best", delta_color="off")
        st.metric("Slope E′(β)", f"{d['d1_grid']:+.1f} kWh/°")
        st.caption("Planned move: 0° → 60° → 30°. Slope > 0: tilt more; < 0: tilt less; 0: the top.")
    with c_fig:
        show(plots.math_tilt(tilts, kwh, abc, beta))


def live_bad_days() -> None:
    by_month = load_summary("probability")["p_bad_by_month"]
    p_bad = np.array([by_month["p_bad"][str(m)] for m in range(1, 13)])
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        name = st.select_slider("Month", plots.MONTHS, value="Jul", key="p_month")
        month = plots.MONTHS.index(name) + 1
        st.metric("Chance of a bad day", f"{100 * p_bad[month - 1]:.0f} %")
        st.metric("Bad days that month", f"{by_month['bad_days_per_month'][str(month)]:.1f}")
        st.caption("Planned move: July → January.")
    with c_fig:
        show(plots.app_bad_days(p_bad, month))


def live_payback() -> None:
    base = load_summary("payback")["base"]
    inp, money = sweep_inputs(next(iter(TARIFFS)))  # ≤ 800 kWh/month block, the household default
    c_in, c_fig = st.columns([1, 2.4])
    with c_in:
        price = st.slider("System price (€ per kWp)", 400, 1200, int(cfg.COST_PER_KWP), step=20, key="p_price")
        ec = payback.economics_for(inp, money, 30.0, 180.0, payback.MOUNTING, cost_per_kwp=float(price))
        res = payback.measures(ec)
        a, b = st.columns(2)
        a.metric("System cost", f"€{res['cost_eur']:,.0f}")
        b.metric("Saved per year", f"€{res['savings_eur']:,.0f}")
        a.metric("Pays back in", years(res["simple_years"]))
        b.metric("Discounted (5 %)", years(res["discounted_years"]))
        st.caption(f"5 kWp on a south roof at 30°, {100 * base['value_eur_per_kwh']:.2f} c/kWh. "
                   "Planned move: €860 → €1,200 per kWp.")
    with c_fig:
        show(plots.app_cash_flow(payback.cash_flows(ec)["cumulative"].to_numpy(), res["discounted_years"]))


def live_answer() -> None:
    st.table({
        "Question": ["How much electricity?", "Best installation?", "Is it worth it?", "How reliable?"],
        "Answer (5 kWp on a roof)": ["about 6,500 kWh per year",
                                     "30° facing south; any south roof 22°–40° is within 1 %",
                                     "pays back in 6.9 years, then ~18 more years of savings",
                                     "1 day in 5 is bad, mostly in winter"],
    })


def live_checks() -> None:
    st.table({
        "Check": ["Sun height, all daylight hours", "Sunrise 21 June (Newton)", "Daily energy above the atmosphere",
                  "Yearly energy at 35°", "Least squares"],
        "Ours": ["course formula", "4.441 h", "Fundamental Theorem", "6,700 kWh", "normal equations"],
        "Reference": ["pvlib SPA", "exact formula", "SciPy quadrature", "PVGIS 6,554 kWh", "scikit-learn"],
        "Agreement": ["within 0.32°", "< 10⁻⁹ h", "all digits", "+2.2 %", "10⁻¹²"],
    })


# --- the storyline (docs/plans/M6_PLAN.md; numbers as in the report, checked by tests/test_report.py) -----

STEPS: list[Step] = [
    Step("How much electricity can a house in Gjilan make?",
         "A **5 kWp system** is about 12 solar panels on a family roof.\n\n"
         "**Two questions:** how many kWh per year, and how should the panels be installed?\n\n"
         "Answered with the math of this course on 19 years of real data.",
         week="Gazmend Halili · Mathematics for Machine Learning · Dr. Sc. Ekrem Alimi · "
              "Public University \"Kadri Zeka\", Gjilan", seconds=45),
    Step("19 years of real data",
         "Every hour 2005–2023 for Gjilan (42.46° N, 21.47° E): sunlight from EU satellites (PVGIS), "
         "weather from ERA5 (Open-Meteo). Bright = sunny day.",
         number="166,536 hours · 437 missing daylight hours found and repaired",
         figure="fig03_irradiation_heatmap.png", week="data", seconds=45),
    Step("Where is the sun?",
         "One trigonometric formula gives the sun's height α for every hour. Its derivative is zero at noon: "
         "the sun stops rising.",
         number="Noon height 71° on 21 June, 24° on 21 December",
         formula=r"\sin\alpha = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos h \qquad "
                 r"\frac{d\alpha}{dt} = 0 \text{ at noon}",
         week="weeks 1, 4–5: trigonometric functions, derivatives (chain rule)", live=live_sun, seconds=75),
    Step("When does the sun rise? Newton's method",
         "Sunrise is the zero of f(t) = sin α(t). Guess, follow the tangent to zero, repeat.",
         number="From t₀ = 6 h: sunrise 4.441 h solar time in 3 steps; correct digits double each step "
                "(bisection: about 32 steps)",
         formula=r"t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)}",
         figure="fig06_newton_convergence.png", week="week 6: Newton's method", seconds=60),
    Step("How much sunlight hits the panel?",
         "The light on a panel depends on the angle θ between the sunlight and the panel: a dot product of "
         "the unit vector to the sun S and the panel normal N. All 166,536 hours in one matrix product.",
         number="35° tilt vs flat: +70–79 % in Dec/Jan, −2 to −6 % in May–July",
         formula=r"\cos\theta = S \cdot N",
         figure="fig10_incidence_poa.png", week="first lecture: vectors", seconds=60),
    Step("From power to energy: integrals",
         "Energy is the area under the power curve. Tested on an exact integral (Fundamental Theorem): "
         "trapezoid and Simpson errors fall with orders 2 and 4. On real power curves sunrise makes kinks "
         "and Simpson loses its advantage, so the hourly trapezoid is enough.",
         number="6,700 kWh per year (5 kWp at 35°), 2.2 % from the official PVGIS estimate",
         formula=r"E = \int P(t)\,dt \qquad \text{trapezoid } \propto h^2 \qquad \text{Simpson } \propto h^4",
         figure="fig12_integration_error.png", week="weeks 8–9: integrals, numerical integration", seconds=75),
    Step("What is the best angle?",
         "Yearly energy for every tilt. The best angle is where the slope is zero; the curve bends down, "
         "so it is a maximum. The top is flat. Direction matters more: SE/SW roof −4 %, east/west −11 to −15 %.",
         number="Best: 30° facing south, +10.4 % vs flat; any south roof 22°–40° loses < 1 %",
         formula=r"\frac{dE}{d\beta} = 0 \quad\text{and}\quad \frac{d^2E}{d\beta^2} < 0 \;\Rightarrow\; \text{maximum}",
         week="weeks 4–7: critical points, concavity, optimization", live=live_tilt, seconds=90),
    Step("Can we predict a day? How often is it bad?",
         "Least squares on the weather (cloud, temperature, humidity, wind; no sunlight data) predicts daily "
         "energy on a year the model never saw. Bad day = less than 30 % of a clear day; bad days come in "
         "streaks (a Markov chain).",
         number="R² 0.83 · 21 % of all days are bad: 47 % in January, 2 % in July",
         formula=r"\min_b \sum (y - Xb)^2 \qquad P(\text{bad}) = \frac{\text{bad days}}{\text{all days}}",
         week="first lecture: regression, probability", live=live_bad_days, seconds=90),
    Step("Is it worth the money?",
         "Each year saves a bit less: panels age (d = 0.5 %/yr) and future money is worth less (r = 5 %). "
         "The savings form a geometric series.",
         number="At €860 per kWp: €4,300 system, €627 saved per year, pays back in 6.85 years (8.79 discounted), "
                "NPV €4,135",
         formula=r"F(n) = \frac{S}{1+r}\cdot\frac{1-q^n}{1-q}, \qquad q = \frac{1-d}{1+r}",
         week="weeks 8–9: geometric series", live=live_payback, seconds=75),
    Step("Can we trust it?",
         "**Limits:** satellite-modelled data, not a meter on a roof · simple sky model · no shading by trees "
         "or neighbours · prices and costs from news reports.",
         week="validation", live=live_checks, seconds=45),
    Step("The answer for a house in Gjilan",
         "A derivative equal to zero found the best angle, the second derivative proved it, and its flat top "
         "means facing south matters more than the exact angle.",
         live=live_answer, seconds=45),
    Step("Thank you", "**Questions?** Any step can be shown live in the Results and Math pages.", seconds=15),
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
    st.metric("Total", mmss(total), f"{mmss(total - plan_end)} vs plan {mmss(plan_end)} at end of step",
              delta_color="inverse")
    st.metric(f"Step {i + 1}", mmss(here), f"{mmss(here - STEPS[i].seconds)} vs budget {mmss(STEPS[i].seconds)}",
              delta_color="inverse")


def rehearsal_results() -> None:
    """Planned vs actual time per step (revisits add up); shown under the clock."""
    log = st.session_state.get(LOG) or []
    if not log:
        return
    spent = rehearsal_times(log, time.monotonic(), len(STEPS))
    with st.expander("Rehearsal results", expanded=st.session_state[KEY] == len(STEPS) - 1):
        st.dataframe({"Step": [f"{k + 1}. {s.title}" for k, s in enumerate(STEPS)],
                      "Plan": [mmss(s.seconds) for s in STEPS], "Actual": [mmss(x) for x in spent],
                      "Over": [mmss(x - s.seconds) for x, s in zip(spent, STEPS)]},
                     hide_index=True, key="p_results")
        st.caption(f"Total {mmss(sum(spent))} of {mmss(sum(s.seconds for s in STEPS))} planned. "
                   "Over on a step: cut a sentence there, do not speak faster.")


st.markdown(CSS, unsafe_allow_html=True)
sweep_inputs(next(iter(TARIFFS)))  # warm the ~3 s cache on opening the page, not live at step 9
if KEY not in st.session_state:  # first load: ?step=7 in the URL resumes at step 7 (e.g. after a restart)
    wanted = st.query_params.get("step", "1")
    st.session_state[KEY] = min(max(int(wanted) - 1, 0), len(STEPS) - 1) if wanted.isdigit() else 0
with st.sidebar:
    st.selectbox("Go to step", range(len(STEPS)), key=KEY, format_func=lambda i: f"{i + 1}. {STEPS[i].title}",
                 on_change=log_step)
    if st.toggle("Rehearsal timer", key=TIMER, on_change=start_timer,
                 help="Starts the clock at the current step. Off for the real talk (or collapse the sidebar)."):
        clock()
        rehearsal_results()
        st.button("Restart timer", on_click=start_timer, key="p_restart")

i = st.session_state[KEY]
step = STEPS[i]
back, bar, nxt = st.columns([1, 6, 1], vertical_alignment="bottom")  # on top: never below the fold
back.button("← Back", on_click=go, args=(-1,), disabled=i == 0, width="stretch", key="p_back")
bar.progress((i + 1) / len(STEPS), text=f"Step {i + 1} of {len(STEPS)}")
nxt.button("Next →", on_click=go, args=(1,), disabled=i == len(STEPS) - 1, width="stretch", key="p_next",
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
