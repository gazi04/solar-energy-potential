# Questions and answers for the final presentation (M6)

Likely questions from the professor and classmates, one block per presentation step. Each answer has:

- **Say:** 2–3 sentences to answer out loud.
- **Board:** the derivation, if asked to show it (short enough to write on the board).
- **If pushed:** the follow-up question and its answer.

Numbers are from `reports/report.pdf` (checked against the code by `tests/test_report.py`). The
app's Math page has a "Step by step" expander for most of these, with live numbers: open it if a
question needs more than the board. This also serves as revision for the written test.

Symbols: φ = 42.46° latitude, δ declination, h hour angle, α sun height, β tilt, γ azimuth.

---

## Step 3: where is the sun?

**Q: Where does the noon height of 71° come from?**

**Say:** At solar noon the hour angle is zero, so the elevation formula simplifies to
α = 90° − φ + δ. In June the declination is +23.45°, which gives 71°; in December −23.45°, which gives 24°.

**Board:**
1. sin α = sin φ sin δ + cos φ cos δ cos h; at noon h = 0, so cos h = 1.
2. sin α = cos φ cos δ + sin φ sin δ = cos(φ − δ)   (cos(a − b) identity)
3. cos(φ − δ) = sin(90° − (φ − δ)), so α = 90° − φ + δ.
4. 21 June: 90 − 42.46 + 23.45 = **70.99°**; 21 December: 90 − 42.46 − 23.45 = **24.09°**.

**Q: Why is dα/dt = 0 at noon? Show the derivative.**

**Say:** I differentiate the formula implicitly with respect to time, using the chain rule. The
result contains sin h, which is zero at noon, so the sun stops rising exactly then.

**Board:**
1. Differentiate both sides in t: cos α · dα/dt = −cos φ cos δ · sin h · dh/dt
2. h = 15°·(t − 12), so dh/dt = 15°/h = π/12 rad/h.
3. dα/dt = −cos φ cos δ sin h · (π/12) / cos α
4. Noon: h = 0, so sin h = 0 and dα/dt = 0. Before noon h < 0, sin h < 0, so dα/dt > 0 (rising);
   after noon dα/dt < 0. The sign change + → − proves a **maximum** (first-derivative test).

**If pushed: why do you need numerical derivatives at all?** Measured data has no formula. From the
Taylor series f(t ± Δt) = f ± f′Δt + f″Δt²/2 ± f‴Δt³/6 …:
forward (f(t+Δt) − f(t))/Δt has error f″Δt/2, which is O(Δt); in the central difference
(f(t+Δt) − f(t−Δt))/(2Δt) the f″ terms cancel, leaving f‴Δt²/6, which is O(Δt²). Measured orders: 0.99 and 1.98.

**If pushed: what is solar time?** Clock time corrected for the longitude (21.47° E is 25.9 min
west of the 15° E zone meridian) and the equation of time; solar noon in Gjilan is about 11:34 CET.

---

## Step 4: Newton's method

**Q: Where does the Newton formula come from?**

**Say:** Replace the function by its tangent line at the current guess and take the point where the
tangent crosses zero as the next guess.

**Board:**
1. Tangent at tₖ: y = f(tₖ) + f′(tₖ)(t − tₖ)
2. Set y = 0: **tₖ₊₁ = tₖ − f(tₖ)/f′(tₖ)**
3. Here f(t) = sin α(t) (geometric sunrise, α₀ = 0) and
   f′(t) = −cos φ cos δ sin h · π/12   (chain rule, as in step 3).

**Q: Why do the correct digits double each step?**

**Say:** Near the root the error is squared each step (quadratic convergence), because the tangent
line is the first-order Taylor approximation, and what it leaves out is the second-order term.

**Board:**
1. Root r, error eₖ = tₖ − r. Taylor around tₖ: 0 = f(r) = f(tₖ) − f′(tₖ)eₖ + ½f″(ξ)eₖ²
2. Divide by f′(tₖ), use the Newton step: eₖ₊₁ = tₖ₊₁ − r = (f″(ξ) / (2f′(tₖ))) · eₖ²
3. So eₖ₊₁ ≈ C·eₖ²: errors 1.6 → 0.04 → 10⁻⁴ → 6·10⁻¹⁰ h.

**If pushed: when does Newton fail?** When f′ ≈ 0: at noon the tangent is horizontal (divide by
zero), and close to noon or midnight the first step jumps to another day's root. The app limits the
start to 2.5–9.5 h, where it always finds today's sunrise. **Compared with bisection:** bisection halves
the interval each step (linear convergence): from 1.6 h to 6·10⁻¹⁰ h it needs log₂(1.6/6·10⁻¹⁰) ≈ 32 steps.

**If pushed: why Newton if a closed form exists?** cos h₀ = −tan φ tan δ is exact only for the
geometric sunrise. With refraction (α₀ = −0.833°) or any measured curve, Newton is the general tool.
The closed form was used to check Newton (< 10⁻⁹ h).

---

## Step 5: the dot product

**Q: Why is the light on the panel proportional to cos θ?**

**Say:** A beam of sunlight with cross-section A covers an area A / cos θ on a panel it hits at an
angle θ. The same power spreads over a larger area, so the power per m² falls by the factor cos θ.

**Board:**
1. Unit vectors (x east, y north, z up):
   s = (cos α sin A, cos α cos A, sin α), n = (sin β sin Aₚ, sin β cos Aₚ, cos β)
2. s · n = |s||n| cos θ = cos θ   (both have length 1)
3. Beam on the panel = DNI · max(0, cos θ)   (0 when the sun is behind the panel)
4. Tilted irradiance: POA = DNI cos θ + DHI (1 + cos β)/2 + GHI ρ (1 − cos β)/2.

**If pushed: why do the matrices matter?** S (hours × 3) times Nᵀ (3 × panels) gives cos θ for every
hour and every panel orientation in one matrix product. That's how 91 tilts × 166,535 hours are
computed at once.

**If pushed: what is the isotropic sky?** It assumes the diffuse sky is equally bright everywhere
(Liu–Jordan). Simple to explain, but 4 % low compared with PVGIS, which uses an anisotropic model
(Hay–Davies brings our gap down to −1.1 %).

---

## Step 6: integrals

**Q: How did you test the integration rules?**

**Say:** I needed an integral with a known answer. The sunlight above the atmosphere has an
antiderivative, so the Fundamental Theorem gives the exact daily value, 11,640 Wh/m² on 21 June.
The rules were compared against that value.

**Board:**
1. g₀(t) = I₀ (sin φ sin δ + cos φ cos δ cos h), h = (π/12)(t − 12)
2. Antiderivative: G(t) = I₀ (sin φ sin δ · t + cos φ cos δ · (12/π) sin h)   (check: G′ = g₀)
3. FTC: H₀ = G(t_set) − G(t_rise)

**Q: Why is Simpson O(h⁴) and the trapezoid O(h²)?**

**Say:** The trapezoid joins the points with straight lines, so its error depends on the curvature f″.
Simpson fits parabolas through three points, which also capture the curvature, so its error depends on
f⁽⁴⁾.

**Board (error terms):** trapezoid −(b − a) h² f″(ξ)/12; Simpson −(b − a) h⁴ f⁽⁴⁾(ξ)/180.
Halving h divides the trapezoid error by 4 and the Simpson error by 16. Measured slopes on the exact
case: 2.00 and 4.00.

**Q: Then why did you use the trapezoid on real data?**

**Say:** The error formulas assume a smooth function. A real power curve has kinks at sunrise and
where the sun comes round to the front of the panel; there f″ and f⁽⁴⁾ do not exist, and Simpson
drops to order 0.8. On hourly data the trapezoid equals the hourly sum (nights are 0), and Simpson changes the yearly total by only 0.01 %.

**If pushed: why +6.5 % (then +2.2 %) against PVGIS?** At 25 °C our estimate is 6,977 kWh. Our
isotropic sky makes us about 4 % low (+289 kWh with PVGIS's sky). PVGIS subtracts losses we do not
model: reflection at a slant −2.8 %, hot cells and weak light −7.6 %, spectrum +1.0 %. Adding our
cell-temperature model gives 6,700 kWh, +2.2 % above PVcalc's 6,554 kWh.

---

## Step 7: the best angle

**Q: Where does the function increase and decrease, and how do you know?**

**Say:** The sign of the derivative tells me. E′ is positive from 0° to 29.5°, so the energy increases there. It is
negative from 29.5° to 90°, so the energy decreases. The sign changes only once, so there is one maximum.

**Board:**
1. E(β) = A cos β + B sin β + C on [0°, 90°], with A, B, C > 0
2. E′(β) = −A sin β + B cos β = A cos β · (B/A − tan β)
3. For β < 90°, A cos β > 0, so E′ has the sign of B/A − tan β. tan β is increasing, so this is positive before
   β\* = arctan(B/A) = 29.5° and negative after it.
4. Mean Value Theorem: for β₁ < β₂, E(β₂) − E(β₁) = E′(c)(β₂ − β₁) with c between them. E′ > 0 gives
   E(β₂) > E(β₁): **increasing on (0°, 29.5°)**. E′ < 0 gives **decreasing on (29.5°, 90°)**.

| β | 0° | (0°, 29.5°) | 29.5° | (29.5°, 90°) | 90° |
|---|---|---|---|---|---|
| E′ (kWh/°) | +43.2 | + | 0 | − | −76.5 |
| E″ (kWh/°²) | −1.34 | − | −1.53 | − | −0.75 |
| E (kWh) | 6,338 | ↗ | 6,990 (max) | ↘ | 4,430 (min) |

**If pushed: where is the minimum?** E is continuous on a closed interval, so it has one (Extreme Value Theorem). The
only critical point is the maximum, so the minimum is at an end: E(0°) = A + C = 6,338, E(90°) = B + C = 4,430.
The smaller one is at 90°, a panel on the wall.

**If pushed: is there an inflection point?** No. E″ = −A cos β − B sin β is negative on the whole interval, so E is
concave. E″ = 0 first happens at β\* + 90° = 119.5°, outside the domain.

**If pushed: does this hold for the real hourly data?** The proof is for the formula. The hourly calculation sets the
light to zero when the sun is behind the panel, which the formula ignores. There I checked it on a 1° grid: it also
increases up to 30°, then decreases, and is concave.

**Q: Show that 30° is a maximum, not just a point where the slope is zero.**

**Say:** Without the cut-off when the sun is behind the panel, the yearly energy is
A cos β + B sin β + C. Setting the derivative to zero gives tan β = B/A, and the second derivative is
negative there, so it's a maximum. It's also the only critical point, so it's the global maximum.

**Board:**
1. E(β) = A cos β + B sin β + C   (A = 4,385, B = 2,478 kWh)
2. E′(β) = −A sin β + B cos β = 0, so tan β\* = B/A = 0.565 and **β\* = 29.5°**
3. E″(β) = −A cos β − B sin β = −(E − C)
4. With R = √(A² + B²) = 5,037: E − C = R cos(β − β\*) = R > 0 at β\*, so E″(β\*) < 0: a **maximum**.

**If pushed: why 30° and not 29.5°?** 29.5° is the closed form, which ignores the clip. On real data
the sun is behind the panel on 7.7 % of sun-up hours (summer mornings and evenings), and the numerical
optimum (Brent's method) is 30°.

**If pushed: why below the latitude (42°)?** Most of the energy comes in summer, when the sun is high,
and diffuse light favours flatter panels. A cloud-free year would want 39°.

**Q: How did you handle tilt and direction together?**

**Say:** With two variables the gradient must be zero and the Hessian must be negative definite.
At 30.2° / 179.6° the gradient is about 10⁻⁴ kWh/° and the Hessian is about diag(−1.37, −0.37), so it's a maximum.

**Board:**
1. ∇E = (∂E/∂β, ∂E/∂γ) = 0
2. H = [[E_ββ, E_βγ], [E_γβ, E_γγ]] ≈ diag(−1.37, −0.37) kWh/°²
3. D = E_ββ E_γγ − E_βγ² ≈ 0.51 > 0 and E_ββ < 0: a **maximum** (second-derivative test).

**If pushed: "turning 2° costs as much as tilting 1°"?** At the maximum ∇E = 0, so the second-order
Taylor term gives the cost of an error: dE ≈ ½ (E_ββ dβ² + E_γγ dγ²). Equal cost when
1.37 dβ² = 0.37 dγ², so dγ = 1.9 dβ. A 5° tilt error: ½ · 1.37 · 25 ≈ **17 kWh/yr** (0.3 %).

---

## Step 8: regression and bad days

**Q: Derive the normal equations.**

**Say:** Least squares minimises the sum of squared errors. Setting the gradient to zero gives
XᵀX b = Xᵀy. The function is a convex quadratic, so this zero gives the minimum.

**Board:**
1. J(b) = ‖y − Xb‖² = yᵀy − 2bᵀXᵀy + bᵀXᵀX b
2. ∇J = −2Xᵀy + 2XᵀX b = 0, so **XᵀX b = Xᵀy**, b = (XᵀX)⁻¹Xᵀy
3. Hessian 2XᵀX is positive semidefinite: convex, so the zero is the minimum.
4. R² = 1 − SS_res / SS_tot: 0.83 means 83 % of the day-to-day variation is explained.

**If pushed: why no radiation in the features?** Radiation is the answer itself (target leakage):
with it, R² would be almost 1 and useless for a forecast. **Why test on 2023?** It's a year the model
never saw (train 2005–2022); a random split would leak days from the same weather spell into training.
**Random forest?** Only slightly better (test R² 0.84) and it overfits (train 0.93), so the linear model
is preferred because it can be explained.

**Q: What is a bad day, and why 30 %?**

**Say:** A bad day produces less than 30 % of a clear day for the same date, so less than a third of
what the panels could make. The threshold is a choice, so I always give it together with the number.
The share does depend on it, but the way the clear-sky reference is fixed hardly matters.

**Numbers:**

| Threshold | 20 % | 25 % | **30 %** | 35 % | 40 % |
|---|---|---|---|---|---|
| Bad days | 12.6 % | 17.2 % | **21.2 %** | 24.7 % | 28.5 % |

(6,913 complete days, calibrated clear sky; computed 2026-12-06 with `probability.calibrate(model.daily_dataset())`,
not in the report.) Clear-sky calibration from none to the 98th percentile: 19.8–21.7 %.

**Q: Why a Markov chain?**

**Say:** Bad days cluster: in winter, after a bad day the chance of another is 0.54 instead of 0.34.
A two-state Markov chain has a probability that depends on yesterday, which captures this.

**Board:**
1. p₁₁ = P(bad | bad yesterday), p₀₁ = P(bad | good yesterday)
2. Stationary share: π = π p₁₁ + (1 − π) p₀₁, so **π = p₀₁ / (p₀₁ + 1 − p₁₁)** = 0.340 (observed 0.341)
3. Streak length: P(streak ≥ k) = p₁₁^(k−1), geometric.
4. A 7-day streak: 0.2 % for independent days, 2.5 % in the chain, 4 % in the data (fog lasts longer
   than a one-day memory).

**If pushed: maximum likelihood?** Choose the beta parameters a, b that make the observed ratios most
probable: maximise Σ log f(rᵢ; a, b). It fits spring–autumn; winter is bimodal (fog vs clear), so
the reported probabilities are the empirical frequencies.

---

## Step 9: payback

**Q: Derive the geometric series.**

**Say:** Year t saves S(1 − d)^(t−1), and a euro in year t is worth 1/(1 + r)^t today. Each term is the
previous one times q = (1 − d)/(1 + r), so the sum is a geometric series.

**Board:**
1. F(n) = Σₜ₌₁ⁿ S (1 − d)^(t−1) / (1 + r)^t = S/(1 + r) · Σⱼ₌₀ⁿ⁻¹ qʲ
2. Σⱼ₌₀ⁿ⁻¹ qʲ = (1 − qⁿ)/(1 − q), so **F(n) = S/(1 + r) · (1 − qⁿ)/(1 − q)**
3. Numbers: q = 0.995/1.05 = 0.9476, S = €627, C = €4,300.
4. Payback: F(n\*) = C, so qⁿ\* = 1 − C(1 − q)(1 + r)/S, n\* = ln(1 − C(1 − q)(1 + r)/S) / ln q ≈ **8.8 years**
   (report: 8.79; Newton from n₀ = C/S agrees in 4 iterations).

**If pushed: the limit as n → ∞?** qⁿ → 0, so F → S/(1 + r − (1 − d)) ≈ €11,400: the most the
system could ever be worth.

**If pushed: where is L'Hôpital?** If d = r = 0 then q = 1 and (1 − qⁿ)/(1 − q) is 0/0. Differentiating in
q: (−n qⁿ⁻¹)/(−1), which goes to n. So F = nS and the payback is C/S = 6.85 years, the simple payback.

**If pushed: NPV and IRR?** NPV = F(25) − C = €4,135 > 0, so it's worth it. IRR = the discount rate where
NPV = 0, found with a root finder (Brent): 13.6 % a year.

**If pushed: why 9.66 c/kWh?** With net metering each kWh replaces a bought kWh at the price of its
hour (9.05 c day / 3.88 c night, plus 8 % VAT). Only 2.0 % of solar energy falls in night-tariff hours.

---

## Backup topics

**Cell temperature (week 1 rational functions, weeks 2–3 limits, weeks 4–5 partial derivatives).**
T_cell = T_air + G/(U₀ + U₁W). As W → ∞, T_cell → T_air (horizontal asymptote).
∂T/∂G = 1/(U₀ + U₁W) > 0 (sun heats), ∂T/∂W = −U₁G/(U₀ + U₁W)² < 0 (wind cools, each m/s less
than the one before). The power factor 1 + γ(T − 25) is the tangent line (linear approximation) at 25 °C.
Result: −4.0 % per year free-standing, −7.1 % on a roof.

**Taylor near noon (learning outcome).**
P(s) ≈ P₀ + ½P″s², with P₀ = 4,192 W and P″ = −296 W/h² on 21 June. Zero at s₀ = √(2P₀/|P″|) = 5.32 h.
Area: ∫ from −s₀ to s₀ of (P₀ − ½|P″|s²) ds = 2P₀s₀ − |P″|s₀³/3 = 2P₀s₀ − (2/3)P₀s₀ = **(4/3)P₀s₀** ≈ 29.7 kWh
(the true value is 32.7, 91 %). The cos series 1 − h²/2! + h⁴/4! − … alternates, so the error after h² is
at most h⁴/4!.

---

## General questions

**Is this machine learning?** Yes, in the course's sense: least squares regression, a random forest,
maximum likelihood fitting and a Markov chain, all trained on 19 years of data and tested on an unseen
year. The calculus parts (derivatives, Newton, integrals, optimisation) are the math these methods are
built on.

**Did you write everything yourself?** The formulas and the code that combines them are mine; I use
libraries (pvlib, NumPy, SciPy, scikit-learn) for standard methods, and I check each one against the
course formula or an exact answer (Newton vs the closed-form sunrise < 10⁻⁹ h, trapezoid/Simpson vs the
Fundamental Theorem, normal equations vs scikit-learn 10⁻¹²).

**Is the data real?** It's real satellite-based data (PVGIS-SARAH3) and weather reanalysis (ERA5),
not a meter on a roof in Gjilan. That's the main limitation. The yearly result agrees with the EU's
official estimate within 2.2 %.

**What would you do next?** Measure a real roof system in Gjilan to validate; add shading; use a
weather forecast for the next-day prediction; add a battery model for self-consumption.

**What surprised you?** How flat the maximum is: the exact tilt hardly matters (22°–40° within 1 %),
while the direction matters much more (east/west −11 to −15 %).
