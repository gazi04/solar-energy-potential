# Solar Energy Potential in Gjilan

**Applying Calculus and Machine Learning to Real Radiation Data**

Course project for *Mathematics for Machine Learning* (MSc Control Systems and AI, Public University "Kadri Zeka", Gjilan).

Main question: **how much electricity would solar panels produce on a house in Gjilan (42.46° N, 21.47° E), and how should they be installed to produce the most?**

The course math (trigonometry, derivatives, Newton's method, numerical integration, optimization, least squares, probability) is applied to 19 years of real hourly data using pvlib, NumPy, SciPy and scikit-learn.

## Data

| Source | Content | Period |
|---|---|---|
| [PVGIS-SARAH3](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en) (EU JRC) | hourly beam/diffuse irradiance, sun height, modelled PV power (5 kWp, 14 % loss), flat and 35° tilt; official PVcalc estimate | 2005–2023 |
| [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) ERA5 | hourly temperature, humidity, cloud cover, wind, radiation | 2005–2023 |

166,536 hourly rows per source; no missing rows, no NaNs, but 437 daylight hours (438 with the pvlib elevation used in cleaning) where PVGIS stores missing satellite data as 0 (handled in cleaning; see [data/README.md](data/README.md#known-issues)). Raw data is about 25 MB in `data/raw/`. File roles, columns and units: [data/README.md](data/README.md).

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                   # Python 3.13 venv + dependencies
uv run python -m solar_gjilan.download    # download data once (~1 min); later runs use the cache
```

Register the project venv as a Jupyter kernel (once per machine). Notebooks name this kernel in their metadata, so editors (JupyterLab, VS Code, Neovim/molten) pick it automatically:

```bash
uv run python -m ipykernel install --user --name solar_energy_potential_in_gjilan
```

`--force` re-downloads; `--only pvgis` or `--only openmeteo` downloads a single source.

## Usage

```bash
uv run python -m solar_gjilan.clean       # build data/processed/ (offline)
uv run python -m solar_gjilan.energy      # M2: own POA, power, kWh vs PVGIS → data/processed/energy_summary.json
uv run python -m solar_gjilan.optimize    # M3: optimal tilt → data/processed/optimize_summary.json
uv run python -m solar_gjilan.temperature # M4: temperature derating → data/processed/temperature_summary.json
uv run python -m solar_gjilan.orientation # M4: best tilt + azimuth → data/processed/orientation_summary.json
uv run python -m solar_gjilan.payback     # M4: payback, NPV, IRR → data/processed/payback_summary.json
uv run python -m solar_gjilan.model       # M3: daily kWh from weather (regression) → model_summary.json
uv run python -m solar_gjilan.probability # M3: bad days, Markov chain, streaks → probability_summary.json
uv run python scripts/make_figures.py     # regenerate reports/figures/*.png (fig01–fig20)
uv run jupyter lab                        # open notebooks/
uv run pytest                             # tests (offline)
uvx basedpyright --pythonpath .venv/bin/python   # type check (0 errors)
```

Slides (Marp markdown):

```bash
npx @marp-team/marp-cli --no-stdin reports/slides/hw1_idea.md --html -o reports/slides/hw1_idea.html
CHROME_PATH=/usr/bin/brave npx @marp-team/marp-cli --no-stdin reports/slides/hw1_idea.md --pdf --allow-local-files   # needs a Chromium-based browser
npx @marp-team/marp-cli --no-stdin reports/slides/hw2_v1.md --html -o reports/slides/hw2_v1.html
npx @marp-team/marp-cli --no-stdin reports/slides/hw3_v2.md --html -o reports/slides/hw3_v2.html
```

## Layout

```
src/solar_gjilan/   config, download, data, sun, clean, derivatives, power, energy, optimize, model, probability, temperature, orientation, payback, plots
scripts/            figure generation
notebooks/          narrative notebooks, one per milestone
tests/              pytest, small fixtures from real data
data/raw/           cached downloads, one folder per source (CSV + .meta.json)
reports/            figures, slides, report
docs/               project context, roadmap, milestone plans
```

## Status

See [docs/ROADMAP.md](docs/ROADMAP.md). M0 (setup, data, first plots, idea slides) and M1 (sun geometry, Newton sunrise/sunset, derivatives, cleaned data in `data/processed/`, notebook `01_sun_geometry_and_cleaning`, HW2 slides) are done. M2 (panel power via the dot product, isotropic transposition, numerical integration; own estimate 6,977 kWh/yr for 5 kWp at 35° vs PVGIS 6,554, notebook `02_power_and_integrals`, HW3 slides) is done. M3 (best tilt 30° = 6,996 kWh/yr, +10.4 % vs flat; daily kWh from weather R² 0.83; 21 % bad days, 47 % in January, winter streaks up to 14 days; notebook `03_optimization_regression_probability`, HW4 slides) is done. M4 step 1 (temperature derating, Faiman model: 6,700 kWh/yr free-standing, −4.0 %; 6,478 on a roof, −7.1 %; now +2.2 % vs PVGIS; notebook `04_temperature_azimuth_payback`) is done. M4 step 2 (azimuth: best 30° facing south; SE/SW roofs −4 %, east/west −11 to −15 %, north −20 to −33 %; notebook 04 Part B) is done. M4 step 3 (payback: 9.66 c/kWh with the day/night tariff, 5 kWp on a south roof pays back in 6.9 years, 8.8 discounted at 5 %; NPV €4,135, IRR 13.6 %; notebook 04 Part C) is done. Next: two-page Streamlit app.
