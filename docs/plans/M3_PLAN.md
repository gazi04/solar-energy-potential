# M3 Plan — Optimization, regression, probability (HW4 / v3.0)

> Status: **done (2026-11-28)**.
>
> **Results:** best tilt **30°** (6,996 kWh/yr, +10.4 % vs flat, 21–39° within 1 %; closed form 29.5°); linear regression R² **0.83**, RMSE 4.0 kWh on 2023 (random forest 0.84 / 3.9, overfits); bad days **21 %** of all days (Jan 47 %, Jul 2 %), winter P(bad | bad) 0.54, longest winter streak median 8.5 days, max 14. 100 tests pass; basedpyright 0 errors; M1/M2 processed files byte-identical.
> **Findings for later:** winter clearness is bimodal (beta fails there); streaks have a heavier tail than a first-order Markov chain.
> v3 after three rounds (draft → own review → independent critique + re-measurement → final own pass). Roadmap: [ROADMAP.md § M3](../ROADMAP.md). Previous milestone: [M2_PLAN.md](M2_PLAN.md).

## Context

M0–M2 are done. There are cleaned hourly/daily tables (`clean.load_hourly/load_daily`), our own isotropic POA and power (`power.py`), and daily/yearly kWh validated against PVGIS (`energy.py`: 6,977 kWh/yr at 35°). M3 answers the rest of the main question:
- **Which tilt** gives the most energy, and why?
- **How well does weather predict** daily output?
- **How often are there bad days**, and how long do bad streaks last?

The open M2 point (clear-sky reference ~10–15 % low on the clearest days) is fixed first.

Course math:
- Optimization with the derivative, critical points, concavity (weeks 4–7).
- Least squares / linear regression and random forest (first-lecture topics, linear algebra).
- Probability: histogram, MLE fit, conditional probability, Markov chain runs (first-lecture topic).

### Facts measured during planning (read-only scripts on the real data)
| Check | Result |
|---|---|
| Tilt sweep β = 0…90° (1°), 166,535 h × 91 via `power.poa_arrays` | 0.2 s, ~800 MB peak |
| Complete-day-mean yearly kWh as hour weights w (day weight = days_in_month / n_complete(year, month) / 19) | wᵀ P(35°) = **6,976.79** = M2 headline exactly |
| Optimum, real data, isotropic | **30°**, 6,996 kWh. Flat 6,338 → **+10.4 %**. 35° = 6,977 (−0.3 %) |
| Flat top | within 1 % of max: 21–39°; within 2 %: 17–43° |
| `minimize_scalar` bounded | 30.05°, 8 evaluations |
| Closed form without the cos θ clip, tan β* = B/A | 29.5° (clip active on 7.7 % of sun-up hours at 30°) |
| Numeric E''(β), 0–90° | all < 0 (−1.53 … −0.31 kWh/deg²) |
| Hay-Davies optimum; PVcalc | 33° (E(35) = 99.9 % of max); PVcalc 35° (anisotropic + horizon) |
| Clear-sky optimum, 2023 (hourly HH:10 = 5 min) | **39°, +23 % vs flat** (CLAUDE.md said ~34°, +19 %: a simplified estimate) |
| Optimum per month | Jan 59, Feb 51, Mar 38, Apr 23, May 13, Jun 8, Jul 10, Aug 22, Sep 34, Oct 49, Nov 58, Dec 61 |
| Re-tilting vs fixed 30° | monthly +3.7 %; two seasons (Apr–Sep 18°, Oct–Mar 51°) +2.9 % |
| measured / Ineichen clear sky, complete days | > 1 on 18.3 %, q99 1.107, max 1.18. Hourly GHI ratio > 1 on 13 % of bright hours → reference too hazy (Linke climatology), not transposition |
| ERA5 cloud < 10 % days (973) | median ratio by month 0.96 (Jan) … 1.09 (Feb). One global factor (1.023) still leaves 13.5 % > 1 |
| Per-month q95 envelope, interpolated mid-month | > 1 on 5.0 %, max 1.115; P(bad) **21.2 %** (raw 19.8; q0.90 20.5; q0.98 21.7 → ±1 pp) |
| P(bad) per month | Jan ~48 %, Dec ~44 %, Jun 4 %, Jul 2 % |
| Beta (MLE) fit of calibrated ratio per season | KS D: DJF 0.14, MAM 0.06, JJA 0.045, SON 0.045. DJF F(0.3) = 0.30 vs empirical 0.42. A fixed scale of 1.2 does not fix DJF (0.32) and worsens JJA → real winter bimodality, not a clip artefact |
| Markov chain, bad days | all year p11 = 0.49, p01 = 0.14, stationary 0.211 = P(bad) ✓. Oct–Mar p11 0.54 / p01 0.24 (P 0.34); Apr–Sep 0.27 / 0.07 |
| Longest bad run per winter (Oct–Mar, 2005/06–2022/23) | median 8.5 days, max 14 (2011/12) |
| Regression ablation (test 2023 / leave-one-year-out RMSE over 2005–22) | climatology R² 0.43 / 7.5. cloud 0.49 / 6.0–7.8. + clear 0.78 / 4.9–5.9. + temp, rh 0.79 / 4.2–5.0. **all 7 features 0.83, RMSE 4.0 / 3.9–4.8**. clear × cloud interaction: no gain. RF 0.84 / 3.9 (train 0.93) |
| `np.linalg.lstsq` / normal equations vs sklearn | 3e-14 / 2e-12; cond(X) ≈ 2,000 |

---

## Decisions

| # | Topic | Choice | Why |
|---|---|---|---|
| F1 | E(β) | Yearly kWh E(β) = wᵀ P(β). w = hour weights that reproduce M2's complete-day-mean rule (new `energy.hour_weights`). P = `power.pv_power(poa_arrays(..., tilt=β))`. One sweep for all tilts | the curve passes through M2's 6,977 at 35°; linear algebra again (matrix-vector product); M4 reuses it for (β, γ) |
| F2 | Optimizer | Grid (0–90°, 1°) for the plot. `scipy.optimize.minimize_scalar(method="bounded")` (Brent: golden-section bracketing + parabolic steps) on −E, with the cheap one-tilt E(β) as objective. Tolerance stated: the top is flat, so ±0.5° does not matter | library-first; the grid is the honest primary method, Brent a cross-check |
| F3 | Analytic view | South-facing: cos θ = sin α cos β + cos α sin β cos(A − A_p). Unclipped, E(β) = A cos β + B sin β + C with A = Σ w k (bhi + dhi/2 − ρ ghi/2), B = Σ w k · DNI cos α cos(A − A_p), C = Σ w k (dhi/2 + ρ ghi/2), k = P_peak(1 − L)/1000. Amplitude form E = R cos(β − β*) + C, R = √(A² + B²), tan β* = B/A → E' = −R sin(β − β*) = 0 at β*, E'' = −(E − C) < 0 (concave). **Concavity is proven for the unclipped model only** (clip = max(0, ·) breaks it); the real E is checked numerically (`np.gradient`, E'' < 0 on the grid) | the professor's calculus; easy to defend in one line; explains 29.5° vs 30° |
| F4 | Headline + sky model | Isotropic (M2 E2) → 30°. Comparison rows only: Hay-Davies 33°, PVcalc 35°, clear sky 39°. Practical answer: "30–35°; anything 21–39° is within 1 %". Why below the 42° latitude: energy is summer-weighted and diffuse light favours flatter panels | one model through the whole project; extras as table rows, not sections |
| F5 | Per month / season | Monthly optimum table; monthly and two-season re-tilt gains as one table | ROADMAP item; small |
| F6 | Clear-sky reference fix | k_m = 95th percentile of measured / clear on complete days of month m, placed at mid-month, periodic linear interpolation over the day of year (`np.interp(..., period=365)`). clear_cal = clear × k(doy). Definition stated honestly: "bad = below 30 % of a typical clear day *for that month*". Defence: q sensitivity table (±1 pp), plus independent evidence from ERA5-clear days (same monthly pattern; January haze/inversion) | fixes the M2 open point without tuning to the answer; no month-boundary jumps |
| F7 | Bad day + system | complete days only; kWh(35°) < 0.30 · clear_cal. Regression and probability use the M2 reference system 35° (one sentence in the notebook and slides: 30° changes kWh by 0.3 %) | consistency with M2 validation |
| F8 | Regression data | `model.daily_dataset`: complete days (6,913); target = own daily kWh 35°. Features: ERA5 daylight means of cloud, temperature, humidity, wind (`load_daily`), sin/cos of day of year, **raw** clear-sky kWh. Never radiation (`ghi|bhi|dhi|poa|p_w|e_kwh|e35|h_kwh|kt|sun_height`), never clear_cal (k_m uses 2023). Wind is beyond the ROADMAP list; this is stated. Temperature is partly a sunshine proxy: it stays in (all features are forecastable weather) and the ablation shows what it adds | no leakage; defensible orally |
| F9 | Models | Ablation ladder: climatology → cloud only (simple regression, slope = cov/var) → + clear → + temp, rh → all 7. `LinearRegression` + `np.linalg.lstsq` + normal equations (XᵀX)β = Xᵀy check. `RandomForestRegressor(n_estimators=300, min_samples_leaf=5, random_state=0)`, untuned (no peeking at 2023). Train 2005–22, test 2023: R², RMSE, plus a leave-one-year-out RMSE range (2005–22) because one test year is noisy. Residuals vs predicted and over 2023. Interaction tried, one row ("linear in parameters, not features"; no gain) | answers "what does each feature add"; robust to one-year noise |
| F10 | Distribution | Histograms of daily kWh per season (DJF/MAM/JJA/SON by month). Beta by MLE (`scipy.stats.beta.fit`, floc 0, fscale 1; "maximise Σ log f(x; a, b)") on the calibrated ratio clipped to [0.001, 0.999] (~5 % above 1, stated). Report **KS D only** as a distance (no p-values: parameters fitted on the same data, dependent days). CDF overlay as the visual argument. Finding: beta fits MAM/JJA/SON (D ≤ 0.06) but misses the bimodal winter (0.30 vs 0.42), with the scale-1.2 check noted | honest statistics; empirical P(bad) is the headline |
| F11 | P(bad) + runs | P(bad) per month = empirical frequency, with year-to-year spread (min–max of 19 per-year values) as the uncertainty. Conditional P(bad \| yesterday bad/good) → **two-state first-order Markov chain**, fitted separately for Oct–Mar and Apr–Sep. Stationary π = p01 / (p01 + 1 − p11) checked against P(bad). Run law P(run ≥ k) = p11^(k−1) vs empirical vs the i.i.d. model (p = P(bad)). Incomplete days break a run (slightly conservative). Longest run per winter (18 full winters) → battery hint | proper model name; dependence made visible; winter is the battery case |
| F12 | Outputs | One JSON per CLI module, as in M2: `optimize_summary.json`, `model_summary.json`, `probability_summary.json`. Optimize keeps the 91-value grid **and (A, B, C) per month and per year** for the Streamlit Math page (E(β) live with tangent, no 800 MB sweep; M4 splits B into cos γ / sin γ parts) | M4 app reads JSON |
| F13 | Docs | CLAUDE.md sanity "optimal tilt low-to-mid 30s, +19 % (clear-sky)" → measured values (30°, +10.4 % real; 33° Hay-Davies; 39°, +23 % clear sky). Architecture: `optimize`, `model`, `probability`. Decision-log rows F1–F13 | keep docs true |

---

## Files

```
src/solar_gjilan/energy.py       EDIT  hour_weights(hourly, complete) -> ndarray (generic; reused by optimize + M4)
src/solar_gjilan/optimize.py     NEW   sweep, yearly_kwh_at, best_tilt (grid + Brent), closed_form ABC, derivatives, monthly, sky-model rows, CLI
src/solar_gjilan/model.py        NEW   daily_dataset, FEATURES, ablation, fit_linear (+lstsq/normal eq), fit_rf, loyo_rmse, CLI
src/solar_gjilan/probability.py  NEW   clearsky_factor (k_m, interp), bad_days, p_bad_by_month, beta_fits, markov, runs, CLI
src/solar_gjilan/plots.py        EDIT  fig14–fig18
scripts/make_figures.py          EDIT  add M3 figures
tests/test_optimize.py, tests/test_model.py, tests/test_probability.py   NEW
notebooks/03_optimization_regression_probability.ipynb                  NEW (kernelspec solar_energy_potential_in_gjilan)
data/processed/{optimize,model,probability}_summary.json                 NEW
reports/slides/hw4_v3.md → .html, .pdf                                   NEW
docs/plans/M3_PLAN.md, docs/ROADMAP.md, CLAUDE.md, README.md, data/README.md   EDIT
```

Reused: `power.poa_arrays/sun_angles/pv_power/clearsky/poa_model`, `energy.model_frame/daily_kwh/yearly_kwh/clearsky_daily_kwh/_jsonable`, `clean.load_hourly/load_daily/run_lengths`, `data.to_local/time_index/load_pvcalc`, `plots.apply_style/save/SERIES`. `clean.py` and the processed hourly/daily tables are not touched.

## Figures
- `fig14_tilt_optimization`: (a) E(β) real data with optimum, 35°, flat, 1 % band, closed-form curve; (b) E′ and E″; (c) optimum per month.
- `fig15_regression`: (a) predicted vs actual 2023, linear and RF; (b) residuals vs predicted; (c) ablation RMSE bars with the leave-one-year-out range.
- `fig16_clearsky_reference`: measured / clear vs day of year, raw and calibrated, k(doy) curve.
- `fig17_daily_distribution`: (a) daily kWh histograms per season; (b) calibrated ratio histogram + beta pdf (DJF, JJA) or CDF overlay.
- `fig18_bad_days`: (a) P(bad) per month with the year spread; (b) run-length survival, log y: empirical vs Markov vs i.i.d.

## Tests (offline: synthetic + 48 h fixtures; never data/processed)
- Closed form: synthetic sun positions with no clip active. The grid optimum equals atan(B/A) within 0.5°. On the unclipped model, E'' = −(E − C) (1e-6 relative); this holds exactly per tilt.
- `hour_weights` · p_w on the cleaned fixture = `energy.yearly_kwh` complete_day_mean (1e-9).
- Fixture 22 Jun: flat yearly-weighted E at β=0 matches the ghi-based value; `minimize_scalar` = grid within 1°; restrict to β ≤ 20° checks where the morning clip is off, or synthetic only.
- Clear-sky optimum 2023 (pvlib only, offline): 39 ± 2°, gain 23 ± 2 %.
- Regression: synthetic y = Xβ + ε recovers β (lstsq = sklearn = normal equations); `FEATURES` contains no radiation pattern and no `clear_cal`; train years ≤ 2022 and test = 2023 only (synthetic frame).
- Probability: envelope gives share > 1 ≈ 1 − q per month on synthetic data; interpolation is periodic (Dec 31 → Jan 1 continuous). Beta fit recovers synthetic a, b (n = 5,000, 5 %). A simulated Markov chain with p11 = 0.5, p01 = 0.15 recovers both within 3 SE and the stationary formula. Run lengths are correct on a hand-made series.

## Notebook `03_optimization_regression_probability.ipynb`
Each section has a week label and follows formula → code → result → interpretation. Built with nbformat, run with nbconvert.
1. Optimal tilt: sweep, grid + Brent (wk 6–7, max/min).
2. Analytic view: A cos β + B sin β + C → R cos(β − β*) + C, E' = 0, E'' = −(E − C); the clip (wk 4–6).
3. Practical answer: per month / season, sky-model rows, why 30° < latitude.
4. Clear-sky reference fix (bridge from M2).
5. Regression: dataset, leakage rules, simple → multiple least squares, normal equations, ablation, RF, leave-one-year-out, residuals.
6. Probability: histograms, beta/MLE, KS distance, P(bad) per month, Markov chain, runs, battery hint.
7. Limitations: modelled data, isotropic, one test year, dependent days, envelope definition.
8. Oral-defence one-liners: 30° vs 42°, 29.5 vs 30, MLE, RF overfit, k(doy) interpolation.

## Slides `hw4_v3.md`
Marp, style of `hw3_v2.md`, ~9 slides: what's new → E(β) + calculus → practical tilt → clear-sky fix → regression ladder → residuals/RF → bad days per month → streaks/Markov → summary + next (M4). Render HTML and PDF (`CHROME_PATH=/usr/bin/brave`), render each slide to PNG and inspect it.

## Docs
- `docs/plans/M3_PLAN.md` = this plan with results.
- ROADMAP: tick boxes; decision-log rows (F1–F13; departures: k_m envelope, Markov chain, ablation + LOYO, CLAUDE sanity corrected).
- CLAUDE.md: status, commands, architecture, sanity values.
- README and data/README: new JSON files and figures.
- No git commands.

## Verification
```bash
sha256sum data/processed/{hourly,daily}_2005_2023.csv data/processed/quality_report.json data/processed/energy_summary.json   # before == after
uv run python -m solar_gjilan.optimize      # 30°, ~6,996 kWh, +10.4 % vs flat
uv run python -m solar_gjilan.model         # linear R² ≈ 0.83, RF ≈ 0.84
uv run python -m solar_gjilan.probability   # P(bad) ≈ 21 %, winter p11 ≈ 0.54
uv run pytest                               # 79 old + new, all pass
uvx basedpyright --pythonpath .venv/bin/python   # 0 errors
uv run python scripts/make_figures.py       # fig01–18; inspect fig14–18 visually
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/03_optimization_regression_probability.ipynb
npx @marp-team/marp-cli --no-stdin reports/slides/hw4_v3.md --html -o reports/slides/hw4_v3.html   # + PDF + per-slide PNG check
```

## Review log
- **Round 1 (own):**
  - k_m interpolated (no 10 % month-boundary jump).
  - MLE named.
  - Winter season defined; 35° choice stated.
  - E(β) data stored for the app; CLAUDE sanity values corrected; notebook layout added.
- **Round 2 (independent critique, 14 items, all adopted after re-measuring):**
  - Closed form written out with the amplitude form and E'' = −(E − C); concavity scoped to the unclipped model.
  - Brent framed as a cross-check.
  - Beta: scale-1.2 test showed the winter miss is real; KS D only, no p-values.
  - Runs: named a Markov chain, split by season, with stationary check and i.i.d. comparison.
  - Envelope definition stated honestly.
  - Regression: ablation ladder, leave-one-year-out range, interaction tried (no gain).
  - App gets (A, B, C); tests per the suggestions.
  - Hay-Davies / clear-sky / re-tilt reduced to table rows.
- **Round 3 (own, final):** checked against the ROADMAP § M3 list; every item is covered:
  - vectorized E(β)
  - grid + `minimize_scalar`
  - dE/dβ, E''
  - gain vs flat
  - per month / season
  - LinearRegression + lstsq + RF
  - time split, R², RMSE, residuals
  - histograms, fitted distribution, clear-sky fix, P(bad) per month, runs

  Kept three modules (one course topic each, matching notebook sections) and three JSONs (M2 pattern). Wilson intervals dropped in favour of the year spread (dependence makes binomial intervals too narrow).
