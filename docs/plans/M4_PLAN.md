# M4 Plan — Extras: temperature, azimuth, payback, app

> Status: **steps 1 (temperature derating), 2 (azimuth) and 3 (payback) done (2026-12-03)**; steps 4a (app setup), 4b (Results page) and 4c (Math page) done (2026-12-04): the app is complete. Optional step 5 (Taylor near noon) done (2026-12-04).
>
> **Later changes (2026-12-05):** every Math tab got a "Step by step" expander (`app/steps.py`, numbers from package helpers; see ROADMAP decision log). The Newton start slider is now 2.5–9.5 h (`sun.NEWTON_T0_RANGE`), not 0.5–11.5 as planned in step 4c below: outside that range Newton finds another day's root. Run the app with `PYTHONPATH=src uv run streamlit run app/Home.py` so package edits reload.
>
> **Step 1 results:** 5 kWp at 35°: 6,977 kWh/yr at 25 °C → **6,700** free-standing (−4.0 %), **6,478** roof-mounted (−7.1 %). Own vs PVcalc +6.5 % → **+2.2 %**. After removing our temperature loss, PVGIS's remaining extra loss is flat (−5.6 … −6.8 %) in every month, so the model explains the whole seasonal shape. Best tilt stays 30°. +1 °C air → −28 kWh/yr (differential exact). 109 tests pass; basedpyright 0 errors; all earlier processed files and fig01–18 byte-identical.
> **Step 2 results:** best orientation **30° tilt, facing south** (0.4° east; PVcalc 1° east), 6,716 kWh free-standing; ∇E ≈ 0, Hessian negative definite (D > 0); 2° azimuth error ≈ 1° tilt error; 5° install error −17 kWh (Taylor). Roof: SE/SW −4 %, E/W −11 … −15 % at 15–30°, north −20 … −33 %. 115 tests pass; earlier outputs byte-identical.
> Roadmap: [ROADMAP.md § M4](../ROADMAP.md). Previous milestone: [M3_PLAN.md](M3_PLAN.md).

## Step 1 — Temperature derating (plan v3, after 3 read-analyze-improve rounds)

Review log: v1 draft → v2 (added course-math map, input choice, mounting decision, PVGIS validation,
γ sensitivity, tests) → v3 (verified loss product, dropped wrong elevation claim, found flat monthly
residual, waterfall chain, kWh-loss day pick, grid for app, sourced γ range).

### Context
M2 computes power at a fixed 25 °C cell temperature (`power.pv_power(temp_cell=25)`), so own
yearly kWh (6,977 at 35°) is +6.5 % above PVGIS PVcalc (6,554); the M2 waterfall books −743 kWh
as "PVGIS extra losses (AOI, temperature, spectral)" we do not model. Real panels run hot and
silicon loses ~0.4 % power per °C above 25 °C. M4 (approved extra 2026-10-31) adds a cell-
temperature model and reports yearly kWh with/without. Output feeds payback + Streamlit app.

### What it is (study notes)
1. **Cell temperature, Faiman (2008)** — PVGIS's own model, IEC 61853:
   `T_cell = T_air + G / (U0 + U1·W)`; G = POA [W/m²], W = wind [m/s].
   PVGIS c-Si coefficients (JRC "PVGIS data sources & calculation methods", after Koehl et al. 2011):
   free-standing U0 = 26.9 W/(°C·m²), U1 = 6.2 W·s/(°C·m³); roof/building U0 = 20.0, U1 = 3.2.
   Meaning: energy balance, absorbed sunlight = heat lost to air; U0 = still-air loss, U1·W = wind cooling.
2. **Power, PVWatts (Dobos 2014)**, already `pv_power`: `P = P_peak·G/1000·(1 + γ(T_cell − 25))·(1 − L)`,
   γ = −0.004 /°C. PVGIS's 14 % "system loss" covers cables/inverter/soiling and excludes temperature,
   so adding temperature is not double counting.

### Course math (each = notebook section, syllabus week label)
| wk | topic | in this step |
|---|---|---|
| 1 | rational functions | T_cell − T_air = G/(U0 + U1·W) is rational in W |
| 2–3 | limits, asymptotes | W → ∞: T_cell → T_air (horizontal asymptote); W = 0: T_air + G/U0 (+37 °C at 1000 W/m²) |
| 4–5 | (partial) derivatives, chain rule | ∂T/∂G = 1/(U0+U1W); ∂T/∂W = −U1·G/(U0+U1W)²; dP/dG via chain rule (P is quadratic in G → concave) |
| 6 | linear approximation | PVWatts γ = tangent line of P(T) at 25 °C |
| LO | differentials / error propagation | dE ≈ (∂E/∂T_air)·dT_air: +1 °C → −28 kWh/yr; exact here since P is linear in T_air (check numerically) |
| 8–9 | integral | energy loss = Σ w·k·G·γ(T_cell − 25) (hour weights = M2 integral rule) |

### Measured during planning (read-only prototype, 5 kWp, 35°, PVGIS T2m + WS10m)
| case | kWh/yr | vs 25 °C |
|---|---|---|
| 25 °C (M2) | 6,977 | — |
| Faiman free-standing | **6,700** | −3.97 % |
| Faiman roof-mounted | **6,478** | −7.15 % |
| Faiman free, Open-Meteo T + wind | 6,682 | −4.23 % |
| Ross NOCT 45 °C | 6,633 | −4.93 % |
| SAPM open rack glass/polymer | 6,688 | −4.14 % |
- Monthly loss (free): Jan +3.3 %, Mar −0.4 %, Jun −6.5 %, Aug −8.4 %, Dec +3.2 % (cold cells gain).
- Energy-weighted mean T_cell: 34.9 °C free, 42.9 °C roof; max 70 / 82.5 °C.
- Optimum tilt with temperature: **30°** for both mountings (unchanged); gain vs flat 9.8 % / 9.3 % (was 10.4 %).
- +1 °C air everywhere → 6,672 kWh (−27.9, −0.42 %).
- PVGIS T2m vs Open-Meteo temp: PVGIS 1.26 °C colder on average, r 0.979 (cause not identified:
  Open-Meteo grid point is at 513 m vs site 515 m, so not elevation); r rises to 0.986 with
  Open-Meteo shifted 1 h → Open-Meteo instantaneous variables (temperature, wind, humidity, cloud)
  sit 50 min after the PVGIS sample at the same key (radiation is an hour mean, so M1's −1 h is right for it).
- PVcalc reference: `l_tg` (temperature **and low irradiance**) −7.64 %, `l_aoi` −2.81 %, `l_spec` +1.01 %.
  Check: (1−0.0281)(1+0.0101)(1−0.0764)(1−0.14) − 1 = −22.02 % = `l_total` → the 14 % is a separate
  factor, so adding temperature is not double counting.
- **Seasonal validation (key result):** on PVGIS's own 35° POA, PVGIS P35 / our 25 °C power = −3.5 % (Jan)
  … −14.4 % (Aug). Divide out our free-standing temperature factor and the rest is flat, −5.6 … −6.8 %
  every month (≈ AOI −2.8 % + low irradiance + spectral). Our temperature model explains the whole
  seasonal shape of PVGIS's extra losses. Yearly on PVGIS POA: 7,266 (25 °C) → 6,958 (temp) vs P35 6,523.
- Headline gap closes: own 35° with temperature 6,700 vs PVcalc 6,554 = **+2.2 %** (was +6.5 %).

### Decisions (G1–G7)
- **G1 Model:** Faiman via `pvlib.temperature.faiman`, PVGIS coefficients. Others = sensitivity rows only.
- **G2 Inputs:** PVGIS `t2m_pvgis` + `ws10m_pvgis` (sampled at HH:10 like the radiation, site elevation,
  what PVGIS itself uses). Open-Meteo = sensitivity row. Document the 50-min offset in `data/README.md`;
  `clean.py` unchanged (processed files stay byte-identical).
- **G3 Mounting:** free-standing for validation vs PVGIS (PVcalc ran "free-standing"); roof-mounted
  reported as the realistic house value; payback/app (later) shows both, roof as default.
- **G4 γ** = −0.004 /°C (25 °C = STC cell temperature) in `config.GAMMA_PDC`; sensitivity rows −0.0030,
  −0.0038 (PVWatts v6+ premium/standard, Dobos, Freeman & Blair 2019) and −0.0047 (PVWatts v5 standard,
  Dobos 2014). Loss scales linearly with γ.
- **G5 No change to M2/M3 numbers:** `pv_power` default stays 25 °C; all `*_summary.json` byte-identical.
- **G6 Low-irradiance, AOI, spectral losses not modelled** (out of scope; PVGIS Huld model): our −4.0 % vs
  PVGIS `l_tg` −7.6 % differ by design. Validation = the flat monthly residual above, not the yearly %.
- **G7 Tilt sweep with temperature** reuses `optimize.monthly_kwh` (new optional `mounting`).

### Implementation
#### New `src/solar_gjilan/temperature.py` (docstring = study notes above)
- `FAIMAN: dict[str, tuple[float, float]]`, `cell_temperature(poa, temp_air, wind, mounting="free_standing")`.
- `faiman_partials(poa, wind, mounting)` → ∂T/∂G, ∂T/∂W (own 2-line glue; no library).
- `hourly_frame(hourly, angles=None)`: poa (35°), temp_air, wind, t_cell_{free,roof}, p_25, p_{free,roof}.
- `yearly_and_monthly(frame, daily)`: via `energy.hour_weights`; month one-hot as in `optimize.monthly_kwh`.
- `model_comparison(...)`: rows of the table above + γ rows.
- `climate_sensitivity(...)`: E(T_air + 1) − E(T_air) numeric vs analytic Σ w·k·G·γ.
- `validation(...)`:
  - waterfall chained like M2: own 25 °C 6,977 → temperature −277 → 6,700 → isotropic vs PVGIS POA +258
    → 6,958 → remaining PVGIS losses (AOI, low irradiance, spectral) −435 → P35 6,523 → PVcalc 6,554;
  - monthly: PVGIS implied extra loss `p35_w / pv_power(poa35)`, our temperature factor on poa35, residual
    (expect flat ≈ −6 %); uses `energy.model_frame` columns.
- `worst_day(...)`: complete day with the largest kWh temperature loss (free) → figure panel (a).
- tilt curves E(β) with temperature (free, roof) via `optimize.monthly_kwh(mounting=…)`, best tilt + gain.
- `build_summary` + `main` CLI → `data/processed/temperature_summary.json` (`energy._jsonable`); includes
  the E(β) grids per mounting so the app reads them without recomputing.

#### Small extensions (backward compatible)
- `config.GAMMA_PDC = -0.004`; `power.pv_power(gamma_pdc=cfg.GAMMA_PDC)`.
- `optimize.prepare` adds `temp_air`, `wind`; `optimize.monthly_kwh(..., mounting=None)`.

#### Figure `fig19_temperature.png` — `plots.temperature_derating`, wired in `make_figures.py`
(a) hottest day: T_air, T_cell free/roof, P at 25 °C vs P_T; (b) Faiman T − T_air vs W for G = 400/700/1000
(rational curve, asymptote); (c) monthly loss % free/roof + PVGIS implied extra-loss line.

#### Notebook `notebooks/04_temperature_azimuth_payback.ipynb` (kernel `solar_energy_potential_in_gjilan`)
Section 1 temperature, one subsection per course-math row (formula → code → result → interpretation);
ends with oral-defence one-liners. No HW slides (M4 is not a homework); results go into the app/final deck later.

#### Tests `tests/test_temperature.py` (offline, fixtures + synthetic)
- G = 0 → T_cell = T_air; G = 1000, W = 0 → T_air + 1000/26.9; roof hotter than free; W → large → T_air.
- partials vs `np.gradient`.
- `pv_power` at 35 °C = 0.96 × 25 °C.
- climate differential numeric = analytic (synthetic).
- `optimize.monthly_kwh(mounting=None)` equals current output; with mounting lower in hot hours.
- `hourly_frame` on the cleaned fixture: no NaN outside gaps, p ≤ p_25 when T_cell > 25.

### Docs
`docs/plans/M4_PLAN.md` (this plan, step 1 filled), ROADMAP tick + decision log, CLAUDE.md
(status, command, sanity values), README status, `data/README.md` (Open-Meteo offset).

### Verification
`uv run pytest`; `uvx basedpyright --pythonpath .venv/bin/python` (0 errors);
`uv run python -m solar_gjilan.temperature`; checksum `data/processed/*` before/after (only new file differs);
`uv run python scripts/make_figures.py` (fig01–18 unchanged); notebook via nbconvert, render fig19 and look at it.

### As built (differences from the plan)
- `data.load_pvcalc` also returns `l_aoi`, `l_spec`, `l_tg` (needed for the loss-product check; additive).
- Sensitivity table also has PVsyst free-standing (−4.1 %).
- Notebook section 3 adds dP/dG at 200/600/1000 W/m² (4.04 / 3.53 / 3.02 W per W/m²) to show concavity.
- Figure (a) shows the day with the largest kWh loss: 5 Aug 2012 (air 35 °C, cell 70 °C, 32.9 → 28.3 kWh, −14 %).

## Step 2 — Azimuth optimization (plan v3, after 3 read-analyze-improve rounds)

Review log: v1 draft → v2 (exact row filter, full-circle grid, headline mounting, week map, SciPy
jacobian/hessian, polar plot, roof table) → v3 (correct sensitivity wording, first-order differential at a
non-optimal roof, tolerances, test sign conventions, Hessian derivation, best tilt per azimuth) → round 3
re-measured: first-order differential fails for tilt at SE 30° (curvature), so add the second-order term.

### Context
M3 found the best tilt for a **south-facing** panel (30°, 6,996 kWh/yr at 25 °C); M4 step 1 added cell
temperature (6,716 free-standing / 6,493 roof at 30°). Real Gjilan roofs face any direction, including
the north side of a gable roof. This step maximizes the yearly energy over **tilt β and azimuth γ together**:
grid + contour plot, partial derivatives, ∇E = 0 at the optimum, `scipy.optimize.minimize` on −E,
Hessian and second-derivative test, and the household answer "my roof faces X at Y° — what do I lose?".
Output (grids per mounting) feeds the Streamlit Results page (tilt + azimuth sliders).

### What it is (study notes)
- E(β, γ) = wᵀ P(β, γ) / 1000: M2/M3 hour weights (`energy.hour_weights`) × hourly power for one
  orientation; `power.poa_arrays` already broadcasts over tilt **and** azimuth arrays, and
  `optimize.monthly_kwh(inp, tilts, surface_azimuth, mounting)` already takes both (+ temperature).
- Azimuth convention: pvlib, clockwise from north (90 E, 180 S, 270 W). PVGIS "aspect" = γ − 180
  (0 south, −90 east). Report both.
- Unclipped closed form (extends M3's A cos β + B sin β + C): cos θ = sin α cos β + cos α sin β cos(A − γ), so
  E(β, γ) = A cos β + sin β (B1 cos γ + B2 sin γ) + C = A cos β + R sin β cos(γ − γ*) + C,
  B1 = k Σ w DNI cos α cos A, B2 = k Σ w DNI cos α sin A, R = √(B1² + B2²), γ* = atan2(B2, B1), tan β* = R/A.
  Meaning: γ* is the energy-weighted mean direction of the beam light (morning vs afternoon balance).
  Derivatives: ∂²E/∂β² = −A cos β − R sin β cos(γ−γ*) = −(E − C) at the optimum, ∂²E/∂γ² = −R sin β* ,
  ∂²E/∂β∂γ = −R cos β sin(γ−γ*) = 0 at γ*. In degrees multiply by (π/180)².

### Course math → notebook sections (syllabus week labels)
| wk | topic | here |
|---|---|---|
| 1 | trigonometric functions | B1 cos γ + B2 sin γ = R cos(γ − γ*) (amplitude–phase form) |
| 4–5 | derivatives, chain rule | partial derivatives ∂E/∂β, ∂E/∂γ (grid `np.gradient`; `scipy.differentiate.jacobian` at the optimum) |
| 6 | critical points, max/min, concavity | ∇E = 0; second-derivative test D = Hββ Hγγ − Hβγ² > 0 and Hββ < 0 → maximum |
| 7 | optimization | grid search, L-BFGS-B on −E (`scipy.optimize.minimize`) |
| LO | Taylor / series expansion, differentials | at the optimum ∇E = 0, so the first-order differential is 0; 2nd-order Taylor dE ≈ ½ dxᵀ H dx gives the loss from installation errors |
| lin. alg. (first lecture) | eigenvalues | eigenvalues of H < 0 (negative definite); eigenvectors = axes of the elliptical contours (Hβγ ≈ 0 → axes along β and γ); √(Hββ/Hγγ) ≈ 1.9 → a ~2° azimuth error costs about as much as a 1° tilt error |
| LO | differentials (first order) | at a non-optimal roof (SE, 30°) ∇E ≠ 0, so dE ≈ ∂E/∂β dβ + ∂E/∂γ dγ; compare with exact (ticks the optional roadmap item) |

### Measured during planning (read-only prototypes)
- Exact speed-up: only rows with w > 0 and ghi > 0 matter (zero GHI → zero POA; zero weight → no
  contribution): 80,269 of 166,535 rows, E identical to 1e-12. (Filter on elevation > 0 is **not** exact:
  0.004 kWh lost.) Grid 46 tilts × 37 azimuths ≈ 5 s at 25 °C, ~11–17 s with temperature.
- Optimum (all three mountings): grid **30°, 180° (south)**. `minimize` L-BFGS-B: 25 °C 30.05° / 179.72°
  (6,995.6 kWh, 15 evals); free 30.22° / 179.60° (6,715.8, 18 evals); roof 30.10° / 179.75° (6,493.4).
  → ~0.3–0.4° east of south; PVcalc `aspect` −1 (1° east) agrees. Morning beam share 50.9 %.
- Closed form: β* 29.47°, γ* 180.02° (clipping, diffuse and temperature move the real optimum < 0.5°).
- Gradient at the optimum (`scipy.differentiate.jacobian`): ~1e-4 kWh/deg ≈ 0.
- Hessian (`scipy.differentiate.hessian`) [kWh/deg²]: 25 °C Hββ −1.536, Hγγ −0.385, Hβγ ≈ 0; analytic unclipped
  −(E*−C)·(π/180)² = −1.534 and −R sin β*·(π/180)² = −0.371 → match. Free-standing: −1.372, −0.366.
- Taylor vs exact (free), loss from install error: dβ 5° → −16.8 vs −15.6 kWh; dγ 10° → −16.0 vs −17.4;
  both → −32.8 vs −37.4; (10°, 20°) → −131 vs −145. Good for small errors, as Taylor predicts.
- Flat top (free): within 1 %: tilt 21–40°, azimuth 160–200°; 2 %: 16–44°, 150–205°; 5 %: 8–52°, 130–230°.
- Roof table (free, % of optimum), tilt 0/15/30/45/60°:
  E −8.9/−10.6/−14.7/−20.5/−27.8; SE −8.9/−4.7/−4.2/−7.3/−13.9; S −8.9/−2.2/0/−2.2/−8.9;
  SW −8.9/−4.7/−4.4/−7.8/−14.6; W −8.9/−10.8/−15.2/−21.3/−28.6. E/W: flat is best. SE/SW best tilt 24°: −4 %.
- East–west split (half 15° E, half 15° W): −10.7 %.
- Best tilt per azimuth (free): N, NE, E, W, NW → 0° (−8.9 %, = flat); SE 24° (−4.0 %), S 30°, SW 24° (−4.1 %).
  At 30°: N −32.8 %, NE −27.0 %, NW −27.4 %.
- First-order differential at SE 30° (free): ∇E = (−6.35 kWh/° tilt, +12.2 kWh/° azimuth toward south).
  Azimuth ±10°: linear ±122 vs exact +110 / −132 (good). Tilt ±5°: linear ∓32 vs exact −46 / +16 (poor:
  30° is near the best SE tilt 24°, so curvature dominates) → also show 1st + 2nd order (Hessian at that point).

### Decisions (H1–H7)
- **H1 New module `src/solar_gjilan/orientation.py`** with its own CLI → `orientation_summary.json`
  (keeps `optimize_summary.json` byte-identical). Reuses `optimize.prepare`, `optimize.monthly_kwh`.
- **H2 Headline = free-standing temperature** (matches PVcalc, which includes temperature and is free-standing);
  25 °C (M3 continuity) and roof-mounted as rows. Grids for all three stored for the app.
- **H3 Grid:** tilt 0–90° step 2°, azimuth 0–355° step 5° (full circle: north faces of gable roofs);
  `minimize` refines. Exact daylight-row filter `optimize.active_rows(inp)` (w > 0 & ghi > 0).
- **H4 Derivatives at the optimum** with `scipy.differentiate.jacobian/hessian` (library, SciPy ≥ 1.15;
  project has 1.18), `initial_step` 1°, tolerances with an `atol` (relative tolerance alone reports
  "not converged" for derivatives ≈ 0); grid partials with `np.gradient` for the arrow field in the figure.
- **H5 L-BFGS-B** (bounded quasi-Newton, uses the gradient by finite differences) from x0 = (30°, 180°).
- **H6 Errors / Taylor:** at the optimum 2nd-order Taylor vs exact for (5°,0), (0,10°), (5°,10°), (10°,20°);
  at SE 30° (γ 135°) first-order differential ∇E·dx, and ∇E·dx + ½ dxᵀ H dx, vs exact for ±5° tilt / ±10° azimuth
  (lesson: the linear term is enough only when the gradient dominates the curvature).
  Temperature moves the optimum azimuth by ~0.1° only (afternoons hotter → tiny east shift); stated, not plotted.
- **H7 No change to earlier numbers:** all existing `*_summary.json` and fig01–19 byte-identical.

### Implementation
#### `optimize.py` (small, backward compatible)
- `active_rows(inp) -> dict`: subset where `w > 0 & nan_to_num(ghi) > 0`.
- `closed_form_2d(inp, albedo)`: A, B1, B2, C, R, β*, γ* (unclipped, 25 °C); `closed_form` unchanged.

#### New `src/solar_gjilan/orientation.py` (docstring = study notes)
- `TILTS = arange(0, 91, 2)`, `AZIMUTHS = arange(0, 360, 5)`.
- `energy_function(inp, mounting) -> Callable`: vectorized E(x), x = (β, γ) arrays (for minimize and scipy.differentiate).
- `grid(inp, mounting)`: E on TILTS × AZIMUTHS (one broadcast sweep).
- `best(inp, mounting)`: grid max, `minimize` result (x, E, nfev), gradient (jacobian), Hessian, eigen(values/vectors), D.
- `bands(grid)`: 1/2/5 % tilt & azimuth ranges.
- `roof_table(grid)`: azimuth N, NE, E, SE, S, SW, W, NW × tilt 0/15/30/45/60 → kWh and % of optimum;
  `best_tilt_by_azimuth` (the best tilt falls from 30° at S to 24° at SE/SW and 0° at E/W: facing away
  from the sun, tilting only loses the noon light).
- `install_errors(f, x*, H)`: Taylor ½ dxᵀ H dx vs exact.
- `differential_at(f, x, steps)`: jacobian + hessian at a non-optimal orientation; first-order, second-order and exact dE.
- `east_west_split(f, tilt=15)`.
- `build_summary` + `main` CLI.

#### Figure `fig20_orientation.png` — `plots.orientation`
(a) polar map: angle = azimuth (N up, clockwise), radius = tilt, colour = % of optimum (free), optimum marked,
1/2/5 % contours; (b) zoom contour near the optimum with ∇E arrows (pointing to the max) and the Taylor ellipse
(½ dxᵀ H dx = −1 % of E*) next to the true −1 % contour; (c) % of optimum at the best tilt vs azimuth for the
three mountings, with the best tilt per azimuth on a second axis. Polar grid closed at 360° = 0°.

#### Notebook `04_temperature_azimuth_payback.ipynb`: append sections "Azimuth: …" (formula → code → result →
interpretation, week labels), oral-defence one-liners. Keep the temperature sections unchanged.

#### Tests `tests/test_orientation.py`
- `active_rows` exact on fixture.
- synthetic mirrored sun (each hour at azimuth A has a twin at 360° − A) → B2 = 0, γ* = 180°; with sun azimuth
  150–210°, elevation 30–70° and orientations β ≤ 40°, γ 150–210° nothing clips → closed form = sweep.
- `closed_form_2d` vs M3 `closed_form` at γ = 180°: same A and C, and B1 cos 180° + B2 sin 180° = −B1 = M3's B.
- minimize finds atan2/atan optimum on synthetic; Hessian vs analytic −(E−C), −R sin β* (deg² units).
- second-derivative test D > 0; Taylor ≈ exact for small steps.

#### Docs
`docs/plans/M4_PLAN.md` step 2, ROADMAP (tick azimuth + optional error-propagation/Taylor items), decision log,
CLAUDE.md, README, `data/README.md` (new summary file).

### Verification
pytest, basedpyright 0 errors, `uv run python -m solar_gjilan.orientation`, checksums of `data/processed/*` and
fig01–19 unchanged, `make_figures.py`, view fig20, notebook nbconvert.

#### As built (differences from the plan)
- Roof table evaluated exactly at 0/15/30/45/60° (the 2° grid has no 15°/45°); best tilt per direction from the grid.
- `energy._jsonable` also serializes NumPy arrays (rounded); plain lists pass through unchanged, so earlier JSONs stay byte-identical.
- `scipy.differentiate` tolerances kept strict (1e-6): 1e-4 was barely faster and shifted the SE Hessian by ~5 %.
- Results: free-standing optimum 30.22° / 179.60° (aspect −0.40°), 6,715.8 kWh, 18 evaluations; 25 °C 30.05° / 179.72°; roof 30.10° / 179.76°.
  Taylor at the optimum: (5°, 0) −17.2 vs exact −17.1 kWh; (0, 10°) −18.3 vs −16.4. SE 30°: 2nd-order −49.8 / +13.7 vs exact −45.6 / +16.3.
- Notebook 04 Part B = sections 10–16. CLI runtime ≈ 60 s (three temperature grids).

## Step 3 — Economic payback (as built)

Plan: three read-analyze-improve rounds; the student chose €860/kWp, net metering, and asked to respect the day/night tariff.

### Inputs and sources
| item | value | source |
|---|---|---|
| Day / night tariff, ≤ 800 kWh/month | 9.05 / 3.88 c/kWh excl. VAT | ERO decision, from 1 May 2025, reported unchanged for 2026 (KosovaPress, Gazeta Express news reports; decision PDF not reachable) |
| Day / night tariff, > 800 kWh/month | 15.43 / 7.28 c/kWh | same |
| High-tariff hours | 07–22 h (Oct–Mar), 08–23 h (Apr–Sep), local | KESCO FAQ |
| Average household price 2025 | 8.17 c excl. VAT | ERO Annual Report 2025 |
| 2023 price | ≈ 6 c | student, KESCO |
| VAT | 8 % | Law 05/L-037 on VAT, Art. 26(2) |
| Net metering / net billing | surplus at supply price / × 0.80–0.90 | ERO concept document, 15 Aug 2025 |
| Cost | €860/kWp (7 kW ≈ €6,000, 2025); €600/kWp (5 kW €3,000, Nov 2024) | Prishtina Insight, 21 Jul 2025 |
| Subsidy (closed) | €250/kWp | same; pv magazine 2024 |
| Degradation | 0.5 %/yr | Jordan & Kurtz 2013 |
| Lifetime, discount rate | 25 yr, 5 % | assumptions |

### Decisions J1–J9
- **J1** Value = time-of-use tariff (≤ 800 block) weighted by hourly production + VAT. **J2** Net metering (household uses ≥ production).
- **J3** Base 5 kWp roof-mounted, 30° south, €860/kWp, no subsidy, no O&M. **J4** Simple / degradation / + 5 % discount; escalation 0 (+2 % scenario).
- **J5** Scenarios: ERO average, 2023 price, > 800 block, €600/kWp, subsidy, net billing (40 % self-use), surplus at night price, +2 %/yr, free-standing, inverter.
- **J6** Roof directions × pitches from two sweeps (weights w and w·price). **J7** Pure functions, CLI from hourly data.
- **J8** Earlier outputs byte-identical. **J9** Inverter replacement year 12 at 15 % of cost (assumption); no O&M.

### Results
- 2.0 % of the energy in low-tariff hours → 9.66 c/kWh incl. VAT; E 6,493 kWh, S €627/yr, C €4,300.
- Simple 6.85 yr, degradation 6.96, discounted 8.79 (Newton = closed form, 4 iterations); NPV €4,135, IRR 13.6 %, LCOE 4.93 c.
- Scenarios (discounted): ERO average 9.9, 2023 price 15.3, > 800 block 4.6, €600/kWp 5.7, subsidy 5.8, net billing 9.9, night credit 15.7, +2 %/yr 8.1, free-standing 8.4 yr.
- Roofs (simple, 30°): S 6.9, SE 7.2, SW 7.1, E 8.1, W 8.0, N 10.2 yr; west worth more per kWh than east.

### As built
`config` economics constants; `payback` (tariff windows, value sweeps, `Economics`, closed form / Newton / cash-flow payback, NPV, IRR, LCOE, sensitivity grid, differentials, scenarios, roof values, CLI → `payback_summary.json`, strict JSON with null for "never"); `plots.payback` (fig21); notebook 04 Part C § 17–24; `tests/test_payback.py` (9 tests).

## Step 4 — App

### Step 4a — App setup (Streamlit dependency + two-page skeleton)

**Plan v3, after 3 read-analyze-improve rounds.**

Review log:
- **v1 → v2:** v1 used the old `pages/` folder auto-discovery, had no shared data layer, "coming soon"
  pages that prove nothing, no test, and no privacy setting (Streamlit sends usage stats by default).
  v2: `st.navigation` router, `app/common.py` cached loaders, real headline numbers from the JSON
  summaries, `.streamlit/config.toml` (stats off), AppTest smoke test, full docs list.
- **v2 → v3:** checked numbers against `*_summary.json` (roof-mounted values differ from free-standing:
  best 30.1°/179.8°, not 30.2°/179.6°, so each metric names its setup); added missing-file handling;
  week labels taken from notebook headings; Math sections as one data list so later steps fill them one
  by one; `config.toml` is read from the working dir (run from project root); theme = `plots.py` palette;
  dropped a plotting helper not needed yet (comes with Page 1); verify `AppTest.switch_page` exists.

#### Context
ROADMAP M4 has one open block: a two-page Streamlit app (decided 2026-11-28): **Results** (tilt/azimuth →
kWh, payback, bad-day chance) and **Math** (one interactive section per course topic: formula → slider →
plot → interpretation). It is the live demo in M6. This step is only the first box: *"Add `streamlit`
dependency; app skeleton with two pages"*. Sliders and plots come in the next steps (4b Results, 4c Math).
Outcome: `uv run streamlit run app/Home.py` opens a working two-page app that already reads the package
outputs, so the next steps only add content.

#### What it is (study notes)
Streamlit is a Python library that turns a script into a web page. Every widget change re-runs the
script top to bottom; `st.cache_data` keeps results of slow functions (file reads) between re-runs.
`st.navigation([st.Page(...), ...])` in the entry script is the current multipage API: the entry file is a
router (page config, shared sidebar), each page is its own file. Runs locally at `localhost:8501`, no
internet needed.

#### Decisions (K1–K6)
- **K1** `streamlit` as a main dependency (`uv add streamlit`), not a dev group: the app is a deliverable,
  `uv sync` must give everything.
- **K2** Router `app/Home.py` (name already in ROADMAP) + `app/views/results.py`, `app/views/math.py`
  (folder not called `pages/`, to avoid Streamlit's legacy auto-discovery).
- **K3** App only reads package outputs: `data/processed/*_summary.json` via `solar_gjilan.config.PROCESSED_DIR`;
  no new math in `app/` and no changes to `src/solar_gjilan/`.
- **K4** `.streamlit/config.toml` at project root: `browser.gatherUsageStats = false` (offline/privacy),
  light theme from `plots.py` (`primaryColor #2a78d6`, `backgroundColor #fcfcfb`, `textColor #0b0b0b`).
- **K5** Results skeleton shows the base case already computed (roof-mounted, 5 kWp, 30° S): metrics only.
- **K6** Math skeleton = list of 7 sections with syllabus week labels (from notebook headings), each a
  placeholder.

#### Implementation
1. `uv add streamlit` → `pyproject.toml`, `uv.lock`.
2. `.streamlit/config.toml` (K4).
3. `app/common.py` (glue only):
   - `SUMMARIES = ("energy", "optimize", "temperature", "orientation", "payback", "probability", "model")`
   - `@st.cache_data load_summary(name) -> dict`: reads `cfg.PROCESSED_DIR / f"{name}_summary.json"`;
     if missing: `st.error("… run uv run python -m solar_gjilan.<name>")` + `st.stop()`.
4. `app/Home.py`: `st.set_page_config(page_title="Solar Gjilan", layout="wide")`; sidebar caption
   (Gjilan 42.46° N, 21.47° E, PVGIS-SARAH3 2005–2023, 5 kWp); `st.navigation([Page(views/results.py,
   title="Results", default=True), Page(views/math.py, title="Math")]).run()`.
5. `app/views/results.py`: title + one-line question; 4 `st.metric` (with `help=` naming the setup):
   - Yearly energy: `payback.base.kwh` 6,493 kWh (roof-mounted, 30° S, with temperature)
   - Best orientation: `orientation.mountings.roof_mounted.best` 30.1° / 179.8°, +9.3 % vs flat
   - Payback: `payback.base.simple_years` 6.9 yr (discounted 8.8 yr as delta/caption)
   - Bad days: `probability.p_bad` 21 % (worst month Jan 47 %)
   - `st.info`: "Sliders for tilt, azimuth, system size and price come next (step 4b)."
6. `app/views/math.py`: `SECTIONS` list of (title, week label, milestone):
   Derivatives (weeks 4–5, M1) · Numerical differences (weeks 4–5, M1) · Newton's method (week 6, M1) ·
   Antiderivative / FTC (weeks 8–9, M2) · Trapezoid vs Simpson (weeks 8–9, M2) · Optimization (weeks 6–7,
   M3/M4) · Regression + probability (first-lecture topics, M3). Loop → `st.subheader` + `st.caption`
   (week) + `st.info("Interactive section comes in step 4c")`.
7. `tests/test_app.py` (`streamlit.testing.v1.AppTest`, timeout 30 s): Home runs with no exception and
   shows 4 metrics with the expected values; `switch_page("views/math.py")` runs with 7 subheaders.
   Skip if `data/processed/payback_summary.json` is missing.
8. Docs: ROADMAP (tick box, decision log row K1–K6, run command), `docs/plans/M4_PLAN.md` Step 4 section
   (this plan + as built), CLAUDE.md (status, command `uv run streamlit run app/Home.py`, architecture
   line), README usage line.

#### Verification
- `uv run pytest` (all pass; count = old + new), `uvx basedpyright --pythonpath .venv/bin/python` 0 errors.
- `uv run streamlit run app/Home.py --server.headless true` in background → `curl localhost:8501` 200,
  then stop it. Both pages checked via AppTest.
- `git status`: only expected files changed; `data/processed/` untouched.
- Propose commit groups as text (no git).

#### As built (differences from the plan)
- Streamlit 1.68.0. The first live run printed an "External URL" (Streamlit looks up the public IP online)
  and listened on all interfaces → added `[server] address = "localhost"` to `.streamlit/config.toml`
  (local only, no lookup).
- Payback metric shows simple years with discounted years as the second line; bad-day metric names the
  worst month (January, 47 %).
- 126 tests pass (124 + 2 in `tests/test_app.py`), basedpyright 0 errors, `data/processed/` untouched.

### Step 4b — App Page 1: Results (sliders → kWh, payback, bad-day chance)

**Plan v3, after 3 read-analyze-improve rounds.**

Review log:
- **v1 → v2:** v1 interpolated the JSON tilt × azimuth grids (`RegularGridInterpolator`) and multiplied by a
  fixed 9.66 c/kWh. Wrong in two ways: bilinear values are approximate, and value per kWh depends on
  orientation (west 9.68 c vs east 9.50 c, tariff hours). Read-only prototype: loading data + `payback.value_inputs`
  takes ~3 s once, then `payback.yearly` for one orientation takes **30 ms** and reproduces the summary exactly
  (6,493.35 kWh, €627.40). → compute live, cached inputs. "Price" in the roadmap is ambiguous → both system
  price (€/kWp) and electricity tariff block. kWp scaling is math → belongs in the package (new function + test).
- **v2 → v3:** `pv_power` is linear in P_peak (no inverter clipping) ⇒ kWh and € scale with kWp, so **kWp
  cancels in T = C/S**: simple payback does not depend on size. Shown as a caption (study point), tested.
  kWp capped at `cfg.MAX_HOUSEHOLD_KW` (7). Gain vs flat uses the same mounting. Azimuth slider in pvlib
  convention (180 = south) with compass name shown. `measures` returns ∞/None for "never" → display text.
  Missing hourly CSV → hint. Charts through `plots.py` (palette), figures closed after `st.pyplot`.
- **v3 check:** rerun cost (~60 ms compute + ~4 small matplotlib figures) is fine without fragments.
  Consistency test: app defaults must equal `payback_summary.json` (live vs stored numbers). Read the
  `dataviz` skill before writing chart code. Bad-day chance does not depend on orientation (ratio to clear
  sky): say so.

#### Context
ROADMAP M4 app, box 2: *"Page 1 — Results: tilt + azimuth sliders → yearly kWh and gain vs flat; system size
+ price → payback years; month picker → P(bad day)"*. Step 4a built the skeleton (`app/views/results.py`
shows 4 fixed metrics from JSON). This step makes the page interactive. It is the practical answer for a
household and the start of the M6 live demo.

#### What it does (three sections, top to bottom)
1. **Panels → energy.** Inputs: mounting (roof-mounted default / free-standing), tilt 0–90° (default 30),
   azimuth 0–355° step 5 (default 180 = S; caption shows compass name). Metrics: yearly kWh, gain vs flat,
   difference vs best orientation (from `orientation_summary.json` best for that mounting). Charts: tilt ×
   azimuth map (JSON `grid_kwh` of that mounting) with "you" and "best" markers; monthly kWh bars (yours vs flat).
2. **Money → payback.** Inputs: system size 1–7 kWp (step 0.5, default 5), system price 400–1200 €/kWp (step
   20, default 860), tariff block (≤ 800 kWh/month 9.05/3.88 c default; > 800 15.43/7.28 c); expander
   "Assumptions": discount rate (0–10 %, default 5), electricity price change per year (0–5 %, default 0);
   degradation 0.5 %/yr and lifetime 25 yr stated. Metrics: cost, yearly savings (+ c/kWh), simple payback,
   discounted payback, NPV, IRR, LCOE ("never" / "—" when ∞/None). Chart: cumulative discounted cash flow
   (`payback.cash_flows`) with zero line and payback year. Caption: simple payback does not change with size.
3. **Bad days.** Input: month (`st.select_slider` Jan–Dec, default Jan). Metrics: P(bad day), mean bad days
   that month, range across the 19 years (min–max), your mean kWh that month. Chart: P(bad) per month bars,
   chosen month highlighted. All from `probability_summary.json` `p_bad_by_month`.

#### Implementation
1. **`src/solar_gjilan/payback.py`** (backward compatible): add
   `economics_for(inp, money, tilt, azimuth, mounting=MOUNTING, kwp=cfg.PEAK_KWP, **econ) -> Economics`:
   kWh, € from `yearly` (computed for `cfg.PEAK_KWP`) × kwp / `cfg.PEAK_KWP` (docstring: P linear in P_peak
   ⇒ kWh, S, C ∝ kWp ⇒ T = C/S independent of size); extra kwargs passed to `Economics` (cost_per_kwp,
   discount, escalation).
2. **`src/solar_gjilan/plots.py`**: "app" section, 4 small functions returning `Figure`, palette + `apply_style`:
   `app_orientation_map(grid, tilts, azimuths, you, best)`, `app_monthly(kwh, flat, month=None)`,
   `app_cash_flow(flows, payback_year)`, `app_bad_days(p_bad, month)`.
3. **`app/common.py`**: `@st.cache_resource(show_spinner="Loading 19 years of hourly data …")
   sweep_inputs(tariff)` → `payback.value_inputs(clean.load_hourly(), clean.load_daily(), day, night)`
   (tariff from `cfg.TARIFF_*`); hint + `st.stop()` if `data/processed/hourly_2005_2023.csv` missing;
   `show(fig)` = `st.pyplot(fig)` + `plt.close(fig)`; `COMPASS` name helper (16-point, from azimuth).
4. **`app/views/results.py`**: rewrite as the three sections above, `st.columns` for inputs/metrics/charts.
   Calls only `payback.economics_for`, `payback.measures`, `payback.cash_flows`, `optimize.monthly_kwh`,
   `plots.app_*`, `load_summary`.
5. **Tests**
   - `tests/test_payback.py`: `economics_for` at 5 kWp equals `yearly` values; at 2.5 / 7 kWp kWh and € scale
     linearly and `simple_payback` is unchanged (fixture data).
   - `tests/test_app.py` (skip if processed hourly CSV missing, timeout 60 s): defaults reproduce
     `payback_summary.json` base (6,493 kWh, 6.9 yr simple, 8.8 discounted); tilt slider → 0 gives gain 0.0 %;
     kWp slider → 7 leaves simple payback unchanged; month select → July shows 2 %; no exception. Math page
     test kept.
6. **Docs:** ROADMAP (tick Page 1 box, decision-log row L1–L5), `docs/plans/M4_PLAN.md` step 4b section
   (this plan + as built), CLAUDE.md status/architecture, README unchanged (command exists).

#### Decisions (L1–L5)
- **L1** Live computation with cached sweep inputs (exact), not grid interpolation.
- **L2** "Price" = system price €/kWp and tariff block; discount and price change in an expander.
- **L3** Size scaling in `payback.economics_for` (package, tested), not in the app.
- **L4** Defaults = payback base case (roof-mounted, 5 kWp, 30° S, €860/kWp, ≤ 800 block, 5 %).
- **L5** Charts as `plots.app_*` matplotlib functions (same palette as report/slides).

#### Verification
- `uv run pytest` all pass; `uvx basedpyright --pythonpath .venv/bin/python` 0 errors.
- Start app headless on localhost, health 200; AppTest covers widget changes.
- `data/processed/` and `reports/figures/` untouched (no figure regeneration needed).
- Propose commit groups as text (no git).

#### As built (differences from the plan)
- Tariff block radio sits in section 1 (it selects the cached inputs used by both sections).
- Section 1 energy numbers and the monthly chart are for 5 kWp (the size slider only changes money), so
  the app never scales kWh itself; the bad-day section shows the 5 kWp kWh of the chosen month.
- "Flat panels" in the monthly chart is a grey dashed reference line, not a series colour; map legend
  moved below the plot (it hid the "S" label); radius ticks replaced by the colorbar text "center flat,
  edge vertical".
- Tests: `test_economics_for_scales_with_size` (fixtures); app tests check the defaults against
  `payback_summary.json`, tilt 0 → +0.0 % vs flat, 7 kWp → same simple payback, July → 2 %.
  128 tests pass, basedpyright 0 errors; `data/processed/` and `reports/figures/` untouched.

### Step 4c — App Page 2: Math (one interactive section per course topic)

**Plan v3, after 3 read-analyze-improve rounds.**

Review log:
- **v1 → v2:** v1 showed static figures and numbers from the JSON summaries in 7 stacked sections. The
  roadmap asks for formula → slider → *live* plot → interpretation, and almost all of this math is cheap
  (sun formulas, H0, integration rules: milliseconds), so compute live with the package functions. A
  7-section page is long for a demo → `st.tabs` (one tab per topic), each tab an `st.fragment` so a slider
  only re-runs its own tab. Formulas with `st.latex`. Figures in `plots.py` (`math_*`), as in step 4b.
- **v2 → v3 (edge cases, measured read-only):** Newton from t₀ = 12 raises `RuntimeError` (f′ = 0 at noon),
  from t₀ = 11.5 it converges to −28.44 h (cos is periodic: wrong root) → slider 0.5–11.5, warning when the
  root is outside 0–12 h, plus a "start at noon" note (teaching point). Simpson needs an even n → slider
  step 2. Over the whole day the integrand is 0 at both ends, so Riemann = trapezoid there → interval
  option "sunrise → noon" where orders 1 / 2 / 4 appear (`energy.h0_study` docstring). The regression
  dataset takes 5.3 s (`model.daily_dataset`) → `st.cache_resource` + spinner, loaded only by that tab's
  fragment. SSE(b) curve is math → new package function.
- **v3 check:** numbers against the sanity list (sunrise 21 Jun 4.44 h, noon 71.0° / 24.1°, Newton 3–4
  iterations, best tilt 30°, simple regression test R² 0.49); optimization tab uses the M3 25 °C E(β)
  (`optimize_summary.json`) and the free-standing E(β, γ) grid (`orientation_summary.json`), both labelled;
  one y-axis per panel (dataviz rule), legends for ≥ 2 series.

#### Context
ROADMAP M4 app, box 3: *"Page 2 — Math: one section per course topic, each formula (`st.latex`) → slider →
live plot → one-line interpretation, labelled with syllabus week"* with 7 topics. Step 4a left 7
placeholders in `app/views/math.py`. This page doubles as study material for the written test and as the
math part of the M6 live demo.

#### The 7 tabs (formula → slider(s) → plot → interpretation; package functions used)
1. **Derivatives** (weeks 4–5, M1). sin α = sin φ sin δ + cos φ cos δ cos h, chain rule dα/dt. Sliders: day
   of year (default 172), solar time t. Plot α(t) with the tangent at t. Metric dα/dt (°/h). Line: "rising
   x °/h; 0 at solar noon = maximum". `sun.elevation_formula`, `sun.elevation_rate`.
2. **Numerical differences** (weeks 4–5, M1). Forward / central formulas, O(Δt) vs O(Δt²). Sliders: Δt
   1–60 min, t. Left: zoom with forward and central secants vs tangent; right: log-log max error vs Δt
   (`derivatives.step_error_study` with the chosen Δt added) and slopes (`convergence_order`). Line: "halving
   Δt halves the forward error, quarters the central error".
3. **Newton's method** (week 6, M1). t_{k+1} = t_k − f(t_k)/f′(t_k), f = sin α − sin α₀. Sliders: t₀
   0.5–11.5 h, day; radio geometric / apparent (α₀ = −0.833°). Plot f(t) with the tangent steps; table k,
   t_k, error (`sun.newton_table`); exact `sun.sunrise_exact`. Warning if the root is outside 0–12 h.
4. **Antiderivative / FTC** (weeks 8–9, M2). H0 = ∫ I0 sin α dt closed form. Slider: day. Plot g0(t) with
   the shaded area; metrics exact (`energy.h0_exact`) vs `scipy.integrate.quad`; day length. Line: summer
   vs winter energy ratio.
5. **Trapezoid vs Simpson** (weeks 8–9, M2). Rules + error orders. Slider n = 2–64 (step 2), radio interval
   (whole day / sunrise → noon), day. Left: curve with trapezoids or Simpson parabolas for the chosen n;
   right: log-log errors of Riemann / trapezoid / Simpson (`energy.rule_errors`, `energy.orders`) with the
   chosen n marked.
6. **Optimization** (weeks 6–7 + weeks 4–6 partial derivatives, M3/M4). E(β) = A cos β + B sin β + C,
   E′(β*) = 0, E″ < 0; ∇E, Hessian. Slider β → left: E(β) (`optimize_summary` grid) + closed form + tangent;
   right: E′(β) (`optimize.derivatives`) crossing 0 at 30°. Second part: sliders β, γ → contour of E(β, γ)
   with gradient arrows (`orientation.grid_partials` on the JSON grid) and the chosen point; metrics
   ∂E/∂β, ∂E/∂γ. Line: "gradient points to the optimum (30°, S)".
7. **Regression + probability** (first-lecture topics, M3). (a) y = a + b x, SSE(b) with a = ȳ − b x̄. Slider b
   → scatter daily kWh vs ERA5 cloud cover (train 2005–2022) with the line; right: SSE(b) parabola, minimum
   at b* = cov/var (`model.simple_regression`). (b) Beta distribution: radio season, slider threshold
   10–60 % → histogram of clearness ratio r with the beta pdf (`probability.beta_fit`), P(bad) empirical vs
   beta CDF. Data: `model.daily_dataset` + `probability.calibrate` (cached).

#### Implementation
1. **Package (small, tested):**
   - `model.sse_curve(x, y, slopes) -> np.ndarray`: SSE(b) with the best intercept for each b
     (docstring: parabola in b, minimum where dSSE/db = 0 ⇒ b* = cov/var).
2. **`plots.py`** "app math" section, each returns `Figure`, palette + `apply_style`, computes through the
   package: `math_elevation(n, t)`, `math_differences(n, t, dt_min)`, `math_newton(n, table, alpha0)`,
   `math_ftc(n)`, `math_rules(n, intervals, half_day)`, `math_tilt(tilts, kwh, abc, beta)`,
   `math_gradient(grid, tilts, azimuths, point)`, `math_regression(x, y, slope)`, `math_beta(r, fit,
   threshold)`.
3. **`app/common.py`:** `daily_dataset()` = `st.cache_resource` of `probability.calibrate(model.daily_dataset())`
   with spinner + missing-file hint; `day_label(n)` (day of year → "21 Jun").
4. **`app/views/math.py`:** keep `SECTIONS` (title, week, milestone); `st.tabs` with short labels; one
   `@st.fragment` function per tab: caption (week · milestone), `st.latex`, sliders (unique keys),
   figure via `common.show`, metrics/table, one-line interpretation (`st.success`) with live numbers.
5. **Tests:** `tests/test_model.py` `sse_curve` (minimum at `simple_regression` slope, values = direct
   SSE). `tests/test_app.py`: Math page runs, 7 tabs, Newton default root 4.44 h (21 Jun) in table, set
   t₀ 11.5 → warning shown, n slider changes run, no exception.
6. **Docs:** ROADMAP (tick Page 2 box + 7 sub-boxes, decision-log row M-decisions N1–N5), M4_PLAN step 4c
   (plan + as built), CLAUDE.md status/architecture.

#### Decisions (N1–N5)
- **N1** Live computation via package functions; only the 2-D grid and E(β) come from JSON (60 s / 20 s jobs).
- **N2** Tabs + one fragment per tab (fast reruns, presentation friendly).
- **N3** Edge cases shown, not hidden (Newton wrong root / no start at noon; Riemann = trapezoid over whole day).
- **N4** Figures in `plots.math_*`; new math only in the package (`model.sse_curve`).
- **N5** Regression feature = cloud cover only (no radiation: leakage rule), train years 2005–2022.

#### Verification
- `uv run pytest` all pass; basedpyright 0 errors; app health 200 on localhost.
- Render each `math_*` figure once to PNG in the scratchpad and look at it (labels, overlaps).
- `data/processed/`, `reports/figures/` untouched. Propose commit groups as text.

#### As built (differences from the plan)
- Figures rendered once and checked: Newton labels near the root are thinned out, the FTC plot shows
  −600 … 1450 W/m² (night part only as context), the rules legend got head room.
- Numerical differences: Δt is a `select_slider` (1, 2, 5, … 60 min); default t = 10.5 h, where the
  curvature makes the secants visibly different.
- Optimization metric names the closed-form β* = atan(B/A) (29.5°) next to the Brent optimum (30.0°).
- Beta tab: beta CDF via `scipy.stats.beta.cdf`, fits cached per season (`common.beta_fit_season`).
- Tests: `test_sse_curve_is_parabola_with_minimum_at_least_squares_slope`; app: 7 tabs, Newton 4.4408 h on
  21 June, t₀ 11.5 → warning, dα/dt = 0 at noon, other widgets run. 130 tests pass, basedpyright 0 errors,
  `data/processed/` and `reports/figures/` untouched.

## Step 5 (optional) — Taylor approximation of power near noon

**Plan v3, after 3 read-analyze-improve rounds.**

Review log:
- **v1 → v2:** v1 fitted a parabola (`np.polyfit`) to measured PVGIS hourly power around noon. Wrong tool: (1)
  only ~5 HH:10 samples within ±2 h, (2) clouds break smoothness, (3) a least-squares fit is not a Taylor
  polynomial (Taylor uses the derivatives at one point). → Use the smooth clear-sky power (`power.clearsky`,
  same model as M2/M3) on a fine grid, derivatives at solar noon by central differences, plus an exact
  analytic case (beam on a south panel, no atmosphere: cos θ = a + b cos h) where the Taylor series of cos
  and its remainder bound are known (course math).
- **v2 → v3 (read-only prototype, 5 kWp, 35° S, 25 °C):** expansion point = solar noon from `sun.to_clock`
  (21 Jun 12.59 h CEST, 21 Dec 11.53 h CET); P′(noon) = 2 W/h vs P₀ = 4,192 W and argmax within 1 min, so noon
  is the maximum and odd terms are ~0 (south-facing ⇒ almost symmetric). June: P″ = −296 W/h², error < 1 %
  within ±2.5 h, < 5 % within ±3.7 h. Area under the Taylor parabola = 29.7 vs 32.7 kWh (91 %); December
  99 %. Real curvature is larger than the cos model (June −0.071 vs −0.065 per h², Dec −0.113 vs −0.073):
  air mass grows away from noon, so the atmosphere bends the curve more → explained, not hidden.
- **v3 check:** P″ is stable across grid steps (10 s … 5 min all −296.4 W/h²), so `np.gradient` twice is
  fine (same as `optimize.derivatives`). One clear day takes 49 ms → the app can compute live. Earlier
  figures must stay byte-identical (`make_figures.py` regenerates all): compare md5 before/after.

### Context
ROADMAP M4 still lists *"(Optional) Taylor approximation of power near noon"*. Taylor expansion is a course
learning outcome; M4 step 2 used it in 2-D for installation errors. This step applies the 1-D Taylor
polynomial to the daily power curve: how well does a parabola describe power around midday, how far does
it hold, and what does it give for daily energy.

### What it is (study notes, = module docstring)
1. **Taylor polynomial** around solar noon (s = solar time − 12 h):
   P(s) ≈ P(0) + P′(0)s + ½P″(0)s² (+ P‴/6 s³ + P⁗/24 s⁴). P′(0) ≈ 0 at the maximum, P″(0) < 0 (concave).
2. **Exact case, no atmosphere:** beam on a south panel of tilt β: cos θ = a + b cos h, a = sin δ sin(φ−β),
   b = cos δ cos(φ−β), h = 15°·s. cos h = 1 − h²/2! + h⁴/4! − …; alternating series ⇒ remainder after the
   h² term ≤ h⁴/24 (after h⁴: ≤ h⁶/720), Lagrange form R = cos(ξ)·h⁴/4!.
3. **Real clear sky:** P″ from central differences on a 30 s grid; error vs |s| gives the validity window.
4. **Integral of the parabola:** P(s) = P₀ − ½|P″|s² is ≥ 0 for |s| ≤ s₀ = √(2P₀/|P″|); ∫ = (4/3)·P₀·s₀
   (antiderivative of a polynomial) → a one-line daily-energy estimate, compared with the true area.

### Implementation
1. **New `src/solar_gjilan/taylor.py`** (docstring = study notes):
   - `noon_clock_hours(date) -> float` (`sun.to_clock(12, [date])`, hours since local midnight).
   - `clear_day(date, tilt=cfg.REF_TILT, step_s=30) -> (s, p)` (`energy.clearsky_day`, shifted to solar noon).
   - `noon_derivatives(s, p) -> dict(p0, p1, p2, p4)` (`np.gradient`, interpolated at s = 0).
   - `taylor_poly(s, d, order=2)`; `validity_window(s, p, approx, tol) -> float` (largest |s| before rel.
     error > tol, relative to P₀).
   - `parabola_energy(p0, p2) -> dict(s0, kwh)` (4/3·P₀·s₀).
   - `cos_coefficients(n, tilt) -> (a, b)`; `cos_taylor(h, order)`; `cos_remainder_bound(h, order)`.
   - `year_ratio(tilt, step_s=300)`: parabola kWh / true clear-sky kWh for each day of 2023 (≈ 7 s).
   - `build_summary()` → `data/processed/taylor_summary.json` (21 Mar, 21 Jun, 21 Dec: P₀, P′, P″, P⁗,
     windows 1 % / 5 %, parabola vs true kWh, cos-model curvature, max errors orders 2/4 within ±3 h, year
     ratio min/mean/max); `main()` CLI.
2. **`plots.taylor_noon(summary, frames)` → `fig22_taylor_noon.png`**: (a) 21 Jun clear-sky P with the
   order-2 Taylor parabola and the 1 % / 5 % windows; (b) relative error vs |s| (log y) for the 3 dates +
   cos model orders 2/4 with the remainder bound; (c) parabola/true daily kWh over the year. Wired in
   `scripts/make_figures.py`.
3. **Notebook `04_temperature_azimuth_payback.ipynb` Part D § 25–29** (formula → code → result →
   interpretation, week labels: week 6 linear approximation / learning outcome Taylor expansion, weeks 4–6
   derivatives, weeks 8–9 integrals): 25 Taylor of cos (exact case, remainder bound); 26 derivatives at noon
   on the clear-sky curve; 27 how far the parabola holds (windows, fig22); 28 parabola integral vs true kWh;
   29 limitations (clear sky only, 25 °C, isotropic, south-facing; atmosphere explains extra curvature).
   Kernel stays `solar_energy_potential_in_gjilan`; execute with nbconvert.
4. **App Math page:** 8th tab "Taylor": day slider, order radio (2 / 4), window slider ±1–6 h → clear-sky
   curve + Taylor polynomial (`plots.math_taylor`), metrics P₀, P″, 1 % window, parabola kWh vs true.
5. **Tests `tests/test_taylor.py`** (offline): synthetic p = a + b cos(πs/12) → `noon_derivatives` gives
   p1 ≈ 0, p2 = −b(π/12)²; `parabola_energy` = `scipy.integrate.quad` of the parabola; cos remainder bound
   ≥ actual error; real 21 Jun clear sky: |P′| < 0.01·P₀ per h, 1 % window 2.3–2.7 h, parabola/true 0.88–0.94.
   `tests/test_app.py`: 8 tabs, Taylor tab runs.
6. **Docs:** ROADMAP (tick optional box, decision-log row P1–P4), M4_PLAN step 5, CLAUDE.md (status, command
   `uv run python -m solar_gjilan.taylor`, architecture, sanity values), README usage line.

### Decisions (P1–P4)
- **P1** Clear-sky model curve (smooth), not measured hourly data; expansion point = solar noon.
- **P2** Exact analytic case (cos model) shown next to the real curve; the curvature difference is explained
  by air mass.
- **P3** Own module `taylor.py` + `taylor_summary.json` (pattern of M4 steps 1–3); power at 25 °C, 35° S
  (reference panel of M2), 5 kWp.
- **P4** App tab computed live (49 ms per day).

### Verification
- `uv run python -m solar_gjilan.taylor`; `uv run python scripts/make_figures.py` (fig01–21 md5 unchanged,
  fig22 new, looked at); notebook executes; `uv run pytest`; basedpyright 0 errors; app health 200.
- Propose commit groups as text.

### As built (differences from the plan)
- Grid 60 s, not 30 s: P″ is the same from 10 s to 5 min, but P⁗ from four repeated differences is round-off
  noise at 10 s (−42 vs +25 W/h⁴) and stable from 30 s on.
- Found while building: in December the order-4 polynomial holds a *shorter* 1 % window than order 2 (±3.35
  vs ±3.88 h). Power drops to 0 with a kink at sunset 4.3 h after noon, which no polynomial follows; this is
  explained in the docstring, notebook § 27 and the app tab.
- Results: 21 Mar / 21 Jun / 21 Dec P″ −349 / −296 / −367 W/h²; 1 % window (order 2) ±2.45 / ±2.51 / ±3.88 h;
  parabola 93.5 / 90.9 / 99.2 % of the clear-sky kWh; over 2023 90.5–99.7 % (mean 94.3 %).
- Notebook 04 Part D § 25–30 (incl. one-line answers); Math page tab 8 "Taylor" (day, order 2/4, window).
- `tests/test_taylor.py` (5 tests); app tests: 8 tabs, Taylor widgets. 135 tests pass, basedpyright 0 errors;
  fig01–21 byte-identical (md5), fig22 new.
