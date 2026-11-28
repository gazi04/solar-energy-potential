# M1 Plan — Data cleaning + sun geometry (HW2 / v1.0)

> Status: **done (2026-11-08)** — decisions D1–D9 reviewed with the user on 2026-11-01; results and deviations in the ROADMAP decision log. Roadmap entry: [ROADMAP.md § M1](../ROADMAP.md). Previous milestone: [M0_PLAN.md](M0_PLAN.md).

## 1. Context

M0 delivered cached raw data, first figures and the HW1 slides. A plausibility analysis afterwards confirmed the data is trustworthy **except** for one defect: PVGIS stores **437 daylight hours of missing satellite data as zeros** (14 full days + scattered hours, also `sun_height = 0`, not flagged by `Int`). Details: [data/README.md § Known issues](../../data/README.md#known-issues).

> **Revision 2026-11-05:** policy changed to *use existing libraries* (see ROADMAP decision log). Wherever this plan says "own implementation" or lists hand-written sun functions (declination, Spencer, EoT, hour angle, elevation), use the pvlib equivalent instead (`pvlib.solarposition`: `declination_cooper69`, `declination_spencer71`, `equation_of_time_spencer71`, `get_solarposition`); Newton's method via `scipy.optimize.newton`; derivatives via `numpy.gradient`. The student still explains each formula in the notebook. Steps 2–3 below were implemented this way (2026-11-06/07); the function tables there describe the original hand-written design, the code in `sun.py` uses the pvlib functions named here.

M1 has two goals:

1. **Clean data**: one aligned, unit-consistent, quality-flagged hourly table (PVGIS + Open-Meteo) and a daily table, saved to `data/processed/`. Every later milestone reads these, never the raw files.
2. **First course math**, using existing library functions (pvlib, SciPy) and explained in the notebook:
   - trigonometric functions → sun position (syllabus wk 1)
   - Newton's method → sunrise / sunset (wk 6)
   - derivatives → rate of change of sun height and PV power (wk 4–5)

Sun geometry is built **first**, because the gap detection in cleaning needs our own computed sun elevation.

### Success criteria (M1 is done when)

- [x] `data/processed/` holds the cleaned hourly + daily tables and a quality report; rebuilt by one command, offline.
- [x] Our sun elevation matches PVGIS `sun_height` (mean abs. error < 0.5°) and pvlib's SPA algorithm. (PVGIS: 0.10° at HH:10; course formulas vs SPA 2023: 0.32°, `test_course_formula_elevation_vs_pvlib_spa_2023`.)
- [x] Newton sunrise = exact formula to < 1e-9 h; quadratic convergence shown.
- [x] Analytic dα/dt = numerical derivative (error shrinks as O(Δt²)).
- [x] All gaps flagged; short gaps filled; no fake 0 kWh days left in the daily table. (9 full-gap days, with no valid hour at sun > 5°, get NaN energies instead of 0 kWh; all are `complete = False`.)
- [x] Notebook `01_sun_geometry_and_cleaning.ipynb` runs top to bottom; each math section labelled with its syllabus week.
- [x] Tests pass offline.

---

## 2. Decisions (agreed 2026-11-01)

| #   | Topic                 | Default                                                                                                                       | Why                                                                 |
| --- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| D1  | Processed file format | **CSV** with ISO UTC timestamps                                                                                               | readable in any tool, no extra dependency; files are small (~15 MB) |
| D2  | Declination formula   | **Cooper** `δ = 23.45° sin(360/365 · (284 + n))` (course formula); Spencer series (≈0.04° accurate) as the reference          | simple trig; vs Spencer: mean error 0.43°, max 1.4° near equinoxes (exact at solstices) — small for energy |
| D3  | Equation of time      | three-term approximation `EoT = 9.87 sin 2B − 7.53 cos B − 1.5 sin B` min, `B = 360/365 (n − 81)` (Milne 1921, as given by [PVEducation](https://www.pveducation.org/pvcdrom/properties-of-sunlight/solar-time)); Spencer EoT series as the reference | short trig sum; vs Spencer: mean 0.4 min, max 0.9 min (≈0.2° of sun angle). Rejected: no EoT (up to 16 min / 4° off), full NOAA/SPA algorithm (astronomy, not course math; pvlib covers it in D4) |
| D4  | Independent check     | **pvlib** is a normal dependency and the source for sun position (revised 2026-11-05: use existing libraries, see ROADMAP log) | professional reference algorithm (SPA). `sun.py` is a thin layer over pvlib (+ `scipy.optimize.newton` for sunrise) |
| D5  | Gap rule              | hour is a gap if computed elevation > **5°** and PVGIS `sun_height == 0` → 437 h, 226 days (sensitivity check, step 4.4) | geometry can't be zero while the sun is up. Below ~2° PVGIS reports 0 at ordinary low sun (705 h at 1–2°, ERA5 ≈ 27 W/m²) → not gaps; 2–5° holds 82 ambiguous low-energy hours (< 0.01 % of yearly energy), left as is |
| D6  | Gap filling           | gaps of **≤ 2 consecutive hours**: interpolate the clearness ratio; longer gaps stay NaN                                      | short gaps are well constrained by neighbours; whole days are not. Data (5° rule): runs of 1 h ×219, 2 h ×18 → 255 of 437 h filled; 182 h in 26 longer runs stay NaN. Rejected: linear on raw W/m² (ignores sun curve), copy ERA5 (mixes sources, +10–15 % winter bias) |
| D7  | Daily table           | a day is `complete` only if it has no remaining NaN daylight hour; regression/probability (M3) use complete days only         | avoids fake 0 kWh days. Data: after D6 filling, 26 of 6,940 days stay incomplete (14 full-gap days + 12 with 3–6 h missing). Rejected: use as is (fake bad days), invent days from ERA5/climatology. Yearly kWh headline = complete-day mean × days |
| D8  | Sunrise definition    | **geometric** (α = 0) as the main case, **apparent** (α = −0.833°) as an extension                                            | geometric = cleanest math; apparent = what calendars publish (−0.833° = sun radius 0.267° + refraction ≈0.567°). Apparent is ≈5 min earlier at sunrise, day ≈9–11 min longer (21 Jun: 04:57 vs 05:02 CEST). Neither includes terrain (hills) → limitation |
| D9  | Notebook              | one notebook for M1: `notebooks/01_sun_geometry_and_cleaning.ipynb`, kernelspec `solar_energy_potential_in_gjilan`            | one notebook per milestone; Neovim/molten picks the right kernel. Section order: sun geometry → Newton → derivatives → cleaning (cleaning needs the computed elevation). Rejected: two notebooks (breaks one-per-milestone), no notebook (no formula→code→result story) |

---

## 3. New and changed files

```
src/solar_gjilan/
  sun.py          NEW   sun geometry: declination, EoT, solar time, hour angle, elevation,
                        Newton sunrise/sunset, exact sunrise, day length, dα/dt
  clean.py        NEW   alignment, unit conversion, value checks, gap detection + filling,
                        build/load processed tables, quality report; CLI
  derivatives.py  NEW   numerical differentiation helpers (own central differences) + ramp analysis
  plots.py        EDIT  M1 figures; fix monthly_energy year count; dayofyear → day_of_year
scripts/make_figures.py   EDIT  add M1 figures
tests/test_sun.py         NEW
tests/test_clean.py       NEW
tests/test_derivatives.py NEW
notebooks/01_sun_geometry_and_cleaning.ipynb  NEW
data/processed/            hourly_2005_2023.csv, daily_2005_2023.csv, quality_report.json
reports/slides/hw2_v1.md   NEW   short v1.0 update slides (Marp)
docs: ROADMAP.md, data/README.md, CLAUDE.md, README.md  EDIT
pyproject.toml             EDIT  pvlib (done)
```

Module dependency order: `config → sun → clean (uses sun, data) → derivatives → plots`.

---

## 4. Steps

### Step 1 — Small fixes carried over from M0

- `plots.irradiation_heatmap`: `dayofyear` → `day_of_year` (deprecated in pandas 3).
- `plots.monthly_energy`: divide yearly sum by the number of **complete years in config** (`END_YEAR − START_YEAR + 1`), not by distinct years in the index.
- `uv add pvlib` (done).

### Step 2 — `sun.py`: sun position with trigonometry (syllabus wk 1)

All functions take NumPy arrays, work in **degrees at the interface and radians inside**, and are fully vectorized (no Python loops). One thin pandas wrapper at the end.

| Function                        | Formula                                                                                      | Notes                                |
| ------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------ |
| `declination(n)`                | δ = 23.45° · sin(360°/365 · (284 + n))                                                       | n = day of year 1…366                |
| `declination_spencer(n)`        | Fourier series (Spencer 1971)                                                                | reference for Cooper's error         |
| `equation_of_time(n)`           | EoT = 9.87 sin 2B − 7.53 cos B − 1.5 sin B [min], B = 360°/365 · (n − 81)                    | Milne 1921 (cite in docstring)       |
| `equation_of_time_spencer(n)`   | EoT = 229.18 · (0.000075 + 0.001868 cos Γ − 0.032077 sin Γ − 0.014615 cos 2Γ − 0.040849 sin 2Γ), Γ = 2π(n − 1)/365 | reference for EoT error              |
| `solar_time(utc_hours, n, lon)` | t_s = t_UTC + λ/15 + EoT/60 [h]                                                              | Gjilan: λ/15 = 1.431 h (85.9 min)    |
| `hour_angle(t_s)`               | h = 15° · (t_s − 12)                                                                         | negative morning, positive afternoon |
| `elevation(phi, delta, h)`      | sin α = sin φ sin δ + cos φ cos δ cos h                                                      | φ = 42.46°                           |
| `solar_noon_utc(n, lon)`        | t_noon = 12 − λ/15 − EoT/60                                                                  |                                      |
| `sun_position(index)`           | wrapper: DatetimeIndex (UTC) → DataFrame `n, solar_time, hour_angle, declination, elevation` | used by cleaning and plots           |

Hand-calculated expectations (from the formulas, to be confirmed by tests):

| Quantity                   | 21 June (n = 172) | 21 December (n = 355) |
| -------------------------- | ----------------- | --------------------- |
| δ                          | +23.45°           | −23.45°               |
| noon elevation 90° − φ + δ | **70.99°**        | **24.09°**            |
| EoT                        | −1.4 min          | +1.4 min              |
| solar noon (clock)         | 12:36 CEST        | 11:33 CET             |

**Validation (in tests + notebook):**

1. Against PVGIS `sun_height` at the HH:10 timestamps, all non-gap daylight hours: mean abs. error, max error, error by month. Expectation from the M0 check: mean ≈ 0.35°.
2. Against `pvlib.solarposition.get_solarposition` (SPA) on a 2023 hourly grid: same statistics. This tells how much error comes from Cooper/EoT approximations.
3. Show that PVGIS `sun_height` matches our elevation at **HH:10** better than at HH:00 or HH:30, which proves PVGIS values are stamped at minute 10 (supports alignment in step 4.1).

**Figures:**

- `fig04_sun_elevation_days.png`: elevation vs clock time for 21 Jun, 21 Mar, 21 Dec (our curve as lines, PVGIS `sun_height` as dots).
- `fig05_declination_eot.png`: δ(n) and EoT(n) over the year as two small panels (no dual axis); Cooper vs Spencer in the δ panel, Milne vs Spencer in the EoT panel.

### Step 3 — Sunrise and sunset with Newton's method (syllabus wk 6)

Problem: find t where the sun crosses the horizon, i.e. solve f(t) = 0 with

```
f(t)  = sin α(t) − sin α₀           α₀ = 0° (geometric) or −0.833° (apparent)
      = sin φ sin δ + cos φ cos δ cos h(t) − sin α₀,     h(t) = 15°(t − 12)
f'(t) = −cos φ cos δ sin h(t) · π/12                      (dh/dt = 15°/h = π/12 rad/h)
Newton:  t_{k+1} = t_k − f(t_k) / f'(t_k)
```

δ is held constant over one day (changes < 0.4°/day; state as an assumption).

| Function                                                       | What it does                                                                                         |
| -------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `newton_sun_crossing(n, t0, alpha0=0, tol=1e-10, max_iter=50)` | returns root + iteration table (k, t_k, f(t_k), f'(t_k), step, error) as a DataFrame                 |
| `sunrise_sunset_newton(n, alpha0=0)`                           | runs Newton from t₀ = 6 (sunrise) and t₀ = 18 (sunset); vectorized over many days                    |
| `sunrise_sunset_exact(n, alpha0=0)`                            | cos h₀ = (sin α₀ − sin φ sin δ)/(cos φ cos δ); for α₀ = 0 this is −tan φ tan δ; sunrise = 12 − h₀/15 |
| `day_length(n, alpha0=0)`                                      | 2h₀/15                                                                                               |
| `to_clock(t_solar, n)`                                         | solar time → UTC → Europe/Belgrade clock time (CET/CEST)                                             |

Analysis for the notebook:

- **Iteration table** for 21 June from t₀ = 6: expect convergence to 4.441 h in 3–4 iterations.
- **Convergence order**: plot log|e_k| vs k and the ratio e_{k+1}/e_k² ≈ constant → quadratic convergence. Optional comparison with bisection (linear) to show why Newton is fast.
- **Failure cases**: what happens with a bad start (t₀ = 12, where f′ = 0 → division by zero); explain and guard (`f'` near 0 → raise).
- **Exact vs Newton** for all 365 days: max difference (expect < 1e-9 h).
- **Geometric vs apparent**: difference of a few minutes; table of sunrise/sunset in clock time for the 1st of each month.
- **Check against pvlib** sunrise/sunset (`sun_rise_set_transit_spa`) for 2023.

Hand-calculated expectations:

|                            | 21 June                   | 21 December             |
| -------------------------- | ------------------------- | ----------------------- |
| h₀ (geometric)             | 113.38°                   | 66.62°                  |
| sunrise, solar time        | **4.441 h (04:26)**       | 7.559 h (07:34)         |
| sunrise, clock (geometric) | ≈ 05:02 CEST              | ≈ 07:06 CET             |
| day length (geometric)     | **15.12 h (15 h 07 min)** | **8.88 h (8 h 53 min)** |

Figure: `fig06_newton_convergence.png` (error per iteration, log scale, sunrise 21 Jun + 21 Dec), `fig07_day_length.png` (sunrise/sunset clock times over the year with CET/CEST switch visible, day length panel).

### Step 4 — `clean.py`: aligned, clean dataset

#### 4.1 Time alignment

| Source     | Stamp     | Represents                                       |
| ---------- | --------- | ------------------------------------------------ |
| PVGIS      | HH:10 UTC | value at ~HH:10 (proven by step 2, check 3)      |
| Open-Meteo | HH:00 UTC | mean of the **preceding** hour (HH−1:00 … HH:00) |

Common key = **the UTC hour interval [HH:00, HH+1:00)**:

- PVGIS row `HH:10` → hour `HH`.
- Open-Meteo row `HH+1:00` (mean over HH…HH+1) → hour `HH`, i.e. shift Open-Meteo labels by −1 h.

Remaining offset: PVGIS is a point near the start of the hour, Open-Meteo the hour mean (centre HH:30), ≈ 20 min. Documented, accepted for hourly work.

**Verification:** cross-correlate PVGIS GHI with Open-Meteo GHI at lags −2…+2 h before and after alignment; after alignment the peak must be at lag 0. Also the mean daily peak hours (M0: PVGIS 10.41, Open-Meteo 10.99 UTC) should come closer.

#### 4.2 Units and names

- Open-Meteo `wind_speed_10m` km/h → m/s (÷ 3.6).
- Final column names with source suffix where both sources measure the same thing:
  `ghi, bhi, dhi` (PVGIS, W/m²), `p_w` (PVGIS PV power, W), `sun_height_pvgis`, `t2m_pvgis`, `ws10m_pvgis` · `ghi_era5, bhi_era5, dhi_era5, temp_era5, rh_era5, cloud_era5, wind_era5` · `elevation, solar_time, declination` (ours) · `g0` (extraterrestrial horizontal irradiance, 1361·(1 + 0.033 cos(360°n/365))·sin α).
- Tilted reference series: kept as separate columns `poa35, p35_w` (validation only, same gap mask).

#### 4.3 Value checks (counted in the quality report; violations flagged, not silently dropped)

| Check                      | Rule                                                | M0 expectation  |
| -------------------------- | --------------------------------------------------- | --------------- |
| negative radiation / power | any < 0                                             | 0               |
| radiation at night         | computed elevation < −1° and G > 0                  | 0               |
| above physical limit       | GHI > 1.1 · g0 (h > 5°)                             | 0 (max kt 0.94) |
| diffuse > global           | Gd > G + 1 W/m²                                     | 0               |
| weather ranges             | temp −40…50 °C, RH 0…100 %, cloud 0…100 %, wind ≥ 0 | 0               |
| stuck values               | ≥ 3 equal consecutive daytime values                | 0               |
| duplicates / missing rows  | after alignment                                     | 0               |

#### 4.4 Gap detection (the M0 finding)

- Rule (D5): `gap = (elevation > 5°) & (sun_height_pvgis == 0)`.
- **Sensitivity check** (pre-run 2026-11-01 with Cooper + Milne EoT, reproduce in notebook): gaps at 0° / 0.5° / 1° / 2° / 3° / 5° / 10° = 3068 / 1958 / 1224 / 519 / 481 / 437 / 395 hours. The big drop 1°→2° (705 h, mostly June mornings, ERA5 ≈ 27 W/m²) is PVGIS reporting 0 at very low sun, not missing data; the >5° gaps have ERA5 ≈ 353 W/m² (clearly daylight). 5° chosen: catches all real gaps, no false alarms at ordinary sunrise/sunset. Record table + choice in the quality report.
- Gap hours: set `ghi, bhi, dhi, p_w, poa35, p35_w` and `sun_height_pvgis` to NaN; flag column `pvgis_gap = True`.
- Expected: ≈ 437 hours at 5°, 14 full-gap days (list in data/README).

#### 4.5 Gap filling (D6)

For runs of ≤ 2 consecutive gap hours:

- clearness ratio k = X / g0 for X ∈ {ghi, bhi, dhi, p_w}, linear interpolation in time between the neighbouring valid hours, X = k · g0.
- flag `filled = True`.
- Longer runs stay NaN.

Validation of the fill method: hide 500 random valid single hours, fill them with the same method, compare with the true values (RMSE, bias). This gives an honest error bar for the filled hours.

#### 4.6 Daily table

Per local calendar day (Europe/Belgrade; days with < 23 rows dropped, as in M0):
`e_kwh` (PV energy, Σ P·1 h), `h_kwh_m2` (irradiation), `h0_kwh_m2` (extraterrestrial), `kt_daily = h/h0`, `e35_kwh`, weather means (temp, cloud during daylight, wind, RH), `n_gap_hours`, `n_filled_hours`, `complete` (no NaN daylight hours left).

Still a left Riemann sum here; M2 replaces it with trapezoid/Simpson and compares.

#### 4.7 Outputs and CLI

```
uv run python -m solar_gjilan.clean          # builds data/processed/* from data/raw/* (offline)
```

- `data/processed/hourly_2005_2023.csv`
- `data/processed/daily_2005_2023.csv`
- `data/processed/quality_report.json`: counts for every check, gap stats per year, threshold sensitivity, fill-validation RMSE, alignment lag result, yearly totals with and without gap days.
- Loader `clean.load_hourly()`, `clean.load_daily()` for all later milestones.

**Yearly totals reported three ways** (raw zeros / gap-filled / complete-days mean × days in year) to show the gap effect (~0.5 %).

### Step 5 — Derivatives (syllabus wk 4–5)

#### 5.1 Analytic dα/dt

Differentiate sin α = sin φ sin δ + cos φ cos δ cos h (chain rule, implicit differentiation):

```
cos α · dα/dt = −cos φ cos δ sin h · dh/dt
dα/dt = −cos φ cos δ sin h · (π/12) / cos α        [rad/h] → × 180/π for °/h
```

- `sun.elevation_rate(n, t_s)` implements it.
- Interpretation: fastest rise near sunrise, **dα/dt = 0 at solar noon** (critical point → maximum, link to wk 6–7 max/min), negative in the afternoon.

#### 5.2 Numerical derivatives (`derivatives.py`)

- Own implementation: forward difference (f(t+Δt) − f(t))/Δt and central difference (f(t+Δt) − f(t−Δt))/(2Δt).
- Verify against `np.gradient`.
- **Error study**: compare with the analytic dα/dt for Δt = 60, 30, 15, 5, 1 min; log–log plot shows slope 1 (forward) vs slope 2 (central) → truncation error O(Δt) vs O(Δt²) (Taylor series argument in the notebook).

#### 5.3 dP/dt on real data

- Hourly PVGIS power, central differences → dP/dt in kW/h.
- Compare one **clear** day (high kt_daily) and one **cloudy/variable** day: smooth curve vs jumps.
- Ramp statistics: distribution of |dP/dt| per season, the 10 largest ramps (passing clouds / storm fronts), share of hours with |dP/dt| > 1 kW/h.
- Note that hourly data hides sub-hourly ramps (limitation).

Figure: `fig08_derivatives.png` (panel A: α and dα/dt for 21 Jun; panel B: error vs Δt log–log; panel C: P and dP/dt clear vs cloudy day).

### Step 6 — Data-quality figure

`fig09_data_quality.png`: panel A gap hours per year (bar), panel B one full-gap day (2008-05-18) showing PVGIS zeros vs Open-Meteo GHI vs our computed elevation, panel C before/after cleaning for a partial-gap day.

### Step 7 — Tests (offline)

`tests/test_sun.py`

- δ(172) ≈ 23.45°, δ(355) ≈ −23.45°, δ(80/81) ≈ 0 (±0.5°).
- Noon elevation 21 Jun = 70.99 ± 0.05°, 21 Dec = 24.09 ± 0.05°.
- EoT extremes within textbook ranges (≈ +16 min early Nov, ≈ −14 min mid Feb).
- Newton sunrise 21 Jun = 4.441 h solar; equals exact formula < 1e-9 h for all n; ≤ 6 iterations from t₀ = 6.
- Newton guard raises on f′ ≈ 0 (t₀ = 12).
- Day length 21 Jun ≈ 15.12 h, 21 Dec ≈ 8.88 h; lengths of 21 Jun + 21 Dec ≈ 24 h (symmetry).
- Solar noon clock time on any day within 11:15–11:50 CET.
- Elevation vs PVGIS `sun_height` on the fixture rows: mean abs. error < 0.5°.
- Elevation vs pvlib on a 2023 grid: mean abs. error < 0.5° (skip if pvlib missing).

`tests/test_derivatives.py`

- Central difference of sin is cos within O(Δt²); forward within O(Δt).
- Analytic dα/dt = numerical (Δt = 1 min) within 1e-3 °/h; dα/dt(noon) ≈ 0.

`tests/test_clean.py`

- Alignment: PVGIS `HH:10` and Open-Meteo `HH+1:00` land on the same key.
- Wind conversion: 36 km/h → 10 m/s.
- Gap detection on a synthetic frame (sun up, sun_height 0 → gap; night zeros → not a gap).
- Fill: 1–2 h gaps filled, 3 h gap stays NaN; filled value = interpolated k · g0.
- Value checks flag injected negative / night radiation.
- Daily table: gap day → `complete = False`.

### Step 8 — Notebook `01_sun_geometry_and_cleaning.ipynb`

Each section: **syllabus week → formula → code (calls `solar_gjilan`) → result/figure → interpretation**, written so it doubles as revision for the written test.

Order follows the dependencies: sun geometry first, because cleaning (gap rule D5, fill via g0 in D6) uses the computed elevation.

1. Introduction and what v1.0 adds
2. **Trigonometric functions (wk 1)**: UTC vs local clock vs solar time, declination (Cooper vs Spencer), EoT (Milne vs Spencer), solar time, hour angle, elevation; worked example for 21 June by hand; fig 4, fig 5; validation vs PVGIS and pvlib
3. **Newton's method (wk 6)**: derivation of f and f′, iteration table, convergence order, failure case, exact formula comparison, geometric vs apparent, fig 6, fig 7
4. **Derivatives (wk 4–5)**: chain rule / implicit derivation of dα/dt, numerical differences and error orders, dP/dt on real data, fig 8
5. **Data cleaning**: alignment (with cross-correlation proof), units, value checks table, gap detection (sensitivity table → 5°, figure 9), filling and its validation, complete-day flag, final quality report, yearly totals three ways
6. Summary: key numbers, limitations (modelled data, terrain horizon ignored in sunrise), what M2 does next

Kernelspec: `solar_energy_potential_in_gjilan`. Built with `nbformat`, executed with `nbconvert --execute`.

### Step 9 — HW2 deliverable and docs

- `reports/slides/hw2_v1.md` (Marp, ~6 slides): what changed since HW1, data quality finding + cleaning, sun position validation, Newton convergence, derivatives, next steps. Export with `--no-stdin`.
- `data/README.md`: add `processed/` files + column dictionary; mark the known issue as handled.
- `docs/ROADMAP.md`: tick M1 tasks, status ✅, decision log (D1–D9 + gap threshold result).
- `CLAUDE.md`: commands (`python -m solar_gjilan.clean`), modules `sun`, `clean`, `derivatives`, rule "later milestones read `data/processed/` via `clean.load_*`".
- `README.md`: status + new commands.

---

## 5. Order of work and checkpoints

| #   | Work                                                           | Checkpoint (stop and verify before continuing)   |
| --- | -------------------------------------------------------------- | ------------------------------------------------ |
| 1   | Carry-over fixes, pvlib dev dep                                | tests still pass                                 |
| 2   | `sun.py` position functions + tests                            | noon elevations, PVGIS + pvlib agreement numbers |
| 3   | Newton + exact sunrise + tests                                 | iteration table, < 1e-9 h agreement              |
| 4   | `clean.py` alignment + units + checks                          | cross-correlation peak at lag 0                  |
| 5   | Gap detection + sensitivity + fill + validation                | gap count, threshold decision, fill RMSE         |
| 6   | Build processed tables + quality report                        | files written; yearly totals three ways          |
| 7   | `derivatives.py` + error study + dP/dt                         | O(Δt) / O(Δt²) slopes                            |
| 8   | Figures 4–9 (dataviz rules: one axis per panel, fixed palette) | visual inspection of each PNG                    |
| 9   | Notebook                                                       | runs top to bottom via nbconvert                 |
| 10  | HW2 slides + docs                                              | slides export; docs consistent                   |

Show the user results at checkpoints 2, 5 and 8 (the numbers that go into the report).

---

## 6. Risks and how they're handled

| Risk                                                                                  | Handling                                                            |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| PVGIS zeroes `sun_height` near the horizon by convention → too many "gaps" at low sun | sensitivity check in 4.4 decides the threshold                      |
| Cooper declination error larger than expected vs pvlib                                | report it honestly; Spencer variant available as comparison         |
| Alignment ambiguity (point value vs hour mean)                                        | cross-correlation check; residual ~20 min offset documented         |
| Filling introduces bias                                                               | hide-and-fill validation gives RMSE/bias; only ≤ 2 h gaps filled    |
| Newton diverges / f′ = 0                                                              | sensible start values (6 h, 18 h), guard, shown as a teaching point |
| Polar-night style no-solution case (                                                  | tan φ tan δ                                                         | > 1) | cannot happen at 42.5° N; assert it in code |

---

## 7. Verification (end of M1)

1. `uv sync` → `uv run python -m solar_gjilan.clean` builds `data/processed/*` offline; second run reproduces identical files.
2. `uv run pytest` all pass (no network).
3. `quality_report.json`: 0 violations for checks in 4.3; gap count and threshold recorded; fill RMSE recorded.
4. Sun elevation: mean abs. error vs PVGIS and vs pvlib < 0.5°.
5. Newton: max |Newton − exact| < 1e-9 h over all days; 21 Jun sunrise 4.441 h solar.
6. `uv run python scripts/make_figures.py` → figures 1–9; each opened and inspected.
7. Notebook executes via `nbconvert --execute`; opens in Neovim with the project kernel.
8. `npx @marp-team/marp-cli --no-stdin reports/slides/hw2_v1.md --html …` exports.
