# M2 Plan — Power + integrals (HW3 / v2.0)

> Status: **done (2026-11-27)**. Roadmap entry: [ROADMAP.md § M2](../ROADMAP.md). Previous milestone: [M1_PLAN.md](M1_PLAN.md).
>
> **Results:** own POA 1,619 kWh/m²/yr (PVGIS −4.0 %); yearly energy **6,977 kWh** (PVcalc 6,554, **+6.5 %**, explained by the waterfall in fig13); clear June day 32.7 kWh; error orders 1.01 / 2.00 / 4.00 on the exact case; 79 tests pass; basedpyright 0 errors; `data/processed/` hourly/daily/quality files byte-identical.
> **Open point for M3:** measured/clear-sky ratio > 1 on 18 % of complete days (max 1.18): the Ineichen + Linke climatology reference is ~10–15 % below PVGIS's clearest days. Check before computing bad-day probabilities.

> v3 after two review rounds (own review, then an independent critique). The changes from each round are listed at the end.

## Context

M0 and M1 are done: cleaned hourly and daily tables are in `data/processed/` (`clean.load_hourly/load_daily`), sun geometry is in `sun.py`, and derivatives are in `derivatives.py`. M2 answers the first part of the main question: **how many kWh would a 5 kWp, 35°, south-facing system in Gjilan produce?**

Pipeline: the PVGIS **horizontal** irradiance (ghi, bhi, dhi) is the input. The dot product gives the angle between the sun and the panel. Isotropic transposition gives the irradiance on the panel (POA). Power is P = P_peak·POA/1000·(1−losses), and integration gives kWh per day and per year. The results are validated against PVGIS's 35° hourly series, PVcalc H(i)_y = 1,680.9 kWh/m², and PVcalc E_y = 6,554 kWh.

Course math covered:
- vectors and the dot product (linear algebra, first-lecture topic)
- antiderivative and Fundamental Theorem, numerical integration: trapezoid, Simpson, error order (syllabus weeks 8–9)

### Facts measured during planning (read-only scripts on the real data)
| Check | Result |
|---|---|
| Own isotropic POA at 35° vs PVGIS `poa35`, all valid hours | 1,618.7 vs 1,685.8 kWh/m²/yr → **−4.0 %**, RMSE 25 W/m², r 0.9995 |
| Same with pvlib Hay-Davies (Reindl, Perez) | −1.05 % (−0.75 %, +0.95 %): PVGIS uses an anisotropic sky, and isotropic misses circumsolar light |
| Single days 2023 (own vs PVGIS daily POA) | 21 Jun −1.1 %, 22 Jun −1.0 %, 21 Mar −2.3 %, **21 Dec −8.8 %** (the isotropic error grows at low sun) |
| Albedo 0.15 / 0.20 / 0.25 | 1,612 / 1,619 / 1,625 kWh/m² (±0.4 %) |
| Beam below 2° elevation | none in the data (sum identical for thresholds 0/1/2°), so bhi/sin α cannot blow up |
| PVGIS power ratio P35 / (5·POA/1000) | 0.772, against our 0.86. PVcalc losses: AOI −2.81 %, temperature/low irradiance −7.64 %, spectral +1.01 % (mounting "free-standing", azimuth −1°) |
| Expected own yearly kWh | 5·1,618.7·0.86 ≈ **6,960 → +6 % vs PVcalc** (inside the 5–10 % target, explained by a waterfall) |
| Clear June day (21 Jun 2023), Ineichen, 35°, 0.86 | **32.71 kWh** (≈ 33 ✓). Flat: 35.5 (flat wins in summer); 21 Dec: 18.4 at 35° vs 8.7 flat |
| Exact ∫ I0·sin α dt from sunrise to sunset vs numeric | trapezoid slope **1.99**, Simpson **3.99**; left Riemann = trapezoid because f = 0 at both ends |
| Clear-sky *power* curve | orders not clean: kinks at sunrise and where cos θ = 0 (sun behind the panel on June mornings); errors < 0.05 % |
| Hourly real data | Riemann = trapezoid **exactly** (night ends are 0); Simpson moves single days by up to 2.2 kWh (weight noise on non-smooth data, even/odd point count), the yearly total by −0.015 % |
| pvlib parts with tilt shape (91, 1) × 166,535 h | broadcast in 1.2 s |
| `lookup_linke_turbidity` | offline (bundled), T_L ≈ 3.6 in June |

---

## Decisions

| # | Topic | Choice | Why |
|---|---|---|---|
| E1 | cos θ | **Own dot product as a matrix product**: S (N×3 sun unit vectors, E/N/U) · Nᵀ (panel normals, k×3) → cos θ (N×k), clipped at 0; checked against `pvlib.irradiance.aoi` | the course's linear algebra, named in the roadmap. One matrix product gives every tilt at once (M3) and later the (β, γ) grid (M4); memory stays low (~120 MB vs ~360 MB for broadcast-multiply-sum) |
| E2 | Transposition | **Isotropic** (Liu & Jordan 1963), the ROADMAP formula: `POA = bhi·cosθ/sinα + dhi·(1+cosβ)/2 + ghi·ρ·(1−cosβ)/2`. Sky and ground terms come from `pvlib.irradiance.isotropic` and `get_ground_diffuse`; the beam term uses our cos θ. Check: `get_total_irradiance(model="isotropic")` to 1e-6. **Hay-Davies** (one line: anisotropy index A = DNI/I0) is the only extra model, shown as the explanation of the −4 %. Perez appears as one table row at most | decided 2026-10-31; the student can explain every term |
| E3 | Beam on the panel | DNI = bhi / sin α where α > 0, else 0; then `.where(ghi.notna())`, so NaN means data gap only (182 h) | ROADMAP formula; no blow-up in this data (see facts); M1 gap logic kept |
| E4 | Sun angles | `sun.sun_position` at the PVGIS stamp HH:10, **geometric** elevation and SPA azimuth. PVGIS values are treated as **instantaneous samples at HH:10** (as in M1: the PVGIS `sun_height` fits best at HH:10) | consistent with `clean.add_geometry`; this sampling view is what makes trapezoid the right rule |
| E5 | Power | `pvlib.pvsystem.pvwatts_dc(poa, temp_cell=25, pdc0=5000, gamma_pdc=-0.004)·(1 − 0.14)`; at 25 °C this is exactly P_peak·POA/1000·(1−losses) | library-first; M4 only has to pass the real cell temperature |
| E6 | Albedo ρ | **0.2** (`config.ALBEDO`), ±0.05 sensitivity | ±0.4 % of POA |
| E7 | Clear sky | `pvlib.clearsky.ineichen(apparent_zenith, airmass, linke_turbidity, altitude=515, dni_extra)` with our own SPA output at the same stamps; Linke from `lookup_linke_turbidity`. Airmass uses the apparent zenith (as the model expects); POA geometry uses the geometric zenith. Written in the docstring and the decision log | one convention, controlled inputs; no hidden `Location` defaults |
| E8 | Integration-order proof | **Exact case** (FTC): H0 = (24/π)·I0·(cos φ cos δ sin ω_s + ω_s sin φ sin δ) Wh/m², ω_s in radians, δ (Spencer) and I0 constant over the day (Duffie & Beckman eq. 1.10.3). Numeric integrand = I0·`sun.horizon_f` (same δ, same I0) on `linspace(sunrise, sunset, n+1)`, **n even**. Two intervals: [sunrise, sunset] (Riemann = trapezoid, both O(h²)) and [sunrise, solar noon] (nonzero end → Riemann O(h), trapezoid O(h²), Simpson O(h⁴)). Orders fitted only on steps above roundoff | FTC + numerical integration in one example; also shows *why* Riemann looked second-order |
| E9 | Rule for daily kWh on hourly data | **trapezoid** (= hourly sum, since the night ends are 0) is the headline. Simpson is shown only as a comparison, with the reason it is not better here (non-smooth hourly samples) | honest; matches the M1 numbers |
| E10 | Clear-sky study at round steps (ROADMAP 60/30/15/5 min vs 1-min reference) | kept as the "real curve" case: the orders degrade because of the kinks, and the size of the error is reported | follows the ROADMAP; the order proof itself moves to E8 (recorded in the decision log) |
| E11 | Daily / yearly | `energy.daily_kwh` copies the `build_daily` rules exactly (HH:00 key → local day, NaN counted as 0, `size() ≥ 23`, NaN on no-data days); `complete` taken from `load_daily`. Yearly = same three ways as `clean.yearly_totals`, headline = complete-day mean ÷ 19. **`clean.py` is not touched**: the generic helper lives in `energy.py` | no risk to processed data |
| E12 | Clear-sky kWh per date (M3 bad days) | `clearsky_daily_kwh()`: every local date 2005–2023 on the **same HH:10 hourly grid, isotropic model, 0.86 factor, local-day rule** as the measured kWh. Ratio measured/clear > 1 on some days is expected (cloud enhancement, Linke climatology) and noted | like-with-like for the < 30 % rule |
| E13 | Gap to PVcalc | **Explain it, don't tune it**: waterfall own POA ↔ PVGIS POA ↔ PVcalc H(i)_y (transposition), then 5·POA·0.86 ↔ PVGIS P35 ↔ PVcalc E_y (PVGIS's AOI/temperature/spectral losses, free-standing mounting) | success criterion: "differences explained" |

---

## Files

```
src/solar_gjilan/config.py   EDIT  ALBEDO = 0.2, ALTITUDE_M = 515, PVLIB_AZIMUTH = 180 + AZIMUTH (PVGIS 0 = south → pvlib 180)
src/solar_gjilan/power.py    NEW   vectors, incidence, POA, power, clear sky
src/solar_gjilan/energy.py   NEW   H0/FTC, rule error studies, daily/yearly kWh, clear-sky daily kWh, validation, CLI
src/solar_gjilan/plots.py    EDIT  fig10–fig13
scripts/make_figures.py      EDIT  add M2 figures
tests/test_power.py, tests/test_energy.py               NEW  (fixtures + synthetic only, never data/processed)
tests/fixtures/pvgis_tilt35_sample.csv                  NEW  same 48 h (21–22 Jun 2023) from the raw tilt35 file
notebooks/02_power_and_integrals.ipynb                  NEW  kernelspec solar_energy_potential_in_gjilan
data/processed/energy_summary.json                      NEW  every M2 number used in the notebook/slides
reports/slides/hw3_v2.md → .html, .pdf                  NEW
docs/plans/M2_PLAN.md (= this plan), docs/ROADMAP.md, CLAUDE.md, README.md, data/README.md   EDIT
```

## Step 1 — `power.py`

| Function | Content |
|---|---|
| `sun_vectors(elevation, azimuth) -> ndarray (N, 3)` | s = (cos α sin A, cos α cos A, sin α), azimuth clockwise from north |
| `panel_normals(tilt, azimuth) -> ndarray (k, 3)` | n = (sin β sin A_p, sin β cos A_p, cos β); south → (0, −sin β, cos β) |
| `cos_incidence(S, Nrm) -> ndarray (N, k)` | `np.clip(S @ Nrm.T, 0, None)` |
| `sun_angles(hourly) -> DataFrame` | elevation, apparent elevation and azimuth at HH:10 via `sun.sun_position` (computed once, passed on) |
| `poa_arrays(ghi, bhi, dhi, elevation, azimuth, tilt, azimuth_p, albedo) -> dict[str, ndarray]` | beam / sky / ground / global, shape (N, k); used by M3 |
| `poa(hourly, tilt=35, ...) -> DataFrame` | thin wrapper for one tilt, UTC index |
| `pv_power(poa_global, peak_kwp, loss_pct)` | E5, W |
| `clearsky(times_utc, tilt, ...) -> DataFrame` | E7: ghi/dni/dhi, POA, power on any grid |

Docstrings cite the sources: Liu & Jordan (1963), Hay & Davies (1980), Ineichen & Perez (2002), Dobos (PVWatts, 2014), Duffie & Beckman.

## Step 2 — `energy.py`

| Function | Content |
|---|---|
| `h0_exact(n)`, `g0_curve(n, t)` | E8 closed form + integrand (reuses `sun.horizon_f`, `sun.sunrise_exact`) |
| `rule_errors(f, a, b, exact, n_list)` | left Riemann / trapezoid / Simpson (`scipy.integrate`); orders from `derivatives.convergence_order` |
| `clearsky_step_study(date, steps_min=(60, 30, 15, 5))` | E10, reference = Simpson on a 1-min grid (and 10 s to show that the reference itself has converged) |
| `daily_kwh(hourly, col, method="trapezoid")` | E11 (methods riemann/trapezoid/simpson) |
| `yearly_kwh(daily_series, complete)` | E11, three ways |
| `clearsky_daily_kwh(index)` | E12 |
| `validation(hourly, daily)` | hourly POA stats vs `poa35` (bias, RMSE, r), isotropic vs Hay-Davies table, albedo sensitivity, daily r/bias vs `e35_kwh`, yearly vs PVGIS P35, PVcalc E_y and H(i)_y, waterfall (E13), Riemann vs trapezoid vs Simpson yearly |
| `main()` | `uv run python -m solar_gjilan.energy` → prints a summary, writes `energy_summary.json` |

## Step 3 — Figures (`plots.py` palette/style; `make_figures.py`)

- `fig10_incidence_poa.png`: clear-sky 21 Jun vs 21 Dec; cos θ flat vs 35°, and the POA components.
- `fig11_poa_validation.png`: hexbin of own vs PVGIS hourly POA, plus monthly bias for isotropic vs Hay-Davies.
- `fig12_integration_error.png`: log-log error vs step. (a) exact H0 on [sunrise, noon]: Riemann 1, trapezoid 2, Simpson 4. (b) clear-sky power at 60/30/15/5 min: the kinks.
- `fig13_yearly_energy.png`: kWh per year own vs PVGIS P35 with the PVcalc line, plus the waterfall.

## Step 4 — Tests (offline)

- Dot product: `cos_incidence` = cos(`pvlib.irradiance.aoi`) on a random grid (1e-9); flat → sin α; normal toward the sun → 1; shape (N, 91).
- POA: own = `get_total_irradiance(isotropic)` (1e-6); flat POA = ghi; NaN only where ghi is NaN; beam 0 at night.
- `pv_power(1000) = 4300 W`.
- Clear sky 21 Jun 2023 at 35°, altitude/Linke fixed: 32.7 ± 1.5 kWh.
- H0: `h0_exact` = `scipy.integrate.quad` (1e-8 rel.); orders on [sunrise, noon]: Riemann 1 ± 0.1, trapezoid 2 ± 0.1, Simpson 4 ± 0.2.
- Trapezoid = Riemann on series with zero ends.
- `daily_kwh(fixture-frame, "p_w")` reproduces the `build_daily` e_kwh (build the frame with `clean` functions from fixtures, as `test_clean` does); partial days dropped.
- Fixture days 21–22 Jun 2023: own daily POA vs PVGIS 35° within ±3 % (measured −1.0/−1.1 %).

## Step 5 — Notebook `02_power_and_integrals.ipynb`

Sections, each formula → code → result → interpretation, with its week label:
1. Vectors and the dot product.
2. Isotropic transposition, validation against PVGIS, why it is 4 % low (Hay-Davies).
3. Power.
4. FTC: H0 exactly.
5. Trapezoid vs Simpson: the rules, error orders, kinks, hourly data.
6. Daily and yearly kWh, validation, waterfall.
7. Clear-sky kWh per day (bridge to M3).
8. Limitations.

Built with nbformat, run with `nbconvert --execute`.

## Step 6 — Slides + docs

- `hw3_v2.md` (Marp, style of `hw2_v1.md`, ~8–10 slides) → HTML and PDF (`CHROME_PATH=/usr/bin/brave`). Render each slide to PNG and inspect it.
- Docs:
  - `docs/plans/M2_PLAN.md` = this plan.
  - ROADMAP: tick the boxes and add a decision-log row (E1–E13; departures from the roadmap: H0 for the order proof, `pvwatts_dc` at 25 °C, FTC example added).
  - CLAUDE.md status, README (figures, commands), data/README (`energy_summary.json`).
- No git commands.

## Verification

```bash
sha256sum data/processed/*   # before == after (clean.py untouched; summary json is new)
uv run python -m solar_gjilan.energy   # own ≈ 6,9xx kWh (+5–7 % vs PVcalc), POA bias ≈ −4 %
uv run pytest                          # 57 old + new, all pass
uvx basedpyright --pythonpath .venv/bin/python   # 0 errors
uv run python scripts/make_figures.py  # fig01–13; inspect fig10–13 visually
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/02_power_and_integrals.ipynb
npx @marp-team/marp-cli --no-stdin reports/slides/hw3_v2.md --html -o reports/slides/hw3_v2.html
```

## Review log
- **Round 1 (own):** `data.daily_energy` uses `count()`, which drops gap days, so the `build_daily` rules are copied instead. Test tolerances come from measured fixture values. The −8.8 % December finding is added.
- **Round 2 (independent critique, 15 items, all adopted):**
  - Instantaneous-sample view stated (E4); trapezoid headline, Simpson only as a comparison (E9).
  - DNI = bhi/sin α with a ghi-tied NaN mask (E3).
  - Riemann = trapezoid in H0, so a [sunrise, noon] case is added (E8). Exact H0 conventions with even n.
  - Explicit apparent/geometric convention (E7).
  - ndarray API plus a matrix-product dot product (E1).
  - Clear-sky daily kWh on the same grid (E12); exact `build_daily` copy (E11).
  - Perez trimmed; PVcalc H(i)_y added (E13); `clean.py` not touched.
  - Tests never read processed data; roadmap departures go into the decision log.
- **Round 3 (own, final):** scope check, since everything must serve "yearly kWh validated + integration error discussed". The clear-sky daily kWh stays because M3 needs it and it costs ~15 lines. The extra notebook section 7 is short. Nothing further removed.
