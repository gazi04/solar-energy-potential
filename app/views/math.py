"""Math page: one interactive tab per course topic (formula → slider → live plot → interpretation).

Every number comes from the package (``sun``, ``derivatives``, ``energy``, ``optimize``, ``orientation``,
``model``, ``probability``); figures from ``plots.math_*``. Each tab is an ``st.fragment``, so moving a
slider re-runs only that tab.
"""

import numpy as np
import pandas as pd
import streamlit as st

import steps
from common import beta_fit_season, daily_dataset, day_label, load_summary, show, sign_table
from i18n import labels, lang, tr
from solar_gjilan import derivatives, energy, model, optimize, orientation, plots, probability, sun, taylor

def lang_sq() -> bool:
    return lang() == "sq"


def sections() -> dict[str, tuple[str, str, str, str]]:
    """Tab key → (tab label, title, syllabus label, milestone), in tab order; labels match the notebook headings."""
    return {
        "study": (tr("Function study", "Studimi i funksionit"),
                  tr("Function study: E(β) and its properties through the derivative",
                     "Studimi i funksionit: E(β) dhe vetitë e tij përmes derivatit"),
                  tr("weeks 2–7: curve sketching", "javët 2–7: studimi dhe skicimi i lakores"), "M3"),
        "derivatives": (tr("Derivatives", "Derivatet"), tr("Derivatives: rate of change of the sun elevation",
                                            "Derivatet: shpejtësia e ndryshimit të lartësisë së diellit"),
         tr("weeks 4–5", "javët 4–5"), "M1"),
        "differences": (tr("Differences", "Diferencat"), tr("Numerical differences: forward vs central",
                                             "Diferencat numerike: e përparme kundrejt qendrores"),
         tr("weeks 4–5", "javët 4–5"), "M1"),
        "newton": (tr("Newton", "Njutoni"), tr("Newton's method: sunrise", "Metoda e Njutonit: lindja e diellit"),
         tr("week 6", "java 6"), "M1"),
        "ftc": (tr("FTC", "TTK"), tr("Antiderivative and the Fundamental Theorem of Calculus",
                              "Primitivja dhe Teorema themelore e kalkulusit (TTK)"),
         tr("weeks 8–9", "javët 8–9"), "M2"),
        "rules": (tr("Trapezoid vs Simpson", "Trapezi kundrejt Simpsonit"),
         tr("Trapezoid vs Simpson", "Rregulli i trapezit kundrejt rregullit të Simpsonit"),
         tr("weeks 8–9", "javët 8–9"), "M2"),
        "optimization": (tr("Optimization", "Optimizimi"), tr("Optimization: best tilt and azimuth",
                                              "Optimizimi: pjerrësia dhe azimuti më i mirë"),
         tr("weeks 6–7 (+ weeks 4–6: partial derivatives)", "javët 6–7 (+ javët 4–6: derivatet e pjesshme)"),
         "M3, M4"),
        "regression": (tr("Regression + probability", "Regresioni + probabiliteti"),
         tr("Regression and probability", "Regresioni dhe probabiliteti"),
         tr("first-lecture topics", "temat e ligjëratës së parë"), "M3"),
        "taylor": (tr("Taylor", "Tejlori"), tr("Taylor polynomial of power near noon",
                                     "Polinomi i Tejlorit për fuqinë afër mesditës"),
         tr("week 6 + learning outcome: Taylor expansion", "java 6 + rezultat i të nxënit: zbërthimi i Tejlorit"),
         "M4"),
    }


def header(key: str) -> None:
    _, title, weeks, milestone = sections()[key]
    st.subheader(title)
    st.caption(tr(f"Syllabus {weeks} · {milestone} · Gjilan φ = 42.46° N",
                  f"Silabusi: {weeks} · {milestone} · Gjilan φ = 42.46° V"))


def day_slider(key: str, default: int = 172) -> int:
    n = st.slider(tr("Day of year", "Dita e vitit"), 1, 365, default, key=key,
                  help=tr("172 = 21 June, 355 = 21 December.", "172 = 21 qershor, 355 = 21 dhjetor."))
    st.caption(tr(f"Day {n} = {day_label(n)}", f"Dita {n} = {day_label(n)}"))
    return n


def property_table(study: dict) -> pd.DataFrame:
    """Every property of E(β) with its result and the reason."""
    p, star = study["points"], study["beta_star"]
    rows = [
        (tr("Domain", "Bashkësia e përkufizimit"), "[0°, 90°]", tr("flat roof to wall", "nga çatia e sheshtë te muri")),
        (tr("Continuity", "Vazhdueshmëria"), tr("continuous, smooth", "i vazhdueshëm, i lëmuar"),
         tr("sum of cosine, sine and a constant", "shumë e kosinusit, sinusit dhe një konstanteje")),
        (tr("Zeros", "Zerot"), tr("none", "nuk ka"),
         tr(f"the nearest are outside the domain ({study['zeros'][0]:.1f}°, {study['zeros'][1]:.1f}°)",
            f"më të afërtat janë jashtë bashkësisë së përkufizimit ({study['zeros'][0]:.1f}°, "
            f"{study['zeros'][1]:.1f}°)")),
        (tr("Sign", "Shenja"), "E > 0", tr("cos β ≥ 0, sin β ≥ 0 and A, B, C > 0", "cos β ≥ 0, sin β ≥ 0 dhe A, B, C > 0")),
        (tr("Derivative", "Derivati"), "E′ = −A sin β + B cos β",
         tr("(cos β)′ = −sin β, (sin β)′ = cos β", "(cos β)′ = −sin β, (sin β)′ = cos β")),
        (tr("Critical point", "Pika kritike"), f"β* = {star:.1f}°",
         tr(f"E′ = 0 ⇔ tan β = B/A = {study['tan_star']:.3f}, only once",
            f"E′ = 0 ⇔ tan β = B/A = {study['tan_star']:.3f}, vetëm një herë")),
        (tr("Monotonicity", "Monotonia"),
         tr(f"increasing on (0°, {star:.1f}°), decreasing on ({star:.1f}°, 90°)",
            f"rritës në (0°, {star:.1f}°), zbritës në ({star:.1f}°, 90°)"),
         tr("E′ > 0 before β*, E′ < 0 after it", "E′ > 0 para β*, E′ < 0 pas tij")),
        (tr("Maximum", "Maksimumi"), f"E({star:.1f}°) = {p['e'][1]:,.0f} kWh",
         tr("E rises up to β* and falls after it: global", "E rritet deri te β* dhe pastaj zbret: global")),
        (tr("Minimum", "Minimumi"), f"E({study['min']['tilt']:.0f}°) = {study['min']['kwh']:,.0f} kWh",
         tr(f"no other critical point, so an endpoint; E(0°) = {p['e'][0]:,.0f} is higher",
            f"s'ka pikë tjetër kritike, pra në skaj; E(0°) = {p['e'][0]:,.0f} është më e lartë")),
        (tr("Concavity", "Konkaviteti"), tr("concave everywhere", "konkav kudo"),
         tr("E″ = −A cos β − B sin β < 0", "E″ = −A cos β − B sin β < 0")),
        (tr("Inflection", "Pika e infleksionit"), tr("none", "nuk ka"),
         tr(f"E″ = 0 first at β* + 90° = {study['inflections'][1]:.1f}°, outside the domain",
            f"E″ = 0 së pari në β* + 90° = {study['inflections'][1]:.1f}°, jashtë bashkësisë së përkufizimit")),
    ]
    names = [tr("Property", "Vetia"), tr("Result", "Rezultati"), tr("Why", "Pse")]
    return pd.DataFrame(rows, columns=names).set_index(names[0])


@st.fragment
def tab_study() -> None:
    header("study")
    opt = load_summary("optimize")
    abc, best = opt["closed_form_year"], opt["best"]
    tilts, kwh = np.asarray(opt["grid"]["tilt"], dtype=float), np.asarray(opt["grid"]["kwh"], dtype=float)
    study = optimize.function_study(abc)
    st.latex(r"E(\beta) = A\cos\beta + B\sin\beta + C,\qquad E'(\beta) = -A\sin\beta + B\cos\beta,\qquad "
             r"E''(\beta) = -A\cos\beta - B\sin\beta")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        beta = st.slider(tr("Tilt β (°)", "Pjerrësia β (°)"), 0.0, 90.0, 10.0, step=0.5, key="s_tilt", format="%.1f",
                         help=tr("0° = flat roof, 90° = wall.", "0° = çati e sheshtë, 90° = mur."))
        d = optimize.tilt_steps(abc, tilts, kwh, beta)
        st.metric(tr("E(β): yearly energy", "E(β): energjia vjetore"), f"{d['e_cf']:,.0f} kWh")
        st.metric(tr("E′(β): slope", "E′(β): derivati i parë"), f"{d['d1_cf']:+.2f} kWh/°")
        st.metric(tr("E″(β): bending", "E″(β): derivati i dytë"), f"{d['d2_cf']:+.3f} kWh/°²")
        st.caption(tr(f"Values of the formula (5 kWp, south, 25 °C). The hour-by-hour data gives the maximum at "
                      f"{best['grid_tilt']:.0f}°, {best['grid_kwh']:,.0f} kWh, and the same behaviour on a 1° grid.",
                      f"Vlerat e formulës (5 kWp, jug, 25 °C). Të dhënat orë pas ore japin maksimumin në "
                      f"{best['grid_tilt']:.0f}°, {best['grid_kwh']:,.0f} kWh, dhe të njëjtën sjellje në rrjetën 1°."))
    with c2:
        show(plots.function_study(opt, beta))
    slope, star = d["d1_cf"], study["beta_star"]
    if abs(beta - star) <= 0.25:  # half a slider step: the closest the slider gets to β*
        st.success(tr(f"E′({beta:g}°) = {slope:+.2f} ≈ 0: practically at the **maximum** (β* = {star:.2f}°). E″ < 0 "
                      "confirms that it is a maximum.",
                      f"E′({beta:g}°) = {slope:+.2f} ≈ 0: praktikisht në **maksimum** (β* = {star:.2f}°). E″ < 0 "
                      "e vërteton që është maksimum."))
    elif slope > 0:
        st.success(tr(f"E′({beta:g}°) = {slope:+.1f} > 0: E is **increasing** here, more tilt gives more energy. "
                      "E″ < 0: concave, so the gain gets smaller with every degree.",
                      f"E′({beta:g}°) = {slope:+.1f} > 0: E është **rritës** këtu, më shumë pjerrësi jep më shumë "
                      "energji. E″ < 0: konkav, prandaj fitimi zvogëlohet me çdo gradë."))
    else:
        st.success(tr(f"E′({beta:g}°) = {slope:+.1f} < 0: E is **decreasing** here, more tilt gives less energy. "
                      "E″ < 0: concave, so the loss grows with every degree.",
                      f"E′({beta:g}°) = {slope:+.1f} < 0: E është **zbritës** këtu, më shumë pjerrësi jep më pak "
                      "energji. E″ < 0: konkav, prandaj humbja rritet me çdo gradë."))
    st.markdown(tr("**Sign table**", "**Tabela e shenjave**"))
    st.table(sign_table(study))
    st.markdown(tr("**All properties**", "**Të gjitha vetitë**"))
    st.table(property_table(study))
    steps.function_study(beta, d, study)


@st.fragment
def tab_derivatives() -> None:
    header("derivatives")
    st.latex(r"\sin\alpha = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos h,\qquad h = 15^\circ\,(t-12)")
    st.latex(r"\cos\alpha\,\frac{d\alpha}{dt} = -\cos\varphi\cos\delta\sin h\,\frac{dh}{dt}"
             r"\;\Rightarrow\;\frac{d\alpha}{dt} = -\frac{\cos\varphi\cos\delta\sin h}{\cos\alpha}\cdot\frac{\pi}{12}")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("d_day")
        t = st.slider(tr("Solar time t (h)", "Koha diellore t (h)"), 0.0, 24.0, 9.0, step=0.25, key="d_t")
        d = derivatives.elevation_steps(n, t)
        rate = d["rate_deg"]
        st.metric(tr("Elevation α", "Lartësia α"), f"{d['alpha_deg']:.1f}°")
        st.metric(tr("dα/dt (chain rule)", "dα/dt (rregulli i zinxhirit)"), f"{rate:+.2f} °/h")
    with c2:
        show(plots.math_elevation(n, t))
    noon = float(sun.elevation_formula(n, 12.0))
    if lang_sq():
        move = "po ngjitet" if rate > 0 else "po zbret" if rate < 0 else "është në pikën më të lartë"
        st.success(f"Dielli {move} me {abs(rate):.1f}° në orë. Në mesditën diellore dα/dt = 0: maksimumi, "
                   f"α = {noon:.1f}°.")
    else:
        st.success(f"The sun is {'rising' if rate > 0 else 'sinking' if rate < 0 else 'at its highest'} at "
                   f"{abs(rate):.1f}° per hour. At solar noon dα/dt = 0: the maximum, α = {noon:.1f}°.")
    steps.derivatives(n, t, d)


@st.fragment
def tab_differences() -> None:
    header("differences")
    st.latex(rf"\text{{{tr('forward', 'e përparme')}: }}" r"\frac{f(t+\Delta t)-f(t)}{\Delta t} = f'(t) + "
             r"\tfrac{f''(t)}{2}\Delta t + \dots"
             rf"\qquad \text{{{tr('central', 'qendrore')}: }}" r"\frac{f(t+\Delta t)-f(t-\Delta t)}{2\Delta t} = "
             r"f'(t) + \tfrac{f'''(t)}{6}\Delta t^2 + \dots")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("x_day")
        t = st.slider(tr("Solar time t (h)", "Koha diellore t (h)"), 6.0, 18.0, 10.5, step=0.25, key="x_t")
        dt_min = st.select_slider(tr("Step Δt (min)", "Hapi Δt (min)"), [1, 2, 5, 10, 15, 20, 30, 45, 60], value=30,
                                  key="x_dt")
        d = derivatives.difference_steps(n, t, dt_min)
        exact, fwd, cen = d["exact"], d["forward"], d["central"]
        err = tr("error", "gabimi")
        st.metric(tr("Exact dα/dt", "dα/dt e saktë"), f"{exact:+.4f} °/h")
        st.metric(tr("Forward", "E përparme"), f"{fwd:+.4f} °/h", f"{err} {fwd - exact:+.4f}", delta_color="off")
        st.metric(tr("Central", "Qendrore"), f"{cen:+.4f} °/h", f"{err} {cen - exact:+.4f}", delta_color="off")
    with c2:
        show(plots.math_differences(n, t, dt_min))
    st.success(tr("Halving Δt halves the forward error (O(Δt)) but quarters the central error (O(Δt²)): "
                  "the f″ terms cancel in the central formula.",
                  "Përgjysmimi i Δt e përgjysmon gabimin e diferencës së përparme (O(Δt)), por e zvogëlon katër "
                  "herë gabimin e qendrores (O(Δt²)): kufizat me f″ thjeshtohen në formulën qendrore."))
    steps.differences(n, t, dt_min, d)


@st.fragment
def tab_newton() -> None:
    header("newton")
    st.latex(r"f(t) = \sin\alpha(t) - \sin\alpha_0,\qquad t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)},\qquad "
             r"f'(t) = -\cos\varphi\cos\delta\sin h\cdot\frac{\pi}{12}")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("n_day")
        t0 = st.slider(tr("Start t₀ (h)", "Fillimi t₀ (h)"), *sun.NEWTON_T0_RANGE, 6.0, step=0.5, key="n_t0",
                       help=tr("From 2.5–9.5 h Newton finds today's sunrise on every day of the year. Closer to "
                               "midnight or noon f′ ≈ 0, the first step is huge and Newton lands on another day's "
                               "root.",
                               "Nga 2.5–9.5 h Njutoni gjen lindjen e sotme të diellit në çdo ditë të vitit. Më afër "
                               "mesnatës ose mesditës f′ ≈ 0, hapi i parë është shumë i madh dhe Njutoni përfundon "
                               "te rrënja e një dite tjetër."))
        kinds = ["geometric (α₀ = 0°)", "apparent (α₀ = −0.833°)"]
        kind = st.radio(tr("Sunrise", "Lindja e diellit"), kinds, key="n_kind",
                        format_func=labels(kinds, lambda k: tr(k, k.replace("geometric", "gjeometrike")
                                                                .replace("apparent", "e dukshme"))))
        alpha0 = 0.0 if kind.startswith("geometric") else -0.8333
        root, table = sun.newton_steps(n, t0, alpha0)
        terms = sun.sunrise_terms(n, alpha0)
        exact = terms["t_exact"]
        st.metric(tr("Newton root", "Rrënja e Njutonit"), f"{root:.4f} h",
                  f"{len(table) - 1} {tr('iterations', 'iteracione')}", delta_color="off")
        st.metric(tr("Exact (closed form, step 8)", "E saktë (formulë e mbyllur, hapi 8)"), f"{exact:.4f} h")
    with c2:
        show(plots.math_newton(n, table, alpha0))
    step_col = tr("step −f/f′ (h)", "hapi −f/f′ (h)")
    err_col = tr("e_k = |t_k − root|", "e_k = |t_k − rrënja|")
    st.dataframe(table.rename(columns={"t_k": "t_k (h)", "h_deg": "h (°)", "f": "f(t_k)", "fprime": "f′(t_k) (1/h)",
                                       "step": step_col, "error": err_col, "ratio": "e_k+1 / e_k²"}),
                 hide_index=True, width="content",
                 column_config={c: st.column_config.NumberColumn(format="%.3e")
                                for c in ("f(t_k)", step_col, err_col, "e_k+1 / e_k²")}
                 | {"t_k (h)": st.column_config.NumberColumn(format="%.10f"),
                    "h (°)": st.column_config.NumberColumn(format="%.4f"),
                    "f′(t_k) (1/h)": st.column_config.NumberColumn(format="%.6f")})
    if 0 <= root <= 12:
        st.success(tr(f"Sunrise at {root:.2f} h solar time ({int(root)}:{round(60 * (root % 1)):02d}). Near the "
                      "root the error is roughly squared each step (quadratic convergence).",
                      f"Lindja e diellit në {root:.2f} h kohë diellore ({int(root)}:{round(60 * (root % 1)):02d}). "
                      "Afër rrënjës gabimi afërsisht ngrihet në katror në çdo hap (konvergjencë kuadratike)."))
    else:
        st.warning(tr(f"Converged to t = {root:.2f} h: a root of the periodic function, not today's sunrise. "
                      "Near noon the tangent is almost flat, so the first step jumps far away. Start closer to "
                      "sunrise.",
                      f"Konvergjoi në t = {root:.2f} h: një rrënjë e funksionit periodik, jo lindja e sotme e diellit. "
                      "Afër mesditës tangjentja është pothuajse horizontale, prandaj hapi i parë kërcen shumë larg. "
                      "Fillo më afër lindjes së diellit."))
    steps.newton(n, t0, alpha0, root, table, terms)


@st.fragment
def tab_ftc() -> None:
    header("ftc")
    st.latex(r"H_0 = \int_{t_{sr}}^{t_{ss}} I_0\sin\alpha(t)\,dt = \frac{24}{\pi}\,I_0\left(\cos\varphi\cos\delta"
             r"\sin\omega_s + \omega_s\sin\varphi\sin\delta\right),\qquad \cos\omega_s = -\tan\varphi\tan\delta")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("f_day")
        d = energy.h0_steps(n)
        st.metric(tr("H0 exact (antiderivative)", "H0 e saktë (primitivja)"), f"{d['exact'] / 1000:.4f} kWh/m²")
        st.metric(tr("H0 numeric (scipy quad)", "H0 numerike (scipy quad)"), f"{d['quad'] / 1000:.4f} kWh/m²",
                  f"{tr('diff', 'dallimi')} {d['quad'] - d['exact']:+.1e} Wh/m²", delta_color="off")
        st.metric(tr("Day length", "Gjatësia e ditës"), f"{d['day_length']:.2f} h")
    with c2:
        show(plots.math_ftc(n))
    ratio = energy.h0_exact(172) / energy.h0_exact(355)
    st.success(tr(f"Area under the curve = energy per m² above the atmosphere. Antiderivative and numeric value "
                  f"agree. 21 June gets {ratio:.1f}× the energy of 21 December (higher sun and longer day).",
                  f"Sipërfaqja nën lakore = energjia për m² mbi atmosferë. Primitivja dhe vlera numerike përputhen. "
                  f"21 qershori merr {ratio:.1f}× energjinë e 21 dhjetorit (diell më i lartë dhe ditë më e gjatë)."))
    other = 355 if d["delta_deg"] >= 0 else 172  # compare summer half with 21 Dec, winter half with 21 Jun
    steps.ftc(n, d, other, energy.h0_steps(other))


@st.fragment
def tab_rules() -> None:
    header("rules")
    st.latex(r"T_n = h\left[\tfrac{y_0}{2} + y_1 + \dots + y_{n-1} + \tfrac{y_n}{2}\right],\qquad "
             r"S_n = \tfrac{h}{3}\left[y_0 + 4y_1 + 2y_2 + \dots + 4y_{n-1} + y_n\right]")
    st.latex(r"|E_T| \le \tfrac{(b-a)h^2}{12}\max|f''|,\qquad |E_S| \le \tfrac{(b-a)h^4}{180}\max|f^{(4)}|")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("r_day")
        intervals = st.slider(tr("Intervals n (even)", "Intervalet n (çift)"), 2, 64, 6, step=2, key="r_n")
        parts = {"sunrise → sunset": "lindja → perëndimi", "sunrise → noon": "lindja → mesdita"}
        part = st.radio(tr("Interval", "Intervali"), list(parts), key="r_part",
                        format_func=labels(parts, lambda k: tr(k, parts[k])))
        half = part.endswith("noon")
        d = energy.rule_steps(n, intervals, half)
        st.metric(tr("Exact", "E saktë"), f"{d['exact']:,.1f} Wh/m²")
        for col, lab in (("riemann", tr("Riemann error", "Gabimi i Rimanit")),
                         ("trapezoid", tr("Trapezoid error", "Gabimi i trapezit")),
                         ("simpson", tr("Simpson error", "Gabimi i Simpsonit"))):
            st.metric(lab, f"{abs(d[f'err_{col}']):.2e} Wh/m²")
    with c2:
        show(plots.math_rules(n, intervals, half))
    if half:
        st.success(tr("Up to noon the end value is not 0: errors fall like h (Riemann), h² (trapezoid), h⁴ "
                      "(Simpson). Doubling n divides the Simpson error by 16.",
                      "Deri në mesditë vlera në fund nuk është 0: gabimet bien si h (Riman), h² (trapezi), h⁴ "
                      "(Simpson). Dyfishimi i n e pjesëton gabimin e Simpsonit me 16."))
    else:
        st.success(tr("Over the whole day the curve is 0 at both ends, so left Riemann = trapezoid (same sum). "
                      "Simpson still wins: h⁴ instead of h².",
                      "Për gjithë ditën lakorja është 0 në të dy skajet, prandaj Rimani i majtë = trapezi (e njëjta "
                      "shumë). Simpsoni prapë fiton: h⁴ në vend të h²."))
    steps.rules(n, intervals, half, d)


@st.fragment
def tab_optimization() -> None:
    header("optimization")
    opt, ori = load_summary("optimize"), load_summary("orientation")
    st.latex(r"\max_{0^\circ\le\beta\le 90^\circ} E(\beta):\qquad E'(\beta) = 0,\quad E''(\beta) < 0,\qquad "
             r"\beta_{k+1} = \beta_k - \frac{E'(\beta_k)}{E''(\beta_k)}")
    tilts, kwh = np.asarray(opt["grid"]["tilt"], dtype=float), np.asarray(opt["grid"]["kwh"], dtype=float)
    abc = opt["closed_form_year"]
    c1, c2 = st.columns([1, 2.6])
    with c1:
        beta = st.slider(tr("Tilt β (°)", "Pjerrësia β (°)"), 0, 90, 45, key="o_beta")
        d = optimize.tilt_steps(abc, tilts, kwh, beta)
        slope, curv = d["d1_grid"], d["d2_grid"]
        st.metric("E(β)", f"{d['e_grid']:,.0f} kWh")
        st.metric("E′(β)", f"{slope:+.2f} kWh/°")
        st.metric("E″(β)", f"{curv:+.3f} kWh/°²")
        st.metric(tr("Closed form β* = atan(B/A)", "Formula e mbyllur β* = atan(B/A)"), f"{abc['beta_star']:.1f}°")
    with c2:
        show(plots.math_tilt(tilts, kwh, abc, beta))
    if lang_sq():
        move = "rrite" if slope > 0.05 else "zvogëloje" if slope < -0.05 else "mbaje"
        st.success(f"E′({beta}°) = {slope:+.1f} kWh/°: {move} pjerrësinë. E′ = 0 në {opt['best']['brent_tilt']:.1f}° "
                   "(Brent), dhe aty E″ < 0, pra është maksimum.")
    else:
        move = "increase" if slope > 0.05 else "decrease" if slope < -0.05 else "keep"
        st.success(f"E′({beta}°) = {slope:+.1f} kWh/°: {move} the tilt. E′ = 0 at {opt['best']['brent_tilt']:.1f}° "
                   "(Brent), and E″ < 0 there, so it is a maximum.")
    steps.optimization_1d(beta, d, opt["best"])

    st.markdown(tr("**Two variables: tilt β and azimuth γ** (free-standing, with temperature, M4)",
                   "**Dy ndryshore: pjerrësia β dhe azimuti γ** (mbajtëse e lirë, me temperaturë, M4)"))
    st.latex(r"\nabla E = \left(\frac{\partial E}{\partial\beta},\,\frac{\partial E}{\partial\gamma}\right),\qquad "
             r"\nabla E = 0,\quad D = E_{\beta\beta}E_{\gamma\gamma} - E_{\beta\gamma}^2 > 0,\quad E_{\beta\beta} < 0")
    m = ori["mountings"][ori["headline"]]
    best = m["best"]
    grid = np.asarray(m["grid_kwh"], dtype=float)
    t2, a2 = np.asarray(ori["tilts"], dtype=float), np.asarray(ori["azimuths"], dtype=float)
    c3, c4 = st.columns([1, 2.6])
    with c3:
        bt = st.slider(tr("Tilt β (°)", "Pjerrësia β (°)"), 0, 80, 50, step=2, key="o_bt")
        az = st.slider(tr("Azimuth γ (°)", "Azimuti γ (°)"), 60, 300, 120, step=5, key="o_az")
        p = orientation.point_steps(grid, t2, a2, best, bt, az)
        st.metric("∂E/∂β", f"{p['d_beta']:+.2f} kWh/°")
        st.metric("∂E/∂γ", f"{p['d_gamma']:+.2f} kWh/°")
        h = np.asarray(best["hessian_kwh_per_deg2"], dtype=float)
        st.caption(tr(f"At the maximum: Hessian diag ({h[0, 0]:.2f}, {h[1, 1]:.2f}) kWh/°², D = {best['det_D']:.2f} > 0.",
                      f"Në maksimum: diagonalja e Hesianit ({h[0, 0]:.2f}, {h[1, 1]:.2f}) kWh/°², "
                      f"D = {best['det_D']:.2f} > 0."))
    with c4:
        show(plots.math_gradient(grid, t2, a2, (bt, az), (best["tilt"], best["azimuth"])))
    st.success(tr(f"The gradient points uphill, toward the maximum at {best['tilt']:.1f}° tilt, "
                  f"{best['azimuth']:.1f}° (south). There ∇E = 0 and D > 0 with E_ββ < 0: a maximum.",
                  f"Gradienti drejtohet përpjetë, drejt maksimumit në pjerrësi {best['tilt']:.1f}°, "
                  f"{best['azimuth']:.1f}° (jug). Aty ∇E = 0 dhe D > 0 me E_ββ < 0: maksimum."))
    steps.optimization_2d(p, best)


@st.fragment
def tab_regression() -> None:
    header("regression")
    ds = daily_dataset()
    train, test = model.split(ds)
    x, y = train["cloud_era5_day"].to_numpy(dtype=float), train["kwh"].to_numpy(dtype=float)
    ls = model.simple_regression(x, y)
    st.markdown(tr("**Least squares** (daily kWh at 35° from ERA5 cloud cover; no radiation as input)",
                   "**Katrorët më të vegjël** (kWh ditore në 35° nga mbulimi me re ERA5; pa rrezatimin si variabël hyrëse)"))
    st.latex(r"\mathrm{SSE}(a,b) = \sum_i (y_i - a - b x_i)^2,\qquad a = \bar y - b\bar x \;\Rightarrow\; "
             r"\mathrm{SSE}(b) = S_{yy} - 2bS_{xy} + b^2S_{xx},\qquad b^* = \frac{S_{xy}}{S_{xx}}")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        b = st.slider(tr("Slope b (kWh per % cloud)", "Koeficienti këndor b (kWh për % re)"), -0.6, 0.2, 0.0,
                      step=0.005, key="g_b")
        rd = model.regression_steps(x, y, b, test["cloud_era5_day"], test["kwh"])
        mse, mse_min = rd["mse"], rd["mse_min"]
        st.metric(tr("Your MSE", "MSE juaj"), f"{mse:.1f} kWh²",
                  f"{mse - mse_min:+.1f} {tr('vs minimum', 'ndaj minimumit')}", delta_color="inverse")
        st.metric(tr("Least squares b*", "b* e katrorëve më të vegjël"), f"{ls['slope']:.4f}",
                  f"a = {ls['intercept']:.2f} kWh", delta_color="off")
        st.metric("R² (train)", f"{1 - mse_min / float(np.var(y)):.2f}")
    with c2:
        show(plots.math_regression(x, y, b))
    st.success(tr(f"Each 10 % more cloud → {10 * ls['slope']:+.1f} kWh per day. The minimum of the parabola is "
                  "where dSSE/db = 0; cloud cover alone explains about half the variance.",
                  f"Çdo 10 % re më shumë → {10 * ls['slope']:+.1f} kWh në ditë. Minimumi i parabolës është aty ku "
                  "dSSE/db = 0; vetëm mbulimi me re shpjegon rreth gjysmën e variancës."))
    steps.regression(b, rd)

    st.markdown(tr("**Probability: how often is a day bad?** (clearness ratio r = kWh / calibrated clear-sky kWh)",
                   "**Probabiliteti: sa shpesh është një ditë e keqe?** (raporti i kthjelltësisë r = kWh / kWh me "
                   "qiell të kthjellët të kalibruar)"))
    st.latex(r"f(r) = \frac{r^{a-1}(1-r)^{b-1}}{B(a,b)},\qquad "
             rf"P(\text{{{tr('bad', 'e keqe')}}}) = P(r < r_0) = \int_0^{{r_0}} f(r)\,dr")
    c3, c4 = st.columns([1, 2.6])
    with c3:
        season = st.radio(tr("Season", "Stina"), ["DJF", "MAM", "JJA", "SON"], horizontal=True, key="g_season",
                          help=tr("DJF = Dec–Feb, MAM = Mar–May, JJA = Jun–Aug, SON = Sep–Nov.",
                                  "DJF = dhj–shk (dimri), MAM = mar–maj (pranvera), JJA = qer–gush (vera), "
                                  "SON = sht–nën (vjeshta)."))
        r0 = st.slider(tr("Bad-day threshold r₀", "Pragu i ditës së keqe r₀"), 0.10, 0.60, 0.30, step=0.05,
                       key="g_r0")
        r = ds.loc[ds["season"] == season, "r"].to_numpy(dtype=float)
        fit = beta_fit_season(season)
        pb = probability.beta_steps(r, r0, fit)
        p_emp, p_fit = pb["p_emp"], pb["p_fit"]
        st.metric(tr("P(bad), days counted", "P(e keqe), ditë të numëruara"), f"{100 * p_emp:.1f} %")
        st.metric(tr("P(bad), beta CDF", "P(e keqe), CDF beta"), f"{100 * p_fit:.1f} %",
                  f"{tr('KS distance', 'distanca KS')} {fit['ks_d']:.3f}", delta_color="off")
    with c4:
        show(plots.math_beta(r, fit, r0))
    st.success(tr(f"In {season}, {100 * p_emp:.0f} % of days give less than {100 * r0:.0f} % of the clear-sky "
                  f"energy (about {p_emp * 30:.0f} days a month). The beta fit (MLE) says {100 * p_fit:.0f} %.",
                  f"Në {season}, {100 * p_emp:.0f} % e ditëve japin më pak se {100 * r0:.0f} % të energjisë me qiell "
                  f"të kthjellët (rreth {p_emp * 30:.0f} ditë në muaj). Përshtatja beta (MLE) jep {100 * p_fit:.0f} %."))
    steps.beta(season, r0, pb)


@st.fragment
def tab_taylor() -> None:
    header("taylor")
    st.latex(r"P(s) \approx P(0) + P'(0)\,s + \tfrac{P''(0)}{2!}s^2 + \tfrac{P^{(3)}(0)}{3!}s^3 + "
             r"\tfrac{P^{(4)}(0)}{4!}s^4,\qquad s = \text{" + tr("hours from solar noon", "orë nga mesdita diellore")
             + "}")
    st.latex(r"\cos h = 1 - \tfrac{h^2}{2!} + \tfrac{h^4}{4!} - \dots,\qquad |R_2| \le \tfrac{h^4}{4!},"
             r"\qquad \int_{-s_0}^{s_0}\left(P_0 - \tfrac{|P''|}{2}s^2\right)ds = \tfrac43 P_0 s_0")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("t_day")
        order = st.radio(tr("Order", "Rendi"), [2, 4], horizontal=True, key="t_order")
        half = st.slider(tr("Window ± (h)", "Dritarja ± (h)"), 1.0, 6.0, 3.0, step=0.5, key="t_half")
        date = (pd.Timestamp("2023-01-01") + pd.Timedelta(days=n - 1)).strftime("%Y-%m-%d")
        d = taylor.step_numbers(date, order, half)
        st.metric(tr("P(0) at solar noon", "P(0) në mesditën diellore"), f"{d['p0']:,.0f} W",
                  f"P′ = {d['p1']:+.1f} W/h", delta_color="off")
        st.metric("P″(0)", f"{d['p2']:.1f} W/h²")
        st.metric(tr(f"Max error within ±{half:g} h", f"Gabimi maksimal brenda ±{half:g} h"),
                  f"{100 * d['err']:.2f} % {tr('of', 'e')} P(0)")
        st.metric(tr("Parabola area vs true day", "Sipërfaqja e parabolës ndaj ditës së vërtetë"),
                  f"{d['parabola_kwh']:.1f} {tr('vs', 'ndaj')} {d['true_kwh']:.1f} kWh",
                  f"{100 * d['parabola_kwh'] / d['true_kwh']:.1f} %", delta_color="off")
    with c2:
        show(plots.math_taylor(date, order, half))
    st.success(tr(f"P′(0) ≈ 0 and P″(0) < 0: noon is the maximum and the curve is a downward parabola there. The "
                  f"order-{order} polynomial stays within 1 % for ±{d['window1']:.1f} h. Near sunrise/sunset power has "
                  "a kink, which no polynomial follows.",
                  f"P′(0) ≈ 0 dhe P″(0) < 0: mesdita është maksimumi dhe aty lakorja është një parabolë me degë poshtë. "
                  f"Polinomi i rendit {order} mbetet brenda 1 % për ±{d['window1']:.1f} h. Afër lindjes/perëndimit "
                  "fuqia ka një thyerje, të cilën asnjë polinom nuk e ndjek."))
    steps.taylor_steps(n, order, half, d, load_summary("taylor")["year"])


st.title(tr("Math", "Matematika"))
st.write(tr("Each tab: formula → slider → live plot → one-line interpretation. Numbers are computed by the package.",
            "Çdo skedë: formula → rrëshqitësi → grafiku që përditësohet → interpretimi në një rresht. Numrat i llogarit "
            "paketa."))
TABS = {"study": tab_study, "derivatives": tab_derivatives, "differences": tab_differences, "newton": tab_newton,
        "ftc": tab_ftc, "rules": tab_rules, "optimization": tab_optimization, "regression": tab_regression,
        "taylor": tab_taylor}
info = sections()
for tab, key in zip(st.tabs([info[k][0] for k in info]), info):
    with tab:
        TABS[key]()
