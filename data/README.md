# Data

All files in `raw/` are downloaded by `uv run python -m solar_gjilan.download` and never edited by hand.
Cleaned and combined tables produced by the project go to `processed/`.

Location: Gjilan, 42.46° N, 21.47° E · Period: 2005–2023 · All timestamps UTC.

## Files and their role

| File | Source | Role | Content |
|---|---|---|---|
| `raw/pvgis/input/hourly_horizontal_2005_2023.csv` | PVGIS `seriescalc` | **input** | hourly irradiance on a flat surface, sun height, PV power of a flat 5 kWp system |
| `raw/pvgis/reference/hourly_tilt35_2005_2023.csv` | PVGIS `seriescalc` | **reference** | same, on a 35° south-facing panel; checks our own tilted-panel calculation hour by hour |
| `raw/pvgis/reference/pvcalc_optimal.json` | PVGIS `PVcalc` | **reference** | official long-term estimate: optimal tilt (35°) and azimuth, yearly kWh (6,554) |
| `raw/openmeteo/era5_hourly_2005_2023.csv` | Open-Meteo archive (ERA5) | **input** | hourly weather: temperature, humidity, cloud cover, wind, radiation |

- **Input**: the project's math runs on it.
- **Reference**: PVGIS's own answer, used only to check our results.

PVGIS files are split into `input/` and `reference/` folders by role. All Open-Meteo data is input, so it has no subfolders.

Each hourly CSV has a `.meta.json` next to it: request URL and parameters, download time, and the API's description of the data (settings used, column units). The hourly rows exist only once, in the CSV.

Each CSV has 166,536 rows (19 years × 8,760 h + 4 leap days × 24 h), with no missing rows and no empty values. **But PVGIS stores some missing data as zeros; see Known issues.**

## Columns

### PVGIS hourly (`raw/pvgis/{input,reference}/hourly_*.csv`)

| Column | Renamed in code to | Unit | Meaning |
|---|---|---|---|
| `time` | index | UTC, `YYYYMMDD:HHMM` | values are stamped at minute 10 of each hour |
| `P` | `P_W` | W | PV power, 5 kWp system, 14 % losses (PVGIS model) |
| `Gb(i)` | `Gb` | W/m² | beam (direct) irradiance on the plane |
| `Gd(i)` | `Gd` | W/m² | diffuse irradiance on the plane |
| `Gr(i)` | `Gr` | W/m² | ground-reflected irradiance on the plane (0 for a flat surface) |
| `H_sun` | `sun_height` | ° | sun elevation above the horizon |
| `T2m` | `T2m` | °C | air temperature at 2 m |
| `WS10m` | `WS10m` | m/s | wind speed at 10 m |
| `Int` | `reconstructed` | 0/1 | 1 = radiation value reconstructed by PVGIS (all 0 here) |

"Plane" means the panel surface: horizontal in the `horizontal` file, 35° south in the `tilt35` file.

### Open-Meteo hourly (`raw/openmeteo/era5_hourly_2005_2023.csv`)

| Column | Unit | Meaning |
|---|---|---|
| `time` | UTC, ISO 8601 | full hour; radiation values are the mean of the **preceding** hour |
| `temperature_2m` | °C | air temperature at 2 m |
| `relative_humidity_2m` | % | relative humidity at 2 m |
| `cloud_cover` | % | total cloud cover |
| `wind_speed_10m` | **km/h** | wind speed at 10 m (PVGIS uses m/s) |
| `shortwave_radiation` | W/m² | global horizontal irradiance |
| `direct_radiation` | W/m² | direct radiation on a horizontal surface |
| `diffuse_radiation` | W/m² | diffuse radiation |

ERA5 is a 0.25° grid; the nearest grid point is 42.5° N, 21.5° E (513 m).

## Known issues

**PVGIS zero-filled gaps.** In 437 daylight hours (0.57 % of hours with the sun above 5°), PVGIS reports `Gb = Gd = Gr = P = 0` **and** `H_sun = 0` although the sun is up. These are missing satellite data, not clouds:

- the sun height is 0 too, which is geometry and cannot be caused by weather;
- Open-Meteo reports a mean of 335 W/m² in the same hours;
- even heavy overcast gives some diffuse light, never exactly 0 at midday;
- `Int` (reconstructed) is 0, so PVGIS does not flag them.

They occur as 14 full days (2005-04-18, 2008-01-23, 2008-03-01, 2008-03-06, 2008-05-17/18/19, 2009-04-18/19, 2009-08-15/16, 2014-12-02, 2016-10-16/17) plus scattered single hours (226 days have at least one). 2008 (85 h) and 2009 (111 h) are worst. The same hours are zero in the `tilt35` file. Impact: yearly totals about 0.5 % too low; the 14 days would look like 0 kWh days.

Detection: our computed sun elevation > 5° while `H_sun == 0`. (Below about 2° PVGIS also reports `H_sun = 0` at ordinary sunrise/sunset, so a lower threshold would give false alarms.) Handled by `solar_gjilan.clean`, see Processed files below. (With pvlib's elevation the rule finds 438 hours.)

## Processed files (`processed/`)

Built offline from `raw/` by `uv run python -m solar_gjilan.clean`. Load them with `clean.load_hourly()` and `clean.load_daily()`.

| File | Content |
|---|---|
| `hourly_2005_2023.csv` | 166,535 rows, one per UTC hour [HH:00, HH+1:00), index `time` (ISO, `Z`) |
| `daily_2005_2023.csv` | 6,939 local days (Europe/Belgrade, days with ≥ 23 rows), index `date` |
| `quality_report.json` | alignment lag correlations, value-check counts, gap sensitivity per threshold, gap runs and per-year counts, fill validation, incomplete dates, yearly kWh three ways |
| `energy_summary.json` | M2 (`uv run python -m solar_gjilan.energy`): own POA vs PVGIS 35° per sky model, albedo sensitivity, monthly bias, daily/yearly kWh own vs PVGIS vs PVcalc, per-year kWh, waterfall, integration-rule comparisons (exact H0 study, clear-sky step study, hourly data), clear-sky days |
| `optimize_summary.json` | M3 (`uv run python -m solar_gjilan.optimize`): best tilt (grid + Brent), gain vs flat, 1 %/2 % bands, closed-form A, B, C and β* (year and per month), E′/E″ checks, best tilt per month, re-tilt gains, sky-model comparison, full E(β) grid 0–90° (yearly and per month) for the M4 app |
| `model_summary.json` | M3 (`uv run python -m solar_gjilan.model`): daily-kWh regression on complete days, train 2005–22 / test 2023: simple and multiple least squares (coefficients, least-squares checks), random forest, feature ablation with leave-one-year-out RMSE, correlations |
| `probability_summary.json` | M3 (`uv run python -m solar_gjilan.probability`): monthly clear-sky envelope k_m, ERA5-clear check, quantile sensitivity, P(bad) per month with year spread, daily kWh per season, beta (MLE) fits, Markov chains (all/Oct–Mar/Apr–Sep), streak lengths and survival, longest streak per winter |
| `temperature_summary.json` | M4 (`uv run python -m solar_gjilan.temperature`): Faiman cell temperature (free-standing, roof-mounted) at 35°, yearly/monthly kWh and loss vs 25 °C, energy-weighted and max cell temperature, model/input/γ sensitivity, +1 °C differential, PVGIS validation (waterfall, monthly residual), worst day, E(β) grids per mounting for the M4 app |
| `payback_summary.json` | M4 (`uv run python -m solar_gjilan.payback`): inputs (tariffs, hours, VAT, cost, d, r, lifetime), low-tariff share, base measures (kWh, EUR/yr, value per kWh, simple/degradation/discounted payback, NPV, IRR, LCOE), Newton check, savings limit, scenarios (scenario → measures), differentials, roofs (table → pitch → direction: kWh, EUR, c/kWh, payback), cumulative cash flows, sensitivity grid (value 4–18 c × cost 400–1,200 €/kWp; null = no payback within 25 yr). Money in EUR incl. 8 % VAT |
| `orientation_summary.json` | M4 (`uv run python -m solar_gjilan.orientation`): per mounting (free-standing headline, 25 °C, roof) the E grid tilt 0–90° (2°) × azimuth 0–355° (5°) for the app, optimum (grid + L-BFGS-B), gradient, Hessian, eigenvalues, 1/2/5 % bands, roof table (8 directions × 5 pitches), best tilt per azimuth; headline also install-error Taylor table, SE 30° differentials, east–west split; closed form (25 °C), PVcalc orientation, morning beam share |

**Time key.** PVGIS `HH:10` is mapped to `HH`. Open-Meteo `HH+1:00`, the mean of the preceding hour, is also mapped to `HH`. The last hour (2023-12-31 23:00 UTC) has no Open-Meteo partner and is dropped by the inner join; it is 1 Jan 2024 in local time anyway.

**Hourly columns**

| Column | Unit | Meaning |
|---|---|---|
| `ghi`, `bhi`, `dhi` | W/m² | PVGIS global, beam, diffuse on a horizontal plane (NaN in unfilled gaps) |
| `p_w` | W | PVGIS PV power, flat 5 kWp |
| `poa35`, `p35_w` | W/m², W | PVGIS 35° reference (validation only, same gap mask) |
| `sun_height_pvgis`, `t2m_pvgis`, `ws10m_pvgis` | °, °C, m/s | PVGIS sun height, temperature, wind |
| `ghi_era5`, `bhi_era5`, `dhi_era5` | W/m² | Open-Meteo ERA5 radiation (hour mean) |
| `temp_era5`, `rh_era5`, `cloud_era5`, `wind_era5` | °C, %, %, m/s | ERA5 weather (wind converted from km/h) |
| `elevation`, `solar_time`, `declination` | °, h, ° | our sun position (pvlib) at the PVGIS stamp HH:10 |
| `g0` | W/m² | extraterrestrial irradiance on a horizontal plane |
| `qc_flag` | bool | any value check violated (none in this data) |
| `pvgis_gap` | bool | zero-filled PVGIS gap (elevation > 5° and `sun_height == 0`) |
| `filled` | bool | gap hour filled by interpolating the clearness ratio k = X / g0 |

**Gap handling.** Gaps of ≤ 2 h are filled when the hours on both sides are valid. If one neighbour is night, k of the daylight neighbour is held constant. Of the 438 gap hours, 256 are filled and 182 (26 runs of 3–14 h) stay NaN. Fill error on 500 hidden real hours: RMSE ≈ 21 % of the mean.

**Daily columns:** `e_kwh`, `e35_kwh` (kWh), `h_kwh_m2`, `h0_kwh_m2` (kWh/m²), `kt_daily = h/h0`, daylight means `temp_era5_day`, `cloud_era5_day`, `wind_era5_day`, `rh_era5_day`, `n_gap_hours`, `n_filled_hours`, `complete` (no NaN daylight hour; 26 days are False). The 9 full-gap days (no valid hour at sun > 5°) have NaN `e_kwh`, `h_kwh_m2`, `e35_kwh`, `kt_daily` instead of a false 0. Energies are left Riemann sums (Σ X · 1 h).

**Yearly kWh, flat 5 kWp** (÷ 19 years): raw zeros 5,618 · gap-filled 5,634 · complete-day mean 5,648 (+0.5 %). At 35°: 6,488 · 6,507 · 6,523.

## Plausibility checks passed

- No negative values, no radiation at night, GHI never above extraterrestrial irradiance (max ratio 0.94).
- Sun height matches the textbook formula within 0.35° on average (M0 check, Cooper/Milne at HH:00). M1 with pvlib SPA at the true stamp HH:10: mean error 0.10°, max 0.39° over 80,139 daylight hours.
- No stuck (repeated) values; weather within plausible ranges (−21 to 41 °C).
- Yearly GHI 1,466 kWh/m² (±3.5 % between years).
- PVGIS vs Open-Meteo daily GHI: r = 0.94, Open-Meteo +1.5 % per year but +10–15 % in winter (PVGIS preferred for radiation).
- Daily clearness vs cloud cover: r = −0.78.

## Caveats

- PVGIS values come from satellite images and a PV model, not from a metered panel.
- ERA5 is a reanalysis (a weather model constrained by observations), not station measurements.
- PVGIS (`HH:10`) and Open-Meteo (`HH:00`, mean of the preceding hour) use different time stamps; `clean.py` aligns them (lag-correlation peak moves from −1 h to 0 h). About 20 min of offset remains (point at HH:10 vs hour mean centred at HH:30). Open-Meteo **instantaneous** variables (`temp_era5`, `wind_era5`, `rh_era5`, `cloud_era5`) are values *at* HH+1:00, so on key HH they sit 50 min after the PVGIS sample (temperature correlates best with PVGIS `T2m` when shifted 1 h: r 0.986 vs 0.979). Daily means are barely affected; hourly temperature work (M4) uses PVGIS `t2m_pvgis`/`ws10m_pvgis`, which are on average 1.26 °C colder than Open-Meteo (cause not identified; both grid elevations ≈ 515 m).
