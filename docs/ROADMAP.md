# Roadmap: Solar Energy Potential in Gjilan

> Living task tracker. Tick boxes as work lands. Full context: [SOLAR_PROJECT_CONTEXT.md](SOLAR_PROJECT_CONTEXT.md).
> Semester started mid-October 2026; week targets below follow the course schedule but are not hard deadlines.

## Goal

Answer, with real data and course math implemented in Python:
**How much electricity would solar panels produce on a house in Gjilan, and how should they be installed to produce the most?**

### Success criteria (project is "done" when)
- [ ] Every number in the report is reproducible from code + cached data (`data/raw/`), offline.
- [ ] Each math topic has: formula → code (library function where one exists) → check against known values → chart → interpretation.
- [ ] Yearly kWh within ~5–10 % of the official PVGIS PVcalc estimate (differences explained).
- [ ] Clear practical answer for households: yearly kWh for 5 kWp, best tilt/azimuth, payback years, bad-day frequency.
- [ ] Report + slides + working code delivered.

---

## Milestones overview

| # | Milestone | Course deliverable | Target week | Status |
|---|---|---|---|---|
| M0 | Setup + idea presentation | HW1 | 5 | ✅ |
| M1 | Data + sun geometry (v1.0) | HW2 | 6 | ✅ |
| M2 | Power + integrals (v2.0) | HW3 | 8 | ✅ |
| M3 | Optimization, regression, probability (v3.0) | HW4 | 9 | ✅ |
| M4 | Extras: azimuth, temperature, payback, two-page app | part of vFinal | 10–12 | 🟨 |
| M5 | Report, slides, polish (vFinal) | Final delivery | 13 | ⬜ |
| M6 | Presentation | Evaluation | 14–15 | ⬜ |

Status: ⬜ not started · 🟨 in progress · ✅ done

---

## M0 — Setup + idea presentation (HW1, week 5) ✅

**Goal:** working project skeleton, real data on disk, idea presented with a first real chart.
Detailed plan: [plans/M0_PLAN.md](plans/M0_PLAN.md).

### Setup
- [x] `uv init` (package `solar_gjilan`, src layout), Python 3.13 pinned, deps: numpy, pandas, scipy, matplotlib, scikit-learn, requests; dev: jupyterlab, ipykernel, nbformat, nbconvert, pytest
- [x] Folder layout: `data/raw`, `data/processed`, `src/solar_gjilan/`, `scripts/`, `notebooks/`, `tests/`, `reports/figures`, `reports/slides`
- [x] `README.md`, `.gitignore`
- [x] `config.py`: location, time zone, period, system defaults (5 kWp, 14 % losses), paths, API endpoints

### Data
- [x] `download.py`: fetch once, cache to `data/raw/<source>/` (CSV + `.meta.json` provenance), skip if exists, retries
  - [x] PVGIS `seriescalc` hourly, SARAH3, 2005–2023, horizontal, `components=1`
  - [x] PVGIS `seriescalc` at 35° tilt (validation)
  - [x] PVGIS `PVcalc` (optimal angles)
  - [x] Open-Meteo ERA5 hourly, 2005–2023 (one request per year)
- [x] Quick look: 166,536 rows per source, 0 missing rows, 0 NaN (`data.quick_summary`)
- [x] Plausibility check: physical limits, cross-source agreement OK; **found 437 zero-filled daylight hours in PVGIS** (14 full days), see `data/README.md`

### Presentation
- [x] Figures: summer vs winter day, monthly energy flat vs 35°, 19-year daily heatmap (`scripts/make_figures.py`)
- [x] First-look notebook `notebooks/00_first_look.ipynb`
- [x] Slides `reports/slides/hw1_idea.md` (Marp) → HTML
- [x] Slides PDF export and visual check (2026-11-08, Marp with `CHROME_PATH=/usr/bin/brave`) → `reports/slides/hw1_idea.pdf`

**First numbers:** PVGIS official 6,554 kWh/yr at optimal tilt 35° (5 kWp). Hourly sum: flat 5,618, 35° 6,488 kWh/yr (+15.5 %).

---

## M1 — Data + sun geometry (HW2 / v1.0, week 6) ✅

**Math:** trigonometric functions (wk 1), derivatives (wk 4–5), Newton's method (wk 6).
Detailed plan: [plans/M1_PLAN.md](plans/M1_PLAN.md).

### Data cleaning (`src/solar_gjilan/clean.py`)
- [x] Parse PVGIS timestamps (UTC, `HH:10`), convert to Europe/Belgrade
- [x] Align PVGIS and Open-Meteo on one hourly UTC index (lag-correlation peak −1 h before → 0 h after, r = 0.939)
- [x] Quality report: missing hours, negative/night radiation, duplicates, DST handling (all checks 0 violations)
- [x] Flag PVGIS zero-filled gaps (computed elevation > 5° but `sun_height == 0`) → NaN; interpolate 1–2 h gaps via clearness ratio; exclude full-gap days from regression/probability; report yearly totals with and without (438 gap h, 256 filled, 182 NaN, 26 incomplete days; fill RMSE ≈ 21 % of mean)
- [x] Save cleaned tables to `data/processed/` (CSV): `uv run python -m solar_gjilan.clean`

### Sun geometry (`src/solar_gjilan/sun.py`)
- [x] Declination δ(n)
- [x] Equation of time + longitude correction → solar time ↔ clock time
- [x] Hour angle h(t), elevation α, azimuth
- [x] Plot elevation 21 June vs 21 December (+ 21 March; PVGIS `sun_height` dots): `plots.sun_elevation_days` → `fig04_sun_elevation_days.png`
- [x] Newton's method sunrise/sunset: iteration table, convergence from t₀ = 6
- [x] Compare with exact `cos h₀ = −tan φ · tan δ`; note geometric vs −0.833° sunrise
- [x] Day length over the year (plot): `plots.day_length_year` → `fig07_day_length.png` (sunrise/sunset clock time with CET/CEST jumps + day length; 15.12 h max, 8.89 h min)

### Derivatives (`src/solar_gjilan/derivatives.py`)
- [x] dα/dt analytic (`sun.elevation_rate`, chain rule) vs `np.gradient` numeric: max diff 2e-4 °/h on 1-min grid; dα/dt = 0 at solar noon (max of α)
- [x] Error study Δt = 60/30/15/5/1 min: log-log slope 0.99 forward, 1.98 central → O(Δt) vs O(Δt²)
- [x] dP/dt on real data: clearest vs most variable day (June 2023: 30 Jun 32.8 kWh, 10 Jun 24.1 kWh); ramp stats: 5.6 % of daylight hours have |ΔP| > 1 kW/h (spring 8.4 %, summer 7.7 %, autumn 3.2 %, winter 1.3 %), max 3.3 kW/h (afternoon storms)
- [x] Figure `fig08_derivatives.png` (`plots.derivatives_overview`), tests `tests/test_derivatives.py`

### Figures
- [x] `fig05_declination_eot.png`: Cooper vs Spencer δ (mean 0.43°, max 1.39°), Milne vs Spencer EoT (mean 0.38 min)
- [x] `fig06_newton_convergence.png`: Newton 3 steps to < 1e-9 h (error ratio e_{k+1}/e_k² ≈ 0.056), bisection ~32 steps
- [x] `fig09_data_quality.png`: gap hours per year (filled vs NaN), full-gap day 2008-05-18, short-gap day

### Tests (`tests/test_sun.py`, `tests/test_clean.py`, `tests/test_derivatives.py`; 57 pass offline)
- [x] Noon elevation ≈ 71.0° (21 Jun), ≈ 24.1° (21 Dec)
- [x] Sunrise 21 Jun ≈ 4.44 h solar time; Newton matches exact formula < 1e-9 h
- [x] Solar noon ≈ 11:34 CET (± equation of time); all 2023 days within 11:15–11:50 CET
- [x] EoT extremes (+16.4 min 1 Nov, −14.3 min 14 Feb); Milne vs Spencer < 1 min
- [x] Elevation vs PVGIS `sun_height` (fixture): mean error < 0.5°, best match at HH:10 (full data: 0.099° at HH:10 vs 1.37° at HH:00, 2.58° at HH:30)
- [x] Apparent sunrise/sunset vs pvlib SPA all of 2023: max 1.3 / 1.8 min
- [x] Course-formula elevation (`sun.elevation_course`, Cooper δ + Milne EoT) vs pvlib SPA, every daylight hour of 2023: mean 0.32°, max 1.1° (Spencer δ + EoT: 0.16° / 0.33°)

### Deliverables
- [x] Notebook `notebooks/01_sun_geometry_and_cleaning.ipynb` (runs top to bottom via nbconvert; kernel `solar_energy_potential_in_gjilan`)
- [x] Slides `reports/slides/hw2_v1.md` → HTML
- [x] Slides visual check (every slide rendered to PNG and inspected) and PDF `reports/slides/hw2_v1.pdf`

**Done when:** sun position validated against known values, Newton converges in 3–4 iterations, notebook section 1–2 written.

---

## M2 — Power + integrals (HW3 / v2.0, week 8) ✅

**Math:** vectors / dot product, numerical integration (wk 8–9), Fundamental Theorem.
Detailed plan: [plans/M2_PLAN.md](plans/M2_PLAN.md).

### Power (`src/solar_gjilan/power.py`)
- [x] Sun unit vector (E, N, U); panel normal for tilt β, azimuth γ (`power.sun_vectors`, `panel_normals`)
- [x] cos θ = sun · n, clipped at 0: one matrix product S Nᵀ for all hours × panels (= pvlib `aoi` to 1e-9)
- [x] Transposition (isotropic): beam·cosθ/sinα + diffuse·(1+cosβ)/2 + GHI·ρ·(1−cosβ)/2 (ρ = 0.2; = pvlib isotropic to 5e-13)
- [x] Check own POA vs PVGIS POA at 35° tilt: −4.0 % yearly, RMSE 25 W/m², r 0.9995; −8 % in winter; Hay-Davies −1.1 % (fig11)
- [x] Clear-sky model: pvlib Ineichen-Perez + Linke climatology, altitude 515 m (`power.clearsky`)
- [x] P = P_peak · POA/1000 · (1 − losses) via `pvwatts_dc` at 25 °C (`power.pv_power`)

### Energy (`src/solar_gjilan/energy.py`)
- [x] Trapezoid and Simpson rules via `scipy.integrate.trapezoid` / `simpson`
- [x] Explain both rules (straight lines vs parabolas through the points) and compare them on the same data (notebook § 5)
- [x] Error study on clear-sky day: step 60/30/15/5/1 min vs 10-s reference (kinks → orders 1.9 / 0.8); order proof on exact H0 (FTC): 1.01 / 2.00 / 4.00 (fig12)
- [x] Daily kWh time series for all years; yearly kWh per year (`energy.daily_kwh`, `per_year`)
- [x] Validate yearly kWh vs PVGIS PVcalc and PVGIS own PV output: 6,977 vs 6,554 (+6.5 %) and 6,523; waterfall explains the gap (fig13)

### Tests
- [x] Clear June day, 5 kWp at 35° ≈ 33 kWh (32.7)
- [x] Integration error shrinks at the expected order (trapezoid O(h²), Simpson O(h⁴)) on a smooth curve (exact H0; the clear-sky power curve has kinks)

### Deliverables
- [x] Notebook `notebooks/02_power_and_integrals.ipynb` (runs top to bottom via nbconvert)
- [x] Figures fig10–fig13; `data/processed/energy_summary.json` (`uv run python -m solar_gjilan.energy`)
- [x] Slides `reports/slides/hw3_v2.md` → HTML + PDF, visually checked
- [x] Tests `tests/test_power.py`, `tests/test_energy.py` (79 pass offline); basedpyright 0 errors

**Done when:** yearly kWh computed and within tolerance of PVGIS, integration error discussed.

---

## M3 — Optimization, regression, probability (HW4 / v3.0, week 9) ✅

**Math:** optimization (wk 7), linear algebra, regression, probability.

### Optimal tilt (`src/solar_gjilan/optimize.py`)
- [x] Vectorized E(β) for β = 0…90° (one NumPy broadcast, 0.2 s; E = wᵀP with `energy.hour_weights`, E(35°) = M2's 6,976.79 exactly)
- [x] Grid search plot + `scipy.optimize.minimize_scalar` (bounded Brent): **30°**, 6,996 kWh; Brent 30.05°, 8 evaluations (fig14)
- [x] Analytic view: unclipped E = A cos β + B sin β + C → tan β* = B/A = 29.5°, E'' = −(E − C) < 0; real curve E'' < 0 on the whole grid (clip on 7.7 % of sun-up hours explains 0.5°)
- [x] Gain vs flat +10.4 %; 21–39° within 1 %; per month 8° (Jun) … 61° (Dec); re-tilt twice a year +2.9 %, monthly +3.7 %; Hay-Davies 33°, PVcalc 35°, clear sky 39° (+23 %)

### Regression (`src/solar_gjilan/model.py`)
- [x] Daily dataset (`model.daily_dataset`, 6,913 complete days): target = own daily kWh at 35°; features = cloud cover, temperature, humidity, wind, day of year (sin/cos), raw clear-sky kWh. **No radiation features** (`check_no_leakage`).
- [x] Fit with sklearn `LinearRegression`; normal equations explained; sklearn = `lstsq` to 4e-14, = normal equations to 2e-12; simple regression slope = cov/var
- [x] Compare with `RandomForestRegressor`: test RMSE 3.93 vs linear 4.02, train R² 0.93 (overfits); feature ablation ladder
- [x] Time split: train 2005–2022, test 2023: linear R² 0.83, RMSE 4.0 kWh; leave-one-year-out RMSE 3.9–4.8; residual plots (fig15)

### Probability
- [x] Histogram of daily kWh, per season (fig17)
- [x] Beta (MLE) on clearness ratio per season: KS D ≤ 0.06 spring–autumn; winter bimodal (D 0.14, 30 % vs 42 % bad) → empirical frequencies used
- [x] Clear-sky reference fixed: monthly 95th-percentile envelope, interpolated mid-month (> 1 on 5 % of days instead of 18 %); P(bad) 19.8 → 21.2 %, 20.5–21.7 % for q 0.90–0.98 (fig16)
- [x] Bad day = daily kWh < 30 % of clear-sky kWh; P(bad day) per month: Jan 47 %, Dec 45 %, Jul 2 %; year spread shown (fig18)
- [x] Longest runs of consecutive bad days: Markov chain (winter p11 0.54 vs P(bad) 0.34, stationary check ✓), longest per winter median 8.5 days, max 14; real tail heavier than the chain

### Deliverables
- [x] Modules `optimize.py`, `model.py`, `probability.py` (+ `energy.hour_weights`), each with a CLI writing `data/processed/*_summary.json`
- [x] Figures fig14–fig18 (`plots.py`, `make_figures.py`)
- [x] Notebook `notebooks/03_optimization_regression_probability.ipynb` (runs top to bottom via nbconvert; ends with oral-defence one-liners)
- [x] Slides `reports/slides/hw4_v3.md` → HTML + PDF, every slide rendered and checked
- [x] Tests `tests/test_optimize.py`, `test_model.py`, `test_probability.py` (100 pass offline); basedpyright 0 errors

**Done when:** optimal tilt reported with gain, regression evaluated on held-out year, bad-day probabilities per month.

---

## M4 — Approved extras (weeks 10–12) 🟨

Detailed plan: [plans/M4_PLAN.md](plans/M4_PLAN.md).

- [x] **Azimuth optimization** (`orientation.py`, notebook 04 Part B § 10–16, fig20, `orientation_summary.json`, `tests/test_orientation.py`):
  - [x] E(β, γ) grid 0–90° × 0–355° for 25 °C, free-standing, roof (exact row filter `optimize.active_rows`); polar map + zoom contour
  - [x] `scipy.optimize.minimize` (L-BFGS-B) on −E: **30.2°, 179.6° (0.4° east of south)**, 6,716 kWh free-standing; PVcalc 35°, 1° east; closed form A cos β + R sin β cos(γ − γ*) + C: 29.5°, 180.0°
  - [x] ∂E/∂β, ∂E/∂γ (`np.gradient` arrows, `scipy.differentiate.jacobian`: ∇E ≈ 1e-4 kWh/°); Hessian (`scipy.differentiate.hessian`) −1.37 / −0.37 kWh/°², D > 0, eigenvalues < 0; 25 °C Hessian = closed form within 0.1 % (ββ)
  - [x] Household: within 1 % 22–40° tilt, 160–200° azimuth; SE/SW −4 %, E/W −11 … −15 % (best flat −8.9 %), north −20 … −33 % at 15–30°; E–W split −10.7 %
- [x] **Temperature derating** (`temperature.py`, notebook `04_temperature_azimuth_payback` § 1–9, fig19, `temperature_summary.json`, `tests/test_temperature.py`):
  - [x] Faiman cell temperature (`pvlib.temperature.faiman`, PVGIS c-Si coefficients: free-standing 26.9/6.2, roof 20.0/3.2) from PVGIS T2m + WS10m; power via `pvwatts_dc` with γ = −0.4 %/°C (`config.GAMMA_PDC`)
  - [x] Yearly kWh at 35°: 6,977 (25 °C) → **6,700 free-standing (−4.0 %)**, **6,478 roof (−7.1 %)**; Aug −8 / −12 %, Dec–Jan +3 % (cold cells); energy-weighted cell 35 / 43 °C, max 70 / 83 °C
  - [x] Validation: own vs PVcalc +6.5 % → **+2.2 %**; PVGIS extra loss / our temperature factor is flat −5.6 … −6.8 % every month (temperature explains the seasonal shape); waterfall own → PVcalc closes
  - [x] Course math: rational function + asymptote (wind), partial derivatives ∂T/∂G, ∂T/∂W (checked vs `np.gradient`), tangent-line γ, P concave in G (chain rule), exact differential dE = (∂E/∂T_air) dT: +1 °C → −28 kWh/yr
  - [x] Sensitivity: Ross, SAPM, PVsyst, Open-Meteo inputs (−4.0 … −4.9 %), γ −0.30 … −0.47 %/°C (−3.0 … −4.7 %); best tilt stays 30° (gain vs flat 9.8 % free, 9.3 % roof)
- [x] **Economic payback** (`payback.py`, notebook 04 Part C § 17–24, fig21, `payback_summary.json`, `tests/test_payback.py`):
  - [x] Value per kWh from hourly data with time-of-use tariff (day 9.05 / night 3.88 c, KESCO windows 07–22 / 08–23 h, + 8 % VAT): 2.0 % of PV energy in low-tariff hours → **9.66 c/kWh**; net metering
  - [x] Base 5 kWp roof-mounted, 30° south, €860/kWp (C €4,300, S €627/yr): **simple 6.85 yr**, with 0.5 %/yr degradation 6.96, + 5 % discount **8.79 yr**; NPV €4,135 (25 yr), IRR 13.6 %, LCOE 4.93 c/kWh
  - [x] Course math: rational T = C/(Ev), ∂T/∂v, ∂T/∂C, elasticities ±1, differentials (exact in C, convex in v); geometric series, limit S/(1 + r − g), L'Hôpital q → 1, log closed form = Newton (4 iterations); IRR by `brentq`
  - [x] Scenarios (2023 price 15.3 yr discounted … > 800 block 4.6 yr), price × cost contour; per roof: west earns more per kWh than east (9.68 vs 9.50 c)
- [x] (Optional) error propagation with differentials: at the optimum ∇E = 0 → 2nd-order Taylor ½ dxᵀ H dx (5° tilt error −17 kWh); at SE 30° first-order ∇E·dx good for azimuth, poor for tilt (curvature) → + 2nd order
- [ ] (Optional) Taylor approximation of power near noon

### Interactive app (`app/`, Streamlit, two pages; decided 2026-11-28)
Runs offline on the laptop: `uv run streamlit run app/Home.py`. Reuses `solar_gjilan` modules and `plots.py`; no new math code in the app.
- [ ] Add `streamlit` dependency; app skeleton with two pages
- [ ] **Page 1 — Results:** tilt + azimuth sliders → yearly kWh and gain vs flat; system size + price → payback years; month picker → P(bad day) (needs M3 + M4)
- [ ] **Page 2 — Math:** one section per course topic, each formula (`st.latex`) → slider → live plot → one-line interpretation, labelled with syllabus week:
  - [ ] Derivatives / rate of change: sun elevation curve + tangent line, dα/dt = 0 at noon (M1)
  - [ ] Numerical differences: Δt slider, forward O(Δt) vs central O(Δt²) error (M1)
  - [ ] Newton's method: t₀ slider → iteration table and convergence to sunrise (M1)
  - [ ] Antiderivative / FTC: exact H0 vs area under the curve (M2)
  - [ ] Trapezoid vs Simpson: step-size slider, shapes + error shrinking (M2)
  - [ ] Optimization: E(β) curve, dE/dβ = 0, concavity (M3); E(β, γ) contour + gradient (M4)
  - [ ] Regression + probability: least-squares fit, bad-day histogram (M3)
- [ ] Use the app in the M6 presentation (live demo)

---

## M5 — Final delivery (week 13)

- [ ] Notebook cleaned: runs top-to-bottom offline, each section labelled with syllabus week
- [ ] Report (`reports/report.pdf`):
  1. Question and why it matters for Gjilan
  2. Data sources and cleaning
  3. One section per math topic: formula → code → result → interpretation
  4. Validation against known values
  5. Limitations (modelled data, isotropic sky, simplified losses)
  6. Conclusions + practical answer for households
- [ ] Abstract rewritten in past tense with real results
- [ ] README: setup (`uv sync`), how to reproduce every figure
- [ ] All tests pass

## M6 — Presentation (weeks 14–15)

- [ ] Slides (10–15 min) built around key charts, with a live demo of the two-page app (M4)
- [ ] Rehearse; prepare answers on math derivations (doubles as test revision)

---

## Ongoing / cross-cutting

- [ ] Ask professor: syllabus vs first-lecture topics; what each HW version must show
- [ ] Keep `docs/` in sync with decisions
- [ ] Study for written test (≥ 20/40 required for anything else to count)

## Decision log

| Date | Decision |
|---|---|
| 2026-10-31 | Topic: solar energy in Gjilan (PVGIS + Open-Meteo) |
| 2026-10-31 | English first; `uv`; hybrid `src/` + notebook |
| 2026-10-31 | Data: PVGIS-SARAH3 2005–2023, Open-Meteo ERA5 |
| 2026-10-31 | Extras approved: azimuth optimization, temperature derating, payback |
| 2026-10-31 | Bad day = < 30 % of clear-sky energy |
| 2026-10-31 | Diffuse transposition: isotropic model |
| 2026-10-31 | Package `solar_gjilan` (src layout) instead of bare `src/` |
| 2026-10-31 | Slides in Marp markdown; one narrative notebook per milestone |
| 2026-10-31 | Daily energy uses local calendar days; partial days (< 23 h) dropped |
| 2026-10-31 | Data layout: one folder per source, PVGIS split into `input/` and `reference/`, CSV + `.meta.json`; full JSON and redundant `pvcalc_tilt35` removed; `data/README.md` = data dictionary |
| 2026-11-01 | M1 decisions D1–D9 agreed ([M1_PLAN.md § 2](plans/M1_PLAN.md)): CSV; Cooper δ + Milne EoT (Spencer as reference); pvlib dev-only check; gap = elevation > 5° & `sun_height == 0`; fill ≤ 2 h gaps via clearness ratio; `complete` day flag; geometric sunrise (+ apparent); notebook `01_sun_geometry_and_cleaning` |
| 2026-11-05 | Policy: professor does not require from-scratch code, so **use existing libraries (pvlib, SciPy, sklearn) wherever they exist**; own code only for project-specific glue. Student must still be able to explain each method. pvlib is a normal dependency; own `declination_spencer` removed. CLAUDE.md, README, SOLAR_PROJECT_CONTEXT, M1_PLAN updated |
| 2026-11-06 | M1 step 4 (`clean.py`): key = UTC hour [HH, HH+1) (PVGIS floor, ERA5 −1 h; last hour 2023-12-31 23:00 lost in inner join, outside the local-day range anyway); sun evaluated at the PVGIS stamp HH:10; g0 from `pvlib.irradiance.get_extra_radiation`; short gaps filled only when both neighbours are valid, k held constant when one neighbour is night (first/last daylight hour). pvlib elevation gives 438 gap h at 5° (plan: 437 with Cooper/Milne) |
| 2026-11-08 | M1 step 5 (derivatives): analytic dα/dt differentiates the course formula (`sun.elevation_formula`, Spencer δ), not SPA, so analytic and numerical use the same function. Central differences via `np.gradient`; forward difference is one line of own code (NumPy has none). Ramp stats use the hour-to-hour step ΔP (what the grid sees) because the central difference averages over 2 h and hides one-hour cloud dips. Variable day = max of Σ|ΔP| − 2·max P (0 for a smooth one-hump day) |
| 2026-11-08 | M1 finished: figures 5, 6, 9; notebook `01_sun_geometry_and_cleaning`; HW2 slides; validation tests (EoT extremes, PVGIS `sun_height` at HH:10, SPA sunrise all year). Verified: `clean` rebuild is byte-identical. Daily table: 9 full-gap days (no valid hour at sun > 5°) now get NaN energies instead of a false 0 kWh; yearly totals unchanged (sums skip NaN); all 9 are `complete = False` |
| 2026-11-08 | Type check: basedpyright went 290 → 0 errors. `pandas-stubs` added as dev dependency (removed ~230 inference errors). New `data.time_index` (runtime-checked DatetimeIndex) and `data.argmax_date`; `plt.Figure/Axes` → `matplotlib.figure/axes` imports; wrong annotations fixed. No runtime bug found; processed data and all figures byte-identical after the refactor |
| 2026-11-16 | Docs synced with the 2026-11-05 library policy: M2–M4 tasks no longer ask for own integrators, own normal-equation solver or hand-written gradient ascent; library call + explanation instead. Module paths corrected to `src/solar_gjilan/`. M1_PLAN marked done |
| 2026-11-27 | M2 decisions E1–E13 ([M2_PLAN.md](plans/M2_PLAN.md)): own dot product as matrix product S Nᵀ; isotropic transposition kept (−4 % vs PVGIS, Hay-Davies shown as the explanation); DNI = BHI/sin α; PVGIS values = instantaneous samples at HH:10 → daily kWh = trapezoid (= hourly sum, night ends 0), Simpson comparison only; power via `pvwatts_dc` at 25 °C (M4 swaps in cell temperature); albedo 0.2; Ineichen clear sky with apparent-zenith air mass, geometric zenith for POA. Departures from the roadmap: order proof on the exact FTC case H0 (clear-sky power has kinks), FTC example added. `clean.py` untouched, processed files byte-identical |
| 2026-11-27 | M2 finished: own 6,977 kWh/yr vs PVcalc 6,554 (+6.5 %). Gap = isotropic sky (−289 kWh) and PVGIS's AOI/temperature/spectral losses not in our flat 14 % (+743 kWh). **M3 open point:** measured/clear-sky > 1 on 18 % of complete days → clear-sky reference ~10–15 % low on the clearest days; fix before bad-day probabilities |
| 2026-11-28 | Interactive app planned (no longer optional): one Streamlit app, two pages: **Results** (tilt/azimuth → kWh, payback, bad-day chance) and **Math** (one interactive section per course topic: formula → slider → plot → interpretation). Only for the final version, not per homework (Marp slides stay for HWs). Math sections for M1/M2 topics can be built any time; results page after M3/M4 |
| 2026-11-28 | M3 decisions F1–F13 ([M3_PLAN.md](plans/M3_PLAN.md), plan reviewed in three rounds incl. an independent critique): E(β) = wᵀP with complete-day-mean hour weights; grid primary, Brent cross-check; closed form A cos β + B sin β + C with concavity proven only for the unclipped model; isotropic headline (30°), other sky models as rows; clear-sky fix = monthly 95th-percentile envelope, interpolated (departure from "scale to the upper envelope": per month, not global; one global factor left 13.5 % > 1); regression/probability on the M2 35° system; raw clear sky as feature (calibration uses 2023); ablation ladder + leave-one-year-out added; beta fit KS D only (no p-values); runs modelled as a two-state Markov chain per season; modules `optimize`, `model`, `probability` with one JSON each. CLAUDE.md sanity corrected: optimum 30° real (+10.4 %), clear sky 39° (+23 %) |
| 2026-11-28 | M3 finished: 100 tests pass, basedpyright 0 errors, processed M1/M2 files byte-identical. Findings: winter daily clearness is bimodal (beta misses it); bad-day streaks have a heavier tail than a first-order Markov chain (fog/inversion spells) |
| 2026-12-03 | M4 step 1 decisions G1–G7 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds): Faiman model with PVGIS c-Si coefficients (JRC); inputs PVGIS T2m + WS10m (Open-Meteo instantaneous variables sit 50 min after the PVGIS sample on the same key, sensitivity row only; `clean.py` unchanged); free-standing for validation, roof-mounted as the realistic house value (payback/app default); γ −0.004 in `config.GAMMA_PDC`; `pv_power` default stays 25 °C so M2/M3 numbers stay identical; AOI/low-irradiance/spectral losses not modelled; tilt sweep reuses `optimize.monthly_kwh(mounting=…)` |
| 2026-12-03 | M4 step 1 finished: 6,700 kWh/yr free-standing (−4.0 %), 6,478 roof (−7.1 %); own vs PVcalc +2.2 %; flat monthly residual vs PVGIS validates the seasonal shape; best tilt unchanged 30°. 109 tests pass, basedpyright 0 errors, all earlier processed files and fig01–18 byte-identical |
| 2026-12-03 | M4 step 2 decisions H1–H7 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds): new module `orientation` with its own JSON (M3 files untouched); headline free-standing temperature, 25 °C and roof as rows; grid tilt 2° × azimuth 5° over the full circle, L-BFGS-B refines; exact row filter w > 0 & GHI > 0 (elevation > 0 is not exact); gradient/Hessian via `scipy.differentiate`; Taylor at the optimum, first-order differential at SE 30° |
| 2026-12-03 | M4 step 2 finished: best 30.2° / 179.6° (south, 0.4° east), maximum confirmed (∇E ≈ 0, D > 0); roof table; 115 tests pass, basedpyright 0 errors, all earlier processed files and fig01–19 byte-identical |
| 2026-12-03 | M4 step 3 decisions J1–J9 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds; student chose €860/kWp and net metering, and asked that day/night prices be respected): value = time-of-use tariff (≤ 800 kWh block) weighted by hourly PV production + 8 % VAT; net metering; base 5 kWp roof-mounted 30° south; three payback measures (simple, degradation 0.5 %/yr, + 5 % discount), lifetime 25 yr, no escalation in base; scenarios incl. net billing (40 % self-use assumed), night-price credit, inverter in year 12 (assumption); roof values from tariff-weighted sweeps; `payback` works from hourly data (no JSON dependency); tariffs from news reports of the ERO decision (stated caveat) |
| 2026-12-03 | M4 step 3 finished: 9.66 c/kWh, simple payback 6.85 yr, discounted 8.79 yr, NPV €4,135, IRR 13.6 %; 124 tests pass, basedpyright 0 errors, all earlier processed files and fig01–20 byte-identical |
