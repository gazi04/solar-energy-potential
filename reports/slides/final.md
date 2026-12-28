---
marp: true
theme: default
paginate: true
size: 16:9
style: |
  section { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 28px; color: #0b0b0b; background: #fcfcfb; padding: 44px 64px; }
  h1 { color: #0b0b0b; font-size: 46px; }
  h2 { color: #2a78d6; font-size: 36px; margin: 0 0 14px 0; }
  table { font-size: 24px; }
  th { background: #eef4fc; }
  .muted { color: #52514e; font-size: 21px; margin-top: 10px; }
  .formula { font-size: 30px; text-align: center; margin: 6px 0 10px 0; }
  .big { font-size: 34px; }
  .app { color: #2a78d6; font-size: 21px; }
  section.title h1 { font-size: 50px; }
  img { display: block; margin: 0 auto; }
  .cols { display: grid; grid-template-columns: 720px 1fr; gap: 32px; align-items: center; }
  .side { font-size: 25px; }
  .side li { margin-bottom: 12px; }
  .study { display: grid; grid-template-columns: 440px 1fr; gap: 28px; align-items: center; }
  .study table { font-size: 20px; }
  .study .side { font-size: 23px; }
  section.backup { background: #f4f4f2; }
  section.backup h2 { color: #52514e; }
---

<!-- _class: title -->
<!-- _paginate: false -->

# How much electricity can a house in Gjilan make?

### Solar Energy Potential in Gjilan: course math on 19 years of real data

<br>

**A 5 kWp system** ≈ 12 solar panels on a family roof.
**Two questions:** how many kWh per year, and how should the panels be installed?

<br>

Gazmend Halili · MSc Control Systems and AI
Mathematics for Machine Learning · Dr. Sc. Ekrem Alimi
Public University "Kadri Zeka", Gjilan

<!--
Say: Everyone has seen panels on roofs. I asked a simple question for our city: if a family puts
about 12 panels on its roof, how much electricity does it get in a year, and what is the best way
to install them? To answer it I used the math of this course on real data. (0:45)
-->

---

## 19 years of real data

![h:400](../figures/fig03_irradiation_heatmap.png)

<p class="muted">Every hour 2005–2023 for Gjilan (42.46° N, 21.47° E): sunlight from EU satellites (PVGIS), weather from ERA5 (Open-Meteo). 166,536 hours per source. 437 daylight hours were stored as 0 (missing satellite data), found and repaired</p>

<!--
Say: Each row is a day of the year, each column an hour; bright = strong sunlight. You see long
summer days and short winter days. The data had hidden holes: hours with the sun up but zero
light. I found and repaired them before any math. (0:45)
-->

---

## Where is the sun?

<p class="formula">sin α = sin φ sin δ + cos φ cos δ cos h &nbsp;&nbsp;·&nbsp;&nbsp; <b>dα/dt = 0 at noon</b></p>

![h:380](../figures/fig04_sun_elevation_days.png)

<p class="muted">Trigonometry (week 1) gives the sun's height α for every hour; φ latitude, δ declination, h hour angle. The derivative (weeks 4–5, chain rule) is zero at noon: the sun stops rising. Noon height <b>71° on 21 June, 24° on 21 December</b> &nbsp;<span class="app">App: day slider June → December</span></p>

<!--
Say: The sun's height comes from one trig formula. Its derivative tells how fast the sun rises;
it is zero exactly at noon, the top of the curve. In June the sun reaches 71°, in December only
24°, which is why winter gives so little energy. (1:15)
-->

---

## When does the sun rise? Newton's method

<p class="formula">t<sub>k+1</sub> = t<sub>k</sub> − f(t<sub>k</sub>) / f′(t<sub>k</sub>)</p>

![h:380](../figures/fig06_newton_convergence.png)

<p class="muted">Sunrise = root of f(t) = sin α(t). Guess, follow the tangent to zero, repeat (week 6). From t₀ = 6 h on 21 June: <b>sunrise 4.441 h solar time in 3 steps</b>, error 1.6 → 0.04 → 10⁻⁴ → 6·10⁻¹⁰ h: correct digits double each step. Bisection needs about 32 steps</p>

<!--
Say: There is no simple way to read sunrise off the formula, so I let Newton find the zero.
Start with a guess, draw the tangent, jump to where it crosses zero, repeat. After three steps
the answer is correct to a billionth of an hour. (1:00)
-->

---

## How much sunlight hits the panel?

<div class="cols">

![w:720](../figures/fig10_incidence_poa.png)

<div class="side">

<p class="big">cos θ = <b>S · N</b></p>

- S: unit vector to the sun, N: panel normal (first lecture: vectors)
- Light on the panel ∝ cos θ
- 35° tilt vs flat: **+70–79 %** in Dec/Jan, **−2 to −6 %** in May–July
- All 166,536 hours at once: one matrix product

</div>
</div>

<!--
Say: How much light a panel catches depends on the angle between the sunlight and the panel.
With vectors that angle is just a dot product. Tilting the panel helps a lot in winter, when the
sun is low, and costs a little in summer. (1:00)
-->

---

## From power to energy: integrals

<p class="formula">E = ∫ P(t) dt &nbsp;&nbsp;·&nbsp;&nbsp; trapezoid error ∝ h² &nbsp;&nbsp;·&nbsp;&nbsp; Simpson error ∝ h⁴</p>

![h:360](../figures/fig12_integration_error.png)

<p class="muted">Energy = area under the power curve (weeks 8–9). Tested on an exact integral (Fundamental Theorem): orders exactly 2 and 4. On real power curves sunrise makes kinks and Simpson loses its advantage; hourly trapezoid is enough. Result: <b>6,700 kWh per year</b> (5 kWp at 35°, with cell temperature), <b>2.2 % from the official PVGIS estimate</b></p>

<!--
Say: Energy is the area under the power curve. I compared two rules on a curve where I know the
exact answer: Simpson's error falls much faster than the trapezoid's. But a real power curve has
corners at sunrise, and there Simpson's advantage disappears, so the simple trapezoid is enough.
The year comes to 6,700 kWh, only 2.2 % from the EU's official number. (1:15)
-->

---

## What is the best angle?

<p class="formula">E(β) = A cos β + B sin β + C &nbsp;·&nbsp; E′(β) = 0 ⇔ tan β* = B/A &nbsp;·&nbsp; E″(β) &lt; 0</p>

<div class="study">

![h:470](../figures/fig23_function_study.png)

<div class="side">

| β | 0° | | 29.5° | | 90° |
|---|---|---|---|---|---|
| E′ | +43.2 | + | 0 | − | −76.5 |
| E″ | −1.34 | − | −1.53 | − | −0.75 |
| E | 6,338 | ↗ | 6,990 max | ↘ | 4,430 min |

- **E′ > 0: increasing, E′ < 0: decreasing**, one sign change: one maximum
- **E″ < 0**: concave, no inflection
- Hourly data: **30° south, +10.4 %** vs flat; 22°–40° loses < 1 %; SE/SW −4 %

<p class="muted">Weeks 4–7 &nbsp;<span class="app">App: tilt slider 0° → 60° → 30°</span></p>

</div>
</div>

<!--
Say: This is the heart of the project: the yearly energy as a function of the tilt. Its derivative
tells the whole story. Up to about 30 degrees the derivative is positive, so the energy
increases. After that it is negative, so the energy decreases. The sign changes only once, so there is exactly
one maximum. The second derivative is negative everywhere: the curve is concave, with no inflection point. The
minimum is at the end, a panel standing on the wall. The good news for families: the top is flat, so
almost any south roof is fine, and the direction matters more than the exact angle. (2:30)
-->

---

## Can we predict a day? How often is it bad?

<p class="formula">min<sub>b</sub> Σ (y − Xb)² &nbsp;&nbsp;·&nbsp;&nbsp; P(bad) = bad days / all days</p>

![h:330](../figures/fig18_bad_days.png)

<p class="muted">Least squares on weather (cloud, temperature, humidity, wind; no sunlight data) predicts daily energy with <b>R² 0.83</b> on a year it never saw. Bad day = less than 30 % of a clear day: <b>21 % of all days, 47 % in January, 2 % in July</b>; they come in streaks (a Markov chain) &nbsp;<span class="app">App: month slider July → January</span></p>

<!--
Say: Two practical questions. First, can the weather forecast tell us tomorrow's energy? A least
squares fit explains 83 % of the variation on a year the model never saw. Second, how often is a
day bad? One day in five, but almost half of January, and bad days come in a row. (1:30)
-->

---

## Is it worth the money?

<p class="formula">F(n) = S/(1+r) · (1 − qⁿ)/(1 − q), &nbsp; q = (1 − d)/(1 + r)</p>

![h:330](../figures/fig21_payback.png)

<p class="muted">Each year saves a bit less: panels age (d = 0.5 %/yr) and future money is worth less (r = 5 %), so the savings form a <b>geometric series</b> (weeks 8–9). 5 kWp on a roof costs <b>€4,300</b> and saves <b>€627 a year</b> (9.66 c/kWh): <b>pays back in 6.85 years</b> (8.79 discounted), NPV €4,135 over 25 years &nbsp;<span class="app">App: price slider €860 → €1,200 per kWp</span></p>

<!--
Say: A family asks: when do I get my money back? Every year saves about 627 euros, but a bit less
each year, and a euro later is worth less than a euro today. That is a geometric series, and its
sum gives the answer: under 7 years, under 9 if we count the value of money. (1:15)
-->

---

## Can we trust it?

| Check | Ours | Reference | Agreement |
|---|---|---|---|
| Sun height, all daylight hours | course formula | pvlib SPA | within 0.32° |
| Sunrise 21 June (Newton) | 4.441 h | exact formula | < 10⁻⁹ h |
| Daily energy above the atmosphere | Fundamental Theorem | SciPy quadrature | all digits |
| Yearly energy at 35° | 6,700 kWh | PVGIS 6,554 kWh | +2.2 % |
| Least squares | normal equations | scikit-learn | 10⁻¹² |

<p class="muted"><b>Limits:</b> satellite-modelled data, not a meter on a roof · simple sky model · no shading by trees or neighbours · system cost from one news article</p>

<!--
Say: Every step was checked against an independent answer, and they agree. The main limit: the
data is modelled from satellites, not measured on a real roof in Gjilan. (0:45)
-->

---

## The answer for a house in Gjilan

| Question | Answer (5 kWp on a roof) |
|---|---|
| How much electricity? | about **6,500 kWh per year** |
| Best installation? | **30° facing south**; any south roof 22°–40° is within 1 % |
| Is it worth it? | pays back in **6.9 years**, then ~18 more years of savings |
| How reliable? | **1 day in 5** is bad, mostly in winter |

<p class="muted">Main lesson: the sign of the derivative showed where the energy rises and falls, its zero gave the best angle, the second derivative proved the maximum. The flat top means facing south matters more than the exact angle</p>

<!--
Say: So, the answer for a family in Gjilan: about 6,500 kWh a year, put the panels facing south
at around 30°, and they pay for themselves in under 7 years. Just don't count on them in January.
(0:45)
-->

---

<!-- _class: title -->
<!-- _paginate: false -->

# Thank you

### Questions?

<br>

Code, data and report: `uv run python scripts/build_report.py` · interactive app: `app/Home.py`

<!--
Say: Thank you. I am happy to answer questions, and I can show any step live in the app. (0:15)
-->

---

<!-- _class: backup -->

## Backup: finite differences

![h:500](../figures/fig08_derivatives.png)

<p class="muted">Hourly data has no formula to differentiate. Forward difference error O(Δt), central O(Δt²), both from the Taylor series (weeks 4–5, learning outcome)</p>

---

<!-- _class: backup -->

## Backup: cell temperature

![h:360](../figures/fig19_temperature.png)

<p class="muted">Faiman model: cell temperature = air + irradiance / (u₀ + u₁ · wind), a rational function of wind (week 1). Hot cells lose 0.4 %/°C: −4.0 % per year free-standing, −7.1 % on a roof; +1 °C warmer air → −28 kWh/yr</p>

---

<!-- _class: backup -->

## Backup: best tilt on hourly data and per month

![h:360](../figures/fig14_tilt_optimization.png)

<p class="muted">All 166,535 hours for every tilt from 0° to 90°, maximum with Brent's method: <b>30°, 6,996 kWh</b>. The formula gives 29.5° because it ignores the hours with the sun behind the panel. Best tilt per month: steep in winter, nearly flat in summer; re-tilting twice a year gains only about 3 %</p>

---

<!-- _class: backup -->

## Backup: direction with gradient and Hessian

![h:360](../figures/fig20_orientation.png)

<p class="muted">E(β, γ) over tilt and direction: gradient = 0 at <b>30.2° / 179.6°</b> (south), Hessian ≈ diag(−1.37, −0.37) kWh/°² is negative definite → maximum. Small curvature in direction: SE/SW −4 %</p>

---

<!-- _class: backup -->

## Backup: Taylor approximation near noon

![h:360](../figures/fig22_taylor_noon.png)

<p class="muted">Power around solar noon ≈ P₀ + ½ P″ t²: on 21 June P₀ = 4,192 W, P″ = −296 W/h². Within 1 % for ±2.5 h (±3.9 h in December). The parabola's area (4/3) P₀ s₀ gives 91 % of the day's energy</p>

---

<!-- _class: backup -->

## Backup: regression in detail

![h:360](../figures/fig15_regression.png)

<p class="muted">Train 2005–2022, test 2023. No radiation features (that would be leakage). Normal equations XᵀXb = Xᵀy; a random forest is barely better (RMSE 3.9 vs 4.0 kWh) and overfits (train R² 0.93)</p>

---

<!-- _class: backup -->

## Backup: yearly energy against PVGIS

![h:360](../figures/fig13_yearly_energy.png)

<p class="muted">Own estimate at 25 °C 6,977 kWh (+6.5 %); the gap is explained: simpler sky model (−4 %), losses PVGIS subtracts that we do not model (reflection, low light, spectrum). With cell temperature: 6,700 kWh, +2.2 %</p>
