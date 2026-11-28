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

### Version 2.0: panel power with vectors, energy with numerical integration

Gazmend Halili · MSc Control Systems and AI
Mathematics for Machine Learning · Dr. Sc. Ekrem Alimi
Public University "Kadri Zeka", Gjilan · HW3

---

## What v2.0 adds since HW2

| Part | Math | Result |
|---|---|---|
| Angle between sun and panel | **vectors, dot product** (linear algebra) | = pvlib to 1e-16 |
| Light on a 35° panel | isotropic transposition | PVGIS −4.0 %, r = 0.9995 |
| Exact daily integral | **antiderivative, FTC** (wk 8–9) | H0 = 11,640 Wh/m² (21 Jun) |
| Energy ∫P dt | **trapezoid vs Simpson** (wk 8–9) | error orders 1, 2, 4 |
| Yearly energy, 5 kWp at 35° | definite integral on 19 years of data | **6,977 kWh/yr** (PVcalc 6,554) |

Notebook `02_power_and_integrals` · `uv run python -m solar_gjilan.energy` rebuilds every number offline

---

## The dot product decides how much sunlight a panel gets

<!-- _class: tight -->

![h:470](../figures/fig10_incidence_poa.png)

<p class="muted">s = (cos α sin A, cos α cos A, sin α), n = (0, −sin β, cos β) for a south panel → cos θ = s · n, clipped at 0. All hours × all tilts = one matrix product S Nᵀ. June: sun behind the tilted panel in the morning/evening; December: tilt doubles the yield (18.4 vs 8.7 kWh)</p>

---

## From flat to tilted: three parts of the light

POA = DNI · cos θ + DHI · (1 + cos β)/2 + GHI · ρ · (1 − cos β)/2,  DNI = BHI / sin α

![h:330](../figures/fig11_poa_validation.png)

<p class="muted">Isotropic sky (Liu & Jordan): yearly 1,619 vs PVGIS 1,686 kWh/m² (−4.0 %), −8 % in winter: it misses the bright sky around the sun. Hay-Davies (circumsolar) −1.1 %. Albedo ±0.05 → ±0.4 %</p>

---

## An integral we can do exactly (FTC)

g0(t) = I0 (sin φ sin δ + cos φ cos δ cos h),  h = π(t − 12)/12

Antiderivative → **H0 = (24/π) I0 (cos φ cos δ sin ωs + ωs sin φ sin δ)**,  cos ωs = −tan φ tan δ

| | 21 June | 21 December |
|---|---|---|
| H0, closed form | **11,640.10 Wh/m²** | 3,339.1 Wh/m² |
| `scipy.integrate.quad` | 11,640.10 Wh/m² | |

The exact value lets us measure the error of the numerical rules.

---

## Trapezoid vs Simpson: error vs step

![h:340](../figures/fig12_integration_error.png)

<p class="muted">Left (smooth curve): slopes 1.01 / 2.00 / 4.00 = theory (Riemann O(h), trapezoid O(h²), Simpson O(h⁴)). Right (real clear-sky power): kinks at sunrise and where cos θ = 0 break the orders; Simpson is no better. All errors &lt; 0.05 % → on hourly data trapezoid = hourly sum (night = 0); Simpson changes single days by up to 2 kWh, the year by 0.01 %</p>

---

## Yearly energy and why it differs from PVGIS

![h:370](../figures/fig13_yearly_energy.png)

<p class="muted">Own model 6,977 kWh/yr, +6.5 % vs the official 6,554 (target ≤ 10 %). The gap is fully explained: the isotropic sky costs −4 %, while PVGIS's extra losses (reflection, hot cells, spectrum) that our flat 14 % ignores account for −10 %. Daily r = 0.990 with PVGIS</p>

---

## Checks

| Check | Expected | Result |
|---|---|---|
| Clear June day, 5 kWp at 35° | ≈ 33 kWh | **32.7 kWh** |
| Flat panel: cos θ | = sin α | ✓ |
| Own POA = pvlib isotropic | identical | 5e-13 W/m² |
| Our daily kWh rules = M1 daily table | identical | ✓ (PVGIS 6,507 / 6,523) |
| Error orders, exact case | 1, 2, 4 | 1.01, 2.00, 4.00 |

79 automated tests pass offline · type check 0 errors

---

## Next: HW4 (v3.0)

- **Optimal tilt:** E(β) for 91 tilts at once (one matrix product), maximize with `scipy.optimize`, dE/dβ = 0
- **Regression:** daily kWh from the weather (cloud cover, temperature, …), least squares vs random forest, test on 2023
- **Probability of bad days** (< 30 % of clear sky): preview 47 % in January, 2 % in July
- Open point: the clear-sky reference is ~10–15 % low on the clearest days → check it first

---

<!-- _paginate: false -->

# Thank you

### Questions?

<p class="muted">All figures regenerate with <code>uv run python scripts/make_figures.py</code></p>
