# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Master's course project (*Mathematics for Machine Learning*, Kadri Zeka University): estimate rooftop PV production in Gjilan, Kosovo (42.46° N, 21.47° E, Europe/Belgrade) and find the best panel orientation, using real PVGIS and Open-Meteo data. The professor grades **course math applied to a real problem** and the student's ability to explain it; he does not care whether code is written from scratch, so use ready-made libraries.

- `docs/SOLAR_PROJECT_CONTEXT.md`: full background, formulas, data sources, expected sanity values. Read before major work.
- `docs/ROADMAP.md`: milestone checklist (M0–M6 ↔ HW1–HW4, final). Tick boxes and append to its decision log when tasks or decisions land.

Status: M0–M3 done; M4 steps 1 (temperature), 2 (azimuth) and 3 (payback) done. M2: `power`, `energy`, figures 10–13, notebook `02_power_and_integrals`, `hw3_v2` slides; own yearly 6,977 kWh vs PVcalc 6,554 (+6.5 %, explained). M3: `optimize`, `model`, `probability`, figures 14–18, notebook `03_optimization_regression_probability`, `hw4_v3` slides, three `*_summary.json`. Results: best tilt 30° (6,996 kWh, +10.4 % vs flat), linear R² 0.83 on 2023, 21 % bad days (clear-sky reference calibrated by a monthly 95th-percentile envelope). M4 step 1: `temperature` (Faiman cell temperature from PVGIS T2m + WS10m), fig19, notebook `04_temperature_azimuth_payback` (§ 1–9), `temperature_summary.json`, plan `docs/plans/M4_PLAN.md`; 35°: 6,700 kWh free-standing (−4.0 %), 6,478 roof (−7.1 %), vs PVcalc +2.2 %; tilt still 30°. M4 step 2: `orientation` (tilt × azimuth grid, L-BFGS-B, `scipy.differentiate` gradient/Hessian, Taylor, roof table), fig20, notebook 04 Part B (§ 10–16), `orientation_summary.json` (E grids per mounting for the app); best 30.2°/179.6° (south). M4 step 3: `payback` (time-of-use value from hourly data, geometric-series payback, Newton, NPV/IRR/LCOE, scenarios, roof values), fig21, notebook 04 Part C (§ 17–24), `payback_summary.json`; 9.66 c/kWh, simple 6.85 yr, discounted 8.79 yr. Next: two-page Streamlit app; reuse the JSON grids/tables, `payback` functions, `optimize.monthly_kwh(mounting=…)`. Daily table: use `complete` days for statistics; 9 full-gap days have NaN energy.

## Commands

Environment is managed with `uv` (Python 3.13 pinned; 3.14 avoided for package compatibility).

```bash
uv sync                                          # install deps
uv run python -m solar_gjilan.download           # fetch + cache raw data (skips existing; --force, --only pvgis|openmeteo)
uv run python -m solar_gjilan.clean              # build data/processed/ (hourly, daily, quality_report.json), offline
uv run python -m solar_gjilan.energy             # M2 numbers → data/processed/energy_summary.json, offline
uv run python -m solar_gjilan.optimize           # M3 tilt → optimize_summary.json (also model, probability → *_summary.json)
uv run python -m solar_gjilan.temperature        # M4 temperature derating → temperature_summary.json
uv run python -m solar_gjilan.orientation        # M4 tilt + azimuth → orientation_summary.json (~60 s)
uv run python -m solar_gjilan.payback            # M4 payback → payback_summary.json (~5 s)
uv run python scripts/make_figures.py            # regenerate reports/figures/*.png
uv run pytest                                    # all tests (offline, use tests/fixtures/)
uvx basedpyright --pythonpath .venv/bin/python   # type check, must stay at 0 errors (pandas-stubs is a dev dep)
uv run pytest tests/test_data.py::test_load_pvcalc   # single test
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/00_first_look.ipynb   # re-run a notebook
npx @marp-team/marp-cli --no-stdin reports/slides/hw1_idea.md --html -o reports/slides/hw1_idea.html  # slides
```

## Architecture

Package `src/solar_gjilan/` (src layout, installed editable by `uv sync`); notebooks in `notebooks/` (one per milestone) only call into it. Figures go through `plots.py` (fixed palette, `apply_style`, `save`) so script, notebook and slides share identical PNGs.

Existing: `config` (all constants/paths/endpoints) → `download` (cache API responses to `data/raw/` as JSON + flat CSV) → `data` (raw loaders return UTC-indexed DataFrames; `daily_energy`, `sunniest_day`, `quick_summary`) → `sun` (pvlib sun position, Newton sunrise) → `clean` (align, checks, gap flag/fill, daily table, quality report; `load_hourly`/`load_daily` are the entry point for all later milestones) → `derivatives` (forward/central differences, dα/dt error study, dP/dt ramps) → `power` (sun/normal vectors, cos θ = S Nᵀ, isotropic POA via `poa_arrays` which broadcasts over tilt/azimuth arrays for M3/M4, `pv_power` = `pvwatts_dc`, 25 °C by default or `temp_cell`, Ineichen `clearsky`) → `energy` (exact H0/FTC, rule error studies, `daily_kwh` with the `build_daily` rules, `yearly_kwh`, `clearsky_daily_kwh`, `hour_weights` (complete-day-mean yearly kWh as wᵀP), validation, CLI) → `optimize` (E(β) sweep, Brent, closed form A cos β + B sin β + C, months/seasons) → `model` (`daily_dataset` shared with probability, least squares, random forest, ablation, leave-one-year-out) → `probability` (clear-sky envelope, P(bad) per month, beta MLE, Markov chain, streaks) → `temperature` (Faiman `cell_temperature`, `faiman_partials`, `hourly_frame`, model/γ sensitivity, exact climate differential, PVGIS seasonal validation, E(β) per mounting; `optimize.monthly_kwh(mounting=…)` uses it) → `orientation` (E(β, γ) via `optimize.monthly_kwh` on `optimize.active_rows`, `best` with L-BFGS-B + `scipy.differentiate`, `optimize.closed_form_2d`, bands, roof table, Taylor/differentials) → `payback` (KESCO day/night windows → price per hour, money sweep = `optimize.monthly_kwh` with weights w·price, `Economics`, closed-form/Newton/cash-flow payback, NPV, IRR, LCOE, scenarios, roof values) → `plots`.

Planned: Final version adds a two-page Streamlit app in `app/` (Results + Math pages, see ROADMAP M4) that only calls the package.

Defaults: 5 kWp system, 14 % losses, south-facing, albedo ρ for ground reflection, γ = −0.4 %/°C (`config.GAMMA_PDC`). Economics (`config`): day/night 9.05/3.88 c excl. 8 % VAT, €860/kWp, d 0.5 %/yr, r 5 %, 25 yr, net metering.

Cached files: `data/raw/pvgis/input/hourly_horizontal_2005_2023.csv` (input), `data/raw/pvgis/reference/{hourly_tilt35_2005_2023.csv,pvcalc_optimal.json}` (reference answers, only for validation), `data/raw/openmeteo/era5_hourly_2005_2023.csv`; each CSV has a `.meta.json` (request + API units). Roles (input vs reference) and column units: `data/README.md`. 166,536 hourly rows each, no gaps. Paths come only from `download.pvgis_hourly_path/pvcalc_path/openmeteo_path`.

## Rules specific to this project

- **Use existing libraries instead of re-implementing** (pvlib, SciPy, sklearn, pandas). Write own code only when no library function exists or the glue is project-specific. The student must understand and be able to explain each formula/method used (e.g. what Cooper and Spencer are, how Newton works), but the professor does not require from-scratch code (student, 2026-11-05).
- **Never call APIs in loops.** Download once, cache in `data/raw/`; everything after must run offline.
- Vectorize with NumPy broadcasting (tilt sweep = angles × timesteps in one array op).
- Each notebook section labels the syllabus week it maps to and shows formula → code → result → interpretation; explanations double as study material for the written calculus test.
- English for code, notebook, report, slides.
- Do not run git commands; the user manages the repo.
- Notebooks must set `metadata.kernelspec.name = "solar_energy_potential_in_gjilan"` (user kernel pointing to this `.venv`). The user runs notebooks in Neovim (jupytext + molten), which starts the kernel named in the metadata; `python3` there is the Neovim venv without project deps.

## Data gotchas

- PVGIS (SARAH3, 2005–2023) timestamps are **UTC** and stamped at `HH:10`. Open-Meteo ERA5 (`timezone=GMT`) is on the full hour, radiation = mean of the preceding hour, and snaps to grid point 42.5 N / 21.5 E. Align on a UTC index before joining.
- PVGIS columns are renamed in `data.PVGIS_COLUMNS`; `sun_height` (H_sun) is a free reference for our own sun-elevation code; `reconstructed` (Int) is all 0.
- **PVGIS zero-filled gaps:** 437 daylight hours (14 full days + scattered hours) have all radiation, P and `sun_height` = 0 while the sun is up — missing satellite data, not flagged by `Int`. Detect via computed elevation > 5° with `sun_height == 0` (lower thresholds catch ordinary low-sun hours that PVGIS reports as 0); never treat as real 0 kWh days. Details in `data/README.md`.
- UTC→local shifts 31 Dec 23:10 into the next year; `daily_energy` drops local days with < 23 hours. Divide yearly sums by 19, not by the number of distinct years.
- PVGIS `seriescalc` with `components=1` returns irradiance **on the requested plane**. Download horizontal (`angle=0`) and do the transposition ourselves; download a 35° series and `PVcalc` only for validation.
- Formulas use **solar time**; converting to clock time needs longitude correction (−25.9 min vs 15° E meridian) and the equation of time. Solar noon ≈ 11:34 CET.
- `sin α = 0` gives geometric sunrise; published times use −0.833°. State which is used.
- Open-Meteo instantaneous variables (temperature, wind, humidity, cloud) are stamped at the hour, so after the −1 h radiation alignment they sit 50 min after the PVGIS HH:10 sample. Use PVGIS `t2m_pvgis`/`ws10m_pvgis` for hourly temperature work.
- Regression features must **exclude radiation** (target leakage). Split by time: train 2005–2022, test 2023.
- Bad day = daily kWh < 30 % of clear-sky kWh for that date, using the calibrated clear sky (`probability.calibrate`); the raw Ineichen reference is too hazy.
- PVGIS output is satellite-modelled, not metered; mention in limitations.

## Sanity checks (use as test expectations)

- Noon elevation ≈ 71.0° (21 Jun), ≈ 24.1° (21 Dec)
- Sunrise 21 Jun ≈ 4.44 h solar time; Newton from t₀ = 6 converges in 3–4 iterations
- Clear June day, 5 kWp at 35° ≈ 33 kWh
- Optimal tilt, real data (isotropic): 30° (+10.4 % vs flat); Hay-Davies 33°; PVcalc 35°. Clear-sky year: 39°, +23 % (the old ~34°/+19 % was a simplified estimate)
- Bad day = kWh < 30 % of the calibrated clear sky (monthly 95th-percentile envelope): P(bad) ≈ 21 %
- Temperature (35°, Faiman, PVGIS T2m/WS10m): 6,700 kWh free-standing (−3.97 %), 6,478 roof (−7.15 %); residual PVGIS loss per month −5.6 … −6.8 %; +1 °C → −27.9 kWh; best tilt 30°
- Orientation (free-standing): optimum 30.2° / 179.6° (6,716 kWh), closed form 29.5° / 180.0°, Hessian ≈ diag(−1.37, −0.37) kWh/°²; E/W at best tilt (flat) −8.9 %; SE/SW best tilt 24°, −4 %
- Payback (5 kWp roof-mounted, 30° S, €860/kWp): 6,493 kWh, 2.0 % in low-tariff hours, 9.66 c/kWh, €627/yr; simple 6.85 yr, degradation 6.96, discounted (5 %) 8.79; NPV €4,135, IRR 13.6 %, LCOE 4.93 c
