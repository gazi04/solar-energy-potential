# M4 Plan — Extras: temperature, azimuth, payback, app

> Status: **step 1 (temperature derating) and step 2 (azimuth) done (2026-12-03)**; payback and the app are planned later in this file.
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
Not planned yet (see ROADMAP M4).
