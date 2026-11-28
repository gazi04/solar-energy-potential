---
marp: true
theme: default
paginate: true
size: 16:9
style: |
  section { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 26px; color: #0b0b0b; background: #fcfcfb; padding: 50px 64px; }
  h1 { color: #0b0b0b; font-size: 44px; }
  h2 { color: #2a78d6; font-size: 34px; margin-bottom: 16px; }
  table { font-size: 21px; }
  th { background: #eef4fc; }
  .muted { color: #52514e; font-size: 20px; }
  section.title h1 { font-size: 46px; }
  img { display: block; margin: 0 auto; }
  .cols { display: grid; grid-template-columns: 740px 1fr; gap: 28px; align-items: center; }
  .side { font-size: 22px; }
  .side li { margin-bottom: 10px; }
  section.tight { padding: 28px 64px; }
  section.tight h2 { margin: 0 0 6px 0; }
  section.tight p.muted { margin: 4px 0 0 0; }
---

<!-- _class: title -->
<!-- _paginate: false -->

# Solar Energy Potential in Gjilan

### Version 3.0: best tilt with derivatives, daily energy with regression, bad days with probability

Gazmend Halili · MSc Control Systems and AI
Mathematics for Machine Learning · Dr. Sc. Ekrem Alimi
Public University "Kadri Zeka", Gjilan · HW4

---

## What v3.0 adds since HW3

| Question | Math | Result |
|---|---|---|
| Best tilt for a 5 kWp roof system | **max of E(β)**: grid + Brent (wk 6–7) | **30°**, 6,996 kWh/yr, +10.4 % vs flat |
| Is it really a maximum? | **E′ = 0, E″ < 0** (concavity, wk 4–6) | closed form tan β* = B/A → 29.5° |
| Predict daily kWh from weather | **least squares**, random forest | R² 0.83, RMSE 4.0 kWh (test 2023) |
| How often is a day bad? | **probability**, MLE fit, Markov chain | 21 % of days; 47 % in January |

Notebook `03_optimization_regression_probability` · `uv run python -m solar_gjilan.optimize | model | probability`

---

## Yearly energy as a function of tilt

<!-- _class: tight -->

![h:400](../figures/fig14_tilt_optimization.png)

<p class="muted">E(β) = wᵀP(β): 166,535 hours × 91 tilts in one NumPy broadcast (0.2 s), then one matrix-vector product (w = M2's complete-day-mean weights, so E(35°) = 6,977 exactly). Grid and scipy's bounded Brent agree: 30°. Flat top: 21–39° all within 1 %</p>

---

## Why 30°? The derivative

Without the clip at cos θ = 0, every part of the light is a cos β, sin β or constant term:

**E(β) = A cos β + B sin β + C = R cos(β − β\*) + C**

| Step | Result |
|---|---|
| E′(β) = −A sin β + B cos β = 0 | **tan β\* = B / A = 2,478 / 4,385 → β\* = 29.5°** |
| E″(β) = −(E − C) < 0 | concave → the only critical point is the maximum |
| real data (with clip) | numeric E′(30°) ≈ 0, E″ < 0 on 0–90° → **30°** |

<p class="muted">The 0.5° gap: on 7.7 % of sun-up hours (summer mornings/evenings) the sun is behind the panel. Why below the latitude (42°)? Energy comes mostly in summer, and diffuse light favours flatter panels</p>

---

## The household answer

| Option | kWh / year | vs fixed 30° |
|---|---|---|
| Flat roof (0°) | 6,338 | −9.4 % |
| **Fixed 30° south** | **6,996** | — |
| 35° (PVGIS optimum, our M2 system) | 6,977 | −0.3 % |
| Twice a year: 18° Apr–Sep, 51° Oct–Mar | 7,196 | +2.9 % |
| Re-tilt every month (8° June … 61° December) | 7,255 | +3.7 % |

Other sky models agree on the range: Hay-Davies 33°, PVGIS 35°; a cloud-free year would want 39°.
**Advice: 30–35° facing south; any roof pitch from 21° to 39° loses less than 1 %.**

---

## First a fair "clear day" reference

![h:370](../figures/fig16_clearsky_reference.png)

<p class="muted">The Ineichen clear sky was too hazy: measured > clear on 18 % of days. Fix: per month, the 95th percentile of measured/clear (only the clearest 5 % may beat it), interpolated between mid-months. Bad-day share 19.8 → 21.2 % (20.5–21.7 % for the 90th–98th pct: robust). January stays low: real winter haze, also seen on ERA5-clear days</p>

---

## Predicting daily energy from the weather

<!-- _class: tight -->

![h:380](../figures/fig15_regression.png)

<p class="muted">Features: ERA5 cloud, temperature, humidity, wind, day of year, clear-sky kWh. <b>No radiation</b> (target leakage). Train 2005–22, test 2023. Least squares: XᵀXβ = Xᵀy (sklearn = np.linalg.lstsq to 1e-14). Random forest: barely better on 2023 (3.9 vs 4.0 kWh), train R² 0.93 → overfits</p>

---

## Distribution of daily energy

![h:360](../figures/fig17_daily_distribution.png)

<p class="muted">Beta distribution fitted by maximum likelihood (maximise Σ log f(rᵢ; a, b)) on r = kWh / clear sky. Fits spring–autumn (KS distance ≤ 0.06), but winter is bimodal: fog/overcast near 0.15 vs clear near 1. The beta says 30 % bad days in winter, the data 42 % → we use the empirical frequencies</p>

---

## Bad days come in streaks

![h:360](../figures/fig18_bad_days.png)

<p class="muted">Winter: P(bad | bad yesterday) = 0.54 vs P(bad) = 0.34 → a Markov chain, not independent days (stationary π = p01/(p01 + 1 − p11) = 0.340 ✓). Longest winter streak: median 8.5 days, worst 14 (2011/12) → a one-day battery cannot bridge winter; it shifts day to night</p>

---

## Checks

| Check | Expected | Result |
|---|---|---|
| E(35°) from the tilt sweep | = M2 headline | 6,976.79 kWh ✓ |
| Closed form vs sweep, no clip (synthetic) | identical | 1e-9 ✓ |
| Grid vs Brent | same maximum | 30° vs 30.05° |
| Least squares: sklearn vs lstsq vs normal equations | identical | 4e-14 / 2e-12 |
| Markov chain on simulated data | recovers p11, p01 | within 3 SE ✓ |
| Beta MLE on simulated data | recovers a, b | within 5 % ✓ |

100 automated tests pass offline · type check 0 errors

---

## Next: final version

- **Tilt + direction:** E(β, γ) surface, partial derivatives, gradient = 0, `scipy.optimize.minimize`
- **Hot panels lose power:** cell temperature from ERA5, −0.4 %/°C above 25 °C
- **Payback:** KESCO tariff × yearly kWh vs system cost
- **Interactive app** (Streamlit): results page + a math page with live sliders for every topic

---

<!-- _paginate: false -->

# Thank you

### Questions?

<p class="muted">All figures regenerate with <code>uv run python scripts/make_figures.py</code></p>
