"""Math page: one interactive tab per course topic (formula → slider → live plot → interpretation).

Every number comes from the package (``sun``, ``derivatives``, ``energy``, ``optimize``, ``orientation``,
``model``, ``probability``); figures from ``plots.math_*``. Each tab is an ``st.fragment``, so moving a
slider re-runs only that tab.
"""

import numpy as np
import pandas as pd
import streamlit as st

import steps
from common import beta_fit_season, daily_dataset, day_label, load_summary, show
from solar_gjilan import derivatives, energy, model, optimize, orientation, plots, probability, sun, taylor

# (tab label, title, syllabus label, milestone); labels match the notebook headings
SECTIONS = [
    ("Derivatives", "Derivatives: rate of change of the sun elevation", "weeks 4–5", "M1"),
    ("Differences", "Numerical differences: forward vs central", "weeks 4–5", "M1"),
    ("Newton", "Newton's method: sunrise", "week 6", "M1"),
    ("FTC", "Antiderivative and the Fundamental Theorem of Calculus", "weeks 8–9", "M2"),
    ("Trapezoid vs Simpson", "Trapezoid vs Simpson", "weeks 8–9", "M2"),
    ("Optimization", "Optimization: best tilt and azimuth", "weeks 6–7 (+ weeks 4–6: partial derivatives)", "M3, M4"),
    ("Regression + probability", "Regression and probability", "first-lecture topics", "M3"),
    ("Taylor", "Taylor polynomial of power near noon", "week 6 + learning outcome: Taylor expansion", "M4"),
]


def header(i: int) -> None:
    _, title, weeks, milestone = SECTIONS[i]
    st.subheader(title)
    st.caption(f"Syllabus {weeks} · {milestone} · Gjilan φ = 42.46° N")


def day_slider(key: str, default: int = 172) -> int:
    n = st.slider("Day of year", 1, 365, default, key=key, help="172 = 21 June, 355 = 21 December.")
    st.caption(f"Day {n} = {day_label(n)}")
    return n


@st.fragment
def tab_derivatives() -> None:
    header(0)
    st.latex(r"\sin\alpha = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos h,\qquad h = 15^\circ\,(t-12)")
    st.latex(r"\cos\alpha\,\frac{d\alpha}{dt} = -\cos\varphi\cos\delta\sin h\,\frac{dh}{dt}"
             r"\;\Rightarrow\;\frac{d\alpha}{dt} = -\frac{\cos\varphi\cos\delta\sin h}{\cos\alpha}\cdot\frac{\pi}{12}")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("d_day")
        t = st.slider("Solar time t (h)", 0.0, 24.0, 9.0, step=0.25, key="d_t")
        d = derivatives.elevation_steps(n, t)
        rate = d["rate_deg"]
        st.metric("Elevation α", f"{d['alpha_deg']:.1f}°")
        st.metric("dα/dt (chain rule)", f"{rate:+.2f} °/h")
    with c2:
        show(plots.math_elevation(n, t))
    noon = float(sun.elevation_formula(n, 12.0))
    st.success(f"The sun is {'rising' if rate > 0 else 'sinking' if rate < 0 else 'at its highest'} at "
               f"{abs(rate):.1f}° per hour. At solar noon dα/dt = 0: the maximum, α = {noon:.1f}°.")
    steps.derivatives(n, t, d)


@st.fragment
def tab_differences() -> None:
    header(1)
    st.latex(r"\text{forward: } \frac{f(t+\Delta t)-f(t)}{\Delta t} = f'(t) + \tfrac{f''(t)}{2}\Delta t + \dots"
             r"\qquad \text{central: } \frac{f(t+\Delta t)-f(t-\Delta t)}{2\Delta t} = f'(t) + "
             r"\tfrac{f'''(t)}{6}\Delta t^2 + \dots")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("x_day")
        t = st.slider("Solar time t (h)", 6.0, 18.0, 10.5, step=0.25, key="x_t")
        dt_min = st.select_slider("Step Δt (min)", [1, 2, 5, 10, 15, 20, 30, 45, 60], value=30, key="x_dt")
        d = derivatives.difference_steps(n, t, dt_min)
        exact, fwd, cen = d["exact"], d["forward"], d["central"]
        st.metric("Exact dα/dt", f"{exact:+.4f} °/h")
        st.metric("Forward", f"{fwd:+.4f} °/h", f"error {fwd - exact:+.4f}", delta_color="off")
        st.metric("Central", f"{cen:+.4f} °/h", f"error {cen - exact:+.4f}", delta_color="off")
    with c2:
        show(plots.math_differences(n, t, dt_min))
    st.success("Halving Δt halves the forward error (O(Δt)) but quarters the central error (O(Δt²)): "
               "the f″ terms cancel in the central formula.")
    steps.differences(n, t, dt_min, d)


@st.fragment
def tab_newton() -> None:
    header(2)
    st.latex(r"f(t) = \sin\alpha(t) - \sin\alpha_0,\qquad t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)},\qquad "
             r"f'(t) = -\cos\varphi\cos\delta\sin h\cdot\frac{\pi}{12}")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("n_day")
        t0 = st.slider("Start t₀ (h)", *sun.NEWTON_T0_RANGE, 6.0, step=0.5, key="n_t0",
                       help="From 2.5–9.5 h Newton finds today's sunrise on every day of the year. Closer to "
                            "midnight or noon f′ ≈ 0, the first step is huge and Newton lands on another day's root.")
        kind = st.radio("Sunrise", ["geometric (α₀ = 0°)", "apparent (α₀ = −0.833°)"], key="n_kind")
        alpha0 = 0.0 if kind.startswith("geometric") else -0.8333
        root, table = sun.newton_steps(n, t0, alpha0)
        terms = sun.sunrise_terms(n, alpha0)
        exact = terms["t_exact"]
        st.metric("Newton root", f"{root:.4f} h", f"{len(table) - 1} iterations", delta_color="off")
        st.metric("Exact (closed form, step 8)", f"{exact:.4f} h")
    with c2:
        show(plots.math_newton(n, table, alpha0))
    st.dataframe(table.rename(columns={"t_k": "t_k (h)", "h_deg": "h (°)", "f": "f(t_k)", "fprime": "f′(t_k) (1/h)",
                                       "step": "step −f/f′ (h)", "error": "e_k = |t_k − root|",
                                       "ratio": "e_k+1 / e_k²"}),
                 hide_index=True, width="content",
                 column_config={c: st.column_config.NumberColumn(format="%.3e")
                                for c in ("f(t_k)", "step −f/f′ (h)", "e_k = |t_k − root|", "e_k+1 / e_k²")}
                 | {"t_k (h)": st.column_config.NumberColumn(format="%.10f"),
                    "h (°)": st.column_config.NumberColumn(format="%.4f"),
                    "f′(t_k) (1/h)": st.column_config.NumberColumn(format="%.6f")})
    if 0 <= root <= 12:
        st.success(f"Sunrise at {root:.2f} h solar time ({int(root)}:{round(60 * (root % 1)):02d}). Near the root "
                   "the error is roughly squared each step (quadratic convergence).")
    else:
        st.warning(f"Converged to t = {root:.2f} h: a root of the periodic function, not today's sunrise. "
                   "Near noon the tangent is almost flat, so the first step jumps far away. Start closer to sunrise.")
    steps.newton(n, t0, alpha0, root, table, terms)


@st.fragment
def tab_ftc() -> None:
    header(3)
    st.latex(r"H_0 = \int_{t_{sr}}^{t_{ss}} I_0\sin\alpha(t)\,dt = \frac{24}{\pi}\,I_0\left(\cos\varphi\cos\delta"
             r"\sin\omega_s + \omega_s\sin\varphi\sin\delta\right),\qquad \cos\omega_s = -\tan\varphi\tan\delta")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("f_day")
        d = energy.h0_steps(n)
        st.metric("H0 exact (antiderivative)", f"{d['exact'] / 1000:.4f} kWh/m²")
        st.metric("H0 numeric (scipy quad)", f"{d['quad'] / 1000:.4f} kWh/m²",
                  f"diff {d['quad'] - d['exact']:+.1e} Wh/m²", delta_color="off")
        st.metric("Day length", f"{d['day_length']:.2f} h")
    with c2:
        show(plots.math_ftc(n))
    ratio = energy.h0_exact(172) / energy.h0_exact(355)
    st.success(f"Area under the curve = energy per m² above the atmosphere. Antiderivative and numeric value agree. "
               f"21 June gets {ratio:.1f}× the energy of 21 December (higher sun and longer day).")
    other = 355 if d["delta_deg"] >= 0 else 172  # compare summer half with 21 Dec, winter half with 21 Jun
    steps.ftc(n, d, other, energy.h0_steps(other))


@st.fragment
def tab_rules() -> None:
    header(4)
    st.latex(r"T_n = h\left[\tfrac{y_0}{2} + y_1 + \dots + y_{n-1} + \tfrac{y_n}{2}\right],\qquad "
             r"S_n = \tfrac{h}{3}\left[y_0 + 4y_1 + 2y_2 + \dots + 4y_{n-1} + y_n\right]")
    st.latex(r"|E_T| \le \tfrac{(b-a)h^2}{12}\max|f''|,\qquad |E_S| \le \tfrac{(b-a)h^4}{180}\max|f^{(4)}|")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("r_day")
        intervals = st.slider("Intervals n (even)", 2, 64, 6, step=2, key="r_n")
        part = st.radio("Interval", ["sunrise → sunset", "sunrise → noon"], key="r_part")
        half = part.endswith("noon")
        d = energy.rule_steps(n, intervals, half)
        st.metric("Exact", f"{d['exact']:,.1f} Wh/m²")
        for col, lab in (("riemann", "Riemann error"), ("trapezoid", "Trapezoid error"), ("simpson", "Simpson error")):
            st.metric(lab, f"{abs(d[f'err_{col}']):.2e} Wh/m²")
    with c2:
        show(plots.math_rules(n, intervals, half))
    if half:
        st.success("Up to noon the end value is not 0: errors fall like h (Riemann), h² (trapezoid), h⁴ (Simpson). "
                   "Doubling n divides the Simpson error by 16.")
    else:
        st.success("Over the whole day the curve is 0 at both ends, so left Riemann = trapezoid (same sum). "
                   "Simpson still wins: h⁴ instead of h².")
    steps.rules(n, intervals, half, d)


@st.fragment
def tab_optimization() -> None:
    header(5)
    opt, ori = load_summary("optimize"), load_summary("orientation")
    st.latex(r"E(\beta) \approx A\cos\beta + B\sin\beta + C,\qquad E'(\beta) = -A\sin\beta + B\cos\beta = 0"
             r"\;\Rightarrow\;\tan\beta^* = B/A,\qquad E''(\beta) < 0 \text{ (maximum)}")
    tilts, kwh = np.asarray(opt["grid"]["tilt"], dtype=float), np.asarray(opt["grid"]["kwh"], dtype=float)
    abc = opt["closed_form_year"]
    c1, c2 = st.columns([1, 2.6])
    with c1:
        beta = st.slider("Tilt β (°)", 0, 90, 45, key="o_beta")
        d = optimize.tilt_steps(abc, tilts, kwh, beta)
        slope, curv = d["d1_grid"], d["d2_grid"]
        st.metric("E(β)", f"{d['e_grid']:,.0f} kWh")
        st.metric("E′(β)", f"{slope:+.2f} kWh/°")
        st.metric("E″(β)", f"{curv:+.3f} kWh/°²")
        st.metric("Closed form β* = atan(B/A)", f"{abc['beta_star']:.1f}°")
    with c2:
        show(plots.math_tilt(tilts, kwh, abc, beta))
    move = "increase" if slope > 0.05 else "decrease" if slope < -0.05 else "keep"
    st.success(f"E′({beta}°) = {slope:+.1f} kWh/°: {move} the tilt. E′ = 0 at {opt['best']['brent_tilt']:.1f}° "
               "(Brent), and E″ < 0 there, so it is a maximum.")
    steps.optimization_1d(beta, d, opt["best"])

    st.markdown("**Two variables: tilt β and azimuth γ** (free-standing, with temperature, M4)")
    st.latex(r"\nabla E = \left(\frac{\partial E}{\partial\beta},\,\frac{\partial E}{\partial\gamma}\right),\qquad "
             r"\nabla E = 0,\quad D = E_{\beta\beta}E_{\gamma\gamma} - E_{\beta\gamma}^2 > 0,\quad E_{\beta\beta} < 0")
    m = ori["mountings"][ori["headline"]]
    best = m["best"]
    grid = np.asarray(m["grid_kwh"], dtype=float)
    t2, a2 = np.asarray(ori["tilts"], dtype=float), np.asarray(ori["azimuths"], dtype=float)
    c3, c4 = st.columns([1, 2.6])
    with c3:
        bt = st.slider("Tilt β (°)", 0, 80, 50, step=2, key="o_bt")
        az = st.slider("Azimuth γ (°)", 60, 300, 120, step=5, key="o_az")
        p = orientation.point_steps(grid, t2, a2, best, bt, az)
        st.metric("∂E/∂β", f"{p['d_beta']:+.2f} kWh/°")
        st.metric("∂E/∂γ", f"{p['d_gamma']:+.2f} kWh/°")
        h = np.asarray(best["hessian_kwh_per_deg2"], dtype=float)
        st.caption(f"At the maximum: Hessian diag ({h[0, 0]:.2f}, {h[1, 1]:.2f}) kWh/°², D = {best['det_D']:.2f} > 0.")
    with c4:
        show(plots.math_gradient(grid, t2, a2, (bt, az), (best["tilt"], best["azimuth"])))
    st.success(f"The gradient points uphill, toward the maximum at {best['tilt']:.1f}° tilt, {best['azimuth']:.1f}° "
               "(south). There ∇E = 0 and D > 0 with E_ββ < 0: a maximum.")
    steps.optimization_2d(p, best)


@st.fragment
def tab_regression() -> None:
    header(6)
    ds = daily_dataset()
    train, test = model.split(ds)
    x, y = train["cloud_era5_day"].to_numpy(dtype=float), train["kwh"].to_numpy(dtype=float)
    ls = model.simple_regression(x, y)
    st.markdown("**Least squares** (daily kWh at 35° from ERA5 cloud cover; no radiation as input)")
    st.latex(r"\mathrm{SSE}(a,b) = \sum_i (y_i - a - b x_i)^2,\qquad a = \bar y - b\bar x \;\Rightarrow\; "
             r"\mathrm{SSE}(b) = S_{yy} - 2bS_{xy} + b^2S_{xx},\qquad b^* = \frac{S_{xy}}{S_{xx}}")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        b = st.slider("Slope b (kWh per % cloud)", -0.6, 0.2, 0.0, step=0.005, key="g_b")
        rd = model.regression_steps(x, y, b, test["cloud_era5_day"], test["kwh"])
        mse, mse_min = rd["mse"], rd["mse_min"]
        st.metric("Your MSE", f"{mse:.1f} kWh²", f"{mse - mse_min:+.1f} vs minimum", delta_color="inverse")
        st.metric("Least squares b*", f"{ls['slope']:.4f}", f"a = {ls['intercept']:.2f} kWh", delta_color="off")
        st.metric("R² (train)", f"{1 - mse_min / float(np.var(y)):.2f}")
    with c2:
        show(plots.math_regression(x, y, b))
    st.success(f"Each 10 % more cloud → {10 * ls['slope']:+.1f} kWh per day. The minimum of the parabola is where "
               "dSSE/db = 0; cloud cover alone explains about half the variance.")
    steps.regression(b, rd)

    st.markdown("**Probability: how often is a day bad?** (clearness ratio r = kWh / calibrated clear-sky kWh)")
    st.latex(r"f(r) = \frac{r^{a-1}(1-r)^{b-1}}{B(a,b)},\qquad P(\text{bad}) = P(r < r_0) = \int_0^{r_0} f(r)\,dr")
    c3, c4 = st.columns([1, 2.6])
    with c3:
        season = st.radio("Season", ["DJF", "MAM", "JJA", "SON"], horizontal=True, key="g_season",
                          help="DJF = Dec–Feb, MAM = Mar–May, JJA = Jun–Aug, SON = Sep–Nov.")
        r0 = st.slider("Bad-day threshold r₀", 0.10, 0.60, 0.30, step=0.05, key="g_r0")
        r = ds.loc[ds["season"] == season, "r"].to_numpy(dtype=float)
        fit = beta_fit_season(season)
        pb = probability.beta_steps(r, r0, fit)
        p_emp, p_fit = pb["p_emp"], pb["p_fit"]
        st.metric("P(bad), days counted", f"{100 * p_emp:.1f} %")
        st.metric("P(bad), beta CDF", f"{100 * p_fit:.1f} %", f"KS distance {fit['ks_d']:.3f}", delta_color="off")
    with c4:
        show(plots.math_beta(r, fit, r0))
    st.success(f"In {season}, {100 * p_emp:.0f} % of days give less than {100 * r0:.0f} % of the clear-sky energy "
               f"(about {p_emp * 30:.0f} days a month). The beta fit (MLE) says {100 * p_fit:.0f} %.")
    steps.beta(season, r0, pb)


@st.fragment
def tab_taylor() -> None:
    header(7)
    st.latex(r"P(s) \approx P(0) + P'(0)\,s + \tfrac{P''(0)}{2!}s^2 + \tfrac{P^{(3)}(0)}{3!}s^3 + "
             r"\tfrac{P^{(4)}(0)}{4!}s^4,\qquad s = \text{hours from solar noon}")
    st.latex(r"\cos h = 1 - \tfrac{h^2}{2!} + \tfrac{h^4}{4!} - \dots,\qquad |R_2| \le \tfrac{h^4}{4!},"
             r"\qquad \int_{-s_0}^{s_0}\left(P_0 - \tfrac{|P''|}{2}s^2\right)ds = \tfrac43 P_0 s_0")
    c1, c2 = st.columns([1, 2.6])
    with c1:
        n = day_slider("t_day")
        order = st.radio("Order", [2, 4], horizontal=True, key="t_order")
        half = st.slider("Window ± (h)", 1.0, 6.0, 3.0, step=0.5, key="t_half")
        date = (pd.Timestamp("2023-01-01") + pd.Timedelta(days=n - 1)).strftime("%Y-%m-%d")
        d = taylor.step_numbers(date, order, half)
        st.metric("P(0) at solar noon", f"{d['p0']:,.0f} W", f"P′ = {d['p1']:+.1f} W/h", delta_color="off")
        st.metric("P″(0)", f"{d['p2']:.1f} W/h²")
        st.metric(f"Max error within ±{half:g} h", f"{100 * d['err']:.2f} % of P(0)")
        st.metric("Parabola area vs true day", f"{d['parabola_kwh']:.1f} vs {d['true_kwh']:.1f} kWh",
                  f"{100 * d['parabola_kwh'] / d['true_kwh']:.1f} %", delta_color="off")
    with c2:
        show(plots.math_taylor(date, order, half))
    st.success(f"P′(0) ≈ 0 and P″(0) < 0: noon is the maximum and the curve is a downward parabola there. The "
               f"order-{order} polynomial stays within 1 % for ±{d['window1']:.1f} h. Near sunrise/sunset power has a kink, "
               "which no polynomial follows.")
    steps.taylor_steps(n, order, half, d, load_summary("taylor")["year"])


st.title("Math")
st.write("Each tab: formula → slider → live plot → one-line interpretation. Numbers are computed by the package.")
tabs = st.tabs([s[0] for s in SECTIONS])
for tab, fn in zip(tabs, [tab_derivatives, tab_differences, tab_newton, tab_ftc, tab_rules, tab_optimization,
                          tab_regression, tab_taylor]):
    with tab:
        fn()
