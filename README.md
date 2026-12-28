# Solar Energy Potential in Gjilan

**Applying Calculus and Machine Learning to Real Radiation Data**

Course project for *Mathematics for Machine Learning* (MSc Control Systems and AI, Public University "Kadri Zeka", Gjilan).

Main question: **how much electricity would solar panels produce on a house in Gjilan (42.46° N, 21.47° E), and how should they be installed to produce the most?**

## Abstract

<!-- abstract:start (copy of the abstract in reports/report.md; tests/test_report.py keeps them equal) -->
This project estimated how much electricity a rooftop solar system would produce in Gjilan,
Kosovo (42.46° N, 21.47° E), and how it should be installed, using 19 years (2005–2023) of hourly
satellite radiation from the EU's PVGIS service and ERA5 weather from Open-Meteo. The course
mathematics was applied step by step in Python. Trigonometric functions gave the sun's position
for every hour, Newton's method the sunrise, and derivatives and their numerical approximations
how fast the sun and the power change. A dot product turned horizontal radiation into radiation
on a tilted panel, and numerical integration (trapezoid and Simpson, tested against an exact
integral from the Fundamental Theorem) turned power into energy. A 5 kWp system at 35° was
estimated at 6,977 kWh per year at 25 °C, 6.5 % above the official PVGIS estimate; a cell
temperature model (a rational function of wind) brought this to 6,700 kWh and the gap to 2.2 %.
The yearly energy as a function of the tilt was studied through its derivatives: it rises to a
single maximum, then falls, and is concave. Maximising it, first over the tilt and then over tilt and direction with
gradient and Hessian, gave 30° facing south, 10.4 % more than a flat panel, with a flat top: any
south roof between 22° and 40° lost less than 1 %. Least squares on weather features predicted
daily energy with R² 0.83 on an unseen year, and 21 % of days were "bad" (below 30 % of a clear
day), almost all in winter and in streaks that a Markov chain describes. A geometric series gave
the economics: a 5 kWp roof system paid for itself in 6.85 years (8.79 years discounted at 5 %),
with a net present value of €4,135 over 25 years.
<!-- abstract:end -->

Full report: [reports/report.pdf](reports/report.pdf) (source `reports/report.md`).

## Answer for a household (5 kWp, roof-mounted, south, 30°)

| Question | Answer |
|---|---|
| Yearly energy | about 6,500 kWh (6,493; 6,700 free-standing at 35°) |
| Best orientation | 30° tilt, facing south; 22°–40° costs < 1 %; SE/SW −4 %; east/west −11 to −15 % |
| Gain vs a flat panel | +10.4 % |
| Value of the energy | 9.66 c/kWh (KESCO day/night tariff), €627 per year |
| Payback | 6.85 years (8.79 discounted at 5 %); NPV €4,135, IRR 13.6 % over 25 years |
| Bad days (< 30 % of a clear day) | 21 % of days: 47 % in January, 45 % in December, 2 % in July |

## Data

| Source | Content | Period |
|---|---|---|
| [PVGIS-SARAH3](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en) (EU JRC) | hourly beam/diffuse irradiance, sun height, modelled PV power (5 kWp, 14 % loss), flat and 35° tilt; official PVcalc estimate | 2005–2023 |
| [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) ERA5 | hourly temperature, humidity, cloud cover, wind, radiation | 2005–2023 |

166,536 hourly rows per source; no missing rows, no NaNs, but 437 daylight hours (438 with the pvlib elevation used in cleaning) where PVGIS stores missing satellite data as 0 (handled in cleaning; see [data/README.md](data/README.md#known-issues)). Raw data is about 25 MB in `data/raw/`. File roles, columns and units: [data/README.md](data/README.md). PVGIS output is satellite-modelled, not metered.

## Setup

Requires [uv](https://docs.astral.sh/uv/) (Python 3.13 is pinned and installed by uv).

```bash
uv sync                                   # .venv + dependencies (incl. dev: pytest, pandoc, typst)
uv run python -m solar_gjilan.download    # download data once (~1 min); later runs use the cache
```

`--force` re-downloads; `--only pvgis` or `--only openmeteo` downloads a single source. This is the only step that needs the network.

Register the project venv as a Jupyter kernel (once per machine). Notebooks name this kernel in their metadata, so editors (JupyterLab, VS Code, Neovim/molten) pick it automatically:

```bash
uv run python -m ipykernel install --user --name solar_energy_potential_in_gjilan
```

## Reproduce everything (offline)

Run in this order from the project root. Each step reads only the cached data and the files written by the steps above it.

```bash
# 1. clean data → data/processed/{hourly,daily}_2005_2023.csv, quality_report.json   (needed by every later step)
uv run python -m solar_gjilan.clean

# 2. results → data/processed/<name>_summary.json   (needed by the app, the report tests and the report text)
uv run python -m solar_gjilan.energy        # own POA, power, kWh vs PVGIS         → energy_summary.json
uv run python -m solar_gjilan.optimize      # optimal tilt                          → optimize_summary.json
uv run python -m solar_gjilan.model         # daily kWh from weather (regression)   → model_summary.json
uv run python -m solar_gjilan.probability   # bad days, Markov chain, streaks       → probability_summary.json
uv run python -m solar_gjilan.temperature   # temperature derating                  → temperature_summary.json
uv run python -m solar_gjilan.orientation   # best tilt + azimuth (~60 s)           → orientation_summary.json
uv run python -m solar_gjilan.payback       # payback, NPV, IRR, LCOE (~5 s)        → payback_summary.json
uv run python -m solar_gjilan.taylor        # Taylor approximation near noon (~8 s) → taylor_summary.json

# 3. figures → reports/figures/fig01–fig23.png (computed from data/processed/, not from the JSON files)
uv run python scripts/make_figures.py

# 4. notebooks (re-run top to bottom, outputs saved in place; run guide: notebooks/README.md)
for nb in notebooks/0*.ipynb; do uv run jupyter nbconvert --to notebook --execute --inplace "$nb"; done

# 5. report → reports/report.pdf (pandoc → Typst, ~5 s; uses reports/figures/)
uv run python scripts/build_report.py
uv run python scripts/build_report_sq.py    # academic report in Albanian → Gazmend_Halili_Potenciali_Diellor_Gjilan.docx
```

Where each figure is used:

| Figures | Topic | Notebook |
|---|---|---|
| fig01–fig03 | first look at the data | `00_first_look` |
| fig04–fig09 | sun position, Newton sunrise, derivatives, data quality | `01_sun_geometry_and_cleaning` |
| fig10–fig13 | dot product, tilted irradiance, integration error, yearly energy | `02_power_and_integrals` |
| fig14–fig18, fig23 | optimal tilt, regression, clear-sky reference, bad days, function study of E(β) | `03_optimization_regression_probability` |
| fig19–fig22 | temperature, orientation, payback, Taylor near noon | `04_temperature_azimuth_payback` |

## Interactive app

```bash
PYTHONPATH=src uv run streamlit run app/Home.py   # http://localhost:8501, needs the JSON summaries from step 2
```

Three pages: **Results** (mounting, tilt, azimuth, tariff, cost → yearly kWh, payback, NPV, IRR, bad-day probability), **Math** (9 tabs: first the function study of E(β), then one per course topic, each with a "Step by step" derivation using the slider's numbers) and **Presentation** (the final talk in 12 steps with Back/Next and live sliders; `http://localhost:8501/presentation?step=7` starts at step 7; same storyline as `reports/slides/final.pdf`). `PYTHONPATH=src` makes edits in `src/solar_gjilan` reload without a restart.

## Tests and type check

```bash
uv run pytest                                    # all tests, offline (~1 min; the app tests take ~45 s)
uvx basedpyright --pythonpath .venv/bin/python   # type check (0 errors)
```

`tests/test_report.py` checks the numbers quoted in `reports/report.md` (and this abstract) against the JSON summaries: if a result moves, update the text and rebuild the report.

## Slides (Marp)

```bash
npx @marp-team/marp-cli --no-stdin reports/slides/hw4_v3.md --html -o reports/slides/hw4_v3.html
CHROME_PATH=/usr/bin/brave npx @marp-team/marp-cli --no-stdin reports/slides/hw4_v3.md --pdf --allow-local-files   # needs a Chromium-based browser
```

Same for `hw1_idea`, `hw2_v1`, `hw3_v2` and the final presentation `final` (backup of the interactive app presentation, with speaker notes).

Before presenting: `uv run python scripts/preflight.py` checks everything the talk needs (files, slide PDF up to date, all 12 Presentation steps) offline and prints READY.

## Layout

```
src/solar_gjilan/   config, download, data, sun, clean, derivatives, power, energy, optimize, model, probability, temperature, orientation, payback, taylor, plots
app/                Streamlit app: Results, Math (9 tabs with step-by-step math), Presentation (final talk)
scripts/            figure generation, report build, presentation preflight
notebooks/          narrative notebooks, one per milestone (run guide + syllabus coverage map in notebooks/README.md)
tests/              pytest, small fixtures from real data
data/raw/           cached downloads, one folder per source (CSV + .meta.json)
data/processed/     cleaned tables and *_summary.json results
reports/            report (report.md → report.pdf), academic report in Albanian (report_sq.md → Word file in the root), figures, slides
docs/               project context, roadmap, milestone plans, presentation Q&A
```

## Status

See [docs/ROADMAP.md](docs/ROADMAP.md). M0–M5 are done: data and sun geometry, power and integrals, optimization, regression and probability, the approved extras (temperature, azimuth, payback, Taylor near noon, the app), cleaned and labelled notebooks, and the final report. M6 (presentation) is prepared: the talk runs as the app's Presentation page with Marp PDF slides as backup ([storyline and checklists](docs/plans/M6_PLAN.md), [Q&A on the derivations](docs/M6_QA.md)); left: timed rehearsals and the talk.
