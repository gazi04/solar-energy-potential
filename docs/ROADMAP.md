# Roadmap: Solar Energy Potential in Gjilan

> Living task tracker. Tick boxes as work lands. Full context: [SOLAR_PROJECT_CONTEXT.md](SOLAR_PROJECT_CONTEXT.md).
> Semester started mid-October 2026; week targets below follow the course schedule but are not hard deadlines.

## Goal

Answer, with real data and course math implemented in Python:
**How much electricity would solar panels produce on a house in Gjilan, and how should they be installed to produce the most?**

### Success criteria (project is "done" when)
- [x] Every number in the report is reproducible from code + cached data (`data/raw/`), offline.
- [x] Each math topic has: formula → code (library function where one exists) → check against known values → chart → interpretation.
- [x] Yearly kWh within ~5–10 % of the official PVGIS PVcalc estimate (differences explained).
- [x] Clear practical answer for households: yearly kWh for 5 kWp, best tilt/azimuth, payback years, bad-day frequency.
- [ ] Report + slides + working code delivered (all built; open until the hand-in and the talk).

---

## Milestones overview

| # | Milestone | Course deliverable | Target week | Status |
|---|---|---|---|---|
| M0 | Setup + idea presentation | HW1 | 5 | ✅ |
| M1 | Data + sun geometry (v1.0) | HW2 | 6 | ✅ |
| M2 | Power + integrals (v2.0) | HW3 | 8 | ✅ |
| M3 | Optimization, regression, probability (v3.0) | HW4 | 9 | ✅ |
| M4 | Extras: azimuth, temperature, payback, app (Results, Math, Presentation) | part of vFinal | 10–12 | ✅ |
| M5 | Report, slides, polish (vFinal) | Final delivery | 13 | ✅ |
| M6 | Presentation | Evaluation | 14–15 | 🟨 |
| – | Academic report (Albanian, IMRaD, Word) | Final delivery, addition to M5 | no fixed date | 🟨 |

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

## M4 — Approved extras (weeks 10–12) ✅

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
- [x] (Optional) Taylor approximation of power near noon (step 5, 2026-12-04; `taylor.py`, notebook 04 Part D § 25–30, fig22, `taylor_summary.json`, `tests/test_taylor.py`, Math tab 8): clear-sky power at solar noon P′ ≈ 0, P″ = −296 W/h² (21 Jun); parabola within 1 % for ±2.5 h (Jun) / ±3.9 h (Dec); cos h series with remainder bound h⁴/4!; real curve bends more than the no-atmosphere cos model (air mass); parabola area (4/3)·P₀·s₀ = 90.5–99.7 % of the day's clear-sky kWh; order 4 does not help near the sunset kink in December

### Interactive app (`app/`, Streamlit, two pages; decided 2026-11-28)
Runs offline on the laptop: `PYTHONPATH=src uv run streamlit run app/Home.py` (`PYTHONPATH=src` lets Streamlit reload edited package modules). Reuses `solar_gjilan` modules and `plots.py`; no new math code in the app.
- [x] Add `streamlit` dependency; app skeleton with two pages (step 4a, 2026-12-04): `app/Home.py` router (`st.navigation`), `app/views/{results,math}.py`, `app/common.py` cached JSON loaders, `.streamlit/config.toml` (localhost only, no usage stats, `plots.py` palette), `tests/test_app.py` (AppTest); Results shows the base-case metrics, Math lists the 7 sections as placeholders
- [x] **Page 1 — Results:** tilt + azimuth sliders → yearly kWh and gain vs flat; system size + price → payback years; month picker → P(bad day) (step 4b, 2026-12-04): live from cached `payback.value_inputs` (~3 s once, 30 ms per change, defaults = `payback_summary.json`); mounting, tariff block, €/kWp, discount, price change; polar map + monthly bars, cash-flow curve, bad days by month (`plots.app_*`); `payback.economics_for` scales with kWp (simple payback independent of size)
- [x] **Page 2 — Math:** one section per course topic, each formula (`st.latex`) → slider → live plot → one-line interpretation, labelled with syllabus week (step 4c, 2026-12-04): `st.tabs`, one `st.fragment` per tab, live package calls, figures `plots.math_*`, new `model.sse_curve`; edge cases shown (Newton t₀ near noon → wrong root, whole-day Riemann = trapezoid):
  - [x] Derivatives / rate of change: sun elevation curve + tangent line, dα/dt = 0 at noon (M1)
  - [x] Numerical differences: Δt slider, forward O(Δt) vs central O(Δt²) error (M1)
  - [x] Newton's method: t₀ slider → iteration table and convergence to sunrise (M1)
  - [x] Antiderivative / FTC: exact H0 vs area under the curve (M2)
  - [x] Trapezoid vs Simpson: step-size slider, shapes + error shrinking (M2)
  - [x] Optimization: E(β) curve, dE/dβ = 0, concavity (M3); E(β, γ) contour + gradient (M4)
  - [x] Regression + probability: least-squares fit, bad-day histogram (M3)
  - [x] Taylor near noon (M4 step 5, tab 8)
  - [x] "Step by step" expander in every tab (2026-12-05): the math by hand with the live slider numbers; numbers from package helpers (`sun.newton_steps`, `derivatives.elevation_steps`/`difference_steps`, `energy.rule_steps`/`h0_steps`, `optimize.tilt_steps`, `orientation.point_steps`, `model.regression_steps`, `probability.beta_steps`, `taylor.step_numbers`), text in `app/steps.py`; Newton start slider limited to 2.5–9.5 h (`sun.NEWTON_T0_RANGE`)
- [x] Use the app in the M6 presentation: the whole talk runs in a third page, Presentation (see M6; built 2026-12-06)

---

## M5 — Final delivery (week 13) ✅

- [x] Notebook cleaned: runs top-to-bottom offline, each section labelled with syllabus week (step 1, 2026-12-04): all 5 re-executed with no network (`unshare -rn`, 00 8 s, 01 13 s, 02 26 s, 03 31 s, 04 140 s); one label format `(week n: …)` / `(first lecture: …)` / `(learning outcome: …)` / `(data, no course math)` on every numbered section, Week column in the intro tables; stale wording fixed (04 title + Part D table, 03 temperature note, 02 open point, 01 § 1); `notebooks/README.md` (run guide + syllabus coverage map); `tests/test_notebooks.py` (static: kernel, clean run, labels, stale phrases)
- [x] Report (`reports/report.pdf`, step 2, 2026-12-04): `reports/report.md` → pandoc → Typst → PDF with `uv run python scripts/build_report.py` (offline, 20 pages, 14 figures, 5 tables, 24 verified references); `tests/test_report.py` checks ~70 quoted numbers against the JSON summaries, figures, citations and labels, and the build:
  1. Question and why it matters for Gjilan
  2. Data sources and cleaning
  3. One section per math topic: formula → code → result → interpretation
  4. Validation against known values
  5. Limitations (modelled data, isotropic sky, simplified losses)
  6. Conclusions + practical answer for households
- [x] Abstract rewritten in past tense with real results (step 3, 2026-12-06): the report's abstract (`reports/report.md` YAML header) is the master; exact copies between `<!-- abstract:start/end -->` markers in `README.md` and `docs/SOLAR_PROJECT_CONTEXT.md` (checked by `tests/test_report.py::test_abstract_copies_match_report`); short Albanian version rewritten in past tense with results
- [x] README: setup (`uv sync`), how to reproduce every figure (step 4, 2026-12-06): abstract, household answer table, ordered offline pipeline (clean → 8 summaries → figures → notebooks → report), figure ↔ notebook map, app, tests, slides, layout
- [x] All tests pass (2026-12-06): `uv run pytest` 253 passed in 38 s, offline; basedpyright 0 errors

## Academic report (Albanian, IMRaD, Word) 🟨

Second report beside the M5 one, which stays unchanged: same results, more context, professional academic format. Plan: [plans/ACADEMIC_REPORT_PLAN.md](plans/ACADEMIC_REPORT_PLAN.md).

- [x] Structure and decisions (2026-12-26)
- [x] Sources for the new context collected and read (2026-12-26): findings, pages and warnings in [literature/README.md](../literature/README.md); long reports read in part, books only located by topic
- [x] Bibliography: typed APA list (42 entries) in `report_sq.md`, checked against the citations by a test; no `.bib` conversion (2026-12-26)
- [x] Build `reports/report_sq.md` → `Gazmend_Halili_Potenciali_Diellor_Gjilan.docx` with Albanian labels: `scripts/build_report_sq.py` (2026-12-26)
- [x] Text: all chapters, 28 pages, 14 figures, 7 tables (2026-12-26)
- [x] Tests (`tests/test_report_sq.py`), every page checked in LibreOffice (2026-12-26)
- [ ] Student: open it in Word, update the contents list (right click → Update field), proofread the Albanian

## Function study of E(β) (professor's main expectation) ✅

Plan, properties and sign table: [FUNCTION_STUDY_PLAN.md](plans/FUNCTION_STUDY_PLAN.md). Planned 2026-12-26.

- [x] Notebook 03 § 2.1–2.4: domain, continuity, zeros and sign, monotonicity, minimum, inflection, sign table, fig23 (E / E′ / E″), check on the hourly curve; `optimize.function_study`, `curve_check` (2026-12-26)
- [x] English report § 3.7: properties with reasons, sign table, fig23; abstract, Table 1, limitations, conclusions, Appendix B adjusted; PDF rebuilt, 21 pages (2026-12-26)
- [x] Albanian Word report: main part of § 2.6 (proofs) and § 3.4 (sign table, extremes, formula vs hourly data) (2026-12-26)
- [x] App: own tab "Function study", first on the Math page (en/sq): slider over E / E′ / E″, sign table, 11 properties with reasons, step by step (2026-12-26)
- [x] Talk: sign table on step and slide 7, 1:30 → 2:30, monotonicity question in `M6_QA.md` (2026-12-26)
- [x] Tests, CLAUDE.md and README updated (2026-12-26)

## M6 — Presentation (weeks 14–15) 🟨

Done: storyline, backup slides, Presentation page, rehearsal timer, Q&A sheet, day-before checklist + preflight. Open (student): timed rehearsals, the checklist on the day, the talk.

Two versions of one talk (decided 2026-12-06): the interactive Streamlit presentation is the main one; Marp slides exported to PDF are the backup if the app freezes or crashes live. Both follow the same storyline, step n = slide n, so the talk can switch to the PDF at the same point.

- [x] Storyline ([M6_PLAN.md](plans/M6_PLAN.md), approved 2026-12-06): 10–12 steps, one idea each (question → math topics → results → answer for households); each step names its formula, chart (`reports/figures/` or `plots.app_*`/`plots.math_*`) and at most one slider
- [x] Backup slides first: `reports/slides/final.md` (Marp, same style as HW1–HW4) → PDF (+ HTML); also the copy to hand in if the professor asks for one (2026-12-06: 12 storyline slides + 6 backup slides, `Say:` speaker notes with timing, every page rendered and checked)
- [x] Interactive version: third app page **Presentation** (`app/views/presentation.py`), one step at a time with Next/Back, large text, wide layout, formula next to each slider; reuses package functions and existing figures, no new math in `app/`; AppTest coverage like the other pages (2026-12-06: 12 steps, 4 live (sun day, tilt, month, price), 8 static PNGs as in the PDF; Back/Next on top, sidebar "Go to step", `?step=n` URL; projector CSS; payback cache warmed on opening; 2 AppTests; checked in a real browser)
- [ ] Before the talk: run locally (offline), open every step once to warm the caches, keep the PDF open in a second window. Checklist + `scripts/preflight.py` ready (2026-12-06, [M6_PLAN.md](plans/M6_PLAN.md) step 6; preflight READY offline); tick on the day
- [ ] Rehearse with a timer (at least 2 timed runs + 1 PDF run, by the student). Rehearsal timer ready (2026-12-06): Presentation page sidebar toggle, per-step budgets, results table; procedure and run log in [M6_PLAN.md](plans/M6_PLAN.md) step 4
- [x] Prepare answers on math derivations (doubles as test revision): [M6_QA.md](M6_QA.md) (2026-12-06): one block per presentation step (Say / Board / If pushed), backup topics, general questions; every board derivation re-checked numerically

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
| 2026-12-04 | M4 step 4a (app setup) decisions K1–K6 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds): `streamlit` as a main dependency; router `app/Home.py` + `app/views/` (not `pages/`); app only reads `data/processed/*_summary.json` (no math in `app/`, package untouched); `.streamlit/config.toml` binds localhost, usage stats off, theme = `plots.py` palette; Results skeleton = roof-mounted base-case metrics; Math skeleton = 7 sections with syllabus week labels. 126 tests pass, basedpyright 0 errors |
| 2026-12-04 | M4 step 4b (Results page) decisions L1–L5 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds): live computation on cached sweep inputs instead of interpolating the JSON grids (exact; value per kWh depends on orientation); "price" = system €/kWp + tariff block, discount and price change in an expander; kWp scaling in `payback.economics_for` (power linear in P_peak ⇒ size cancels in T = C/S); defaults = payback base case; charts as `plots.app_*` (project palette). 128 tests pass, basedpyright 0 errors |
| 2026-12-04 | M4 step 4c (Math page) decisions N1–N5 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds): live computation with package functions (only E(β) and the E(β, γ) grid from JSON); 7 tabs, one `st.fragment` each; edge cases shown instead of hidden (Newton t₀ ≤ 11.5, near noon converges to −28.44 h; t₀ = 12 has f′ = 0; sunrise → noon option for orders 1/2/4); figures `plots.math_*`, only new math `model.sse_curve` (SSE(b) parabola, tested); regression on cloud cover only (leakage rule), train 2005–2022; daily dataset cached (~5 s once). 130 tests pass, basedpyright 0 errors |
| 2026-12-04 | M4 step 5 (Taylor near noon) decisions P1–P4 ([M4_PLAN.md](plans/M4_PLAN.md), three plan review rounds): clear-sky curve (smooth), not measured hourly data (too few samples, clouds, a fit is not a Taylor polynomial); expansion at solar noon; exact cos model shown next to it; own module + `taylor_summary.json`, 25 °C, 35° S, 5 kWp; derivatives on a 60 s grid (P⁗ is round-off noise below 30 s); app tab computed live. 135 tests pass, basedpyright 0 errors, fig01–21 byte-identical |
| 2026-12-04 | M5 step 1 (notebooks) decisions: labels both in headings and in an intro-table Week column; labels stay honest (pure data sections say `data, no course math`, nothing stretched into a week); milestone references (M*n* = notebook 0*n*) kept, only now-false statements rewritten; 01 gets a § 1 Overview heading instead of renumbering; guard = static test, not execution in pytest (minutes); offline proven by running nbconvert in a network-less namespace. Re-run changed one text output (00: PVcalc dict now lists l_aoi/l_spec/l_tg), no number quoted in markdown changed. Not covered by the project: syllabus weeks 11–13, Mean Value Theorem. 157 tests pass, basedpyright 0 errors |
| 2026-12-04 | M5 step 2 (report) decisions: Markdown source, PDF via `pypandoc-binary` (bundled pandoc) + `typst` Python package as dev deps, bundled fonts only (machine-independent); Lua filter `reports/crossref.lua` turns @fig:/@tbl:/@sec:/@eq: into Typst references, Typst numbers floats and prints the bibliography (no citeproc); numbers typed in the text and guarded by `tests/test_report.py` (text fixed on mismatch, never the test); every reference verified by web search (titles, DOIs); tariff re-checked: ERO kept 2026–27 household tariffs unchanged (board decision 7 May 2026, KoSSev), so 9.05/3.88 c stands; abstract written in the report (README/context copies left for box 3). 231 tests pass, basedpyright 0 errors |
| 2026-12-05 | Math page "Step by step" expanders, done tab by tab (user reviews each before the next); Newton first. Math stays in the package (`sun.newton_steps`: per-step h, f, f′, step, error, e_{k+1}/e_k² masked below 1e−12 h; `sun.sunrise_terms`: A, B, cos h₀, exact root, C = \|f″/2f′\|; `sun.classify_root`), text/formatting in `app/steps.py` (one function per tab), collapsed by default; numbers follow the sliders. Verified: t₁ = 6 − (12/π)tan φ tan δ = 4.4837 h, ratios → C = 0.0566 h⁻¹, sunrise 05:02 / sunset 20:09 CEST on 21 Jun; the t₀ = 11.5 root −28.44 h is the sunset two days earlier (19.56 − 48), not sunrise − 24k. 235 tests pass, basedpyright 0 errors |
| 2026-12-05 | Math page step-by-step, tab 2 (Derivatives): helper `derivatives.elevation_steps` (lives next to `central_diff`, `derivatives` already imports `sun`), text `app/steps.derivatives`. Shows implicit differentiation and the arcsin route (√(1−u²) = cos α, answers "why cos α"), radians for dh/dt, sign reading, noon critical point α_max = 90° − \|φ − δ\| (70.99° / 24.12°), second-derivative test α″(12) = −B(π/12)²/cos α_max = −8.160 °/h² (numeric second difference agrees), central-difference check (Δt = 1 min, 3e−5 °/h), differential 15 min ahead (48.352° → 51.053° vs 51.034°); at noon the flat tangent is explained by the ½α″Δt² term (0.253° vs 0.255°); below-horizon note when α < 0. |
| 2026-12-05 | Math page step-by-step, tab 3 (Differences): helper `derivatives.difference_steps`, text `app/steps.differences`. Steps: why numeric (hourly data), forward and central with numbers (21 Jun, 10.5 h, 30 min: −0.8553 vs −0.1251 °/h), Taylor derivation (f″ cancels in central), error predicted from α″, α‴ (taken from the exact α′ by tiny central differences): one forward term gives −0.716, two terms −0.840 vs measured −0.855, so two terms are shown; central −0.1245 vs −0.1251; halving Δt → p = log₂(ratio) (2.19/4.02 at 30 min, 2.01/4.00 at 1 min); round-off (10⁻⁵ h best, 10⁻¹² h error 7e−3, best Δt ~ ε^{1/3}); hourly data Δt = 1 h (central 6 % vs forward 24 %, why `np.gradient`). Noon: central exact by symmetry, ratio NaN, explained. Small errors shown in scientific notation. |
| 2026-12-05 | Math page step-by-step, tab 5 (Trapezoid vs Simpson; FTC tab skipped for now at the user's request): helper `energy.rule_steps` (own weighted sums = SciPy to 1e−9, nodes table with both weight patterns), text `app/steps.rules`. Steps: grid, Riemann, trapezoid strip by hand, Simpson weights derived from ∫(p + qx + rx²) on [−h, h], first pair by hand (21 Jun, n = 6: T −229.11, S +6.96 Wh/m²); errors predicted by Euler–Maclaurin end terms (−227.44, +6.60) and checked against the textbook bounds (490.4, 14.23; exact max\|f″\|, max\|f⁽⁴⁾\| since g0 is a cosine); doubling n → 4 / 16 (Riemann 2 up to noon); hourly grid link (trapezoid −0.28 %), why the project keeps the trapezoid on cloudy data. Caveat for n < 6 (asymptotic prediction rough). LaTeX fixes: `%` escaped (comment in TeX), thousands comma as `{,}`. |
| 2026-12-05 | Math page step-by-step, tab 6 (Optimization): helpers `optimize.tilt_steps` (closed form A, B, C → tan β* = B/A = 0.5650, β* = 29.47°, E″(β*) = −R(π/180)² = −1.534 kWh/°², E_max = R + C; Newton on E′ with the exact closed-form derivatives, since the grid E″ is one-sided at 0°/90° (−0.67 → would jump to 63°); 1 % band ±9.5° from the second-order Taylor polynomial vs grid 21–39°) and `orientation.point_steps` (gradient at the slider point, H, D = 0.5016, eigenvalues, equal-loss ratio √(E_ββ/E_γγ) = 1.94, quadratic ½ΔᵀHΔ vs grid loss with a caveat far from the optimum); text `app/steps.optimization_1d/_2d`, step 2 derives the A cos β + B sin β + C shape from the POA formula, step 7 explains closed form vs Brent (cos θ < 0 clipping). `_latex` helper moved to module level (thousands `{,}`). |
| 2026-12-05 | Math page step-by-step, tab 7 (Regression + probability): helpers `model.regression_steps` (centred sums, normal equations b* = Sxy/Sxx = −0.22628, a = 31.518, SSE(b) parabola with SSE″ = 2Sxx > 0, MSE at b = 0 = var(y) = 105.51, R² 0.546 = r², test 2023 R² 0.492) and `probability.beta_steps` (MLE score equations ψ(a) − ψ(a+b) = mean ln r verified to 1e−5, ℓ drops under ±5 %, method-of-moments start, P(bad) = beta CDF = numeric integral, KS D vs 1.36/√n, bad days per month); text `app/steps.regression/beta`. Honest fit assessment: KS formally rejects even JJA at n ≈ 1,700 (D 0.045 > 0.033) while P(bad) is close (3.0 vs 3.4 %); DJF beta clearly off (29.8 vs 42.3 %), which is why the project reports counted frequencies. `_latex` thousands regex fixed for numbers with two separators (lookarounds). |
| 2026-12-05 | Math page step-by-step, tab 8 (Taylor): helper `taylor.step_numbers(date, order, half)` (derivatives at noon by repeated `np.gradient`, coefficients P⁽ᵏ⁾/k!, peak offset, sunrise/sunset, errors of order 2 and 4 within ±half, 1 % window, cos model a, b, P″/P₀ = −b(π/12)²/(a + b) vs real, remainder bound vs actual, parabola s₀ and (4/3)P₀s₀ vs trapezoid); text `app/steps.taylor_steps` (steps 1–10), tab metrics now read from the helper (no math left in the tab); `taylor` added to `common.SUMMARIES` for the 2023 ratio range (90.5 % 15 Jul … 99.7 % 12 Jan). Checked: 21 Jun ±3 h bound 1.500 % ≥ actual 1.455 %; real curve bends more than the cos model (−0.0707 vs −0.0649, Dec −0.1126 vs −0.0727, air mass); 21 Dec ±4 h order 4 worse than order 2 (1.78 vs 1.61 %, kink at sunset) → conditional text. |
| 2026-12-05 | Math page, Newton tab: start slider limited to `sun.NEWTON_T0_RANGE` = 2.5–9.5 h (was 0.5–11.5). Check over all 365 days, geometric and apparent: every start in 2.5–9.5 h gives today's sunrise in ≤ 6 iterations; outside, f′ ≈ 0 near midnight/noon makes the first step huge and Newton converges to another day's root (always a true root, |f| ≈ 1e−16). The plot's x-axis followed those far iterates (up to ±36 h, some roots off the plot at 40/90/−42 h), which looked broken. Step 10 of the step-by-step text explains the limit; tests `test_newton_start_range_finds_todays_sunrise`, app widget test at both slider ends. |
| 2026-12-05 | Math page step-by-step, tab FTC (last open tab): helper `energy.h0_steps(n)` (g₀ = I₀(A + B cos ω(t − 12)), limits from sin α = 0, antiderivative G(t) = I₀(At + (B/ω) sin ω(t − 12)) checked by G′ = g₀, FTC G(t_ss) − G(t_sr), symmetric simplification to the Duffie–Beckman closed form, `quad` check, mean/peak irradiance); text `app/steps.ftc` (steps 1–8); tab metrics from the helper (inline sunrise/quad removed). 21 Jun: 10,080.98 − (−1,559.12) = 11,640.10 Wh/m² = closed form = quad (diff < 1e−12); June/December 3.49 = day length 1.70 × mean irradiance 2.05, although I₀ is 7 % higher in December. Comparison day: 21 Dec for δ ≥ 0, 21 Jun otherwise; text branch for δ < 0, ≈ 0 (equinox), > 0. All 8 Math tabs now have step-by-step expanders. |
| 2026-12-05 | App run command: `PYTHONPATH=src uv run streamlit run app/Home.py`. Streamlit only reloads modules under the entry script's folder (`app/`) or on `PYTHONPATH`; the editable package in `src/` was neither, so a server started before `energy.h0_steps` existed kept the old `solar_gjilan.energy` while the new `app/views/math.py` called it (AttributeError). With `PYTHONPATH=src` edits to the package are picked up on rerun; otherwise restart the server after changing `src/`. |
| 2026-12-06 | M5 closed. Abstract: one master copy in `reports/report.md`, verbatim copies in README and the context doc kept equal by a test (a result change then fails in one place, not silently in three). README rewritten as the reproduction guide (step order follows file dependencies: clean tables feed every step, the JSON summaries feed the app and the report tests, figures are computed from `data/processed/` and do not need the JSON files). Tests: 253 pass, basedpyright 0 errors. |
| 2026-12-06 | M6 format: the whole presentation runs in the Streamlit app (new Presentation page, Next/Back steps) because it is more engaging and lets the audience try the math; Marp PDF slides built first as the backup and hand-in copy, with the same storyline step for step. Marp (not PowerPoint) to match HW1–HW4 and reuse `reports/figures/`; it can export .pptx if needed. Order: storyline → Marp PDF → app page → rehearsal with timer. |
| 2026-12-06 | M6 storyline approved: 12 steps / 12 min, mixed audience (professor + classmates), 6 merged math steps, Payback as the one extra with its own step (more interesting for classmates, easier math than gradient + Hessian; Direction one sentence in the tilt step), question first and household answer last, ≤ 4 sliders with planned moves. Backup slides built: one figure per slide, speaker notes as Marp `Say:` comments, small topics as grey backup slides after "Thank you". |
| 2026-12-06 | Presentation page: storyline lives as a `Step` list in `app/views/presentation.py` (text, formula, number, week; static PNG or a live function); live steps only call the package and `plots.*` like the other pages. Back/Next placed **above** the content (step 9 is taller than a 1000 px window, buttons at the bottom fell below the fold). Sidebar "Go to step" and `?step=n` resume at any step after a crash or restart. `sweep_inputs` warmed when the page opens (~3 s on step 1, before the talk) instead of live at step 9. Larger type via page-only CSS (metric values need `!important`). M4 closed. 255 tests pass, basedpyright 0 errors. |
| 2026-12-06 | Rehearsal timer in the Presentation page instead of a separate tool: the budgets live next to the steps (`Step.seconds`), the clock is an `st.fragment(run_every=1)` in the sidebar (off by default, so the audience never sees it), time per step is computed by `common.rehearsal_times` (revisits add up; unit-tested). `Say:` notes are 545 words ≈ 4:10 spoken, so the 12:00 budget leaves room for figures and sliders; checkpoints 1:30 / 6:00 / 10:15 / 12:00. 257 tests pass, basedpyright 0 errors. |
| 2026-12-06 | Q&A sheet `docs/M6_QA.md`: per step a 2–3 sentence spoken answer, a board derivation and the likely follow-up, all with the report's numbers. While writing it, the "why 30 %" answer was found to have no evidence (the report only varies the clear-sky calibration), so the threshold sensitivity was computed: 12.6 / 17.2 / 21.2 / 24.7 / 28.5 % bad days at 20–40 %. The answer now says the share depends on the threshold and is always quoted with it. The rehearsal box was split from the Q&A box; the rehearsal stays open until the student's timed runs. |
| 2026-12-06 | Day-before checklist: automatic part as `scripts/preflight.py` (files, PDF freshness, all 12 Presentation steps in AppTest with timings; exit code for READY), manual part as a ticked list in M6_PLAN step 6 (day before / 30 min before / if it fails). Preflight run without network: READY in 9 s, steps ≤ 0.6 s. F5 resets every slider to its planned start because the Presentation state is session-only. |
| 2026-12-10 | App in two languages, English (default) and Albanian: sidebar "Language / Gjuha" (`?lang=sq` opens in Albanian). Page text only, all three pages incl. the step-by-step expanders and the 12 Presentation steps; figures, numbers (English format) and the Marp slides stay English. Text as inline pairs `tr(en, sq)` (`app/i18n.py`) instead of a key dictionary, so both versions share one f-string of numbers and LaTeX. Widget values stay English (keys, cache keys, tests); shown labels via `format_func=labels(...)`, resolved during the run because AppTest calls `format_func` outside the script. Results widgets got keys so values survive a language switch. 258 tests pass (new `test_albanian_all_pages`), basedpyright 0 errors. |
| 2026-12-26 | Second report decided: Albanian, IMRaD, Word, with more context (background, related work, comparison with other studies). It does not replace `reports/report.md`/`report.pdf`. No rules or fixed deadline from the professor. Results come from the existing JSON summaries, no new computation; new sources are verified before citing. Exception to "English for report". Plan: [ACADEMIC_REPORT_PLAN.md](plans/ACADEMIC_REPORT_PLAN.md) |
| 2026-12-26 | Literature read for the academic report. Section 4.3 (comparison with other studies) stays (student). Yield agrees with the Global Solar Atlas for Gjilan (1,340 vs 1,342.5 kWh/kWp). Berisha et al. find 34.7° for Pristina, ours is 30°: mostly their lower diffuse share, 0.27 % energy difference between 30° and 35°. ERO Annual Report 2025 (p. 52) confirms all household tariffs and time windows. The official support scheme is net billing while our base case is net metering: the new report shows both (8.79 and 9.94 years discounted). |
| 2026-12-26 | Word file with title, chapter structure and literature created in the project root (`Gazmend_Halili_Potenciali_Diellor_Gjilan.docx`). Citation style of the academic report: APA 7 (student). 42 references, each cited in the structure and checked against DOI registries or the source page. Found while checking: `kossev2025tariffs` in `reports/references.bib` is dated 2025, but the article is from 1 April 2026; fixed the same day: the English report now cites the ERO Annual Report 2025 (p. 52), and its Hay & Davies pages (59–72) and Milne DOI were completed. Four weak sources (Barhdadi, Akbarov, Pianese, Rama) removed from `literature/`. |
| 2026-12-26 | Professor's main expectation (told to the student): the model/function itself, its derivative, monotonicity and all properties found through the derivative; everything else is a good plus. Decided: study one function in full, E(β), the yearly energy by tilt; it gets its own tab on the Math page instead of the Optimization tab; nothing existing is deleted. Missing so far: domain, continuity, zeros and sign, monotonicity, minimum, inflection. Plan: [FUNCTION_STUDY_PLAN.md](plans/FUNCTION_STUDY_PLAN.md); not started. |
| 2026-12-26 | Function study step 1 (notebook 03) done. It sits in `###` subsections 2.1–2.4, because the report and README cite 03 § 3–6. Concavity is now proved for the whole domain (A, B > 0), not only near the optimum. The formula's properties are proved; the hourly curve is only checked on the 1° grid, since the clip adds kinks. The old E″ upper bound −0.31 was an edge effect of applying `np.gradient` twice; second differences give −1.54 … −0.40. The report (Limitations) still says the Mean Value Theorem is not used: change it in step 2. |
| 2026-12-26 | Function study step 2 (English report) done. § 3.7 is now "Optimal tilt: a function study with the derivative" (label `sec:tilt` unchanged). It says which statements are proved (closed form) and which are checked on the 1° grid (hourly data). Named as week 7 "curve sketching", a syllabus topic nothing claimed before. The abstract got one sentence, in all three copies. `test_function_study_in_report` ties the sign table to `optimize.function_study`. |
| 2026-12-26 | Function study, app part done: tab "Function study" / "Studimi i funksionit", first of 9. Steps 2–6 of the Optimization expander were moved there, not copied; Optimization keeps Brent, Newton on E′, the 1 % band and tilt + azimuth. Values follow the formula (the proofs hold for it), with the hourly result beside it. Slider step 0.5°, because β* = 29.47° is between whole degrees. Tabs are addressed by key instead of number. Found by looking at the page, not by tests: `st.table` turned "+" into a list bullet, and the C formula was cut off. Also corrected: "β in degrees is π/180 times radians" (it is the other way round; now 1° = π/180 rad). |
| 2026-12-26 | Function study in the talk: step 7 = slide 7 shows formula, sign table and the slider; budget 2:30, talk 13:00. fig14 moved to a seventh backup slide. "Prices from news reports" corrected: the regulator confirms the tariffs, only the system cost comes from a news article. |
| 2026-12-26 | Academic report written and built. Citations stay typed (APA) instead of a `.bib` conversion, because the list was already checked. Both payback schemes are always shown (net metering 6.85, net billing 7.53 years). The tilt difference to Pristina is explained in words only; its comparison table is not in the code. Base for ERO 2024: only the 671 applications are quoted, because the report gives two different kW totals (13,560 and 13,660). |
