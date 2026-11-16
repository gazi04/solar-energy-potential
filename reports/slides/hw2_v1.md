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

### Version 1.0: sun geometry, Newton's method, derivatives, clean data

Gazmend Halili · MSc Control Systems and AI
Mathematics for Machine Learning · Dr. Sc. Ekrem Alimi
Public University "Kadri Zeka", Gjilan · HW2

---

## What v1.0 adds since HW1

| Part | Math (syllabus week) | Result |
|---|---|---|
| Sun position at every hour | trigonometric functions (wk 1) | matches PVGIS to **0.1°** |
| Sunrise and sunset | **Newton's method** (wk 6) | 3 iterations, = exact formula to 1e-15 h |
| Rate of change of sun and power | **derivatives** (wk 4–5) | dα/dt = 0 at noon; error orders 1 and 2 |
| Clean dataset | alignment, checks, gap filling | 438 gap hours found and handled |

Tools: well-tested libraries (pvlib, SciPy, NumPy), each formula derived and explained in the notebook `01_sun_geometry_and_cleaning`.

---

## Sun height from trigonometry (wk 1)

<div class="cols">
<div>

![w:740](../figures/fig04_sun_elevation_days.png)

</div>
<div class="side">

- sin α = sin φ sin δ + cos φ cos δ cos h
- Noon: α = 90° − φ + δ = **70.99°** (21 Jun), **24.09°** (21 Dec)
- Dots = PVGIS sun height. Mean error **0.10°** at minute 10 of each hour, 14–26× larger at :00 / :30 → PVGIS values are **HH:10 snapshots**

</div>
</div>

---

## Sunrise with Newton's method (wk 6)

![h:330](../figures/fig06_newton_convergence.png)

f(t) = sin α(t) − sin α₀,  t<sub>k+1</sub> = t<sub>k</sub> − f(t<sub>k</sub>)/f′(t<sub>k</sub>),  t₀ = 6 h

- Error 1.6 → 0.04 → 1e-4 → 6e-10 h: digits **double** each step (quadratic); bisection needs ~32 steps to reach 1e-9 h
- Sunrise 21 Jun = **4.441 h** solar time; day length **15.12 h** (21 Jun) vs **8.89 h** (21 Dec)
- Apparent sunrise/sunset within **2 min** of pvlib SPA all year · t₀ = 12 fails: f′ = 0

---

## Derivatives (wk 4–5)

<!-- _class: tight -->

![h:560](../figures/fig08_derivatives.png)

<p class="muted">dα/dt = 0 at noon (max; same idea finds the best tilt in HW4) · error slopes 0.99 / 1.98 · 5.6 % of daylight hours swing &gt; 1 kW/h</p>

---

## Data quality: PVGIS hides missing data as 0

![h:440](../figures/fig09_data_quality.png)

<p class="muted">Rule: sun > 5° but PVGIS sun height = 0 → 438 h. 1–2 h gaps filled with the clearness ratio (RMSE 21 %), longer ones left empty · 26 incomplete days excluded from statistics · all 11 value checks: 0 violations</p>

---

## Effect on the yearly numbers (5 kWp)

| | raw (gaps = 0) | gaps filled | complete days only |
|---|---|---|---|
| flat 0° | 5,618 kWh/yr | 5,634 | **5,648** |
| tilted 35° | 6,488 kWh/yr | 6,507 | **6,523** |

- Gaps cost only **~0.5 %** of the energy, but would create fake 0 kWh "bad days"
- Two sources aligned on one UTC hour key: correlation peak moved from lag −1 h to **0 h** (r = 0.94)
- `uv run python -m solar_gjilan.clean` rebuilds everything offline; 57 automated tests pass (offline)

---

## Next: HW3 (v2.0)

- Sun as a **unit vector**, panel normal for tilt β and azimuth γ → cos θ = **s · n** (dot product)
- Irradiance on the tilted panel (beam + diffuse + ground reflection) and power P(t)
- **Numerical integration** ∫P dt: trapezoid vs Simpson, error vs step size
- Daily and yearly kWh, validated against PVGIS (official: 6,554 kWh/yr at 35°)

---

<!-- _paginate: false -->

# Thank you

### Questions?

<p class="muted">All figures regenerate with <code>uv run python scripts/make_figures.py</code></p>
