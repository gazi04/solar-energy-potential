"""Step-by-step explanations for the Math page: one function per tab, drawn inside a collapsed expander.

Formatting only: every number comes from the package (here ``sun.newton_steps``, ``sun.sunrise_terms``,
``sun.to_clock``) and is written into the text, so the steps change with the sliders. Text is in English or
Albanian (``tr(en, sq)``, see ``i18n``); formulas and numbers are shared.
"""

import math
import re
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from common import day_label
from i18n import lang, tr
from solar_gjilan import config as cfg
from solar_gjilan import sun


def _sci(x: float, digits: int = 2) -> str:
    """LaTeX number: 0.26867 stays plain, 1.02e-04 becomes 1.02 \\cdot 10^{-4}."""
    if x == 0 or 1e-3 <= abs(x) < 1e4:
        return f"{x:.6g}"
    mant, exp = f"{x:.{digits}e}".split("e")
    return rf"{mant}\cdot 10^{{{int(exp)}}}"


def _err(x: float) -> str:
    """Signed LaTeX number: 4 decimals from 0.01 up, scientific below (small errors stay readable)."""
    if abs(x) >= 0.01 or x == 0:
        return f"{x:+.4f}"
    return ("+" if x > 0 else "-") + _sci(abs(x))


def _latex(text: str) -> None:
    """st.latex with thousands commas written as {,}: in math mode a bare comma adds a space after it."""
    st.latex(re.sub(r"(?<=\d),(?=\d{3})", "{,}", text))


def _follow(what: str = "sliders") -> str:
    """Expander suffix: "(numbers follow the sliders)"."""
    sq = {"sliders": "rrëshqitësit", "slider": "rrëshqitësin", "inputs": "hyrjet"}[what]
    return tr(f"(numbers follow the {what})", f"(numrat ndjekin {sq})")


def newton(n: int, t0: float, alpha0: float, root: float, table: pd.DataFrame, terms: dict[str, float]) -> None:
    """Newton's method for sunrise, steps 1–10 with the numbers of the current sliders."""
    A, B, sin_a0, C = terms["A"], terms["B"], terms["sin_a0"], terms["C"]
    r0 = table.iloc[0]
    f0, fp0, step0 = float(r0["f"]), float(r0["fprime"]), float(r0["step"])
    t1 = t0 + step0
    good = 0 <= root <= 12
    a0_txt = r"0^\circ" if alpha0 == 0 else r"-0.833^\circ"
    a0_term = "" if sin_a0 == 0 else rf" + {abs(sin_a0):.5f}"  # -sin(alpha0) > 0 for alpha0 < 0

    with st.expander(tr("Step by step: how Newton's method finds sunrise ",
                        "Hap pas hapi: si e gjen metoda e Njutonit lindjen e diellit ") + _follow()):
        st.markdown(tr(f"**1. The problem.** Sunrise is the solar time $t$ at which the sun elevation $\\alpha(t)$ "
                       f"reaches $\\alpha_0 = {a0_txt}$. ",
                       f"**1. Problemi.** Lindja e diellit është koha diellore $t$ kur lartësia e diellit "
                       f"$\\alpha(t)$ arrin $\\alpha_0 = {a0_txt}$. ")
                    + (tr("Geometric sunrise: the centre of the sun on the mathematical horizon.",
                          "Lindja gjeometrike: qendra e diellit në horizontin matematik.")
                       if alpha0 == 0 else
                       tr("Apparent sunrise: $-0.833^\\circ = 34'$ (atmospheric refraction lifts the image) "
                          "$+\\;16'$ (radius of the sun: its upper edge appears first).",
                          "Lindja e dukshme: $-0.833^\\circ = 34'$ (përthyerja atmosferike e ngre figurën) "
                          "$+\\;16'$ (rrezja e diellit: skaji i sipërm duket i pari).")))

        st.markdown(tr(f"**2. Write it as a root problem $f(t) = 0$.** Gjilan $\\varphi = {cfg.LAT}^\\circ$, "
                       f"{day_label(n)} (day {n}): declination $\\delta = {terms['delta_deg']:.3f}^\\circ$ "
                       "(Spencer 1971). The hour angle turns $15^\\circ$ per hour, $0$ at solar noon.",
                       f"**2. Shkruaje si problem rrënje $f(t) = 0$.** Gjilan $\\varphi = {cfg.LAT}^\\circ$, "
                       f"{day_label(n)} (dita {n}): deklinacioni $\\delta = {terms['delta_deg']:.3f}^\\circ$ "
                       "(Spencer 1971). Këndi orar rrotullohet $15^\\circ$ në orë, $0$ në mesditën diellore."))
        st.latex(r"f(t) = \underbrace{\sin\varphi\sin\delta}_{A} + \underbrace{\cos\varphi\cos\delta}_{B}\cos h"
                 r" - \sin\alpha_0,\qquad h = 15^\circ\,(t-12)")
        st.latex(rf"A = {A:.5f},\quad B = {B:.5f},\quad \sin\alpha_0 = {sin_a0:.5f}"
                 rf"\;\Rightarrow\; f(t) = {A:.5f} + {B:.5f}\cos h{a0_term}")

        st.markdown(tr("**3. Derivative with the chain rule.** $\\sin\\alpha_0$ is a constant (derivative $0$); "
                       "$\\cos h$ gives $-\\sin h$, times the inner derivative $dh/dt = 15^\\circ/\\text{h} = "
                       "\\pi/12$ rad/h (radians, because $(\\cos x)' = -\\sin x$ holds only for $x$ in radians).",
                       "**3. Derivati me rregullin e zinxhirit.** $\\sin\\alpha_0$ është konstante (derivati $0$); "
                       "$\\cos h$ jep $-\\sin h$, herë derivatin e brendshëm $dh/dt = 15^\\circ/\\text{h} = "
                       "\\pi/12$ rad/h (në radianë, sepse $(\\cos x)' = -\\sin x$ vlen vetëm për $x$ në radianë)."))
        st.latex(rf"f'(t) = -B\sin h\cdot\frac{{dh}}{{dt}} = -B\sin h\cdot\frac{{\pi}}{{12}} = "
                 rf"-{B * math.pi / 12:.5f}\,\sin h\quad[\text{{1/h}}]")

        st.markdown(tr("**4. Newton's formula from the tangent line** (first-order Taylor polynomial at $t_k$). "
                       "Replace $f$ by its tangent and find where the tangent crosses zero:",
                       "**4. Formula e Njutonit nga drejtëza tangjente** (polinomi i Tejlorit i rendit të parë në "
                       "$t_k$). Zëvendëso $f$ me tangjenten e saj dhe gjej ku tangjentja pret boshtin $t$:"))
        st.latex(r"y = f(t_k) + f'(t_k)\,(t - t_k) = 0\;\Rightarrow\; t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)}")

        h0 = float(r0["h_deg"])
        st.markdown(tr(f"**5. First step by hand** from $t_0 = {t0:g}$ h:",
                       f"**5. Hapi i parë me dorë** nga $t_0 = {t0:g}$ h:"))
        st.latex(rf"h_0 = 15^\circ({t0:g} - 12) = {h0:.1f}^\circ,\quad "
                 rf"f(t_0) = {A:.5f} + {B:.5f}\cos({h0:.1f}^\circ){a0_term} = {f0:.5f}")
        st.latex(rf"f'(t_0) = -{B * math.pi / 12:.5f}\,\sin({h0:.1f}^\circ) = {fp0:.5f}")
        st.latex(rf"t_1 = {t0:g} - \frac{{{f0:.5f}}}{{{fp0:.5f}}} = {t0:g} {'-' if step0 < 0 else '+'} "
                 rf"{abs(step0):.4f} = {t1:.4f}\ \text{{h}}")
        if t0 == 6.0:
            st.markdown(tr("At $t_0 = 6$ h, $h = -90^\\circ$: $\\cos h = 0$ and $\\sin h = -1$, so $f(6) = A - "
                           "\\sin\\alpha_0$ and $f'(6) = B\\pi/12$. ",
                           "Në $t_0 = 6$ h, $h = -90^\\circ$: $\\cos h = 0$ dhe $\\sin h = -1$, pra $f(6) = A - "
                           "\\sin\\alpha_0$ dhe $f'(6) = B\\pi/12$. ")
                        + (tr("For $\\alpha_0 = 0$ the first step is $t_1 = 6 - \\frac{12}{\\pi}\\tan\\varphi"
                              "\\tan\\delta$.",
                              "Për $\\alpha_0 = 0$ hapi i parë është $t_1 = 6 - \\frac{12}{\\pi}\\tan\\varphi"
                              "\\tan\\delta$.") if alpha0 == 0 else ""))
        if step0 < 0:
            st.markdown(tr("$f(t_0) > 0$: the sun is already above $\\alpha_0$ at $t_0$, so the step goes back in "
                           "time (sunrise is earlier).",
                           "$f(t_0) > 0$: dielli është tashmë mbi $\\alpha_0$ në $t_0$, prandaj hapi shkon prapa në "
                           "kohë (lindja është më herët)."))
        else:
            st.markdown(tr("$f(t_0) < 0$: the sun is still below $\\alpha_0$ at $t_0$, so the step goes forward in "
                           "time (sunrise is later).",
                           "$f(t_0) < 0$: dielli është ende nën $\\alpha_0$ në $t_0$, prandaj hapi shkon përpara në "
                           "kohë (lindja është më vonë)."))

        st.markdown(tr("**6. Repeat** until the step is smaller than $10^{-12}$ h. Each row of the table above is one "
                       "step: $t_{k+1} = t_k + \\text{step}$, with $\\text{step} = -f(t_k)/f'(t_k)$.",
                       "**6. Përsërit** derisa hapi të jetë më i vogël se $10^{-12}$ h. Çdo rresht i tabelës më "
                       "sipër është një hap: $t_{k+1} = t_k + \\text{hapi}$, me $\\text{hapi} = -f(t_k)/f'(t_k)$."))
        ks, ts, es = (table[c].to_numpy() for c in ("k", "t_k", "error"))
        rows = [rf"t_{{{k}}} = {t:.10f}\ \text{{h}},\quad e_{{{k}}} = {_sci(float(e))}"
                for k, t, e in zip(ks.astype(int), ts.astype(float), es.astype(float))]
        st.latex(r"\\".join(rows))

        ratios = table["ratio"].dropna()
        st.markdown(tr("**7. Why so fast: quadratic convergence.** Expand $f$ around the root $t^*$ (Taylor, "
                       "second order). The new error is proportional to the old error squared:",
                       "**7. Pse kaq shpejt: konvergjenca kuadratike.** Zbërthe $f$ rreth rrënjës $t^*$ (Tejlor, "
                       "rendi i dytë). Gabimi i ri është në përpjesëtim me katrorin e gabimit të vjetër:"))
        st.latex(r"e_{k+1} \approx C\,e_k^2,\qquad C = \left|\frac{f''(t^*)}{2f'(t^*)}\right|,\qquad "
                 r"f''(t) = -B\cos h\left(\frac{\pi}{12}\right)^2")
        if len(ratios):
            meas = ",\\ ".join(f"{x:.4f}" for x in ratios)
            st.latex(rf"C = {C:.4f}\ \text{{h}}^{{-1}},\qquad \text{{{tr('measured', 'e matur')} }}"
                     rf"e_{{k+1}}/e_k^2:\ {meas}")
            st.markdown(tr("The measured ratios approach $C$ as $t_k$ gets close to the root: the number of "
                           "correct digits roughly doubles each step. The errors $e_k$ use the converged value "
                           "as reference.",
                           "Raportet e matura i afrohen $C$ kur $t_k$ i afrohet rrënjës: numri i shifrave të sakta "
                           "afërsisht dyfishohet në çdo hap. Gabimet $e_k$ maten ndaj vlerës ku konvergjoi metoda.")
                        + ("" if good else tr(" Convergence is quadratic even here, only toward the wrong root "
                                              "(same $C$: $|f''/f'|$ is the same at every root of this $f$).",
                                              " Konvergjenca është kuadratike edhe këtu, vetëm drejt rrënjës së "
                                              "gabuar (i njëjti $C$: $|f''/f'|$ është i njëjtë në çdo rrënjë të "
                                              "këtij $f$).")))

        st.markdown(tr("**8. Check against the exact solution.** Here $f(t) = 0$ can also be solved by hand:",
                       "**8. Kontrollo me zgjidhjen e saktë.** Këtu $f(t) = 0$ mund të zgjidhet edhe me dorë:"))
        st.latex(rf"\cos h_0 = \frac{{\sin\alpha_0 - A}}{{B}} = {terms['cos_h0']:.5f}\;\Rightarrow\; "
                 rf"h_0 = -\arccos({terms['cos_h0']:.5f}) = {terms['h0_deg']:.4f}^\circ\;\Rightarrow\; "
                 rf"t = 12 + \frac{{h_0}}{{15}} = {terms['t_exact']:.6f}\ \text{{h}}")
        if good:
            diff = abs(root - terms["t_exact"])
            st.markdown(tr(f"Newton gives {root:.6f} h; difference ${_sci(diff)}$ h. ",
                           f"Njutoni jep {root:.6f} h; dallimi ${_sci(diff)}$ h. ")
                        + (tr("For $\\alpha_0 = 0$ this is $\\cos h_0 = -\\tan\\varphi\\tan\\delta$. ",
                              "Për $\\alpha_0 = 0$ kjo është $\\cos h_0 = -\\tan\\varphi\\tan\\delta$. ")
                           if alpha0 == 0 else "")
                        + tr("Newton matters because it works for any $f$, also when no closed form exists.",
                             "Njutoni ka rëndësi sepse punon për çdo $f$, edhe kur nuk ka formulë të mbyllur."))

            sunset = 24 - root
            date = (pd.Timestamp("2023-01-01") + pd.Timedelta(days=n - 1)).strftime("%Y-%m-%d")
            clock = sun.to_clock([root, sunset], [date, date]).round("min")
            st.markdown(tr(f"**9. Sunset, day length, clock time.** $f$ depends on $\\cos h$, which is symmetric "
                           f"about noon, so sunset $= 24 - t^* = {sunset:.4f}$ h and the day lasts "
                           f"$24 - 2t^* = {sunset - root:.2f}$ h. Solar time → clock time (Europe/Belgrade) adds "
                           f"the longitude correction ($4$ min per degree from $15^\\circ$ E: "
                           f"${-4 * (cfg.LON - 15):.1f}$ min) and the equation of time: sunrise "
                           f"**{clock[0]:%H:%M}**, sunset **{clock[1]:%H:%M}** ({clock[0]:%Z}).",
                           f"**9. Perëndimi, gjatësia e ditës, ora zyrtare.** $f$ varet nga $\\cos h$, që është "
                           f"simetrik rreth mesditës, prandaj perëndimi $= 24 - t^* = {sunset:.4f}$ h dhe dita zgjat "
                           f"$24 - 2t^* = {sunset - root:.2f}$ h. Koha diellore → ora zyrtare (Europe/Belgrade) shton "
                           f"korrigjimin për gjatësinë gjeografike ($4$ min për gradë nga $15^\\circ$ L: "
                           f"${-4 * (cfg.LON - 15):.1f}$ min) dhe ekuacionin e kohës: lindja "
                           f"**{clock[0]:%H:%M}**, perëndimi **{clock[1]:%H:%M}** ({clock[0]:%Z})."))
        else:
            st.markdown(tr(f"Newton converged to {root:.4f} h, not to {terms['t_exact']:.4f} h: see step 10.",
                           f"Njutoni konvergjoi në {root:.4f} h, jo në {terms['t_exact']:.4f} h: shih hapin 10."))

        st.markdown(tr("**10. When Newton fails.** The step $-f/f'$ divides by $f'(t_k) = -B\\sin h\\cdot\\pi/12$. "
                       "At solar noon $h = 0$, so $f'(12) = 0$: the tangent is horizontal and never crosses zero. "
                       "The same happens at midnight. Close to these points $f'$ is tiny, the first step is huge, and "
                       "since $f$ repeats every 24 h Newton lands on the sunrise or sunset of another day. Tried on "
                       "every day of the year: starts from 2.5 h to 9.5 h always give today's sunrise in at most 6 "
                       "steps, so the slider is limited to that range.",
                       "**10. Kur dështon Njutoni.** Hapi $-f/f'$ pjesëton me $f'(t_k) = -B\\sin h\\cdot\\pi/12$. "
                       "Në mesditën diellore $h = 0$, pra $f'(12) = 0$: tangjentja është horizontale dhe nuk e pret "
                       "kurrë boshtin $t$. E njëjta ndodh në mesnatë. Afër këtyre pikave $f'$ është shumë i vogël, hapi i "
                       "parë është shumë i madh, dhe meqë $f$ përsëritet çdo 24 h, Njutoni përfundon te lindja ose "
                       "perëndimi i një dite tjetër. Provuar në çdo ditë të vitit: fillimet nga 2.5 h deri 9.5 h "
                       "japin gjithmonë lindjen e sotme në të shumtën 6 hapa, prandaj rrëshqitësi është i kufizuar "
                       "në këtë interval."))
        if not good:
            kind, k = sun.classify_root(root, terms["t_exact"])
            base = terms["t_exact"] if kind == "sunrise" else 24 - terms["t_exact"]
            sign = "-" if k < 0 else "+"
            if lang() == "sq":
                kind_txt = "lindjen" if kind == "sunrise" else "perëndimin"
                today = "e sotme" if kind == "sunrise" else "e sotëm"
                days_txt = today if k == 0 else f"{abs(k)} ditë më {'parë' if k < 0 else 'vonë'}"
                st.markdown(f"Këtu $t_0 = {t0:g}$ h është afër mesditës: $f'(t_0) = {fp0:.5f}$ është i vogël, prandaj "
                            f"hapi i parë është ${step0:+.2f}$ h dhe përfundon në $t_1 = {t1:.2f}$ h. Meqë $\\cos h$ "
                            f"përsëritet çdo $24$ h, $f$ ka rrënjët $t_{{sr}} + 24k$ dhe $t_{{ss}} + 24k$: Njutoni "
                            f"gjeti {kind_txt} {days_txt} ({root:.4f} h $= {base:.4f} {sign} {24 * abs(k)}$ h), jo "
                            "lindjen e sotme. Fillo më afër lindjes së diellit.")
            else:
                days_txt = ("today" if k == 0 else
                            f"{abs(k)} day{'s' if abs(k) > 1 else ''} {'earlier' if k < 0 else 'later'}")
                st.markdown(f"Here $t_0 = {t0:g}$ h is close to noon: $f'(t_0) = {fp0:.5f}$ is small, so the first "
                            f"step is ${step0:+.2f}$ h and lands at $t_1 = {t1:.2f}$ h. Since $\\cos h$ repeats every "
                            f"$24$ h, $f$ has roots $t_{{sr}} + 24k$ and $t_{{ss}} + 24k$: Newton found the "
                            f"{kind} of {days_txt} ({root:.4f} h $= {base:.4f} {sign} "
                            f"{24 * abs(k)}$ h), not today's sunrise. "
                            "Start closer to sunrise.")


def derivatives(n: int, t: float, d: dict[str, float]) -> None:
    """dα/dt of the sun elevation, steps 1–10 with the numbers of the current sliders."""
    A, B, h, u = d["A"], d["B"], d["h_deg"], d["u"]
    alpha, rate = d["alpha_deg"], d["rate_deg"]
    k = math.pi / 12
    at_noon = abs(rate) < 0.05

    with st.expander(tr("Step by step: how we get dα/dt ", "Hap pas hapi: si e marrim dα/dt ") + _follow()):
        st.markdown(tr("**1. The question.** How fast does the sun rise (or sink) at solar time "
                       f"$t = {t:g}$ h on {day_label(n)}? A rate of change is a derivative: $d\\alpha/dt$ in "
                       "degrees per hour.",
                       "**1. Pyetja.** Sa shpejt ngjitet (ose zbret) dielli në kohën diellore "
                       f"$t = {t:g}$ h më {day_label(n)}? Shpejtësia e ndryshimit është derivat: $d\\alpha/dt$ në "
                       "gradë për orë."))

        st.markdown(tr(f"**2. The function.** Gjilan $\\varphi = {cfg.LAT}^\\circ$, declination "
                       f"$\\delta = {d['delta_deg']:.3f}^\\circ$ (Spencer 1971). The elevation is given through its "
                       "sine (spherical trigonometry), with the hour angle $h$ turning $15^\\circ$ per hour:",
                       f"**2. Funksioni.** Gjilan $\\varphi = {cfg.LAT}^\\circ$, deklinacioni "
                       f"$\\delta = {d['delta_deg']:.3f}^\\circ$ (Spencer 1971). Lartësia jepet përmes sinusit të saj "
                       "(trigonometria sferike), me këndin orar $h$ që rrotullohet $15^\\circ$ në orë:"))
        st.latex(r"\sin\alpha = \underbrace{\sin\varphi\sin\delta}_{A} + \underbrace{\cos\varphi\cos\delta}_{B}"
                 rf"\cos h,\qquad A = {A:.5f},\ B = {B:.5f},\qquad h = 15^\circ(t-12)")
        st.latex(rf"h = 15^\circ({t:g} - 12) = {h:.2f}^\circ,\quad \sin\alpha = {A:.5f} + {B:.5f}\cos({h:.2f}^\circ)"
                 rf" = {u:.5f}\;\Rightarrow\;\alpha = \arcsin({u:.5f}) = {alpha:.3f}^\circ")

        st.markdown(tr("**3. Differentiate both sides with respect to $t$** (implicit differentiation). Both sides "
                       "need the chain rule: $\\alpha$ depends on $t$, and $h$ depends on $t$. $A$ and $B$ are "
                       "constants during one day.",
                       "**3. Derivo të dyja anët sipas $t$** (derivimi implicit). Të dyja anët kërkojnë rregullin "
                       "e zinxhirit: $\\alpha$ varet nga $t$, dhe $h$ varet nga $t$. $A$ dhe $B$ janë konstante gjatë një "
                       "dite."))
        st.latex(r"\frac{d}{dt}\sin\alpha = \cos\alpha\cdot\frac{d\alpha}{dt},\qquad "
                 r"\frac{d}{dt}\left(A + B\cos h\right) = -B\sin h\cdot\frac{dh}{dt},\qquad "
                 r"\frac{dh}{dt} = 15^\circ/\text{h} = \frac{\pi}{12}\ \text{rad/h}")
        st.latex(r"\cos\alpha\cdot\frac{d\alpha}{dt} = -B\sin h\cdot\frac{\pi}{12}\quad\Rightarrow\quad"
                 r"\frac{d\alpha}{dt} = -\frac{B\sin h}{\cos\alpha}\cdot\frac{\pi}{12}")
        st.markdown(tr("$dh/dt$ must be in radians: $(\\cos x)' = -\\sin x$ holds only for $x$ in radians. "
                       "The result is in rad/h; multiply by $180/\\pi$ for °/h.",
                       "$dh/dt$ duhet të jetë në radianë: $(\\cos x)' = -\\sin x$ vlen vetëm për $x$ në radianë. "
                       "Rezultati del në rad/h; shumëzo me $180/\\pi$ për °/h."))

        st.markdown(tr("**4. Put in the numbers.**", "**4. Vendos numrat.**"))
        st.latex(rf"-B\sin h\cdot\frac{{\pi}}{{12}} = -{B:.5f}\cdot\sin({h:.2f}^\circ)\cdot{k:.6f} = "
                 rf"{d['uprime']:.5f},\qquad \cos\alpha = \cos({alpha:.3f}^\circ) = {d['cos_alpha']:.5f}")
        st.latex(rf"\frac{{d\alpha}}{{dt}} = \frac{{{d['uprime']:.5f}}}{{{d['cos_alpha']:.5f}}} = "
                 rf"{d['rate_rad']:.5f}\ \text{{rad/h}}\cdot\frac{{180}}{{\pi}} = {rate:.3f}\ ^\circ/\text{{h}}")

        st.markdown(tr("**5. Same answer the explicit way.** Write $\\alpha = \\arcsin u$ with "
                       "$u = A + B\\cos h$, and use $(\\arcsin u)' = u'/\\sqrt{1-u^2}$:",
                       "**5. E njëjta përgjigje në mënyrë eksplicite.** Shkruaj $\\alpha = \\arcsin u$ me "
                       "$u = A + B\\cos h$, dhe përdor $(\\arcsin u)' = u'/\\sqrt{1-u^2}$:"))
        st.latex(rf"\sqrt{{1-u^2}} = \sqrt{{1-{u:.5f}^2}} = {math.sqrt(max(0.0, 1 - u * u)):.5f} = \cos\alpha"
                 rf"\quad\Rightarrow\quad \frac{{d\alpha}}{{dt}} = \frac{{u'}}{{\sqrt{{1-u^2}}}} = "
                 rf"{d['rate_rad']:.5f}\ \text{{rad/h}}")
        st.markdown(tr("Both routes agree because $\\sqrt{1 - \\sin^2\\alpha} = \\cos\\alpha$ for "
                       "$-90^\\circ < \\alpha < 90^\\circ$, which always holds for the sun's elevation.",
                       "Të dyja rrugët përputhen sepse $\\sqrt{1 - \\sin^2\\alpha} = \\cos\\alpha$ për "
                       "$-90^\\circ < \\alpha < 90^\\circ$, që vlen gjithmonë për lartësinë e diellit."))

        if at_noon:
            trend = tr("the sun is at its highest point: the rate is zero",
                       "dielli është në pikën më të lartë: shpejtësia është zero")
        elif rate > 0:
            trend = tr(f"the sun is rising by {rate:.2f}° per hour", f"dielli ngjitet me {rate:.2f}° në orë")
        else:
            trend = tr(f"the sun is sinking by {abs(rate):.2f}° per hour", f"dielli zbret me {abs(rate):.2f}° në orë")
        st.markdown(tr("**6. Read the sign.** $B > 0$ and $\\cos\\alpha > 0$, so the sign of $d\\alpha/dt$ is the "
                       "sign of $-\\sin h$: positive in the morning ($h < 0$), negative in the afternoon ($h > 0$). "
                       f"Here {trend}.",
                       "**6. Lexo shenjën.** $B > 0$ dhe $\\cos\\alpha > 0$, prandaj shenja e $d\\alpha/dt$ është "
                       "shenja e $-\\sin h$: pozitive në mëngjes ($h < 0$), negative pasdite ($h > 0$). "
                       f"Këtu {trend}.")
                    + ("" if at_noon else tr(f" The curve is symmetric about noon: at $t = {24 - t:g}$ h the rate is "
                                             f"${-rate:+.3f}$ °/h.",
                                             f" Lakorja është simetrike rreth mesditës: në $t = {24 - t:g}$ h "
                                             f"shpejtësia është ${-rate:+.3f}$ °/h."))
                    + (tr(f" At $t = {t:g}$ h the sun is below the horizon ($\\alpha = {alpha:.2f}^\\circ$); the "
                          "formula still holds, it describes the sun's motion under the horizon.",
                          f" Në $t = {t:g}$ h dielli është nën horizont ($\\alpha = {alpha:.2f}^\\circ$); formula "
                          "vlen prapë, ajo përshkruan lëvizjen e diellit nën horizont.") if alpha < 0 else ""))

        st.markdown(tr("**7. Solar noon is a critical point.** At $t = 12$: $h = 0$, $\\sin h = 0$, so "
                       "$d\\alpha/dt = 0$. The highest elevation follows from $\\cos(\\varphi-\\delta) = "
                       "\\cos\\varphi\\cos\\delta + \\sin\\varphi\\sin\\delta = A + B$:",
                       "**7. Mesdita diellore është pikë kritike.** Në $t = 12$: $h = 0$, $\\sin h = 0$, pra "
                       "$d\\alpha/dt = 0$. Lartësia më e madhe del nga $\\cos(\\varphi-\\delta) = "
                       "\\cos\\varphi\\cos\\delta + \\sin\\varphi\\sin\\delta = A + B$:"))
        st.latex(rf"\sin\alpha_{{\max}} = A + B = {A + B:.5f} = \cos(\varphi-\delta)\;\Rightarrow\;"
                 rf"\alpha_{{\max}} = 90^\circ - |\varphi - \delta| = 90^\circ - |{cfg.LAT} - ({d['delta_deg']:.3f})|"
                 rf" = {d['alpha_max_deg']:.2f}^\circ")

        st.markdown(tr("**8. Second-derivative test: maximum or minimum?** Differentiate "
                       "$\\cos\\alpha\\cdot\\alpha' = -B\\frac{\\pi}{12}\\sin h$ once more (product rule left):",
                       "**8. Testi i derivatit të dytë: maksimum apo minimum?** Derivo edhe një herë "
                       "$\\cos\\alpha\\cdot\\alpha' = -B\\frac{\\pi}{12}\\sin h$ (rregulli i prodhimit majtas):"))
        st.latex(r"-\sin\alpha\,(\alpha')^2 + \cos\alpha\,\alpha'' = -B\left(\frac{\pi}{12}\right)^2\cos h"
                 r"\;\xrightarrow{\;t=12:\ \alpha'=0,\ h=0\;}\;"
                 r"\alpha''(12) = -\frac{B\,(\pi/12)^2}{\cos\alpha_{\max}}")
        st.latex(rf"\alpha''(12) = -\frac{{{B:.5f}\cdot{k:.6f}^2}}{{\cos({d['alpha_max_deg']:.2f}^\circ)}}\cdot"
                 rf"\frac{{180}}{{\pi}} = {d['alpha2_noon_deg']:.3f}\ ^\circ/\text{{h}}^2 < 0"
                 rf"\;\Rightarrow\;\text{{{tr('maximum', 'maksimum')}}}")
        st.markdown(tr(f"Numeric check (second central difference, $\\Delta t = 1$ min): "
                       f"${d['alpha2_noon_num']:.3f}$ °/h². The same idea, derivative $= 0$ and second derivative "
                       "$< 0$, finds the best panel tilt in the Optimization tab.",
                       f"Kontroll numerik (diferenca e dytë qendrore, $\\Delta t = 1$ min): "
                       f"${d['alpha2_noon_num']:.3f}$ °/h². E njëjta ide, derivati $= 0$ dhe derivati i dytë "
                       "$< 0$, gjen pjerrësinë më të mirë të panelit te skeda Optimizimi."))

        st.markdown(tr("**9. Numeric check of $d\\alpha/dt$.** Central difference with $\\Delta t = 1$ min "
                       "(next tab: why this works and how the error depends on $\\Delta t$):",
                       "**9. Kontroll numerik i $d\\alpha/dt$.** Diferenca qendrore me $\\Delta t = 1$ min "
                       "(skeda tjetër: pse funksionon dhe si varet gabimi nga $\\Delta t$):"))
        st.latex(rf"\frac{{\alpha(t+\Delta t)-\alpha(t-\Delta t)}}{{2\Delta t}} = {d['central_deg']:.6f}\ ^\circ/"
                 rf"\text{{h}}\quad\text{{{tr('vs exact', 'ndaj vlerës së saktë')}}}\quad {rate:.6f}\ ^\circ/\text{{h}}\quad"
                 rf"(\text{{{tr('difference', 'dallimi')} }}{_sci(abs(d['central_deg'] - rate))})")

        lin, true = d["alpha_next_lin"], d["alpha_next_true"]
        st.markdown(tr("**10. What the number means: the differential** $d\\alpha \\approx \\alpha'\\,dt$. "
                       "Predict the elevation 15 minutes later with the tangent line:",
                       "**10. Çfarë do të thotë numri: diferenciali** $d\\alpha \\approx \\alpha'\\,dt$. "
                       "Parashiko lartësinë 15 minuta më vonë me drejtëzën tangjente:"))
        st.latex(rf"\alpha({t:g} + 0.25) \approx {alpha:.3f}^\circ + ({rate:.3f})\cdot 0.25 = {lin:.3f}^\circ"
                 rf"\qquad\text{{{tr('true', 'vlera e vërtetë')}: }}{true:.3f}^\circ\quad"
                 rf"(\text{{{tr('error', 'gabimi')} }}{abs(lin - true):.3f}^\circ)")
        if at_noon:
            st.markdown(tr(f"At noon the tangent is flat and predicts no change, but the sun drops "
                           f"{d['noon_drop_true']:.3f}°. The second-order term of the Taylor polynomial explains it: ",
                           f"Në mesditë tangjentja është horizontale dhe nuk parashikon ndryshim, por dielli bie "
                           f"{d['noon_drop_true']:.3f}°. Kufiza e rendit të dytë e polinomit të Tejlorit e shpjegon: ")
                        + f"$\\tfrac12|\\alpha''|\\,\\Delta t^2 = \\tfrac12\\cdot{abs(d['alpha2_noon_deg']):.3f}\\cdot"
                        f"0.25^2 \\approx {0.5 * abs(d['alpha2_noon_deg']) * 0.0625:.3f}^\\circ$.")
        else:
            st.markdown(tr("The small error comes from the curvature ($\\alpha''$ term) that the tangent line "
                           "ignores; it shrinks like $\\Delta t^2$.",
                           "Gabimi i vogël vjen nga lakimi (kufiza me $\\alpha''$) që drejtëza tangjente e "
                           "injoron; ai zvogëlohet si $\\Delta t^2$."))


def differences(n: int, t: float, dt_min: float, d: dict[str, float]) -> None:
    """Forward vs central differences of α(t), steps 1–10 with the numbers of the current sliders."""
    dt, ex = d["dt_h"], d["exact"]
    a_m, a_0, a_p = d["alpha_m"], d["alpha_0"], d["alpha_p"]
    symmetric = abs(d["err_cen"]) < 1e-9  # solar noon: α(12 − Δt) = α(12 + Δt)
    fwd_t, cen_t, err_t = tr("forward", "e përparme"), tr("central", "qendrore"), tr("error", "gabimi")
    meas_t = tr("measured", "e matur")

    def order(ratio: float) -> str:
        return f"{math.log2(ratio):.2f}" if ratio > 0 else "\\text{n/a}"

    def pct(err: float) -> str:
        return tr(f" ({100 * abs(err / ex):.1f} % of the exact rate)",
                  f" ({100 * abs(err / ex):.1f} % e shpejtësisë së saktë)") if abs(ex) > 0.5 else ""

    with st.expander(tr("Step by step: forward vs central differences ",
                        "Hap pas hapi: diferencat e përparme kundrejt atyre qendrore ") + _follow()):
        st.markdown(tr("**1. Why numerical derivatives?** Measured data have no formula: PVGIS gives one value per "
                       "hour, so a rate like $dP/dt$ can only come from differences of neighbouring samples. For the "
                       "sun elevation we also know the exact $\\alpha'(t)$ (Derivatives tab), so here we can "
                       "measure how wrong each difference formula is.",
                       "**1. Pse derivate numerike?** Të dhënat e matura nuk kanë formulë: PVGIS jep një vlerë në "
                       "orë, prandaj një shpejtësi si $dP/dt$ mund të vijë vetëm nga diferencat e vlerave fqinje. "
                       "Për lartësinë e diellit e dimë edhe $\\alpha'(t)$ të saktë (skeda Derivatet), prandaj këtu "
                       "mund të masim sa gabon secila formulë diferencash."))

        st.markdown(tr("**2. From the definition.** The derivative is the limit of the difference quotient. A "
                       "numerical derivative stops before the limit and keeps a finite step $\\Delta t$:",
                       "**2. Nga përkufizimi.** Derivati është limiti i herësit të diferencave. Një derivat "
                       "numerik ndalet para limitit dhe mban një hap të fundëm $\\Delta t$:"))
        st.latex(r"f'(t) = \lim_{\Delta t\to 0}\frac{f(t+\Delta t)-f(t)}{\Delta t}\quad\longrightarrow\quad"
                 rf"\Delta t = {dt_min:g}\ \text{{min}} = {dt:.4f}\ \text{{h}}")

        st.markdown(tr(f"**3. Forward difference** (secant from $t$ to $t + \\Delta t$), at $t = {t:g}$ h on "
                       f"{day_label(n)}:",
                       f"**3. Diferenca e përparme** (sekantja nga $t$ te $t + \\Delta t$), në $t = {t:g}$ h më "
                       f"{day_label(n)}:"))
        st.latex(rf"\frac{{\alpha({t + dt:g}) - \alpha({t:g})}}{{\Delta t}} = "
                 rf"\frac{{{a_p:.4f} - {a_0:.4f}}}{{{dt:.4f}}} = {d['forward']:.4f}\ ^\circ/\text{{h}},"
                 rf"\qquad \text{{{tr('exact', 'vlera e saktë')} }} {ex:.4f}\;\Rightarrow\;\text{{{err_t} }} "
                 rf"{_err(d['err_fwd'])}")

        st.markdown(tr("**4. Central difference** (secant from $t - \\Delta t$ to $t + \\Delta t$, centred on $t$; "
                       "it is the average of the forward and the backward difference):",
                       "**4. Diferenca qendrore** (sekantja nga $t - \\Delta t$ te $t + \\Delta t$, me qendër në "
                       "$t$; është mesatarja e diferencës së përparme dhe asaj të prapme):"))
        ratio_txt = (tr(f"The central error is {abs(d['err_fwd'] / d['err_cen']):.0f}× smaller.",
                        f"Gabimi qendror është {abs(d['err_fwd'] / d['err_cen']):.0f}× më i vogël.")
                     if not symmetric else "")
        st.latex(rf"\frac{{\alpha({t + dt:g}) - \alpha({t - dt:g})}}{{2\Delta t}} = "
                 rf"\frac{{{a_p:.4f} - {a_m:.4f}}}{{{2 * dt:.4f}}} = {d['central']:.4f}\ ^\circ/\text{{h}}"
                 rf"\;\Rightarrow\;\text{{{err_t} }} {_err(d['err_cen'])}")
        if ratio_txt:
            st.markdown(ratio_txt)

        st.markdown(tr("**5. Where the errors come from: Taylor series.** Expand $f$ around $t$:",
                       "**5. Nga vijnë gabimet: seria e Tejlorit.** Zbërthe $f$ rreth $t$:"))
        st.latex(r"f(t\pm\Delta t) = f(t) \pm f'(t)\,\Delta t + \frac{f''(t)}{2}\Delta t^2 \pm "
                 r"\frac{f'''(t)}{6}\Delta t^3 + \dots")
        st.latex(rf"\text{{{fwd_t}: }}" r"\frac{f(t+\Delta t)-f(t)}{\Delta t} = f'(t) + \underbrace{\frac{f''(t)}{2}"
                 rf"\Delta t + \frac{{f'''(t)}}{{6}}\Delta t^2 + \dots}}_{{\text{{{err_t}}} = O(\Delta t)}}")
        st.latex(rf"\text{{{cen_t}: }}" r"\frac{f(t+\Delta t)-f(t-\Delta t)}{2\Delta t} = f'(t) + "
                 rf"\underbrace{{\frac{{f'''(t)}}{{6}}\Delta t^2 + \dots}}_{{\text{{{err_t}}} = O(\Delta t^2)}}")
        st.markdown(tr("In the central formula the $f(t)$ and $f''$ terms appear with the same sign in both "
                       "expansions, so they cancel when we subtract. That is why it is one order better.",
                       "Në formulën qendrore kufizat me $f(t)$ dhe $f''$ dalin me të njëjtën shenjë në të dy "
                       "zbërthimet, prandaj thjeshtohen kur zbresim. Prandaj kjo formulë është një rend më e saktë."))

        st.markdown(tr("**6. Predict the error before measuring it.** We need $\\alpha''$ and $\\alpha'''$ at $t$; "
                       "they come from the exact $\\alpha'$ by a very small central difference:",
                       "**6. Parashiko gabimin para se ta masësh.** Na duhen $\\alpha''$ dhe $\\alpha'''$ në $t$; "
                       "ato dalin nga $\\alpha'$ e saktë me një diferencë qendrore shumë të vogël:"))
        st.latex(rf"\alpha''({t:g}) = {d['a2']:.4f}\ ^\circ/\text{{h}}^2,\qquad "
                 rf"\alpha'''({t:g}) = {d['a3']:.4f}\ ^\circ/\text{{h}}^3")
        st.latex(rf"\text{{{fwd_t}: }}\frac{{{d['a2']:.4f}\cdot{dt:.4f}}}{{2}} + \frac{{{d['a3']:.4f}\cdot"
                 rf"{dt:.4f}^2}}{{6}} = {_err(d['pred_fwd1'])} {'+' if d['pred_fwd2'] >= d['pred_fwd1'] else '-'} "
                 rf"{_err(abs(d['pred_fwd2'] - d['pred_fwd1']))[1:]} = {_err(d['pred_fwd2'])}\quad"
                 rf"\text{{({meas_t} }}{_err(d['err_fwd'])})")
        st.latex(rf"\text{{{cen_t}: }}\frac{{{d['a3']:.4f}\cdot{dt:.4f}^2}}{{6}} = {_err(d['pred_cen'])}\quad"
                 rf"\text{{({meas_t} }}{_err(d['err_cen'])})")
        if abs(d["pred_fwd1"]) > 0 and abs(d["pred_fwd1"] - d["err_fwd"]) > 0.05 * abs(d["err_fwd"]):
            st.markdown(tr("For the forward difference the first term alone is not enough at this step: "
                           f"{_err(d['pred_fwd1'])} vs {_err(d['err_fwd'])}. With the second term the prediction is "
                           "close; the remaining gap is the next, smaller term. Theory and measurement agree.",
                           "Për diferencën e përparme vetëm kufiza e parë nuk mjafton me këtë hap: "
                           f"{_err(d['pred_fwd1'])} ndaj {_err(d['err_fwd'])}. Me kufizën e dytë parashikimi është "
                           "i afërt; dallimi që mbetet është kufiza tjetër, më e vogël. Teoria dhe matja përputhen."))
        else:
            st.markdown(tr("Prediction and measurement agree: the Taylor argument is not just theory, it gives the "
                           "actual numbers.",
                           "Parashikimi dhe matja përputhen: argumenti i Tejlorit nuk është vetëm teori, ai jep "
                           "numrat e vërtetë."))

        st.markdown(tr("**7. Halve the step.** If the error is $C\\,\\Delta t^p$, halving $\\Delta t$ divides it "
                       "by $2^p$, so $p = \\log_2(\\text{ratio})$:",
                       "**7. Përgjysmo hapin.** Nëse gabimi është $C\\,\\Delta t^p$, përgjysmimi i $\\Delta t$ e "
                       "pjesëton me $2^p$, pra $p = \\log_2(\\text{raporti})$:"))
        st.latex(rf"\text{{{fwd_t}: }}\frac{{{_err(d['err_fwd'])}}}{{{_err(d['err_fwd_half'])}}} = "
                 rf"{d['ratio_fwd']:.2f}\;\Rightarrow\;p = {order(d['ratio_fwd'])}")
        if symmetric:
            st.markdown(tr("Central: the error is exactly 0 here. At solar noon $\\alpha$ is symmetric, "
                           "$\\alpha(12 - \\Delta t) = \\alpha(12 + \\Delta t)$, so the central difference gives 0, "
                           "which is the exact $\\alpha'(12)$ ($\\alpha'''(12) = 0$ too). Move $t$ away from 12 to "
                           "see the $\\Delta t^2$ behaviour.",
                           "Qendrore: gabimi këtu është saktësisht 0. Në mesditën diellore $\\alpha$ është simetrike, "
                           "$\\alpha(12 - \\Delta t) = \\alpha(12 + \\Delta t)$, prandaj diferenca qendrore jep 0, "
                           "që është $\\alpha'(12)$ e saktë (edhe $\\alpha'''(12) = 0$). Largo $t$ nga 12 për të parë "
                           "sjelljen $\\Delta t^2$."))
        else:
            st.latex(rf"\text{{{cen_t}: }}\frac{{{_err(d['err_cen'])}}}{{{_err(d['err_cen_half'])}}} = "
                     rf"{d['ratio_cen']:.2f}\;\Rightarrow\;p = {order(d['ratio_cen'])}")
            st.markdown(tr("So the forward difference is first order (ratio → 2) and the central difference second "
                           "order (ratio → 4). For large $\\Delta t$ the ratios differ a bit from 2 and 4 because the "
                           "higher Taylor terms still matter; with $\\Delta t = 1$ min they are 2.01 and 4.00. The "
                           "right plot shows the same as slopes 1 and 2 on log-log axes.",
                           "Pra diferenca e përparme është e rendit të parë (raporti → 2) dhe ajo qendrore e rendit "
                           "të dytë (raporti → 4). Për $\\Delta t$ të madh raportet ndryshojnë pak nga 2 dhe 4, sepse "
                           "kufizat më të larta të Tejlorit ende kanë rëndësi; me $\\Delta t = 1$ min ato janë 2.01 "
                           "dhe 4.00. Grafiku djathtas tregon të njëjtën gjë si pjerrësi 1 dhe 2 në boshte log-log."))

        st.markdown(tr("**8. Why not take $\\Delta t$ tiny?** Round-off. A computer stores about 16 digits "
                       "($\\varepsilon \\approx 2.2\\cdot 10^{-16}$). For tiny $\\Delta t$, $\\alpha(t+\\Delta t)$ "
                       "and $\\alpha(t-\\Delta t)$ agree in almost all digits, the subtraction cancels them, and the "
                       "rounding error is divided by $\\Delta t$:",
                       "**8. Pse jo një $\\Delta t$ shumë i vogël?** Rrumbullakimi. Kompjuteri ruan rreth 16 shifra "
                       "($\\varepsilon \\approx 2.2\\cdot 10^{-16}$). Për $\\Delta t$ shumë të vogël, "
                       "$\\alpha(t+\\Delta t)$ dhe $\\alpha(t-\\Delta t)$ përputhen pothuajse në të gjitha shifrat, "
                       "zbritja i anulon ato, dhe gabimi i rrumbullakimit pjesëtohet me $\\Delta t$:"))
        if symmetric:
            st.markdown(tr("(At noon all central differences are exactly 0 by symmetry; move $t$ to see the numbers.)",
                           "(Në mesditë të gjitha diferencat qendrore janë saktësisht 0 për shkak të simetrisë; "
                           "lëviz $t$ për të parë numrat.)"))
        else:
            rows = ",\\quad ".join(rf"\Delta t = 10^{{{int(round(math.log10(s)))}}}\text{{ h: }}"
                                   rf"{_sci(abs(d[f'round_{s:.0e}']))}" for s in (1e-2, 1e-5, 1e-8, 1e-12))
            st.latex(rf"|\text{{{tr('central error', 'gabimi qendror')}}}|:\quad " + rows)
        st.latex(rf"\text{{{tr('total error', 'gabimi total')}}} \approx \underbrace{{\frac{{|f'''|}}{{6}}\Delta t^2}}"
                 rf"_{{\text{{{tr('truncation', 'cungimi')}}}}} + "
                 rf"\underbrace{{\frac{{\varepsilon\,|f|}}{{\Delta t}}}}_{{\text{{{tr('round-off', 'rrumbullakimi')}}}}}"
                 rf"\;\Rightarrow\;\text{{{tr('best', 'më i miri')} }}\Delta t \sim \varepsilon^{{1/3}} \approx "
                 r"10^{-5}\ \text{h}")

        st.markdown(tr("**9. What it means for our data.** The PVGIS series has one value per hour, so "
                       "$\\Delta t = 1$ h. At this $t$:",
                       "**9. Çfarë do të thotë për të dhënat tona.** Seria PVGIS ka një vlerë në orë, pra "
                       "$\\Delta t = 1$ h. Në këtë $t$:"))
        st.latex(rf"\text{{{tr('forward error', 'gabimi i përparmë')} }}{d['hourly_fwd']:+.3f}\ ^\circ/\text{{h}},"
                 rf"\qquad \text{{{tr('central error', 'gabimi qendror')} }}{d['hourly_cen']:+.3f}\ ^\circ/\text{{h}}")
        st.markdown(tr(f"Forward is off by {abs(d['hourly_fwd']):.2f} °/h{pct(d['hourly_fwd'])}, central by "
                       f"{abs(d['hourly_cen']):.2f} °/h{pct(d['hourly_cen'])}. That is why the power ramps "
                       "$dP/dt$ (M1) use `numpy.gradient`: central differences inside the series, one-sided only at "
                       "the two ends.",
                       f"E përparmja gabon me {abs(d['hourly_fwd']):.2f} °/h{pct(d['hourly_fwd'])}, qendrorja me "
                       f"{abs(d['hourly_cen']):.2f} °/h{pct(d['hourly_cen'])}. Prandaj ndryshimet e fuqisë "
                       "$dP/dt$ (M1) përdorin `numpy.gradient`: diferenca qendrore brenda serisë, të njëanshme vetëm "
                       "në dy skajet."))

        st.markdown(tr("**10. Summary.** Same data points, better formula: the central difference costs nothing "
                       "extra (two function values) and its error falls like $\\Delta t^2$ instead of $\\Delta t$.",
                       "**10. Përmbledhje.** Të njëjtat pika, formulë më e mirë: diferenca qendrore nuk kushton asgjë "
                       "më shumë (dy vlera të funksionit) dhe gabimi i saj bie si $\\Delta t^2$ në vend të "
                       "$\\Delta t$."))


def rules(n: int, intervals: int, half: bool, d: dict[str, Any]) -> None:
    """Riemann, trapezoid and Simpson for the daily H0, steps 1–10 with the numbers of the current sliders."""
    a, b, h, ex = d["a"], d["b"], d["h"], d["exact"]
    nodes: pd.DataFrame = d["nodes"]
    y = nodes["y_i"].to_numpy(dtype=float)
    y = np.where(np.abs(y) < 0.005, 0.0, y)  # -0.00 at sunrise/sunset is round-off
    end = tr("noon", "mesdita") if half else tr("sunset", "perëndimi")
    err_t, meas_t = tr("error", "gabimi"), tr("measured", "e matur")

    def pct(err: float) -> str:  # used inside LaTeX: % starts a comment there
        return f"{100 * err / ex:+.3g}\\,\\%"

    with st.expander(tr("Step by step: trapezoid and Simpson ", "Hap pas hapi: trapezi dhe Simpsoni ") + _follow()):
        st.markdown(tr(f"**1. The problem.** The energy that reaches $1$ m² (above the atmosphere) on {day_label(n)} "
                       f"from sunrise to {end} is the area under $g_0(t) = I_0\\sin\\alpha(t)$. Measured data are "
                       "samples, so in practice the area is computed from point values with a numerical rule. Here "
                       "the exact value is known from the antiderivative (FTC tab), so every error can be measured:",
                       f"**1. Problemi.** Energjia që arrin në $1$ m² (mbi atmosferë) më {day_label(n)} nga lindja "
                       f"deri në {'mesditë' if half else 'perëndim'} është sipërfaqja nën $g_0(t) = I_0\\sin\\alpha(t)$. "
                       "Të dhënat e matura janë mostra, prandaj në praktikë sipërfaqja llogaritet nga vlerat në pika "
                       "me një rregull numerik. Këtu vlera e saktë dihet nga primitivja (skeda TTK), prandaj çdo "
                       "gabim mund të matet:"))
        _latex(rf"H = \int_a^b g_0(t)\,dt,\qquad g_0(t) = I_0\left(A + B\cos\tfrac{{\pi}}{{12}}(t-12)\right),"
               rf"\quad I_0 = {d['i0']:.2f}\ \text{{W/m}}^2,\quad H_{{\text{{{tr('exact', 'saktë')}}}}} = {ex:,.3f}\ "
               r"\text{Wh/m}^2")

        st.markdown(tr(f"**2. The grid.** Split $[a, b]$ into $n = {intervals}$ equal steps and evaluate $g_0$ at the "
                       "$n + 1$ nodes $t_i = a + ih$:",
                       f"**2. Rrjeta.** Ndaje $[a, b]$ në $n = {intervals}$ hapa të barabartë dhe llogarit $g_0$ në "
                       "$n + 1$ nyjet $t_i = a + ih$:"))
        _latex(rf"a = {a:.4f}\ \text{{h ({tr('sunrise', 'lindja')})}},\quad b = {b:.4f}\ \text{{h}},\quad "
               rf"h = \frac{{b-a}}{{n}} = \frac{{{b - a:.4f}}}{{{intervals}}} = {h:.4f}\ \text{{h}} = {60 * h:.1f}\ "
               r"\text{min}")
        y_col = "y_i = g0(t_i) (W/m²)"
        st.dataframe(nodes.rename(columns={"t_i": "t_i (h)", "y_i": y_col,
                                           "w_trap": tr("trapezoid weight", "pesha e trapezit"),
                                           "w_simp": tr("Simpson weight", "pesha e Simpsonit")}),
                     hide_index=True, height=min(35 * (len(nodes) + 1) + 3, 280),
                     column_config={"t_i (h)": st.column_config.NumberColumn(format="%.4f"),
                                    y_col: st.column_config.NumberColumn(format="%.2f")})

        st.markdown(tr("**3. Left Riemann sum** (rectangles with the height of the left node):",
                       "**3. Shuma e majtë e Rimanit** (drejtkëndësha me lartësinë e nyjës së majtë):"))
        _latex(rf"R = h\sum_{{i=0}}^{{n-1}} y_i = {d['riemann']:,.2f}\quad(\text{{{err_t} }}{d['err_riemann']:+,.2f}"
               rf" = {pct(d['err_riemann'])})")
        if half:
            st.markdown(tr("Up to noon the curve is still rising, so every rectangle misses the triangle above it: "
                           "the Riemann sum is too small and only first order (see step 8).",
                           "Deri në mesditë lakorja ende rritet, prandaj çdo drejtkëndësh e humb trekëndëshin mbi të: "
                           "shuma e Rimanit është shumë e vogël dhe vetëm e rendit të parë (shih hapin 8)."))
        else:
            st.markdown(tr("Over the whole day $y_0 = y_n = 0$ (the sun is on the horizon), so the left Riemann sum "
                           "and the trapezoid rule (next step) give exactly the same number.",
                           "Për gjithë ditën $y_0 = y_n = 0$ (dielli është në horizont), prandaj shuma e majtë e "
                           "Rimanit dhe rregulli i trapezit (hapi tjetër) japin saktësisht të njëjtin numër."))

        st.markdown(tr("**4. Trapezoid rule.** Join neighbouring points with a straight line; each strip is a "
                       "trapezoid with area $h\\,(y_i + y_{i+1})/2$. The inner points are shared by two strips, so "
                       "the weights are $\\tfrac12, 1, 1, \\dots, 1, \\tfrac12$:",
                       "**4. Rregulli i trapezit.** Bashko pikat fqinje me një vijë të drejtë; çdo shirit është një "
                       "trapez me sipërfaqe $h\\,(y_i + y_{i+1})/2$. Pikat e brendshme ndahen nga dy shirita, prandaj "
                       "peshat janë $\\tfrac12, 1, 1, \\dots, 1, \\tfrac12$:"))
        _latex(rf"\text{{{tr('first strip', 'shiriti i parë')}: }}{h:.4f}\cdot\frac{{{y[0]:.2f} + {y[1]:.2f}}}{{2}} = "
               rf"{d['trap_first']:,.2f}"
               r"\qquad T = h\left[\tfrac{y_0}{2} + y_1 + \dots + y_{n-1} + \tfrac{y_n}{2}\right]"
               rf" = {d['trapezoid']:,.2f}\quad(\text{{{err_t} }}{d['err_trapezoid']:+,.2f})")

        st.markdown(tr("**5. Simpson's rule.** Through each pair of strips put a parabola. Where do the weights "
                       "$1, 4, 1$ come from? Centre the pair at $0$ and integrate $p + qx + rx^2$:",
                       "**5. Rregulli i Simpsonit.** Nëpër çdo çift shiritash vendos një parabolë. Nga vijnë peshat "
                       "$1, 4, 1$? Vendose çiftin me qendër në $0$ dhe integro $p + qx + rx^2$:"))
        _latex(r"\int_{-h}^{h}(p + qx + rx^2)\,dx = 2ph + \tfrac{2}{3}rh^3,\qquad "
               r"y(-h) + 4y(0) + y(h) = 6p + 2rh^2\;\Rightarrow\;\int_{-h}^{h} = \frac{h}{3}\left(y_0 + 4y_1 + "
               r"y_2\right)")
        st.markdown(tr("The odd term $qx$ integrates to $0$ on the symmetric interval. Adding all pairs gives the "
                       "weights $1, 4, 2, 4, \\dots, 2, 4, 1$ (inner even nodes belong to two pairs):",
                       "Kufiza tek $qx$ integrohet në $0$ në intervalin simetrik. Mbledhja e të gjitha çifteve jep "
                       "peshat $1, 4, 2, 4, \\dots, 2, 4, 1$ (nyjet e brendshme çift u përkasin dy çifteve):"))
        _latex(rf"\text{{{tr('first pair', 'çifti i parë')}: }}\frac{{{h:.4f}}}{{3}}\left({y[0]:.2f} + 4\cdot{y[1]:.2f} "
               rf"+ {y[2]:.2f}\right) = {d['simp_first']:,.2f}\qquad S = {d['simpson']:,.2f}\quad(\text{{{err_t} }}"
               rf"{_err(d['err_simpson'])})")
        better = abs(d["err_trapezoid"] / d["err_simpson"]) if d["err_simpson"] else float("inf")
        st.markdown(tr(f"Same {intervals + 1} function values, but the Simpson error is {better:,.0f}× smaller than "
                       "the trapezoid error.",
                       f"Të njëjtat {intervals + 1} vlera të funksionit, por gabimi i Simpsonit është {better:,.0f}× "
                       "më i vogël se gabimi i trapezit."))

        st.markdown(tr("**6. Predict the errors before measuring them** (Euler–Maclaurin: only the ends of the "
                       "interval matter). $g_0$ is a cosine, so its derivatives are exact: "
                       "$f' = -I_0B\\omega\\sin$, $f''' = I_0B\\omega^3\\sin$, with $\\omega = \\pi/12$.",
                       "**6. Parashiko gabimet para se t'i masësh** (Euler–Maclaurin: kanë rëndësi vetëm skajet e "
                       "intervalit). $g_0$ është kosinus, prandaj derivatet e tij janë të sakta: "
                       "$f' = -I_0B\\omega\\sin$, $f''' = I_0B\\omega^3\\sin$, me $\\omega = \\pi/12$."))
        _latex(rf"T - H \approx \frac{{h^2}}{{12}}\big(f'(b) - f'(a)\big) = {d['pred_trap']:+,.2f}\quad"
               rf"(\text{{{meas_t} }}{d['err_trapezoid']:+,.2f})")
        _latex(rf"S - H \approx \frac{{h^4}}{{180}}\big(f'''(b) - f'''(a)\big) = {_err(d['pred_simp'])}\quad"
               rf"(\text{{{meas_t} }}{_err(d['err_simpson'])})")
        if intervals < 6:
            st.markdown(tr(f"With only $n = {intervals}$ intervals these formulas are a rough guide: they describe the "
                           "error for small $h$. Increase $n$ and prediction and measurement meet.",
                           f"Me vetëm $n = {intervals}$ intervale këto formula janë udhëzues i përafërt: ato "
                           "përshkruajnë gabimin për $h$ të vogël. Rrit $n$ dhe parashikimi e matja takohen."))
        else:
            st.markdown(tr("Prediction and measurement agree: the error is not random, it follows from the shape of "
                           "the curve.",
                           "Parashikimi dhe matja përputhen: gabimi nuk është i rastësishëm, ai del nga forma e "
                           "lakores."))

        st.markdown(tr("**7. Guaranteed error bounds** (the textbook formulas). With $|\\cos| \\le 1$: "
                       "$\\max|f''| = I_0B\\omega^2$, $\\max|f^{(4)}| = I_0B\\omega^4$:",
                       "**7. Kufijtë e garantuar të gabimit** (formulat e librit mësimor). Me $|\\cos| \\le 1$: "
                       "$\\max|f''| = I_0B\\omega^2$, $\\max|f^{(4)}| = I_0B\\omega^4$:"))
        _latex(rf"|E_T| \le \frac{{(b-a)h^2}}{{12}}\max|f''| = {d['bound_trap']:,.2f}\ \ "
               rf"(\text{{{meas_t} }}{abs(d['err_trapezoid']):,.2f}),\qquad "
               rf"|E_S| \le \frac{{(b-a)h^4}}{{180}}\max|f^{{(4)}}| = {_sci(d['bound_simp'])}\ \ "
               rf"(\text{{{meas_t} }}{_sci(abs(d['err_simpson']))})")
        st.markdown(tr("A bound is a guarantee, not an estimate: the true error is always below it, here by about "
                       f"a factor {d['bound_trap'] / abs(d['err_trapezoid']):.1f} (trapezoid) and "
                       f"{d['bound_simp'] / abs(d['err_simpson']):.1f} (Simpson).",
                       "Kufiri është garanci, jo vlerësim: gabimi i vërtetë është gjithmonë nën të, këtu afërsisht "
                       f"me faktor {d['bound_trap'] / abs(d['err_trapezoid']):.1f} (trapezi) dhe "
                       f"{d['bound_simp'] / abs(d['err_simpson']):.1f} (Simpsoni)."))

        st.markdown(tr(f"**8. Double the number of intervals** ($n = {intervals} \\to {2 * intervals}$). If the "
                       "error is $C h^p$, halving $h$ divides it by $2^p$:",
                       f"**8. Dyfisho numrin e intervaleve** ($n = {intervals} \\to {2 * intervals}$). Nëse gabimi "
                       "është $C h^p$, përgjysmimi i $h$ e pjesëton me $2^p$:"))
        _latex(rf"\text{{{tr('Riemann', 'Rimani')}: }}{d['ratio_riemann']:.2f},\qquad "
               rf"\text{{{tr('trapezoid', 'trapezi')}: }}{d['ratio_trapezoid']:.2f}"
               rf"\ (2^2 = 4),\qquad \text{{{tr('Simpson', 'Simpsoni')}: }}{d['ratio_simpson']:.2f}\ (2^4 = 16)")
        if half:
            st.markdown(tr("Riemann is first order here (ratio ≈ 2): the end value $y_n$ at noon is not $0$, so the "
                           "rectangles lose a whole triangle per strip.",
                           "Rimani këtu është i rendit të parë (raporti ≈ 2): vlera në fund $y_n$ në mesditë nuk "
                           "është $0$, prandaj drejtkëndëshat humbin një trekëndësh të tërë në çdo shirit."))
        else:
            st.markdown(tr("Riemann matches the trapezoid over the full day because both end values are $0$. "
                           "Switch to sunrise → noon to see it drop to first order.",
                           "Rimani përputhet me trapezin për gjithë ditën sepse të dyja vlerat në skaje janë $0$. "
                           "Kalo te lindja → mesdita për ta parë të bjerë në rendin e parë."))

        st.markdown(tr("**9. Why Simpson is so much better.** A parabola follows the curvature that straight lines "
                       "miss. Simpson is even exact for cubics (the $x^3$ term integrates to $0$ on a symmetric pair), "
                       "so its error starts with $f^{(4)}$ and $h^4$.",
                       "**9. Pse Simpsoni është kaq më i mirë.** Parabola e ndjek lakimin që vijat e drejta e humbin. "
                       "Simpsoni është i saktë edhe për polinomet e shkallës së tretë (kufiza $x^3$ integrohet në $0$ "
                       "në një çift simetrik), prandaj gabimi i tij fillon me $f^{(4)}$ dhe $h^4$."))

        st.markdown(tr(f"**10. What it means for our data.** PVGIS gives one value per hour. The closest grid here is "
                       f"$n = {d['n_hour']}$ ($h = {60 * d['h_hour']:.1f}$ min):",
                       f"**10. Çfarë do të thotë për të dhënat tona.** PVGIS jep një vlerë në orë. Rrjeta më e afërt "
                       f"këtu është $n = {d['n_hour']}$ ($h = {60 * d['h_hour']:.1f}$ min):"))
        _latex(rf"\text{{{tr('trapezoid error', 'gabimi i trapezit')} }}{d['err_trap_hour']:+,.2f}\ "
               rf"({pct(d['err_trap_hour'])}),\qquad "
               rf"\text{{{tr('Simpson error', 'gabimi i Simpsonit')} }}{_err(d['err_simp_hour'])}\ "
               rf"({pct(d['err_simp_hour'])})")
        st.markdown(tr("The project sums the hourly power with the trapezoid rule (`energy.daily_kwh`). On a smooth "
                       "clear day Simpson would be more accurate, but real days have clouds: the curve jumps from "
                       "hour to hour and is not a smooth parabola, so Simpson's advantage disappears. With hourly "
                       "steps the trapezoid error on a clear day is a fraction of a percent.",
                       "Projekti e mbledh fuqinë orare me rregullin e trapezit (`energy.daily_kwh`). Në një ditë të "
                       "kthjellët dhe të lëmuar Simpsoni do të ishte më i saktë, por ditët reale kanë re: lakorja "
                       "kërcen nga ora në orë dhe nuk është parabolë e lëmuar, prandaj përparësia e Simpsonit zhduket. "
                       "Me hapa orarë gabimi i trapezit në një ditë të kthjellët është më pak se një përqind."))


def function_study(beta: float, d: dict[str, Any], study: dict[str, Any]) -> None:
    """Every property of E(β) through E′ and E″, steps 1–9 with the numbers of the current slider."""
    A, B, C, R = d["A"], d["B"], d["C"], d["R"]
    bs = d["beta_star"]
    pt = study["points"]

    with st.expander(tr("Step by step: every property of E(β) from its derivatives ",
                        "Hap pas hapi: çdo veti e E(β) nga derivatet e tij ") + _follow("slider")):
        st.markdown(tr("**1. Where the shape of $E(\\beta)$ comes from.** For one hour, the irradiance on the panel "
                       "(isotropic sky) is beam × $\\cos\\theta$ + sky diffuse + ground reflection, with "
                       "$\\cos\\theta = \\sin e\\cos\\beta + \\cos e\\sin\\beta\\cos(a-\\gamma)$ (sun elevation $e$, "
                       "azimuth $a$, panel azimuth $\\gamma$):",
                       "**1. Nga vjen forma e $E(\\beta)$.** Për një orë, rrezatimi mbi panel (qiell izotropik) është "
                       "rrezatimi direkt × $\\cos\\theta$ + rrezatimi difuz i qiellit + reflektimi nga toka, me "
                       "$\\cos\\theta = \\sin e\\cos\\beta + \\cos e\\sin\\beta\\cos(a-\\gamma)$ (lartësia e diellit "
                       "$e$, azimuti $a$, azimuti i panelit $\\gamma$):"))
        _latex(r"G(\beta) = \text{DNI}\cos\theta + \text{DHI}\,\frac{1+\cos\beta}{2} + "
               r"\rho\,\text{GHI}\,\frac{1-\cos\beta}{2},\qquad \text{DNI}\sin e = \text{BHI}")
        st.markdown(tr("Every term is a number times $\\cos\\beta$, $\\sin\\beta$ or $1$. Adding all hours of the "
                       "year (weights $w$, factor $K$ from W/m² to kWh) keeps that form:",
                       "Çdo kufizë është një numër herë $\\cos\\beta$, $\\sin\\beta$ ose $1$. Mbledhja e të gjitha "
                       "orëve të vitit (peshat $w$, faktori $K$ nga W/m² në kWh) e ruan këtë formë:"))
        _latex(r"E(\beta) = A\cos\beta + B\sin\beta + C,\quad "
               r"A = \sum wK\left(\text{BHI} + \tfrac{\text{DHI}}{2} - \tfrac{\rho\,\text{GHI}}{2}\right),\quad "
               r"B = \sum wK\,\text{DNI}\cos e\cos(a-\gamma)")
        _latex(r"C = \sum wK\left(\tfrac{\text{DHI}}{2} + \tfrac{\rho\,\text{GHI}}{2}\right)")

        st.markdown(tr("**2. The numbers for Gjilan** (19-year mean, south-facing):",
                       "**2. Numrat për Gjilanin** (mesatarja 19-vjeçare, nga jugu):"))
        _latex(rf"A = {A:,.2f},\quad B = {B:,.2f},\quad C = {C:,.2f}\ \text{{kWh}}")

        st.markdown(tr("**3. Domain, continuity, zeros and sign.** A panel can stand between $0^\\circ$ (flat roof) and "
                       "$90^\\circ$ (wall). Sine, cosine and constants are continuous, so $E$ is too, and a continuous "
                       "function on a closed interval has a maximum and a minimum (Extreme Value Theorem). There "
                       "$\\cos\\beta \\ge 0$ and $\\sin\\beta \\ge 0$, and $A, B, C$ are positive:",
                       "**3. Bashkësia e përkufizimit, vazhdueshmëria, zerot dhe shenja.** Paneli mund të qëndrojë midis "
                       "$0^\\circ$ (çati e sheshtë) dhe $90^\\circ$ (mur). Sinusi, kosinusi dhe konstantet janë të "
                       "vazhdueshme, prandaj edhe $E$, dhe një funksion i vazhdueshëm në një segment të mbyllur ka "
                       "maksimum dhe minimum (Teorema e Vajershtrasit). Aty $\\cos\\beta \\ge 0$ dhe $\\sin\\beta \\ge 0$, "
                       "kurse $A, B, C$ janë pozitive:"))
        _latex(rf"E(\beta) \ge C = {C:,.2f} > 0\;\Rightarrow\;\text{{{tr('positive, no zeros', 'pozitiv, pa zero')}}}")

        st.markdown(tr("**4. First derivative and critical point.** Set $E'$ to zero:", "**4. Derivati i parë dhe pika kritike.** Barazo $E'$ me zero:"))
        _latex(rf"E'(\beta) = -A\sin\beta + B\cos\beta = 0\;\Rightarrow\;\tan\beta^* = \frac{{B}}{{A}} = "
               rf"\frac{{{B:,.2f}}}{{{A:,.2f}}} = {d['tan_star']:.4f}\;\Rightarrow\;\beta^* = "
               rf"\arctan({d['tan_star']:.4f}) = {bs:.2f}^\circ")

        st.markdown(tr("The tangent only increases on $[0^\\circ, 90^\\circ)$, so it takes the value $B/A$ once: there is "
                       "**one** critical point.",
                       "Tangjenti vetëm rritet në $[0^\\circ, 90^\\circ)$, prandaj e merr vlerën $B/A$ një herë: ka "
                       "**një** pikë kritike."))

        st.markdown(tr("**5. Monotonicity.** For $\\beta < 90^\\circ$ take out the positive factor $A\\cos\\beta$:",
                       "**5. Monotonia.** Për $\\beta < 90^\\circ$ nxirr si faktor $A\\cos\\beta$, që është pozitiv:"))
        _latex(r"E'(\beta) = A\cos\beta\left(\frac{B}{A} - \tan\beta\right)\quad\Rightarrow\quad "
               rf"\begin{{cases}}\beta < {bs:.2f}^\circ: & E' > 0\ \text{{({tr('increasing', 'rritës')})}}\\"
               rf"\beta > {bs:.2f}^\circ: & E' < 0\ \text{{({tr('decreasing', 'zbritës')})}}\end{{cases}}")
        st.markdown(tr("Why does the sign of $E'$ decide this? The Mean Value Theorem: for $\\beta_1 < \\beta_2$ there is a "
                       "$c$ between them with",
                       "Pse vendos shenja e $E'$? Teorema e Lagranzhit (e vlerës së mesme): për $\\beta_1 < \\beta_2$ "
                       "ekziston një $c$ midis tyre me"))
        _latex(r"E(\beta_2) - E(\beta_1) = E'(c)\,(\beta_2 - \beta_1),")
        st.markdown(tr("so if $E'$ is positive on the interval, then $E(\\beta_2) > E(\\beta_1)$.",
                       "prandaj, nëse $E'$ është pozitiv në interval, atëherë $E(\\beta_2) > E(\\beta_1)$."))

        st.markdown(tr("**6. Maximum and minimum.** $E$ rises up to $\\beta^*$ and then falls, so $\\beta^*$ is the **global "
                       "maximum**. How high is it? Write $A\\cos\\beta + B\\sin\\beta = R\\cos(\\beta - "
                       "\\beta^*)$ (harmonic addition). The cosine is at most $1$:",
                       "**6. Maksimumi dhe minimumi.** $E$ rritet deri te $\\beta^*$ dhe pastaj zbret, prandaj $\\beta^*$ është "
                       "**maksimumi global**. Sa i lartë është? Shkruaj $A\\cos\\beta + B\\sin\\beta = R\\cos(\\beta - "
                       "\\beta^*)$ (mbledhja harmonike). Kosinusi është më së shumti $1$:"))
        _latex(rf"E_{{\max}} = R + C = {R:,.2f} + {C:,.2f} = {d['e_max_cf']:,.2f}\ \text{{kWh}}")
        st.markdown(tr("There is no other critical point, so the **minimum** is at an end of the domain. Compare the two:",
                       "Nuk ka pikë tjetër kritike, prandaj **minimumi** është në një skaj. Krahaso të dy skajet:"))
        _latex(rf"E(0^\circ) = A + C = {pt['e'][0]:,.2f},\qquad E(90^\circ) = B + C = {pt['e'][2]:,.2f}\ \text{{kWh}}"
               rf"\;\Rightarrow\;\text{{{tr('minimum at', 'minimumi në')} }}{study['min']['tilt']:.0f}^\circ")

        st.markdown(tr("**7. Second derivative and concavity.** Differentiate once more. On $[0^\\circ, 90^\\circ]$ sine and "
                       "cosine are never negative and never both $0$, and $A, B > 0$, so $E'' < 0$ **everywhere**: $E$ is "
                       "**concave**. At $\\beta^*$ this is the second-derivative test for a maximum:",
                       "**7. Derivati i dytë dhe konkaviteti.** Derivo edhe një herë. Në $[0^\\circ, 90^\\circ]$ sinusi dhe "
                       "kosinusi nuk janë kurrë negativë dhe kurrë të dy $0$, dhe $A, B > 0$, prandaj $E'' < 0$ **kudo**: "
                       "$E$ është **konkav**. Në $\\beta^*$ ky është testi i derivatit të dytë për maksimum:"))
        _latex(rf"E''(\beta) = -A\cos\beta - B\sin\beta,\qquad E''(\beta^*) = -\sqrt{{A^2+B^2}} = -R = "
               rf"-{R:,.2f}\ \text{{kWh/rad}}^2")
        _latex(rf"\text{{{tr('per degree', 'për gradë')}: }}E''(\beta^*)\cdot\left(\frac{{\pi}}{{180}}\right)^2 = "
               rf"{d['d2_star_deg']:.3f}\ \text{{kWh/}}^\circ{{}}^2 < 0\;\Rightarrow\;"
               rf"\text{{{tr('maximum', 'maksimum')}}}")
        st.markdown(tr("(Degrees: $1^\\circ = \\frac{\\pi}{180}$ rad, so by the chain rule each derivative "
                       "with respect to degrees gets one factor $\\frac{\\pi}{180}$.)",
                       "(Gradët: $1^\\circ = \\frac{\\pi}{180}$ rad, prandaj sipas rregullit të zinxhirit çdo derivat sipas "
                       "gradëve merr një faktor $\\frac{\\pi}{180}$.)"))

        st.markdown(tr("**8. Inflection.** An inflection point needs $E'' = 0$ and a change of sign. With $E'' = "
                       "-R\\cos(\\beta - \\beta^*)$ this happens first $90^\\circ$ away from $\\beta^*$:",
                       "**8. Pika e infleksionit.** Ajo kërkon $E'' = 0$ dhe ndryshim të shenjës. Me $E'' = "
                       "-R\\cos(\\beta - \\beta^*)$ kjo ndodh së pari $90^\\circ$ larg nga $\\beta^*$:"))
        _latex(rf"\beta^* \pm 90^\circ = {study['inflections'][0]:.2f}^\circ,\ {study['inflections'][1]:.2f}^\circ"
               rf"\;\notin\;[0^\circ, 90^\circ]\;\Rightarrow\;\text{{{tr('no inflection point', 'nuk ka pikë infleksioni')}}}")

        st.markdown(tr(f"**9. At your slider value $\\beta = {beta:g}^\\circ$** (per degree, factor $\\frac{{\\pi}}{{180}}$ "
                       "for each derivative):",
                       f"**9. Te vlera juaj $\\beta = {beta:g}^\\circ$** (për gradë, faktori $\\frac{{\\pi}}{{180}}$ për "
                       "çdo derivat):"))
        _latex(rf"E = {A:,.1f}\cos {beta:g}^\circ + {B:,.1f}\sin {beta:g}^\circ + {C:,.1f} = {d['e_cf']:,.1f}\ \text{{kWh}}")
        _latex(rf"E' = \left(-{A:,.1f}\sin {beta:g}^\circ + {B:,.1f}\cos {beta:g}^\circ\right)\tfrac{{\pi}}{{180}} = "
               rf"{d['d1_cf']:+.3f}\ \text{{kWh/}}^\circ,\qquad E'' = {d['d2_cf']:+.4f}\ \text{{kWh/}}^\circ{{}}^2")
        st.markdown(tr("These proofs hold for the formula. The hour-by-hour computation sets hours with the sun behind the "
                       "panel to $0$, which adds small kinks, so there the same properties were **checked** on a "
                       "$1^\\circ$ grid, not proved.",
                       "Këto vërtetime vlejnë për formulën. Llogaritja orë pas ore i bën $0$ orët kur dielli është pas "
                       "panelit, gjë që shton thyerje të vogla, prandaj aty të njëjtat veti u **kontrolluan** në një "
                       "rrjetë $1^\\circ$, nuk u vërtetuan."))


def optimization_1d(beta: float, d: dict[str, Any], best: dict[str, Any]) -> None:
    """Best tilt from E′(β) = 0, steps 1–5 with the numbers of the current slider."""
    bs = d["beta_star"]
    path = d["newton"]

    with st.expander(tr("Step by step: best tilt from E′(β) = 0 ", "Hap pas hapi: pjerrësia më e mirë nga E′(β) = 0 ")
                     + _follow("slider")):
        st.markdown(tr("**1. The question.** Which tilt $\\beta$ gives the most energy per year? $E(\\beta)$ is a "
                       "function of one variable; at a maximum the derivative is $0$ and the second derivative is "
                       "negative.",
                       "**1. Pyetja.** Cila pjerrësi $\\beta$ jep më shumë energji në vit? $E(\\beta)$ është funksion "
                       "i një ndryshoreje; në maksimum derivati është $0$ dhe derivati i dytë është negativ."))

        st.markdown(tr("**2. The formula's answer.** Without the clip (sun behind the panel) $E(\\beta) = A\\cos\\beta + "
                       "B\\sin\\beta + C$, and $E' = 0$ can be solved by hand (derived in the Function study tab):",
                       "**2. Përgjigjja e formulës.** Pa prerjen (dielli pas panelit) $E(\\beta) = A\\cos\\beta + "
                       "B\\sin\\beta + C$, dhe $E' = 0$ zgjidhet me dorë (nxjerrja te skeda Studimi i funksionit):"))
        _latex(rf"\beta^* = \arctan\frac{{B}}{{A}} = {bs:.2f}^\circ,\qquad E_{{\max}} = {d['e_max_cf']:,.2f}\ \text{{kWh}},"
               rf"\qquad E''(\beta^*) = {d['d2_star_deg']:.3f}\ \text{{kWh/}}^\circ{{}}^2")

        diff = bs - best["brent_tilt"]
        st.markdown(tr("**3. Check with the real computation.** In some hours the sun is behind the panel "
                       "($\\cos\\theta < 0$); those hours give $0$, not a negative number, which the formula above "
                       "does not know. The project therefore also computes $E(\\beta)$ hour by hour and maximises it "
                       f"numerically (Brent's method): **{best['brent_tilt']:.2f}°**, {best['brent_kwh']:,.1f} kWh, "
                       f"{best['gain_vs_flat_pct']:+.1f} % compared with a flat panel. The formula is off by only "
                       f"{abs(diff):.2f}°: it explains the answer, the computation refines it.",
                       "**3. Kontrollo me llogaritjen e vërtetë.** Në disa orë dielli është pas panelit "
                       "($\\cos\\theta < 0$); këto orë japin $0$, jo numër negativ, gjë që formula më sipër nuk e di. "
                       "Prandaj projekti e llogarit $E(\\beta)$ edhe orë pas ore dhe e maksimizon numerikisht "
                       f"(metoda e Brentit): **{best['brent_tilt']:.2f}°**, {best['brent_kwh']:,.1f} kWh, "
                       f"{best['gain_vs_flat_pct']:+.1f} % krahasuar me një panel horizontal. Formula gabon vetëm me "
                       f"{abs(diff):.2f}°: ajo e shpjegon përgjigjen, llogaritja e saktëson."))

        if lang() == "sq":
            move = "rrite" if d["d1_grid"] > 0.05 else "zvogëloje" if d["d1_grid"] < -0.05 else "mbaje"
            st.markdown(f"**4. Te vlera juaj $\\beta = {beta}^\\circ$.** Në lakoren orë pas ore (diferenca qendrore, "
                        f"rrjetë $1^\\circ$): E = {d['e_grid']:,.1f} kWh, $E' = {d['d1_grid']:+.2f}$ kWh/°, prandaj "
                        f"**{move}** pjerrësinë. Sa? Metoda e Njutonit gjen ku $E' = 0$ (skeda Njutoni, e zbatuar te "
                        "$E'$ në vend të $f$):")
        else:
            move = "increase" if d["d1_grid"] > 0.05 else "decrease" if d["d1_grid"] < -0.05 else "keep"
            st.markdown(f"**4. At your slider value $\\beta = {beta}^\\circ$.** On the hour-by-hour curve "
                        f"(central differences, $1^\\circ$ grid): E = {d['e_grid']:,.1f} kWh, "
                        f"$E' = {d['d1_grid']:+.2f}$ kWh/°, so **{move}** the tilt. How far? Newton's method finds "
                        "where $E' = 0$ (the Newton tab, applied to $E'$ instead of $f$):")
        _latex(rf"\beta_{{k+1}} = \beta_k - \frac{{E'(\beta_k)}}{{E''(\beta_k)}},\qquad \beta_1 = {beta} - "
               rf"\frac{{{d['d1_cf']:+.3f}}}{{{d['d2_cf']:.4f}}} = {path[1]:.3f}^\circ")
        _latex(r"\beta:\ " + r"\to ".join(f"{x:.4f}" for x in path) + r"^\circ")
        st.markdown(tr("The steps use the exact derivatives of the formula: on the grid, $E''$ at the ends "
                       "($0^\\circ$, $90^\\circ$) comes from a one-sided difference and is not reliable.",
                       "Hapat përdorin derivatet e sakta të formulës: në rrjetë, $E''$ në skaje ($0^\\circ$, "
                       "$90^\\circ$) vjen nga një diferencë e njëanshme dhe nuk është e besueshme.")
                    + (tr(" Here the first step overshoots: far from the top $E''$ is small, so $-E'/E''$ is large. "
                          "Newton still converges, because the next points are closer.",
                          " Këtu hapi i parë kalon përtej majës: larg majës $E''$ është i vogël, prandaj $-E'/E''$ është i "
                          "madh. Njutoni prapë konvergjon, sepse pikat e ardhshme janë më afër.")
                       if any(x < 0 or x > 90 for x in path) else ""))

        lo, hi = bs - d["band_half"], bs + d["band_half"]
        band = best["band_within"]["1pct"]
        st.markdown(tr("**5. The top is flat.** Second-order Taylor polynomial at $\\beta^*$ "
                       "($E'(\\beta^*) = 0$):",
                       "**5. Maja është e sheshtë.** Polinomi i Tejlorit i rendit të dytë në $\\beta^*$ "
                       "($E'(\\beta^*) = 0$):"))
        _latex(rf"E(\beta^*+\Delta) \approx E_{{\max}} + \tfrac12 E''(\beta^*)\Delta^2 \;\Rightarrow\; "
               rf"1\,\%\text{{ {tr('loss at', 'humbje në')} }}\Delta = "
               rf"\sqrt{{\frac{{2\cdot 0.01\cdot E_{{\max}}}}{{|E''(\beta^*)|}}}} = "
               rf"{d['band_half']:.1f}^\circ\;\Rightarrow\;{lo:.1f}^\circ\ldots{hi:.1f}^\circ")
        st.markdown(tr(f"The hour-by-hour curve gives {band[0]:.0f}°–{band[1]:.0f}°. Any roof between roughly 20° and "
                       "40° loses less than 1 %: the exact tilt matters much less than facing south.",
                       f"Lakorja orë pas ore jep {band[0]:.0f}°–{band[1]:.0f}°. Çdo çati afërsisht midis 20° dhe 40° "
                       "humb më pak se 1 %: pjerrësia e saktë ka shumë më pak rëndësi se drejtimi nga jugu."))


def optimization_2d(d: dict[str, Any], best: dict[str, Any]) -> None:
    """Gradient at the slider point and the Hessian test at the optimum, steps 10–12."""
    h = d["hessian"]
    ev = d["eigenvalues"]
    db, dg = d["d_beta"], d["d_gamma"]
    far = abs(d["delta"][0]) > 10 or abs(d["delta"][1]) > 30

    with st.expander(tr("Step by step: gradient and Hessian ", "Hap pas hapi: gradienti dhe Hesiani ") + _follow()):
        st.markdown(tr("This part uses the full model: free-standing panels with the cell temperature (Faiman), "
                       f"so the best value is {best['kwh']:,.1f} kWh instead of the 25 °C value above. Now $E$ "
                       "depends on two variables, tilt $\\beta$ and azimuth $\\gamma$.",
                       "Kjo pjesë përdor modelin e plotë: panele në mbajtëse të lirë me temperaturën e qelizës "
                       f"(Faiman), prandaj vlera më e mirë është {best['kwh']:,.1f} kWh në vend të vlerës me 25 °C më "
                       "sipër. Tani $E$ varet nga dy ndryshore, pjerrësia $\\beta$ dhe azimuti $\\gamma$."))

        toward_south = (dg > 0) == (d["azimuth"] < 180)
        if lang() == "sq":
            tb = "rrite" if db > 0 else "zvogëloje"
            turn = (f"{'rrite' if dg > 0 else 'zvogëloje'} azimutin $\\gamma$ (rrotullo "
                    f"{'në drejtim të akrepave të orës' if dg > 0 else 'kundër akrepave të orës'}, "
                    f"{'drejt jugut' if toward_south else 'larg jugut'})")
        else:
            tb = "increase" if db > 0 else "decrease"
            turn = (f"{'increase' if dg > 0 else 'decrease'} the azimuth $\\gamma$ (turn "
                    f"{'clockwise' if dg > 0 else 'counter-clockwise'}, "
                    f"{'toward' if toward_south else 'away from'} south)")
        st.markdown(tr(f"**10. The gradient at $(\\beta, \\gamma) = ({d['tilt']:.0f}^\\circ, {d['azimuth']:.0f}^\\circ)$.** "
                       "The partial derivatives come from central differences on the $2^\\circ \\times 5^\\circ$ grid:",
                       f"**10. Gradienti në $(\\beta, \\gamma) = ({d['tilt']:.0f}^\\circ, {d['azimuth']:.0f}^\\circ)$.** "
                       "Derivatet e pjesshme dalin nga diferencat qendrore në rrjetën $2^\\circ \\times 5^\\circ$:"))
        _latex(rf"\nabla E = \left(\frac{{\partial E}}{{\partial\beta}}, \frac{{\partial E}}{{\partial\gamma}}\right)"
               rf" = ({db:+.2f},\ {dg:+.2f})\ \text{{kWh/}}^\circ,\qquad |\nabla E| = \sqrt{{({db:.2f})^2 + "
               rf"({dg:.2f})^2}} = {d['grad_norm']:.2f}")
        if d["grad_norm"] < 1:
            st.markdown(tr("The gradient is almost zero: this point is at the top.",
                           "Gradienti është pothuajse zero: kjo pikë është në majë."))
        else:
            st.markdown(tr(f"The gradient points uphill: **{tb}** the tilt and **{turn}**. Following it step by step "
                           "leads to the maximum.",
                           f"Gradienti drejtohet përpjetë: **{tb}** pjerrësinë dhe **{turn}**. Duke e ndjekur "
                           "hap pas hapi arrihet te maksimumi."))

        st.markdown(tr(f"**11. The maximum: $\\nabla E = 0$ and the Hessian.** A numerical optimiser (L-BFGS-B) finds "
                       f"$\\beta = {best['tilt']:.2f}^\\circ$, $\\gamma = {best['azimuth']:.2f}^\\circ$ (south), "
                       f"{best['kwh']:,.1f} kWh. The second derivatives there (`scipy.differentiate`) form the "
                       "Hessian matrix:",
                       f"**11. Maksimumi: $\\nabla E = 0$ dhe Hesiani.** Një optimizues numerik (L-BFGS-B) gjen "
                       f"$\\beta = {best['tilt']:.2f}^\\circ$, $\\gamma = {best['azimuth']:.2f}^\\circ$ (jug), "
                       f"{best['kwh']:,.1f} kWh. Derivatet e dyta aty (`scipy.differentiate`) formojnë matricën "
                       "Hesiane:"))
        _latex(rf"H = \begin{{pmatrix}} E_{{\beta\beta}} & E_{{\beta\gamma}} \\ E_{{\gamma\beta}} & "
               rf"E_{{\gamma\gamma}} \end{{pmatrix}} = \begin{{pmatrix}} {h[0, 0]:.4f} & {h[0, 1]:.4f} \\ "
               rf"{h[1, 0]:.4f} & {h[1, 1]:.4f} \end{{pmatrix}}\ \text{{kWh/}}^\circ{{}}^2")
        _latex(rf"D = E_{{\beta\beta}}E_{{\gamma\gamma}} - E_{{\beta\gamma}}^2 = ({h[0, 0]:.4f})({h[1, 1]:.4f}) - "
               rf"({h[0, 1]:.4f})^2 = {d['D']:.4f} > 0,\qquad E_{{\beta\beta}} < 0\;\Rightarrow\;"
               rf"\text{{{tr('maximum', 'maksimum')}}}")
        st.markdown(tr(f"Same result with the eigenvalues: {ev[0]:.4f} and {ev[1]:.4f}, both negative, so $E$ curves "
                       "down in every direction. $E_{\\beta\\gamma} \\approx 0$: tilt and azimuth act almost "
                       "independently near the optimum.",
                       f"I njëjti rezultat me vlerat vetjake: {ev[0]:.4f} dhe {ev[1]:.4f}, të dyja negative, prandaj "
                       "$E$ përkulet poshtë në çdo drejtim. $E_{\\beta\\gamma} \\approx 0$: pjerrësia dhe azimuti "
                       "veprojnë pothuajse në mënyrë të pavarur afër optimumit."))

        st.markdown(tr("**12. What the Hessian means in practice.** Near the top $E$ is a quadratic bowl "
                       "(second-order Taylor polynomial in two variables, $\\nabla E = 0$):",
                       "**12. Çfarë do të thotë Hesiani në praktikë.** Afër majës $E$ është një sipërfaqe kuadratike "
                       "(polinomi i Tejlorit i rendit të dytë me dy ndryshore, $\\nabla E = 0$):"))
        _latex(rf"E(x^* + \Delta) \approx E^* + \tfrac12\,\Delta^{{\mathsf T}} H\,\Delta,\qquad "
               rf"\sqrt{{\frac{{E_{{\beta\beta}}}}{{E_{{\gamma\gamma}}}}}} = \sqrt{{\frac{{{h[0, 0]:.4f}}}{{{h[1, 1]:.4f}}}}}"
               rf" = {d['equal_loss']:.2f}")
        st.markdown(tr(f"So $1^\\circ$ of wrong tilt costs as much as {d['equal_loss']:.2f}° of wrong azimuth: the "
                       "energy is less sensitive to the direction than to the tilt, near the optimum.",
                       f"Pra $1^\\circ$ pjerrësi e gabuar kushton sa {d['equal_loss']:.2f}° azimut i gabuar: afër "
                       "optimumit energjia është më pak e ndjeshme ndaj drejtimit se ndaj pjerrësisë."))
        _latex(rf"\Delta = ({d['delta'][0]:+.1f}^\circ,\ {d['delta'][1]:+.1f}^\circ):\quad "
               rf"\tfrac12\Delta^{{\mathsf T}}H\Delta = {d['quad_loss']:+,.1f}\ \text{{kWh}}\quad"
               rf"\text{{{tr('vs grid', 'ndaj rrjetës')} }}{d['grid_loss']:+,.1f}\ \text{{kWh}}")
        if far:
            st.markdown(tr("This point is far from the optimum, so the quadratic model is only rough: a Taylor "
                           "polynomial describes the function near the point where it is built. Move the sliders "
                           "close to 30°, 180° and the two numbers agree.",
                           "Kjo pikë është larg optimumit, prandaj modeli kuadratik është vetëm i përafërt: një polinom "
                           "i Tejlorit e përshkruan funksionin afër pikës ku ndërtohet. Lëviz rrëshqitësit afër 30°, "
                           "180° dhe dy numrat përputhen."))
        else:
            st.markdown(tr("Close to the optimum the quadratic model and the real grid agree.",
                           "Afër optimumit modeli kuadratik dhe rrjeta reale përputhen."))


def regression(slope: float, d: dict[str, Any]) -> None:
    """Least squares for daily kWh vs cloud cover, steps 1–6 with the numbers of the current slider."""
    b, a = d["slope"], d["intercept"]
    near = d["mse"] - d["mse_min"] < 0.05

    with st.expander(tr("Step by step: least squares ", "Hap pas hapi: katrorët më të vegjël ") + _follow("slider")):
        st.markdown(tr(f"**1. The question.** Can the daily cloud cover $x$ (%, ERA5) predict the daily energy $y$ "
                       f"(kWh, 5 kWp at 35°)? We fit a straight line $y \\approx a + bx$ on the training years "
                       f"2005–2022 (n = {d['n']:,} days). Radiation is not used as input: it would be the answer "
                       "itself (target leakage).",
                       f"**1. Pyetja.** A mund ta parashikojë mbulimi ditor me re $x$ (%, ERA5) energjinë ditore $y$ "
                       f"(kWh, 5 kWp në 35°)? Përshtatim një drejtëz $y \\approx a + bx$ në vitet e trajnimit "
                       f"2005–2022 (n = {d['n']:,} ditë). Rrezatimi nuk përdoret si variabël hyrëse: do të ishte vetë "
                       "përgjigjja (rrjedhje e informacionit të objektivit, *target leakage*)."))

        st.markdown(tr("**2. How to measure a bad line.** Each day leaves a residual $e_i = y_i - a - bx_i$. We add "
                       "the squares: signs cannot cancel, big misses count more, and the result is smooth, so we can "
                       "differentiate it:",
                       "**2. Si matet një drejtëz e keqe.** Çdo ditë lë një mbetje $e_i = y_i - a - bx_i$. Mbledhim "
                       "katrorët: shenjat nuk anulohen, gabimet e mëdha llogariten më shumë, dhe rezultati është i "
                       "lëmuar, prandaj mund ta derivojmë:"))
        _latex(r"\text{SSE}(a, b) = \sum_{i=1}^{n}\left(y_i - a - bx_i\right)^2")

        st.markdown(tr("**3. Set both partial derivatives to zero** (the normal equations):",
                       "**3. Barazo të dy derivatet e pjesshme me zero** (ekuacionet normale):"))
        _latex(r"\frac{\partial\,\text{SSE}}{\partial a} = -2\sum\left(y_i - a - bx_i\right) = 0\;\Rightarrow\;"
               r"a = \bar y - b\,\bar x")
        _latex(r"\frac{\partial\,\text{SSE}}{\partial b} = -2\sum x_i\left(y_i - a - bx_i\right) = 0\;"
               r"\xRightarrow{\;a = \bar y - b\bar x\;}\; b^* = \frac{S_{xy}}{S_{xx}},\quad "
               r"S_{xy} = \sum(x_i-\bar x)(y_i-\bar y),\ S_{xx} = \sum(x_i-\bar x)^2")
        _latex(rf"\bar x = {d['x_mean']:.3f}\,\%,\quad \bar y = {d['y_mean']:.3f}\ \text{{kWh}},\quad "
               rf"S_{{xx}} = {d['sxx']:,.0f},\quad S_{{xy}} = {d['sxy']:,.0f}")
        _latex(rf"b^* = \frac{{{d['sxy']:,.0f}}}{{{d['sxx']:,.0f}}} = {b:.5f}\ \text{{kWh {tr('per', 'për')} \%}},"
               rf"\qquad a = {d['y_mean']:.3f} - ({b:.5f})({d['x_mean']:.3f}) = {a:.3f}\ \text{{kWh}}")

        st.markdown(tr("**4. Why this is a minimum.** Put $a = \\bar y - b\\bar x$ into SSE: what is left is a "
                       "parabola in $b$ that opens upward, so its only critical point is the minimum:",
                       "**4. Pse ky është minimum.** Vendos $a = \\bar y - b\\bar x$ në SSE: ajo që mbetet është një "
                       "parabolë në $b$ me degë lart, prandaj pika e saj e vetme kritike është minimumi:"))
        _latex(rf"\text{{SSE}}(b) = S_{{yy}} - 2b\,S_{{xy}} + b^2 S_{{xx}},\qquad \text{{SSE}}''(b) = 2S_{{xx}} > 0,"
               rf"\qquad \text{{SSE}}_{{\min}} = S_{{yy}} - b^* S_{{xy}} = {d['sse_min']:,.0f}")
        _latex(rf"\text{{MSE}} = \text{{SSE}}/n:\quad \text{{{tr('your', 'zgjedhja juaj')} }}b = {slope:+.3f}:\ {d['mse']:.2f},"
               rf"\qquad b^* = {b:+.3f}:\ {d['mse_min']:.2f},\qquad b = 0:\ {d['mse_mean']:.2f}\ \text{{kWh}}^2")
        st.markdown((tr("Your slope is at the bottom of the parabola. ", "Koeficienti juaj është në fund të parabolës. ")
                     if near else
                     tr(f"Your slope is {d['mse'] - d['mse_min']:.2f} kWh² above the minimum. ",
                        f"Koeficienti juaj është {d['mse'] - d['mse_min']:.2f} kWh² mbi minimum. "))
                    + tr("With $b = 0$ the line is just the mean $\\bar y$, and its MSE is the variance of $y$: that "
                         "is the error of knowing nothing about the clouds.",
                         "Me $b = 0$ drejtëza është thjesht mesatarja $\\bar y$, dhe MSE e saj është varianca e $y$: "
                         "ky është gabimi kur nuk dimë asgjë për retë."))

        st.markdown(tr("**5. How good is the line? $R^2$.** The share of the variance that the line removes, compared "
                       "with predicting the mean:",
                       "**5. Sa e mirë është drejtëza? $R^2$.** Pjesa e variancës që drejtëza e heq, krahasuar me "
                       "parashikimin me mesatare:"))
        _latex(rf"R^2 = 1 - \frac{{\text{{SSE}}_{{\min}}}}{{S_{{yy}}}} = 1 - \frac{{{d['sse_min']:,.0f}}}"
               rf"{{{d['syy']:,.0f}}} = {d['r2']:.3f} = r^2,\qquad r = \frac{{S_{{xy}}}}{{\sqrt{{S_{{xx}}S_{{yy}}}}}}"
               rf" = {d['r']:.3f}")
        st.markdown(tr(f"Cloud cover alone explains about {100 * d['r2']:.0f} % of the day-to-day differences. Each "
                       f"10 % more cloud costs {abs(10 * b):.2f} kWh per day.",
                       f"Vetëm mbulimi me re shpjegon rreth {100 * d['r2']:.0f} % të dallimeve nga dita në ditë. Çdo "
                       f"10 % re më shumë kushton {abs(10 * b):.2f} kWh në ditë."))

        st.markdown(tr(f"**6. Does it work on new data?** On the test year 2023, which the fit never saw: "
                       f"$R^2 = {d['r2_test']:.3f}$. Almost the same as on the training years, so the line is not "
                       "just memorising the past. With more weather inputs (temperature, humidity, …) the project's "
                       "linear model reaches $R^2 = 0.83$ on 2023 (M3); cloud cover is its strongest single input.",
                       f"**6. A funksionon në të dhëna të reja?** Në vitin e testimit 2023, që përshtatja nuk e pa "
                       f"kurrë: $R^2 = {d['r2_test']:.3f}$. Pothuajse njësoj si në vitet e trajnimit, prandaj "
                       "drejtëza nuk po e mëson përmendësh të kaluarën. Me më shumë variabla moti (temperatura, "
                       "lagështia, …) modeli linear i projektit arrin $R^2 = 0.83$ në 2023 (M3); mbulimi me re është "
                       "variabla e tij më e fortë."))


def beta(season: str, r0: float, d: dict[str, Any]) -> None:
    """Beta model of the clearness ratio and P(bad day), steps 7–12 with the numbers of the current inputs."""
    a, b = d["a"], d["b"]
    gap = abs(d["p_fit"] - d["p_emp"])

    with st.expander(tr("Step by step: beta distribution and P(bad day) ",
                        "Hap pas hapi: shpërndarja beta dhe P(ditë e keqe) ") + _follow("inputs")):
        st.markdown(tr(f"**7. The data.** For each day $r = $ kWh / clear-sky kWh (calibrated), so $r$ lies between 0 "
                       f"(dark) and 1 (perfectly clear). Season {season}: n = {d['n']:,} days. A day is *bad* if "
                       f"$r < r_0 = {r0:.2f}$.",
                       f"**7. Të dhënat.** Për çdo ditë $r = $ kWh / kWh me qiell të kthjellët (të kalibruar), prandaj "
                       f"$r$ është midis 0 (errësirë) dhe 1 (krejt e kthjellët). Stina {season}: n = {d['n']:,} ditë. "
                       f"Një ditë është *e keqe* nëse $r < r_0 = {r0:.2f}$."))

        st.markdown(tr("**8. The model.** The beta distribution lives on $[0, 1]$ and its two parameters can make it "
                       "rise, fall, or have a U shape:",
                       "**8. Modeli.** Shpërndarja beta është e përcaktuar në $[0, 1]$ dhe dy parametrat e saj mund ta bëjnë të "
                       "rritet, të bjerë, ose të ketë formë U:"))
        _latex(r"f(r) = \frac{r^{a-1}(1-r)^{b-1}}{B(a,b)},\qquad B(a,b) = \int_0^1 t^{a-1}(1-t)^{b-1}dt,"
               rf"\qquad \text{{{tr('mean', 'mesatarja')}}} = \frac{{a}}{{a+b}}")

        st.markdown(tr("**9. Find $a$ and $b$: maximum likelihood.** Choose the parameters that make the observed "
                       "days most probable. Take the log of the product of densities:",
                       "**9. Gjej $a$ dhe $b$: përgjasia maksimale.** Zgjidh parametrat që i bëjnë ditët e vëzhguara "
                       "më të mundshme. Merr logaritmin e prodhimit të dendësive:"))
        _latex(r"\ell(a,b) = (a-1)\sum\ln r_i + (b-1)\sum\ln(1-r_i) - n\ln B(a,b)")
        st.markdown(tr("Set both partial derivatives to zero. The derivative of $\\ln B$ uses the digamma function "
                       "$\\psi = \\Gamma'/\\Gamma$; there is no closed-form solution, so SciPy solves these two "
                       "equations numerically:",
                       "Barazo të dy derivatet e pjesshme me zero. Derivati i $\\ln B$ përdor funksionin digama "
                       "$\\psi = \\Gamma'/\\Gamma$; nuk ka zgjidhje me formulë të mbyllur, prandaj SciPy i zgjidh "
                       "numerikisht këto dy ekuacione:"))
        _latex(rf"\psi(a) - \psi(a+b) = \overline{{\ln r}}:\quad {d['score_a_lhs']:.5f} = {d['score_a_rhs']:.5f},"
               rf"\qquad \psi(b) - \psi(a+b) = \overline{{\ln(1-r)}}:\quad {d['score_b_lhs']:.5f} = "
               rf"{d['score_b_rhs']:.5f}")
        _latex(rf"a = {a:.3f},\quad b = {b:.3f},\quad \text{{{tr('mean', 'mesatarja')}}} = {d['mean']:.3f};\qquad "
               rf"\ell = {d['ll']:,.2f}\ \to\ a\times1.05: {d['ll_a']:,.2f},\ b\times1.05: {d['ll_b']:,.2f}")
        st.markdown(tr(f"Both equations hold, and changing $a$ or $b$ lowers $\\ell$: it is a maximum. The search "
                       f"starts from the method of moments (match mean and variance): $a_0 = {d['mom_a']:.3f}$, "
                       f"$b_0 = {d['mom_b']:.3f}$. Values of $r$ are clipped to $[0.001, 0.999]$ because "
                       f"$\\ln 0 = -\\infty$ ({100 * d['clip_share']:.1f} % of the days).",
                       f"Të dy ekuacionet plotësohen, dhe ndryshimi i $a$ ose $b$ e ul $\\ell$: është maksimum. "
                       f"Kërkimi nis nga metoda e momenteve (përputh mesataren dhe variancën): "
                       f"$a_0 = {d['mom_a']:.3f}$, $b_0 = {d['mom_b']:.3f}$. Vlerat e $r$ kufizohen në "
                       f"$[0.001, 0.999]$ sepse $\\ln 0 = -\\infty$ ({100 * d['clip_share']:.1f} % e ditëve)."))

        st.markdown(tr("**10. Probability of a bad day = area under the density up to $r_0$:**",
                       "**10. Probabiliteti i një dite të keqe = sipërfaqja nën dendësinë deri në $r_0$:**"))
        _latex(rf"P(r < {r0:.2f}) = \int_0^{{{r0:.2f}}} f(r)\,dr = {d['p_fit']:.4f}\quad"
               rf"(\text{{{tr('numeric integral', 'integrali numerik')} }}{d['p_quad']:.4f}),\qquad "
               rf"\text{{{tr('counted', 'e numëruar')}: }}{d['p_emp']:.4f}")

        ok = d["ks_d"] <= d["ks_crit"]
        st.markdown(tr("**11. How good is the fit?** The Kolmogorov–Smirnov distance is the largest gap between the "
                       "counted share of days below $r$ and the model's CDF:",
                       "**11. Sa e mirë është përshtatja?** Distanca Kolmogorov–Smirnov është dallimi më i madh midis "
                       "pjesës së numëruar të ditëve nën $r$ dhe CDF-së së modelit:"))
        _latex(rf"D = \max_r\left|F_n(r) - F(r)\right| = {d['ks_d']:.4f},\qquad "
               rf"\text{{{tr('5\\,\\% critical value', 'vlera kritike 5\\,\\%')} }}"
               rf"\frac{{1.36}}{{\sqrt n}} = {d['ks_crit']:.4f}")
        if ok:
            st.markdown(tr("$D$ is below the critical value: the beta distribution is not rejected.",
                           "$D$ është nën vlerën kritike: shpërndarja beta nuk refuzohet."))
        elif gap > 0.05:
            st.markdown(tr("$D$ is far above the critical value: the test rejects the beta model.",
                           "$D$ është shumë mbi vlerën kritike: testi e refuzon modelin beta."))
        else:
            st.markdown(tr("$D$ is above the critical value, so the test formally rejects the beta model. With "
                           f"{d['n']:,} days the test notices even small differences in shape, so also look at the "
                           "number that matters here, P(bad).",
                           "$D$ është mbi vlerën kritike, prandaj testi formalisht e refuzon modelin beta. Me "
                           f"{d['n']:,} ditë testi vëren edhe dallime të vogla në formë, prandaj shiko edhe numrin që "
                           "ka rëndësi këtu, P(e keqe)."))
        if gap > 0.05:
            st.markdown(tr(f"Here the fit is clearly off: {100 * d['p_fit']:.1f} % from the beta vs "
                           f"{100 * d['p_emp']:.1f} % counted. The days of this season do not follow one smooth "
                           "beta shape below the threshold, so the beta underestimates the bad days. That is why the "
                           "project's P(bad) values (Results page, report) are counted frequencies; the beta is the "
                           "smooth model of the shape.",
                           f"Këtu përshtatja qartë nuk qëndron: {100 * d['p_fit']:.1f} % nga beta ndaj "
                           f"{100 * d['p_emp']:.1f} % të numëruara. Ditët e kësaj stine nuk ndjekin një formë beta të "
                           "lëmuar nën prag, prandaj beta i nënvlerëson ditët e këqija. Prandaj vlerat P(e keqe) të "
                           "projektit (faqja Rezultatet, raporti) janë frekuenca të numëruara; beta është modeli i "
                           "lëmuar i formës."))
        else:
            st.markdown(tr(f"In practice the fit is close for this question: {100 * d['p_fit']:.1f} % from the beta "
                           f"vs {100 * d['p_emp']:.1f} % counted. The project still reports the counted frequencies.",
                           f"Në praktikë përshtatja është e afërt për këtë pyetje: {100 * d['p_fit']:.1f} % nga beta "
                           f"ndaj {100 * d['p_emp']:.1f} % të numëruara. Projekti prapë raporton frekuencat e "
                           "numëruara."))

        st.markdown(tr(f"**12. What it means.** Expected bad days in a 30-day month: beta {d['days_fit']:.1f}, counted "
                       f"{d['days_emp']:.1f}.",
                       f"**12. Çfarë do të thotë.** Ditë të këqija të pritura në një muaj 30-ditor: beta "
                       f"{d['days_fit']:.1f}, të numëruara {d['days_emp']:.1f}."))


def taylor_steps(n: int, order: int, half: float, d: dict[str, Any], year: dict[str, Any]) -> None:
    """Taylor polynomial of the clear-sky power near solar noon, steps 1–10 with the numbers of the inputs."""
    day = day_label(n)

    def pct(x: float) -> str:
        return f"{100 * x:.3f}" if x < 0.001 else f"{100 * x:.2f}"

    def term(c: float, k: int) -> str:
        power = {0: "", 1: "s", 2: "s^2"}.get(k, f"s^{k}")
        return f"{'-' if c < 0 else '+'} {abs(c):,.3f}\\,{power}" if k else f"{c:,.1f}"

    with st.expander(tr("Step by step: Taylor polynomial near noon ", "Hap pas hapi: polinomi i Tejlorit afër mesditës ")
                     + _follow("inputs")):
        st.markdown(tr(f"**1. The question.** On a clear {day} (5 kWp at 35°, south, 25 °C) the power $P(s)$ is a "
                       "complicated function of time ($s$ = hours from solar noon). Near noon, can we replace it by a "
                       "simple polynomial that we can differentiate and integrate by hand?",
                       f"**1. Pyetja.** Në një ditë të kthjellët {day} (5 kWp në 35°, jug, 25 °C) fuqia $P(s)$ është "
                       "funksion i ndërlikuar i kohës ($s$ = orë nga mesdita diellore). Afër mesditës, a mund ta "
                       "zëvendësojmë me një polinom të thjeshtë që e derivojmë dhe e integrojmë me dorë?"))

        st.markdown(tr("**2. Taylor polynomial around $s = 0$.** A polynomial that has the same value and the same "
                       "first $N$ derivatives as $P$ at noon:",
                       "**2. Polinomi i Tejlorit rreth $s = 0$.** Një polinom që ka të njëjtën vlerë dhe të njëjtat "
                       "$N$ derivate të para si $P$ në mesditë:"))
        _latex(r"P(s) \approx \sum_{k=0}^{N}\frac{P^{(k)}(0)}{k!}\,s^k = P(0) + P'(0)\,s + \frac{P''(0)}{2!}s^2"
               r" + \frac{P^{(3)}(0)}{3!}s^3 + \frac{P^{(4)}(0)}{4!}s^4")

        st.markdown(tr("**3. The derivatives at noon.** $P$ is only known as numbers on a 60 s grid, so each derivative "
                       "is a central difference of the previous one (`np.gradient`, see the Differences tab), "
                       "repeated four times. A finer grid would make $P^{(4)}$ noisy: four differences amplify "
                       "round-off.",
                       "**3. Derivatet në mesditë.** $P$ njihet vetëm si numra në një rrjetë 60 s, prandaj çdo derivat "
                       "është diferencë qendrore e derivatit të mëparshëm (`np.gradient`, shih skedën Diferencat), "
                       "e përsëritur katër herë. Një rrjetë më e imët do ta bënte $P^{(4)}$ të zhurmshëm: katër "
                       "diferenca e zmadhojnë gabimin e rrumbullakimit."))
        _latex(rf"P(0) = {d['p0']:,.1f}\ \text{{W}},\quad P'(0) = {d['p1']:+.2f}\ \tfrac{{\text{{W}}}}{{\text{{h}}}},"
               rf"\quad P''(0) = {d['p2']:.2f}\ \tfrac{{\text{{W}}}}{{\text{{h}}^2}},\quad P^{{(3)}}(0) = "
               rf"{d['p3']:+.2f},\quad P^{{(4)}}(0) = {d['p4']:+.2f}")

        st.markdown(tr(f"**4. Divide by $k!$ to get the coefficients** (order {order}):",
                       f"**4. Pjesëto me $k!$ për të marrë koeficientët** (rendi {order}):"))
        _latex(r"P(s) \approx " + " ".join(term(d[f"c{k}"], k) for k in range(order + 1)) + r"\ \text{W}")

        st.markdown(tr("**5. Why noon is the maximum.** At a maximum the first derivative is zero and the second is "
                       "negative (second-derivative test):",
                       "**5. Pse mesdita është maksimumi.** Në maksimum derivati i parë është zero dhe i dyti negativ "
                       "(testi i derivatit të dytë):"))
        _latex(rf"P'(0) = {d['p1']:+.2f}\ \text{{W/h}} \approx 0\ \ (\text{{{tr('true peak', 'maja e vërtetë')} }}"
               rf"{d['argmax_min']:+.1f}\text{{ {tr('min from noon', 'min nga mesdita')}}}),\qquad "
               rf"P''(0) = {d['p2']:.1f} < 0\ \Rightarrow\ \text{{{tr('concave', 'konkave')}}}")
        st.markdown(tr(f"So near noon the curve is a downward parabola: one hour from noon it is about "
                       f"$\\tfrac12|P''| = {d['drop_1h']:.0f}$ W ({100 * d['drop_1h'] / d['p0']:.1f} %) lower. "
                       "$P^{(3)}$ is close to 0 too: the curve is almost symmetric around noon.",
                       f"Pra afër mesditës lakorja është një parabolë me degë poshtë: një orë nga mesdita ajo është "
                       f"rreth $\\tfrac12|P''| = {d['drop_1h']:.0f}$ W ({100 * d['drop_1h'] / d['p0']:.1f} %) më "
                       "poshtë. Edhe $P^{(3)}$ është afër 0: lakorja është pothuajse simetrike rreth mesditës."))

        st.markdown(tr("**6. Check with an exact formula (no atmosphere).** For a south panel the direct light "
                       "follows $\\cos\\theta = a + b\\cos h$ with hour angle $h = \\tfrac{\\pi}{12}s$. Chain rule: "
                       "$\\tfrac{d^2}{ds^2}\\cos(\\tfrac{\\pi}{12}s) = -(\\tfrac{\\pi}{12})^2\\cos(\\tfrac{\\pi}{12}s)$, "
                       "so at $s = 0$:",
                       "**6. Kontrollo me një formulë të saktë (pa atmosferë).** Për një panel nga jugu drita direkte "
                       "ndjek $\\cos\\theta = a + b\\cos h$ me këndin orar $h = \\tfrac{\\pi}{12}s$. Rregulli i zinxhirit: "
                       "$\\tfrac{d^2}{ds^2}\\cos(\\tfrac{\\pi}{12}s) = -(\\tfrac{\\pi}{12})^2\\cos(\\tfrac{\\pi}{12}s)$, "
                       "pra në $s = 0$:"))
        _latex(rf"a = \sin\delta\sin(\varphi-\beta) = {d['a']:+.4f},\quad b = \cos\delta\cos(\varphi-\beta) = "
               rf"{d['b']:.4f},\qquad \frac{{P''}}{{P_0}} = -\frac{{b\,(\pi/12)^2}}{{a+b}} = {d['ratio_cos']:.4f}"
               rf"\ \text{{h}}^{{-2}}")
        more = abs(d["ratio_real"]) > abs(d["ratio_cos"])
        st.markdown(tr(f"The real clear sky gives $P''/P_0 = {d['ratio_real']:.4f}$ h⁻²",
                       f"Qielli real i kthjellët jep $P''/P_0 = {d['ratio_real']:.4f}$ h⁻²")
                    + (tr(": it bends more, because away from noon the light also travels a longer path through the "
                          "air and loses more. The effect is largest in winter, when the sun is low.",
                          ": përkulet më shumë, sepse larg mesditës drita përshkon edhe një rrugë më të gjatë nëpër "
                          "ajër dhe humb më shumë. Efekti është më i madh në dimër, kur dielli është i ulët.")
                       if more else tr(", close to the formula.", ", afër formulës.")))

        st.markdown(tr("**7. How big can the error be? The remainder.** The series of cosine alternates and its terms "
                       "shrink, so the error is at most the first term left out:",
                       "**7. Sa i madh mund të jetë gabimi? Mbetja.** Seria e kosinusit ka shenja të alternuara dhe "
                       "kufizat e saj zvogëlohen, prandaj gabimi është më së shumti kufiza e parë e lënë jashtë:"))
        k = order + 2
        _latex(rf"\cos h = 1 - \frac{{h^2}}{{2!}} + \frac{{h^4}}{{4!}} - \frac{{h^6}}{{6!}} + \dots,\qquad "
               rf"|R_{order}| \le \frac{{|h|^{k}}}{{{k}!}},\qquad h = \frac{{\pi}}{{12}}\cdot{half:g} = "
               rf"{d['h_half']:.3f}")
        _latex(rf"\text{{{tr('bound', 'kufiri')}}} = \frac{{b}}{{a+b}}\cdot\frac{{{d['h_half']:.3f}^{k}}}{{{k}!}} = "
               rf"{100 * d['cos_bound']:.4f}\,\%\ \text{{{tr('of', 'e')} }}P_0,\qquad "
               rf"\text{{{tr('actual', 'vlera e vërtetë')}}} = {100 * d['cos_err']:.4f}\,\%\ \le\ "
               rf"\text{{{tr('bound', 'kufiri')}}}\ \checkmark")

        st.markdown(tr(f"**8. Error on the real curve.** Largest $|\\text{{polynomial}} - P|$ within ±{half:g} h: "
                       f"order 2 {pct(d['err2'])} %, order 4 {pct(d['err4'])} % of $P_0$. The order-{order} "
                       f"polynomial stays within 1 % for ±{d['window1']:.2f} h.",
                       f"**8. Gabimi në lakoren reale.** $|\\text{{polinomi}} - P|$ më i madh brenda ±{half:g} h: "
                       f"rendi 2 {pct(d['err2'])} %, rendi 4 {pct(d['err4'])} % e $P_0$. Polinomi i rendit {order} "
                       f"mbetet brenda 1 % për ±{d['window1']:.2f} h."))

        st.markdown(tr("**9. Is a higher order always better?**", "**9. A është gjithmonë më i mirë një rend më i lartë?**"))
        if d["err4"] > d["err2"]:
            st.markdown(tr(f"No: here order 4 is *worse* ({pct(d['err4'])} % vs {pct(d['err2'])} %). The sun "
                           f"sets {d['sunset_s']:.2f} h after noon and the power drops to 0 with a kink. A Taylor "
                           "polynomial only knows the derivatives at noon; it cannot follow a kink, and the extra "
                           "$s^4$ term grows fastest far from noon.",
                           f"Jo: këtu rendi 4 është *më i keq* ({pct(d['err4'])} % ndaj {pct(d['err2'])} %). Dielli "
                           f"perëndon {d['sunset_s']:.2f} h pas mesditës dhe fuqia bie në 0 me një thyerje. Polinomi i "
                           "Tejlorit njeh vetëm derivatet në mesditë; ai nuk mund ta ndjekë një thyerje, dhe kufiza "
                           "shtesë $s^4$ rritet më shpejt larg mesditës."))
        else:
            if lang() == "sq":
                inside = "mbetet mirë brenda ditës" if d["sunset_s"] - half > 1 else "mbaron afër perëndimit"
                st.markdown(f"Këtu po ({pct(d['err4'])} % ndaj {pct(d['err2'])} %); dritarja {inside} (perëndimi "
                            f"{d['sunset_s']:.2f} h pas mesditës). Afër perëndimit, p.sh. 21 dhj në ±4 h, rendi 4 "
                            "bëhet më i keq se rendi 2: fuqia bie në 0 me një thyerje, të cilën asnjë polinom nuk e "
                            "ndjek. Tejlori është lokal.")
            else:
                inside = "stays well inside the day" if d["sunset_s"] - half > 1 else "ends close to sunset"
                st.markdown(f"Here yes ({pct(d['err4'])} % vs {pct(d['err2'])} %); the window {inside} (sunset "
                            f"{d['sunset_s']:.2f} h after noon). Close to sunset, e.g. "
                            "21 Dec at ±4 h, order 4 gets worse than order 2: the power drops to 0 with a kink, which "
                            "no polynomial follows. Taylor is local.")
        if half > d["sunset_s"]:
            st.markdown(tr(f"Your window (±{half:g} h) goes past sunrise/sunset (±{d['sunset_s']:.2f} h), where the "
                           "power is 0 but the polynomial is not.",
                           f"Dritarja juaj (±{half:g} h) e kalon lindjen/perëndimin (±{d['sunset_s']:.2f} h), ku fuqia "
                           "është 0 por polinomi jo."))

        st.markdown(tr("**10. The energy of a day from the parabola.** Keep only the order-2 part without the small "
                       "$P'$ term. It is positive up to $s_0$, and its antiderivative is a cubic:",
                       "**10. Energjia e një dite nga parabola.** Mbaj vetëm pjesën e rendit 2 pa kufizën e vogël "
                       "$P'$. Ajo është pozitive deri në $s_0$, dhe primitivja e saj është polinom i shkallës së tretë:"))
        _latex(rf"P_0 - \tfrac12|P''|s^2 = 0\ \Rightarrow\ s_0 = \sqrt{{\frac{{2P_0}}{{|P''|}}}} = "
               rf"\sqrt{{\frac{{2\cdot{d['p0']:,.1f}}}{{{abs(d['p2']):.2f}}}}} = {d['s0']:.3f}\ \text{{h}}")
        _latex(rf"\int_{{-s_0}}^{{s_0}}\left(P_0 - \tfrac{{|P''|}}{{2}}s^2\right)ds = \left[P_0 s - "
               rf"\tfrac{{|P''|}}{{6}}s^3\right]_{{-s_0}}^{{s_0}} = 2P_0s_0 - \tfrac{{|P''|}}{{3}}s_0^3 = "
               rf"\tfrac43 P_0 s_0 = {d['parabola_kwh']:.2f}\ \text{{kWh}}")
        ratio = d["parabola_kwh"] / d["true_kwh"]
        gap = d["sunset_s"] - d["s0"]
        st.markdown(tr(f"True energy of the day (trapezoid rule): {d['true_kwh']:.2f} kWh, so the parabola gives "
                       f"{100 * ratio:.1f} %. ",
                       f"Energjia e vërtetë e ditës (rregulli i trapezit): {d['true_kwh']:.2f} kWh, pra parabola jep "
                       f"{100 * ratio:.1f} %. ")
                    + (tr(f"It ends {gap:.1f} h before sunset and misses the long morning and evening tails. ",
                          f"Ajo mbaron {gap:.1f} h para perëndimit dhe humb bishtat e gjatë të mëngjesit dhe "
                          "mbrëmjes. ")
                       if gap > 0.5 else tr("It ends close to sunrise/sunset, so little is missed. ",
                                            "Ajo mbaron afër lindjes/perëndimit, prandaj humbet pak. "))
                    + tr(f"Over all of 2023 the ratio is {100 * year['ratio_min']:.1f} % ({day_label(year['day_min'])}) "
                         f"to {100 * year['ratio_max']:.1f} % ({day_label(year['day_max'])}): best in winter, when the "
                         "short day really is close to a parabola, worst in summer.",
                         f"Për gjithë vitin 2023 raporti është {100 * year['ratio_min']:.1f} % "
                         f"({day_label(year['day_min'])}) deri {100 * year['ratio_max']:.1f} % "
                         f"({day_label(year['day_max'])}): më i miri në dimër, kur dita e shkurtër vërtet është afër "
                         "një parabole, më i keqi në verë."))


def ftc(n: int, d: dict[str, Any], other_n: int, o: dict[str, Any]) -> None:
    """Daily extraterrestrial energy H0 by the Fundamental Theorem of Calculus, steps 1–8 for day n."""
    day, other = day_label(n), day_label(other_n)

    with st.expander(tr("Step by step: energy as an area ", "Hap pas hapi: energjia si sipërfaqe ") + _follow("slider")):
        st.markdown(tr(f"**1. The question.** How much solar energy reaches 1 m² of flat ground at the top of the "
                       f"atmosphere on {day}? Power (W/m²) times time (h) is energy (Wh/m²), so the answer is the "
                       "area under the power curve $g_0(t)$ from sunrise to sunset.",
                       f"**1. Pyetja.** Sa energji diellore arrin në 1 m² sipërfaqe horizontale në kufirin e sipërm të "
                       f"atmosferës më {day}? Fuqia (W/m²) herë koha (h) është energji (Wh/m²), prandaj përgjigjja "
                       "është sipërfaqja nën lakoren e fuqisë $g_0(t)$ nga lindja deri në perëndim."))

        st.markdown(tr("**2. The curve.** Sunlight above the atmosphere $I_0$ times the sine of the sun height, with "
                       "the sun-height formula from the Newton tab ($\\omega = \\pi/12$ rad/h, one hour = 15°):",
                       "**2. Lakorja.** Rrezatimi mbi atmosferë $I_0$ herë sinusi i lartësisë së diellit, me formulën "
                       "e lartësisë nga skeda Njutoni ($\\omega = \\pi/12$ rad/h, një orë = 15°):"))
        _latex(rf"g_0(t) = I_0\sin\alpha(t) = I_0\left(A + B\cos\omega(t-12)\right),\qquad A = \sin\varphi\sin\delta"
               rf" = {d['A']:+.5f},\quad B = \cos\varphi\cos\delta = {d['B']:.5f}")
        _latex(rf"\delta = {d['delta_deg']:+.3f}^\circ,\qquad I_0 = {d['i0']:,.2f}\ \text{{W/m}}^2\ "
               r"(1361\ \text{W/m}^2\ \text{"
               + tr("corrected for the Earth–Sun distance", "e korrigjuar për largësinë Tokë–Diell") + "})")

        st.markdown(tr("**3. Where to start and stop: sunrise and sunset.** The sun is on the horizon when "
                       "$\\sin\\alpha = 0$:",
                       "**3. Ku fillojmë dhe ku ndalojmë: lindja dhe perëndimi.** Dielli është në horizont kur "
                       "$\\sin\\alpha = 0$:"))
        _latex(rf"A + B\cos\omega_s = 0\ \Rightarrow\ \cos\omega_s = -\frac{{A}}{{B}} = -\tan\varphi\tan\delta = "
               rf"{d['cos_ws']:+.5f}\ \Rightarrow\ \omega_s = {d['ws']:.5f}\ \text{{rad}} = {d['ws_deg']:.3f}^\circ")
        _latex(rf"t_{{sr}} = 12 - \frac{{\omega_s}}{{\omega}} = {d['t_sr']:.4f}\ \text{{h}},\qquad t_{{ss}} = 12 + "
               rf"\frac{{\omega_s}}{{\omega}} = {d['t_ss']:.4f}\ \text{{h}},\qquad "
               rf"\text{{{tr('day length', 'gjatësia e ditës')}}} = {d['day_length']:.4f}\ \text{{h}}")
        st.markdown(tr("Same sunrise as Newton finds in the Newton tab, here directly with arccos.",
                       "E njëjta lindje që gjen Njutoni te skeda Njutoni, këtu drejtpërdrejt me arccos."))

        st.markdown(tr("**4. Find an antiderivative** $G$ (a function whose derivative is $g_0$). The constant $A$ "
                       "becomes $At$. For the cosine we need $\\frac{1}{\\omega}$, because the chain rule will "
                       "multiply by $\\omega$ when we differentiate back:",
                       "**4. Gjej një primitive** $G$ (një funksion derivati i të cilit është $g_0$). Konstantja $A$ "
                       "bëhet $At$. Për kosinusin na duhet $\\frac{1}{\\omega}$, sepse rregulli i zinxhirit do të "
                       "shumëzojë me $\\omega$ kur derivojmë përsëri:"))
        _latex(rf"G(t) = I_0\left(A\,t + \frac{{B}}{{\omega}}\sin\omega(t-12)\right)\qquad"
               rf"\text{{{tr('check', 'kontroll')}: }}"
               r"G'(t) = I_0\left(A + \frac{B}{\omega}\cdot\omega\cos\omega(t-12)\right) = g_0(t)\ \checkmark")
        _latex(rf"\text{{{tr('numerically at', 'numerikisht në')} }}t = {d['t_check']:g}\text{{ h: }}\ "
               rf"G'({d['t_check']:g}) \approx {d['dG']:.4f},\qquad g_0({d['t_check']:g}) = {d['g0_t']:.4f}")

        st.markdown(tr("**5. The Fundamental Theorem of Calculus.** The area under $g_0$ is the change of $G$ "
                       "between the limits:",
                       "**5. Teorema themelore e kalkulusit.** Sipërfaqja nën $g_0$ është ndryshimi i $G$ midis "
                       "kufijve:"))
        _latex(rf"H_0 = \int_{{t_{{sr}}}}^{{t_{{ss}}}} g_0(t)\,dt = G(t_{{ss}}) - G(t_{{sr}}) = {d['g_ss']:,.2f} - "
               rf"({d['g_sr']:,.2f}) = {d['ftc']:,.2f}\ \text{{Wh/m}}^2")
        st.markdown(tr("A negative $G(t_{sr})$ is no problem: $G + C$ is also an antiderivative for any constant $C$, "
                       "and $C$ cancels in the difference. Only the change of $G$ matters.",
                       "Një $G(t_{sr})$ negativ nuk është problem: $G + C$ është gjithashtu primitive për çdo "
                       "konstante $C$, dhe $C$ thjeshtohet në diferencë. Ka rëndësi vetëm ndryshimi i $G$."))

        st.markdown(tr("**6. Simplify to the textbook formula.** The limits are symmetric around noon: "
                       "$t_{ss} - t_{sr} = 2\\omega_s/\\omega$ and $\\sin(-\\omega_s) = -\\sin\\omega_s$, so",
                       "**6. Thjeshto në formulën e librit mësimor.** Kufijtë janë simetrikë rreth mesditës: "
                       "$t_{ss} - t_{sr} = 2\\omega_s/\\omega$ dhe $\\sin(-\\omega_s) = -\\sin\\omega_s$, pra"))
        _latex(r"H_0 = I_0\left(A\cdot\frac{2\omega_s}{\omega} + \frac{B}{\omega}\cdot 2\sin\omega_s\right) = "
               r"\frac{24}{\pi}\,I_0\left(\cos\varphi\cos\delta\sin\omega_s + \omega_s\sin\varphi\sin\delta\right)")
        _latex(rf"= \frac{{24}}{{\pi}}\cdot{d['i0']:,.2f}\cdot\left({d['term_sin']:.5f} "
               rf"{'+' if d['term_ws'] >= 0 else '-'} {abs(d['term_ws']):.5f}\right) = {d['exact']:,.2f}\ "
               rf"\text{{Wh/m}}^2 = {d['exact'] / 1000:.4f}\ \text{{kWh/m}}^2")
        if abs(d["delta_deg"]) < 1:
            st.markdown(tr("Here $\\delta \\approx 0$ (equinox): $A \\approx 0$, so the second term almost vanishes, "
                           "$\\omega_s \\approx 90°$ and day and night are both about 12 h.",
                           "Këtu $\\delta \\approx 0$ (ekuinoksi): $A \\approx 0$, prandaj kufiza e dytë pothuajse "
                           "zhduket, $\\omega_s \\approx 90°$ dhe dita e nata zgjasin secila rreth 12 h."))
        elif d["A"] < 0:
            st.markdown(tr("Here $\\delta < 0$ (the sun is south of the equator), so $A < 0$ and the second term is "
                           "negative: the sun stays low and the day is shorter than 12 h ($\\omega_s < 90°$).",
                           "Këtu $\\delta < 0$ (dielli është në jug të ekuatorit), prandaj $A < 0$ dhe kufiza e dytë "
                           "është negative: dielli qëndron i ulët dhe dita është më e shkurtër se 12 h "
                           "($\\omega_s < 90°$)."))
        else:
            st.markdown(tr("Here $\\delta > 0$ (the sun is north of the equator), so $A > 0$ and the second term "
                           "adds energy: the sun climbs high and the day is longer than 12 h ($\\omega_s > 90°$).",
                           "Këtu $\\delta > 0$ (dielli është në veri të ekuatorit), prandaj $A > 0$ dhe kufiza e dytë "
                           "shton energji: dielli ngjitet lart dhe dita është më e gjatë se 12 h ($\\omega_s > 90°$)."))

        st.markdown(tr("**7. Check with a computer.** `scipy.integrate.quad` adds up the area numerically, without "
                       "an antiderivative:",
                       "**7. Kontrollo me kompjuter.** `scipy.integrate.quad` e mbledh sipërfaqen numerikisht, pa "
                       "primitive:"))
        _latex(rf"\text{{quad}} = {d['quad']:,.6f},\qquad \text{{quad}} - \text{{{tr('exact', 'vlera e saktë')}}} = "
               rf"{_sci(d['quad'] - d['exact'])}\ \text{{Wh/m}}^2")
        st.markdown(tr("Both ways give the same number, so the antiderivative and the limits are right.",
                       "Të dyja mënyrat japin të njëjtin numër, prandaj primitivja dhe kufijtë janë të saktë."))

        st.markdown(tr(f"**8. What it means.** On average {d['mean']:.1f} W/m² falls on each m² while the sun is up "
                       f"(at noon {d['peak']:,.1f} W/m²). Compare {day} with {other}:",
                       f"**8. Çfarë do të thotë.** Mesatarisht {d['mean']:.1f} W/m² bien në çdo m² sa dielli është "
                       f"lart (në mesditë {d['peak']:,.1f} W/m²). Krahaso {day} me {other}:"))
        _latex(rf"\frac{{H_0(\text{{{day}}})}}{{H_0(\text{{{other}}})}} = \frac{{{d['exact']:,.0f}}}"
               rf"{{{o['exact']:,.0f}}} = {d['exact'] / o['exact']:.2f} = \underbrace{{\frac{{{d['day_length']:.2f}}}"
               rf"{{{o['day_length']:.2f}}}}}_{{\text{{{tr('day length', 'gjatësia e ditës')}}}}}\times"
               rf"\underbrace{{\frac{{{d['mean']:.1f}}}{{{o['mean']:.1f}}}}}_{{\text{{{tr('mean power', 'fuqia mesatare')}}}}}")
        st.markdown(tr(f"$I_0$ is {d['i0']:,.0f} W/m² on {day} and {o['i0']:,.0f} W/m² on {other}: the Earth is "
                       "closest to the Sun in early January. That changes $I_0$ by only a few percent; the length of "
                       "the day and the height of the sun make the big difference.",
                       f"$I_0$ është {d['i0']:,.0f} W/m² më {day} dhe {o['i0']:,.0f} W/m² më {other}: Toka është më "
                       "afër Diellit në fillim të janarit. Kjo e ndryshon $I_0$ vetëm me pak përqind; gjatësia e ditës "
                       "dhe lartësia e diellit bëjnë dallimin e madh."))
