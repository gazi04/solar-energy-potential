---
title: "Solar Energy Potential in Gjilan"
subtitle: "Applying Calculus and Machine Learning to Real Radiation Data"
author:
  - name: "Gazmend Halili"
    affiliation: "Kadri Zeka University, Gjilan · Master's programme, Mathematics for Machine Learning"
date: "December 2026"
abstract: |
  This project estimated how much electricity a rooftop solar system would produce in Gjilan,
  Kosovo (42.46° N, 21.47° E), and how it should be installed, using 19 years (2005–2023) of hourly
  satellite radiation from the EU's PVGIS service and ERA5 weather from Open-Meteo. The course
  mathematics was applied step by step in Python. Trigonometric functions gave the sun's position
  for every hour, Newton's method the sunrise, and derivatives and their numerical approximations
  how fast the sun and the power change. A dot product turned horizontal radiation into radiation
  on a tilted panel, and numerical integration (trapezoid and Simpson, tested against an exact
  integral from the Fundamental Theorem) turned power into energy. A 5 kWp system at 35° was
  estimated at 6,977 kWh per year at 25 °C, 6.5 % above the official PVGIS estimate; a cell
  temperature model (a rational function of wind) brought this to 6,700 kWh and the gap to 2.2 %.
  The yearly energy as a function of the tilt was studied through its derivatives: it rises to a
  single maximum, then falls, and is concave. Maximising it, first over the tilt and then over tilt and direction with
  gradient and Hessian, gave 30° facing south, 10.4 % more than a flat panel, with a flat top: any
  south roof between 22° and 40° lost less than 1 %. Least squares on weather features predicted
  daily energy with R² 0.83 on an unseen year, and 21 % of days were "bad" (below 30 % of a clear
  day), almost all in winter and in streaks that a Markov chain describes. A geometric series gave
  the economics: a 5 kWp roof system paid for itself in 6.85 years (8.79 years discounted at 5 %),
  with a net present value of €4,135 over 25 years.
toc: true
section-numbering: "1.1"
papersize: a4
fontsize: 11pt
bibliography: references.bib
header-includes: |
  ```{=typst}
  #show table.cell: set par(justify: false)
  #show table.cell: set align(left)
  #show table: set text(size: 9.5pt)
  #show figure.where(kind: image): set figure(placement: auto)
  #show figure.where(kind: table): set block(breakable: true)
  #show raw.where(block: true): set text(size: 8.5pt)
  ```
---

```{=typst}
#pagebreak()
```

# Introduction {#sec:intro}

**Main question.** *How much electricity would solar panels produce on a house in Gjilan, and how
should they be installed to produce the most?*

Kosovo produces most of its electricity from lignite, and household prices rose by 16 % in May 2025.
Since 2017 households may install up to 7 kW of panels as "prosumers": every kWh they produce
replaces a kWh they would otherwise buy (net metering). Before spending several thousand euros, a
household needs three numbers: how many kWh per year, which roof direction and angle, and after how
many years the system has paid for itself. This report answers those questions for Gjilan with real
data and with the mathematics of the course.

The main question splits into sub-questions, each answered with one piece of mathematics
(@tbl:questions). The syllabus of the course is single-variable calculus [@smith2012calculus]; the
first lecture also named linear algebra, probability and regression as project topics, so both are
covered.

| Sub-question | Mathematics | Week | Section |
|------------------------------|----------------------------------------|----------|------------|
| Where is the sun at each hour? | trigonometric functions | 1 | @sec:sun |
| When does the sun rise? | Newton's method | 6 | @sec:newton |
| How fast do sun and power change? | derivatives, numerical differences | 4–5 | @sec:deriv |
| How much light reaches a tilted panel? | vectors, dot product | 1, first lecture | @sec:vectors |
| How much power, and how much does heat cost? | linear and rational functions, partial derivatives, linear approximation | 1–6 | @sec:power |
| How many kWh per day and per year? | antiderivative, Fundamental Theorem, trapezoid, Simpson | 8–9 | @sec:integrals |
| Which tilt gives the most energy? | function study with E′ and E″: monotonicity, extremes, concavity; optimization | 2–7 | @sec:tilt |
| Which direction? What does a wrong angle cost? | partial derivatives, Hessian, Taylor expansion | 4–7 | @sec:azimuth |
| Can the weather predict daily energy? | least squares, normal equations, random forest | first lecture | @sec:regression |
| How often is a day bad, and for how long? | maximum likelihood, conditional probability, Markov chain | first lecture | @sec:probability |
| When does the system pay for itself? | geometric series, limits, L'Hôpital, logarithms, Newton | 1–9 | @sec:payback |
| How well does a parabola describe midday? | Taylor polynomial, remainder, integral of a polynomial | 6, 8–9 | @sec:taylor |

: Sub-questions, the mathematics that answers them, the syllabus week [@smith2012calculus] and the section of this report. {#tbl:questions}

**How the work is organised.** All computation lives in a Python package (`src/solar_gjilan/`).
Five Jupyter notebooks (00–04) tell the story step by step and are the detailed companion to this
report: each section below names the notebook section it summarises. A three-page Streamlit app shows
the results and the mathematics interactively and carries the presentation. Following the course rules, existing libraries are
used wherever they exist: pvlib for solar geometry and PV models [@anderson2023pvlib], SciPy for
root finding, integration and optimisation [@virtanen2020scipy], scikit-learn for regression
[@pedregosa2011sklearn]. The mathematics behind each library call is explained, and checked against
an independent result wherever one exists (@sec:validation).

**Default system.** 5 kWp (peak power at 1000 W/m²), 14 % system losses (cables, inverter, dirt;
the PVGIS default), facing south, ground reflectance (albedo) 0.2.

# Data and cleaning {#sec:data}

*Notebooks 00 and 01 § 5. No course mathematics; everything later depends on it.*

## Sources

| Source | Content | Role |
|-------------------------|--------------------------------------------------|--------------------|
| PVGIS 5.3, SARAH-3 [@jrc2024pvgis; @pfeifroth2024sarah3] | hourly beam, diffuse and global irradiance on a **horizontal** plane, sun height, air temperature, wind, 2005–2023 | input |
| PVGIS, same, on a 35° south plane | irradiance and modelled PV power at 35° | reference only |
| PVGIS PVcalc | official long-term yearly estimate (6,554 kWh, optimal 35°) | reference only |
| ERA5 reanalysis via Open-Meteo [@hersbach2020era5; @zippenfenig2023openmeteo] | hourly cloud cover, temperature, humidity, wind | input (regression, probability) |

: Data sources. PVGIS radiation is derived from satellite images [@huld2012pvgis]; it is modelled, not metered on a roof. {#tbl:data}

Each series has 166,536 hourly rows. Everything was downloaded once and cached; all later steps run
offline. The horizontal series is the input; the 35° series and PVcalc are used only to check our own
calculation, never as input.

## Cleaning

**Alignment.** PVGIS stores instantaneous values at minute 10 of each UTC hour (proved in
@sec:sun: our sun height matches PVGIS's at HH:10 to 0.1°, and is 14–26 times worse at other
minutes). ERA5 stamps the mean of the *preceding* hour at the full hour. Both were put on one hourly
key; the correlation of the two global-irradiance series then peaks at lag 0 (r = 0.939).

**Value checks.** Eleven physical checks (no negative radiation, no radiation at night, nothing above
the extraterrestrial limit, diffuse ≤ global, plausible temperature, humidity, cloud and wind, no
duplicated or missing hours) all returned 0 violations.

**Gaps.** PVGIS stores missing satellite images as 0, not as "missing": some hours report zero
radiation and zero sun height while the sun is clearly up. Rule: *our* computed elevation above 5°
but PVGIS sun height 0 → missing data. This found 438 hours (whole days such as 18 May 2008 and scattered hours, mostly
2008–2009; ERA5 shows a mean of 352 W/m² in them, clearly daylight). Runs of 1–2 hours were filled by
interpolating the clearness ratio k = GHI/g₀ (g₀ = radiation at the top of the atmosphere), which
changes slowly while GHI follows the sun; tested on 500 hidden hours the fill error is RMSE 83 W/m²,
the normal hour-to-hour cloud noise. Longer runs stay missing.

**Days.** A day is *complete* if no daylight hour is missing after filling: 6,913 of 6,939 local days.
Full-gap days get "no value", not a false 0 kWh, which would otherwise count as a very bad day in
@sec:probability. Yearly totals average complete days per month (× days in the month) and divide
by 19 years. The gaps cost only about 0.5 % of the yearly energy.

![PVGIS gaps: hours stored as 0 per year, filled (runs ≤ 2 h, 256 h) or left missing (182 h); a full-gap day that ERA5 shows as sunny; a one-hour gap filled with k·g₀ (notebook 01 § 5).](figures/fig09_data_quality.png){#fig:quality width=78%}

# Mathematics applied to the problem {#sec:math}

Each subsection names the syllabus week, gives the formula, the method or library that computes it,
the result on the Gjilan data and what it means. The notebooks contain the full derivations and
tables.

## Sun position: trigonometric functions {#sec:sun}

*Week 1: trigonometric functions. Notebook 01 § 2.*

The formulas use **solar time** $t_s$ (12:00 when the sun is highest):
$t_s = t_\text{UTC} + \lambda/15 + EoT/60$, where $\lambda/15 = 21.47/15 = 1.431$ h is Gjilan's
longitude in hours and EoT the *equation of time* (minutes). The **declination** $\delta$ (how far
north or south the sun stands) is a sine with a period of one year [@cooper1969]:

$$\delta = 23.45^\circ\,\sin\left(\frac{360^\circ}{365}\,(284 + n)\right), \qquad n = \text{day of year}.$$

With the hour angle $h = 15^\circ(t_s - 12)$ and the latitude $\varphi$, spherical trigonometry gives the
**sun elevation** $\alpha$:

$$\sin\alpha = \sin\varphi\,\sin\delta + \cos\varphi\,\cos\delta\,\cos h.$$

At solar noon ($h = 0$) the identity $\cos(a-b) = \cos a\cos b + \sin a \sin b$ collapses this to
$\alpha = 90^\circ - \varphi + \delta$: **70.99°** on 21 June and **24.09°** on 21 December. The
code uses pvlib's more accurate Fourier series [@spencer1971] and the NREL SPA algorithm; the
course formulas (Cooper for $\delta$, Milne for EoT [@milne1921]) are kept to explain the geometry.

**Result.** The course formulas place the sun within 0.32° on average (max 1.1°) of the reference
algorithm. Our elevation agrees with PVGIS's own sun height to 0.1° when compared at minute 10 of each
hour, which proved when in the hour PVGIS samples its data (@sec:data).

![Declination and equation of time over 2023: course formulas (Cooper, Milne) against the accurate Fourier series (Spencer).](figures/fig05_declination_eot.png){#fig:declination width=100%}

## Sunrise: Newton's method {#sec:newton}

*Week 6: Newton's method. Notebook 01 § 3.*

Sunrise is the root of $f(t) = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos h(t) - \sin\alpha_0$
($\alpha_0 = 0$ for the geometric sunrise). Newton's method replaces $f$ by its tangent line and
jumps to the tangent's zero:

$$t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)}, \qquad f'(t) = -\cos\varphi\cos\delta\,\sin h(t)\cdot\frac{\pi}{12},$$

where $f'$ comes from the chain rule ($dh/dt = \pi/12$ rad/h). Computed with `scipy.optimize.newton`.

**Result.** From $t_0 = 6$ h on 21 June, Newton reaches the sunrise **4.441 h solar time** in
3 steps; the error goes 1.6 → 0.04 → 10⁻⁴ → 6·10⁻¹⁰ h, the number of correct digits roughly
doubling each step (quadratic convergence), against about 32 steps for bisection. It matches the
exact formula $\cos h_0 = -\tan\varphi\tan\delta$ for every day. Starting at noon fails: there
$f'(12) = 0$ and the tangent is horizontal. The apparent sunrise ($\alpha_0 = -0.833°$ for refraction
and the sun's radius) agrees with pvlib to within 2 minutes all year; the day lasts 15.12 h on 21 June
and 8.88 h on 21 December.

![Newton's method for the sunrise: error per step from t₀ = 6 h on 21 June and 21 December, and Newton (quadratic) against bisection (linear).](figures/fig06_newton_convergence.png){#fig:newton width=100%}

## Derivatives and numerical differences {#sec:deriv}

*Weeks 4–5: chain rule, implicit differentiation; learning outcome: series expansion. Notebook 01 § 4.*

Differentiating the elevation formula implicitly with respect to time:

$$\cos\alpha\,\frac{d\alpha}{dt} = -\cos\varphi\cos\delta\sin h\cdot\frac{dh}{dt}
\quad\Rightarrow\quad \frac{d\alpha}{dt} = \frac{-\cos\varphi\cos\delta\,\sin h\cdot\pi/12}{\cos\alpha}.$$

At solar noon $\sin h = 0$, so $d\alpha/dt = 0$: the simplest "derivative = 0 → maximum" example,
used again for the best tilt (@sec:tilt). Data has no formula, so derivatives must be estimated by
differences. From the Taylor series $f(t\pm\Delta t) = f(t) \pm f'(t)\Delta t + f''(t)\Delta t^2/2 \pm \dots$
the forward difference has error $f''\Delta t/2 = O(\Delta t)$ and the central difference
$f'''\Delta t^2/6 = O(\Delta t^2)$.

**Result.** Against the exact $d\alpha/dt$ the fitted error orders are **0.99** (forward) and
**1.98** (central), as the Taylor argument predicts; at the 1-hour data step the central difference
is off by 0.7 °/h, the forward one by 3.9 °/h, so `numpy.gradient` (central) is the right tool. On real
data the hour-to-hour power change shows passing clouds: 5.6 % of daylight hours swing by more than
1 kW (20 % of the peak), mostly in spring and summer afternoons.

![Derivatives: sun elevation on 21 June and its rate dα/dt (zero at noon), forward and central difference errors against the step (slopes 1 and 2), fast power swings by season, and P(t) and dP/dt on the clearest and the most variable June day of 2023.](figures/fig08_derivatives.png){#fig:derivatives width=70%}

## Vectors and the irradiance on a tilted panel {#sec:vectors}

*First lecture: linear algebra; week 1: trigonometric functions. Notebook 02 § 1–2.*

With x = east, y = north, z = up, the sun and the panel normal are unit vectors

$$\vec s = (\cos\alpha\sin A,\ \cos\alpha\cos A,\ \sin\alpha), \qquad
\vec n = (\sin\beta\sin A_p,\ \sin\beta\cos A_p,\ \cos\beta),$$

($A$ sun azimuth, $\beta$ tilt, $A_p$ panel azimuth, 180° = south). Their **dot product** is the cosine
of the angle of incidence, $\cos\theta = \vec s\cdot\vec n$; light at a slant spreads over more
area, so the panel receives the fraction $\cos\theta$ (0 if the sun is behind it). For all hours and
many panels at once this is one matrix product, $\cos\theta = S\,N^\top$, which the tilt sweep of
@sec:tilt uses. The irradiance on the panel (plane of array, POA) adds beam, sky and ground light,
assuming an equally bright sky [@liu1963]:

$$\text{POA} = \text{DNI}\cos\theta + \text{DHI}\,\frac{1+\cos\beta}{2} + \text{GHI}\,\rho\,\frac{1-\cos\beta}{2},
\qquad \text{DNI} = \frac{\text{BHI}}{\sin\alpha}.$$

**Result.** On a clear June day the 35° panel collects slightly *less* than a flat one (32.7 vs
35.5 kWh): the morning and evening sun stands behind it. In December it collects twice as much
(18.4 vs 8.7 kWh), because the low sun meets it almost head-on. Over 19 years our POA at 35° is 4.0 %
below PVGIS's own (1,619 vs 1,686 kWh/m² per year) although the hours agree closely (r = 0.9995):
the isotropic sky spreads the bright circumsolar light evenly. The Hay–Davies model [@hay1980]
reduces the gap to −1.1 %; isotropic was kept because every term can be explained in one line.

![Angle of incidence and irradiance on flat and 35° panels on clear days in June and December.](figures/fig10_incidence_poa.png){#fig:incidence width=82%}

## Power and cell temperature {#sec:power}

*Week 1: linear and rational functions; weeks 2–3: limits, asymptotes; weeks 4–5: partial
derivatives; week 6: linear approximation. Notebooks 02 § 3 and 04 § 1–7.*

Power follows the PVWatts model [@dobos2014pvwatts] (`pvlib.pvsystem.pvwatts_dc`):

$$P = P_\text{peak}\,\frac{\text{POA}}{1000}\,\bigl(1 + \gamma\,(T_\text{cell} - 25)\bigr)(1 - L), \qquad \gamma = -0.4\ \%/°\text{C},\ L = 14\ \%.$$

The factor $1 + \gamma(T - 25)$ is a **linear approximation**: the tangent line of the power–temperature
curve at the 25 °C test condition. The cell temperature comes from the Faiman model [@faiman2008],
an energy balance (absorbed sun = heat lost to the air), with PVGIS's coefficients for crystalline
silicon [@koehl2011] (free-standing $U_0 = 26.9$, $U_1 = 6.2$; roof-mounted 20.0 and 3.2):

$$T_\text{cell} = T_\text{air} + \frac{G}{U_0 + U_1 W}.$$

For fixed sunlight $G$ it is a **rational function** of the wind speed $W$: in still air the panel is
$G/U_0$ = 37.2 °C above the air at 1000 W/m², and as $W\to\infty$ it approaches the air temperature, a
**horizontal asymptote**. The **partial derivatives**
$\partial T/\partial G = 1/(U_0 + U_1W) > 0$ and $\partial T/\partial W = -U_1G/(U_0 + U_1W)^2 < 0$
say that sun heats and wind cools, each extra m/s less than the one before. Substituting
$T_\text{cell}$ into $P$ (chain rule) gives $d^2P/dG^2 = 2k\gamma/U < 0$: power is **concave** in the
light, because more light also heats the cell.

**Result.** Heat costs **4.0 %** of the yearly energy for a free-standing rack
(6,977 → **6,700 kWh**) and **7.1 %** on a roof (**6,478 kWh**); about 8–12 % in August, while cold
winter cells gain about 3 %. The temperature model explains PVGIS's seasonal losses: after removing
it, PVGIS's remaining loss is flat at −5.6 to −6.8 % in every month (@sec:validation). The yearly
energy depends on the air temperature linearly, so the **differential** is exact: +1 °C warmer air
costs 28 kWh per year (0.42 %).

![Cell temperature: a hot August day, the cell temperature above the air against wind (the asymptote at the air temperature), and the monthly change against 25 °C: ours (free-standing, roof) and PVGIS's extra losses before and after removing our temperature loss.](figures/fig19_temperature.png){#fig:temperature width=100%}

## Integrals: the Fundamental Theorem, trapezoid and Simpson {#sec:integrals}

*Weeks 8–9: antiderivatives, Fundamental Theorem, numerical integration. Notebook 02 § 4–6.*

Energy is the integral of power over time, $E = \int P(t)\,dt$. Measured data has no formula, so the
integral must be computed numerically; to *test* the rules we first need an integral with a known
value. Outside the atmosphere the irradiance on a horizontal surface is
$g_0(t) = I_0(\sin\varphi\sin\delta + \cos\varphi\cos\delta\cos h)$; it has the antiderivative
$G(t) = I_0(\sin\varphi\sin\delta\,t + \cos\varphi\cos\delta\,\tfrac{12}{\pi}\sin h)$, and the
**Fundamental Theorem** gives the daily total between sunrise and sunset ($h = \mp\omega_s$):

$$H_0 = G(t_\text{set}) - G(t_\text{rise}) = \frac{24}{\pi}I_0\bigl(\cos\varphi\cos\delta\sin\omega_s + \omega_s\sin\varphi\sin\delta\bigr).$$

On 21 June $H_0$ = 11,640 Wh/m², equal to SciPy's adaptive quadrature to all digits. The **trapezoid** rule (straight lines between
samples) has error $O(h^2)$, **Simpson** (parabolas through three points) $O(h^4)$; both come from
Taylor series and need a smooth function (`scipy.integrate.trapezoid`, `simpson`).

**Result.** From sunrise to noon the fitted error orders are exactly 1.01 (Riemann), 2.00
(trapezoid) and 4.00 (Simpson). On a clear-sky *power* curve the orders break down (trapezoid ≈ 1.9,
Simpson ≈ 0.8): the curve has **kinks** at sunrise and where the sun comes round to the front of
the panel, where $f''$ and $f^{(4)}$ do not exist. All errors are tiny (trapezoid with a 1-hour step:
0.05 %). On hourly data the trapezoid equals the hourly sum (nights are 0) and Simpson changes
the yearly total by only 0.01 %, so **daily energy = trapezoid**. The yearly energy of a 5 kWp system
at 35° (25 °C) is **6,977 kWh**, +6.5 % above PVcalc, a gap explained in @sec:validation.

![Error of the integration rules against the step: the exact case (slopes 1, 2, 4) and a real clear-sky power curve, where the kinks break the orders.](figures/fig12_integration_error.png){#fig:integration width=100%}

## Optimal tilt: a function study with the derivative {#sec:tilt}

*Weeks 2–5: continuity, derivatives, Mean Value Theorem; week 6: maximum and minimum values, concavity;
week 7: curve sketching, optimization. Notebook 03 § 1–3.*

The daily-mean rule of @sec:data is linear in the hourly values, so the yearly energy is a weighted
sum with one weight per hour, $E(\beta) = \sum_t w_t\,P(t,\beta) = \mathbf w^\top\mathbf P(\beta)$.
NumPy broadcasting evaluates 91 tilts × 166,535 hours in one array operation, and
`scipy.optimize.minimize_scalar` finds the maximum by minimising $-E$ with Brent's method
[@brent1973] (golden-section steps plus parabolic interpolation, 8 evaluations).

Ignoring the clip at $\cos\theta = 0$, every part of POA is a multiple of $\cos\beta$, $\sin\beta$ or a
constant, so the sum collapses to a closed form:

$$E(\beta) = A\cos\beta + B\sin\beta + C, \qquad E'(\beta) = -A\sin\beta + B\cos\beta = 0 \iff \tan\beta^* = \frac{B}{A}.$$

For Gjilan $A = 4{,}385$, $B = 2{,}478$ and $C = 1{,}953$ kWh, all positive, so $\beta^* = 29.5°$. The
derivatives give every property of this function (@tbl:signs, @fig:study):

- **Domain and sign.** The tilt runs from 0° (flat roof) to 90° (wall). $E$ is continuous on this closed
  interval, so it has a maximum and a minimum (Extreme Value Theorem). Sine and cosine are not negative
  there, so $E \ge C > 0$: no zeros.
- **Monotonicity.** For $\beta < 90°$ the sign of $E'$ is the sign of $B/A - \tan\beta$, and $\tan\beta$ is increasing.
  So $E' > 0$ before $\beta^*$ and $E' < 0$ after it. By the Mean Value Theorem $E$ is **increasing on
  (0°, 29.5°)** and **decreasing on (29.5°, 90°)**.
- **Maximum and minimum.** $\beta^*$ is therefore the only critical point and the global maximum,
  $E(\beta^*) = \sqrt{A^2 + B^2} + C$ = 6,990 kWh. The minimum lies at an end of the domain:
  $E(0°) = A + C$ = 6,338 and $E(90°) = B + C$ = 4,430 kWh, so it is the wall.
- **Concavity.** $E'' = -A\cos\beta - B\sin\beta < 0$ on the whole domain: $E$ is **concave**. $E''$ first
  becomes zero at $\beta^* + 90°$ = 119.5°, outside the domain, so there is **no inflection point**.

| $\beta$ | 0° | (0°, 29.5°) | 29.5° | (29.5°, 90°) | 90° |
|:-------------|:---------:|:-------------:|:--------------:|:-------------:|:--------------:|
| $E'$ (kWh/°) | +43.2 | $+$ | 0 | $-$ | −76.5 |
| $E''$ (kWh/°²) | −1.34 | $-$ | −1.53 | $-$ | −0.75 |
| $E$ (kWh) | 6,338 | increasing | 6,990 (max) | decreasing | 4,430 (min) |

: Sign table of $E(\beta) = A\cos\beta + B\sin\beta + C$ for 5 kWp facing south at 25 °C. The derivatives are per degree: the factor π/180 enters once in $E'$ and twice in $E''$. {#tbl:signs}

![Function study of the yearly energy: E, E′ and E″ against tilt for the closed form (solid) and the hourly data (dashed). E rises where E′ is positive, peaks where E′ is zero and falls where E′ is negative.](figures/fig23_function_study.png){#fig:study width=75%}

These properties are proved for the closed form. In the hourly calculation the clip adds small kinks, so there
they were checked on the 1° grid instead: the curve also increases up to its maximum, decreases after
it down to 4,540 kWh at 90°, and is concave.

**Result.** On the hourly data the best fixed tilt is **30°** with **6,996 kWh** per year, **10.4 % more than a flat
panel**. The maximum is very flat: every tilt from 21° to 39° is within 1 % of the best, and the
35° reference loses only 0.3 %. The half-degree gap to the closed form is the clip (on 7.7 % of
sun-up hours the sun is behind the panel). The best tilt per month runs from steep in winter to
nearly flat in summer, but re-tilting twice a year gains only about 3 %. The optimum is below the
latitude (42°) because most energy comes in summer, when the sun is high, and diffuse light favours
flatter panels. The first degrees of tilt gain the most (43 kWh per degree at 0°), and a panel steeper
than about 59–60° produces less than a flat one. Other sky models agree on the range: Hay–Davies 33°, PVGIS 35°; on clear days only
39°.

![Optimal tilt: yearly energy against tilt with the closed form, the derivative E′ crossing zero, and the best tilt per month.](figures/fig14_tilt_optimization.png){#fig:tilt width=100%}

## Tilt and direction: gradient, Hessian and Taylor expansion {#sec:azimuth}

*Weeks 4–6: partial derivatives, second-derivative test; week 7: optimization; learning outcomes:
Taylor expansion, differentials. Notebook 04 § 10–16.*

With the panel azimuth $\gamma$ the same weighted sum becomes a function of two angles,

$$E(\beta,\gamma) = A\cos\beta + \sin\beta\,(B_1\cos\gamma + B_2\sin\gamma) + C = A\cos\beta + R\sin\beta\cos(\gamma - \gamma^*) + C,$$

where the amplitude–phase identity (week 1) gives $R = \sqrt{B_1^2 + B_2^2}$ and makes
$\gamma^* = \operatorname{atan2}(B_2, B_1)$ the
energy-weighted direction of the beam light. The maximum was found on a 2° × 5° grid of all
orientations and with `scipy.optimize.minimize` (L-BFGS-B, a bounded quasi-Newton method),
including the cell temperature. At a maximum inside the domain the **gradient** is zero; the
**second-derivative test** uses the Hessian

$$H = \begin{pmatrix} E_{\beta\beta} & E_{\beta\gamma}\\ E_{\gamma\beta} & E_{\gamma\gamma}\end{pmatrix}, \qquad D = \det H = E_{\beta\beta}E_{\gamma\gamma} - E_{\beta\gamma}^2:$$

$D > 0$ and $E_{\beta\beta} < 0$ (equivalently, both eigenvalues negative) mean a maximum. Gradient and Hessian were computed with
`scipy.differentiate`.

**Result.** The best orientation is **30.2° tilt, 179.6° azimuth** (south, 0.4° east) with
6,716 kWh (free-standing); PVGIS gives 35°, 1° east. Mornings and afternoons bring almost the same
beam light (50.9 % / 49.1 %). At the optimum $\nabla E \approx 10^{-4}$ kWh/° and
$H \approx \operatorname{diag}(-1.37, -0.37)$ kWh/°², so $D > 0$: a maximum, with elliptical contours
about twice as wide in azimuth as in tilt (**turning 2° costs as much as tilting 1°**). Because
$\nabla E = 0$ there, the first-order differential vanishes and the cost of an installation error
$dx = (d\beta, d\gamma)$ is the second-order **Taylor** term $dE \approx \tfrac12\,dx^\top H\,dx$: a 5° tilt
error costs only 17 kWh per year. On a southeast roof, where $\nabla E \neq 0$, the first-order
differential $dE \approx E_\beta\,d\beta + E_\gamma\,d\gamma$ is good for the azimuth but poor for the
tilt, where the curvature dominates.

For households: south roofs at 15–45° are within 2.2 % of the best; the 1 % region spans 22–40° tilt
and SSE to SSW. Southeast/southwest roofs lose about 4 %, east/west 11–15 % (flat −8.9 %), north
halves 20–33 %.

![Tilt and azimuth: yearly energy over all orientations, the zoom around the optimum with gradient arrows and the Taylor ellipse, and the best tilt for each direction.](figures/fig20_orientation.png){#fig:orientation width=100%}

## Regression: least squares and random forest {#sec:regression}

*First lecture: linear regression, random forest. Notebook 03 § 5.*

Can tomorrow's weather forecast predict tomorrow's energy? Target $y$: the daily kWh at 35°; features:
ERA5 daylight means of cloud cover, temperature, humidity and wind, $\sin$ and $\cos$ of the day of
year, and the clear-sky kWh of the date. Radiation is **not** a feature: it *is* the answer (target
leakage). Training uses 2005–2022, testing the unseen year 2023 (6,548 and 365 days). Least squares
minimises $\lVert \mathbf y - X\boldsymbol\beta\rVert^2$; setting the gradient to zero gives the
**normal equations**

$$X^\top X\,\boldsymbol\beta = X^\top\mathbf y \quad\Rightarrow\quad \boldsymbol\beta = (X^\top X)^{-1}X^\top\mathbf y.$$

scikit-learn's `LinearRegression` solves the same problem with a numerically safer factorisation;
the two agree to 10⁻¹² kWh. A random forest [@breiman2001] (300 trees on bootstrap samples, averaged)
is the non-linear comparison.

**Result.** Cloud cover alone explains half of the variance (R² 0.49); adding the clear-sky kWh,
which says what the season allows, lifts it to 0.77, and the full linear model reaches
**R² 0.83, RMSE 4.0 kWh** on 2023 (mean 18.9 kWh per day). Holding out each training year in turn
gives RMSE 3.9–4.8 kWh. The random forest is only slightly better (test R² 0.84) and overfits
(train R² 0.93). The largest errors are partly cloudy days, where a daily mean cannot say *when*
the clouds came.

![Regression: predicted against actual daily energy in 2023 (linear model and random forest), the residuals of the linear model, and what each feature adds (RMSE and R² on 2023; lines: range when each training year is the test year).](figures/fig15_regression.png){#fig:regression width=100%}

## Probability of bad days {#sec:probability}

*First lecture: probability and analysis. Notebook 03 § 4 and § 6.*

A **bad day** produces less than 30 % of a clear day for its date. The clear-sky model
[@ineichen2002] with pvlib's turbidity climatology was too hazy for Gjilan (18 % of days exceeded
it), so it was scaled per month by the 95th percentile of measured/clear, interpolated over the
year (an *envelope*: only the clearest 5 % of days exceed it). The bad-day share barely depends on this
choice (19.8–21.7 % for none to the 98th percentile).

The daily ratio $r = \text{kWh}/\text{clear} \in [0, 1]$ was modelled with a **beta distribution**
fitted by **maximum likelihood** (choose $a, b$ to maximise $\sum_i \log f(r_i; a, b)$). It fits
spring to autumn well but not winter, which is **bimodal** (fog days near 0.15, clear days near 1), so
the probabilities below are empirical frequencies. Days are not independent: a **two-state Markov
chain** with $p_{11} = P(\text{bad}\mid\text{bad yesterday})$ has the stationary share
$\pi = p_{01}/(p_{01} + 1 - p_{11})$ and geometric streak lengths, $P(\text{streak} \ge k) = p_{11}^{k-1}$.

**Result.** Over the year **21 %** of days are bad: 47 % in January and 45 % in December, but only
2–4 % in June–August. In winter $P(\text{bad}\mid\text{bad yesterday}) = 0.54$ against
$P(\text{bad}) = 0.34$; the chain's stationary share (0.340) matches the observed 0.341. A 7-day
streak would have probability 0.2 % for independent days, 2.5 % in the chain, and 4 % in the data:
winter fog and inversions last longer than a first-order chain remembers. A typical winter's longest
bad streak is 8–9 days (worst 14, in 2011/12), so a home battery cannot bridge winter; the grid stays
the backup.

![Bad days: probability per month with the spread between years, and the Markov chain against independent days for streak lengths.](figures/fig18_bad_days.png){#fig:baddays width=100%}

## Payback: geometric series, limits and Newton {#sec:payback}

*Week 1: rational functions, logarithms; weeks 2–3: limits; weeks 4–5: partial derivatives; week 6:
L'Hôpital, Newton's method; weeks 8–9: sums, geometric series. Notebook 04 § 17–24.*

**Value of a kWh.** The household tariff (up to 800 kWh/month) is 9.05 c/kWh by day and 3.88 c/kWh by
night, plus 8 % VAT [@ero2026annual, p. 52]; the regulator kept it unchanged for 2026–27
[@kossev2026tariffs]. With net metering each produced kWh replaces a bought kWh at the price of its
hour, so the yearly saving is the weighted sum of @sec:tilt with one more factor,
$S = \sum_t w_t\,p(t)\,P(t)$ with the price $p(t)$ of each hour. Only 2.0 % of the energy falls in low-tariff hours, so a kWh
is worth **9.66 c**. The base system (5 kWp, roof-mounted, 30° south, €860/kWp
[@prishtinainsight2025solar]) costs $C$ = €4,300 and produces 6,493 kWh, saving $S$ = €627 per year.

**Simple payback** $T = C/S = C/(E\,v)$ is a rational function of the price $v$, with
$\partial T/\partial v = -C/(Ev^2)$ and $\partial T/\partial C = 1/(Ev)$ (elasticities −1 and +1).
**Degradation** $d = 0.5$ %/yr [@jordan2013degradation] and **discounting** at $r = 5$ % make the
yearly savings a **geometric series** with ratio $q = (1-d)/(1+r)$:

$$F(n) = \sum_{t=1}^{n}\frac{S\,(1-d)^{t-1}}{(1+r)^t} = \frac{S}{1+r}\cdot\frac{1-q^n}{1-q} \;\xrightarrow{\,n\to\infty\,}\; \frac{S}{1+r-(1-d)}.$$

For $q \to 1$, **L'Hôpital** gives $(1-q^n)/(1-q) \to n$, so $F = nS$ and the simple payback is the
special case. The payback year solves $F(n^*) = C$: with **logarithms**
$n^* = \ln\bigl(1 - C(1-q)(1+r)/S\bigr)/\ln q$, or with **Newton's method** from $n_0 = C/S$.

**Result.** Simple payback **6.85 years**; with degradation 6.96; discounted at 5 % **8.79 years**
(Newton: 4 iterations, same as the formula). Over 25 years the net present value is **€4,135**, the
internal rate of return (`scipy.optimize.brentq` on NPV(r) = 0) **13.6 %** a year, and a kWh from the
panels costs **4.93 c** (levelised cost), half of what it replaces. One cent per kWh moves the payback
by about 0.7–0.8 years. Every roof direction except steep north roofs pays back well within 25 years;
a west roof earns slightly more per kWh than an east roof (evenings are high tariff).

![Payback: discounted cash flow of the base system, payback over price and cost (rays = equal simple payback), and payback by roof direction.](figures/fig21_payback.png){#fig:payback width=100%}

## Taylor approximation of power near noon {#sec:taylor}

*Week 6: linear approximation; weeks 4–6: critical points, concavity; weeks 8–9: antiderivative;
learning outcome: Taylor expansion. Notebook 04 § 25–30.*

Without an atmosphere the beam on a south panel follows $\cos\theta = a + b\cos h$, and
$\cos h = 1 - h^2/2! + h^4/4! - \dots$; the series alternates, so the error after the $h^2$ term is at
most $h^4/4!$. For the real clear-sky power the derivatives at solar noon were computed by repeated
central differences on a 60 s grid, giving the Taylor polynomial
$P(s) \approx P_0 + P'(0)\,s + \tfrac12 P''(0)\,s^2 + \dots$ ($s$ = hours from noon). The parabola is
positive for $\left|s\right| \le s_0 = \sqrt{2P_0/\left|P''\right|}$, and its integral is

$$\int_{-s_0}^{s_0}\Bigl(P_0 - \tfrac12\left|P''\right| s^2\Bigr)ds = \tfrac43\,P_0\,s_0.$$

**Result.** On 21 June $P_0$ = 4,192 W, $P'(0) \approx 2$ W/h (noon is the critical point) and
$P''(0) = -296$ W/h² (concave: a maximum). The parabola stays within 1 % for ±2.5 h (±3.9 h in
December). The real curve bends more than the no-atmosphere cos model, because away from noon the
light crosses more air. A fourth-order term does not help in December: power drops to 0 with a kink at
sunset, which no polynomial can follow. The parabola area gives 29.7 of 32.7 kWh in June (91 %) and
90.5–99.7 % over the year: two numbers measured at noon estimate the whole day.

![Taylor near noon: the clear-sky power and its parabola on 21 June, the error against hours from noon for orders 2 and 4, and the parabola area as a share of the day's energy over the year.](figures/fig22_taylor_noon.png){#fig:taylor width=100%}

# Validation {#sec:validation}

Every method was checked against an independent result (@tbl:validation).

| Quantity | Own result | Reference | Agreement |
|------------------------------|----------------------|------------------------------|------------------|
| Noon elevation 21 Jun / 21 Dec | 70.99° / 24.09° | 90° − φ + δ by hand | exact |
| Sun elevation, all daylight hours | pvlib SPA | PVGIS sun height at HH:10 | 0.10° mean |
| Sunrise 21 June (Newton) | 4.441 h | closed form cos h₀ = −tan φ tan δ | < 10⁻⁹ h |
| Apparent sunrise/sunset, 2023 | own | pvlib SPA | ≤ 2 min |
| cos θ (dot product) | own | pvlib angle of incidence | 10⁻⁹ |
| Daily H₀ (Fundamental Theorem) | 11,640 Wh/m² | SciPy quadrature | all digits |
| POA at 35°, yearly | 1,619 kWh/m² | PVGIS 35° series 1,686 | −4.0 % (sky model) |
| Daily energy at 35° | own | PVGIS 35° power | r = 0.990 |
| Yearly energy at 35°, 25 °C | 6,977 kWh | PVcalc 6,554 kWh | +6.5 % |
| Yearly energy at 35°, free-standing | 6,700 kWh | PVcalc 6,554 kWh | +2.2 % |
| Best tilt, closed form | 29.5° | numerical optimum 30° | clip, 7.7 % of hours |
| Hessian at 25 °C | −1.536 / −0.385 kWh/°² | closed form −1.534 / −0.371 | < 4 % |
| Least squares | normal equations | `lstsq`, scikit-learn | 10⁻¹² |
| Markov stationary share | 0.340 | observed winter share 0.341 | 0.001 |
| Discounted payback | Newton | logarithm formula | same, 4 iterations |

: Validation of each step against an independent reference. {#tbl:validation}

**Yearly energy against PVGIS.** Our 25 °C estimate is 6.5 % above the official PVcalc value, and the
gap is fully explained (@fig:yearly). With PVGIS's own (anisotropic) sky our power formula would give
289 kWh *more*: the isotropic sky makes us about 4 % low. PVGIS then subtracts 743 kWh of losses that
our flat 14 % does not contain: reflection at a slant (−2.8 %), hot cells and weak light (−7.6 %) and
spectrum (+1.0 %). PVcalc's long-term averaging adds 31 kWh, giving 6,554 kWh. Our temperature model
(@sec:power) brings our estimate to 6,700 kWh and the gap to +2.2 %; what PVGIS subtracts on top is
flat at −5.6 to −6.8 % in every month, the angle and spectral losses we do not model. From year to
year our total moves with PVGIS's (daily r = 0.990): the best year was 2011, the worst 2010.

![Yearly energy at 35° and 25 °C: own estimate and PVGIS for every year 2005–2023, and the waterfall from the own estimate to PVcalc.](figures/fig13_yearly_energy.png){#fig:yearly width=100%}

# Limitations {#sec:limitations}

- **Modelled data.** PVGIS irradiance is derived from satellite images and ERA5 is a reanalysis on a
  ~25 km grid; neither is metered on a roof in Gjilan.
- **Physical model.** Isotropic sky (−4 % POA, −8 % in winter); flat 14 % losses plus temperature,
  without angle-of-incidence, low-light and spectral losses (about 6 %, @sec:validation); no shading
  by terrain, trees or neighbours; hourly samples treated as instantaneous.
- **Statistics.** One test year for the regression (the leave-one-year-out range shows the spread);
  days are dependent, so simple binomial confidence intervals would be too narrow; the first-order
  Markov chain underestimates long winter streaks.
- **Economics.** The tariffs are the regulator's for 2025; that they stay unchanged for 2026–27 rests on a
  news report. System costs come from one
  article; future prices, the discount rate and the 25-year lifetime are assumptions; net metering
  assumes the household uses at least as much as it produces; no maintenance or financing costs.
  The price × cost contour (@fig:payback) shows how the payback moves with these inputs.
- **Syllabus coverage.** Weeks 11–13 (integration techniques, improper integrals, complex numbers,
  areas and volumes) are not used.

# Conclusions and answer for households {#sec:conclusions}

The course mathematics answered a real question with real data, and each step was checked
against an independent reference. For a household in Gjilan:

| Question | Answer |
|-------------------------|---------------------------------------------------------------------------|
| How much electricity? | 5 kWp on a roof, 30° south: about **6,500 kWh per year** (6,493), roughly 1,300 kWh per kWp |
| Which angle and direction? | **30° facing south**; any south roof from 22° to 40° is within 1 % |
| Other roof directions? | SE/SW −4 %, E/W −11 to −15 %, flat −9 %, north half −20 to −33 % |
| Does a wrong angle matter? | Little: 5° off costs 17 kWh per year (0.3 %) |
| How much does heat cost? | 7.1 % on a roof (4.0 % free-standing); +1 °C warmer air −28 kWh per year |
| When does it pay back? | **6.85 years** simple, **8.79 years** discounted at 5 %; NPV €4,135 over 25 years, return 13.6 % a year |
| How reliable is a day? | 21 % of days are bad, almost all in winter (47 % of January days); bad days come in streaks of up to 8–9 days in a typical winter |

: Practical answers for a 5 kWp system in Gjilan. {#tbl:answers}

The main mathematical lesson was that the derivative describes the whole function: its sign shows where
the yearly energy rises and falls with the tilt, and its zero marks the best tilt, the best direction and
the time of maximum power. The second derivative or Hessian proves that each is a maximum. The flatness of that maximum, measured by the Hessian and the Taylor expansion, is the most
useful practical result: the exact angle matters much less than facing roughly south. Numerical
methods need smooth functions to reach their textbook accuracy (kinks break the orders of
Simpson's rule and of Taylor polynomials). Simple, explainable models were within a few percent of
the official PVGIS estimate once their assumptions were understood.

# Appendix A: Reproducibility {.unnumbered}

All numbers in this report come from the cached data and the package; nothing needs the internet
after the first download. With Python 3.13 and `uv`:

```bash
uv sync                                  # install dependencies
uv run python -m solar_gjilan.download   # once: cache the raw data
uv run python -m solar_gjilan.clean      # cleaned hourly and daily tables
uv run python -m solar_gjilan.energy     # summary JSON; likewise optimize,
                                         # temperature, orientation, payback,
                                         # taylor
uv run python scripts/make_figures.py    # reports/figures/*.png
uv run python scripts/build_report.py    # this report
uv run pytest                            # tests, offline
uv run streamlit run app/Home.py         # interactive app
```

The key numbers quoted in this report are checked against the JSON summaries by
`tests/test_report.py`, so a change in the code that moves a result makes the test fail.

# Appendix B: Where each topic is in the notebooks {.unnumbered}

| Syllabus week | Topic | Notebook § |
|---------------|---------------------------------------------|----------------------------------------|
| 1 | trigonometric functions | 01 § 2; 02 § 1–2; 04 § 10 |
| 1 | polynomial, rational, logarithmic functions | 02 § 3; 04 § 1, 18, 19 |
| 2–3 | limits, asymptotes; continuity | 04 § 1, 19; 03 § 2 |
| 4–5 | derivatives, chain rule, implicit differentiation, Mean Value Theorem | 01 § 4; 03 § 2; 04 § 2, 12, 18, 26 |
| 6 | Newton's method; linear approximation; L'Hôpital | 01 § 3; 04 § 3, 19, 20, 25 |
| 6–7 | critical points, monotonicity, concavity, inflection, curve sketching, optimization | 03 § 1–3; 04 § 7, 11, 12, 14, 26 |
| 8–9 | antiderivatives, Fundamental Theorem, numerical integration, series | 02 § 4–7; 04 § 4, 17, 19, 21, 28 |
| learning outcome | differentials, Taylor expansion | 01 § 4; 04 § 6, 13, 22, 25, 27 |
| first lecture | linear algebra | 02 § 1; 04 § 12 (Hessian eigenvalues) |
| first lecture | probability; regression | 03 § 4, 6; 03 § 5 |

: Syllabus coverage; the notebooks hold the full derivations (`notebooks/README.md`). {#tbl:coverage}

