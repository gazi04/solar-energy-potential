# M0 Plan — Setup, data download, first plot, idea slides (HW1)

## Context

Repo holds only `docs/` (context, roadmap) and `CLAUDE.md`; no code. M0 in `docs/ROADMAP.md` = first milestone / HW1: working project skeleton, real data cached on disk, first real-data chart, idea-presentation slides. Everything later (sun geometry, integrals, optimization, regression) depends on the cached data and package layout created here.

User decisions: English; `uv`; hybrid `src/` package + notebook; slides in **Marp markdown**; **small first-look notebook** yes; Claude runs **no git commands**.

Verified API facts (live calls, 2026-10-31):
- PVGIS v5.3 `seriescalc`, SARAH3, `angle=0, components=1, pvcalculation=1` → `outputs.hourly` rows `{time:"20230101:0010", P (W), Gb(i), Gd(i), Gr(i) (W/m²), H_sun (deg), T2m, WS10m, Int}`; 8760 rows/yr; `inputs.location.elevation = 515 m`. `H_sun` = free reference for our sun-elevation code (M1). `Int=1` = reconstructed values → quality flag.
- Open-Meteo archive with `models=era5&timezone=GMT` → column arrays `hourly.time` ISO, snaps to ERA5 grid point 42.5 N / 21.5 E, elevation 513 m.
- Tooling: `uv` present, system Python 3.14 (uv will fetch 3.13), `npx` present, no Chromium/LibreOffice/pandoc.

## Layout created

```
pyproject.toml / uv.lock / .python-version (3.13)
.gitignore                     # .venv, __pycache__, .ipynb_checkpoints, *.egg-info
README.md
src/solar_gjilan/              # installable package (uv src layout)
  __init__.py
  config.py                    # constants only
  download.py                  # fetch + cache, CLI
  data.py                      # load cached raw files → tidy DataFrames
  plots.py                     # figure functions (return fig, save PNG)
scripts/make_figures.py        # regenerates reports/figures/*.png
notebooks/00_first_look.ipynb
tests/test_data.py             # offline parsing tests with tiny fixtures
tests/fixtures/                # 1–2 day sample JSON for PVGIS + Open-Meteo
data/raw/   data/processed/    # (processed empty until M1)
reports/figures/  reports/slides/hw1_idea.md (+ exported .html)
```

Package name `solar_gjilan` (src layout) instead of bare `src/` from context doc: imports become `from solar_gjilan import data`; tests work after `uv sync` without path hacks. Update `CLAUDE.md` commands/architecture accordingly.

## Steps

### 1. Project setup
- `uv init --package --name solar-gjilan --python 3.13` (keeps existing files), `uv python pin 3.13`.
- `uv add numpy pandas scipy matplotlib scikit-learn requests`
- `uv add --dev pytest jupyterlab ipykernel nbformat nbconvert`
- `.gitignore`, `README.md` (purpose, `uv sync`, download, figures, tests, notebook).

### 2. `config.py`
`LAT=42.46, LON=21.47, TZ="Europe/Belgrade"`, `START_YEAR=2005, END_YEAR=2023`, `PEAK_KWP=5.0, LOSS_PCT=14.0`, `REF_TILT=35`, paths `ROOT, RAW_DIR, PROCESSED_DIR, FIG_DIR` from `Path(__file__)` parents, API base URLs.

### 3. `download.py` — fetch once, cache forever
- Helper `_fetch_json(url, params) -> dict`: `requests.get(timeout=120)`, `raise_for_status`, retry up to 3× with backoff on network/5xx/429.
- Helper `_cached(path, fetch_fn, force)`: skip if file exists unless `--force`; write atomically (tmp file → rename).
- Datasets (each saved as raw JSON exactly as returned + a flat CSV next to it; JSON keeps `inputs/meta` provenance):
  1. `pvgis_hourly_horizontal_2005_2023` — seriescalc, angle 0, aspect 0, components 1, pvcalculation 1, 5 kWp, 14 % loss, `usehorizon=1`. One request for all years (~166k rows). Fallback: if request fails/too large, chunk per ~5 years and concatenate.
  2. `pvgis_hourly_tilt35_2005_2023` — same with angle 35 (validation for M2 transposition).
  3. `pvgis_pvcalc_optimal` — PVcalc 5 kWp, 14 %, `optimalangles=1` (official yearly kWh + optimal tilt/azimuth); also `pvgis_pvcalc_tilt35`.
  4. `openmeteo_era5_hourly_2005_2023` — archive API, `models=era5`, `timezone=GMT`, hourly `temperature_2m, relative_humidity_2m, cloud_cover, wind_speed_10m, shortwave_radiation, direct_radiation, diffuse_radiation`; one request per year (19 calls, 1 s pause, avoids heavy-request limits), concatenated to one CSV, per-year raw JSON kept.
- CLI: `uv run python -m solar_gjilan.download [--force] [--only pvgis|openmeteo]`; prints file, rows, date range, size.
- After download: assert year coverage (2005-01-01 → 2023-12-31), print counts. If SARAH3 range differs, record actual range in README/config.

### 4. `data.py` — loaders (no cleaning beyond parsing; full cleaning is M1)
- `parse_pvgis_time(series)`: `"%Y%m%d:%H%M"` → tz-aware UTC.
- `load_pvgis_hourly(tilt=0) -> DataFrame` indexed UTC, columns renamed: `P_W, Gb, Gd, Gr, sun_height, T2m, WS10m, reconstructed` + derived `GHI = Gb+Gd+Gr` (for angle 0, Gr≈0).
- `load_openmeteo_hourly() -> DataFrame` indexed UTC.
- `load_pvcalc(name) -> dict` with yearly kWh, optimal angles.
- `daily_energy(df) -> Series` kWh/day = sum of hourly P (W·1 h)/1000 (hourly rectangle sum; proper integration rules come in M2 — note in docstring).
- `quick_summary(df)`: rows, start/end, missing hours vs full hourly range, NaN counts, % reconstructed.

### 5. Figures (`plots.py`, run via `scripts/make_figures.py`)
Read `dataviz` skill before writing chart code. Figures saved to `reports/figures/` (PNG 200 dpi, also used by slides):
1. **fig01_summer_vs_winter_day.png** — headline HW1 plot: clearest real June day vs clearest real December day (selected automatically = highest daily GHI in that month of 2023), local clock time x-axis (Europe/Belgrade), GHI split into beam + diffuse, secondary panel with 5 kWp PV power. Title states date and daily kWh.
2. **fig02_monthly_energy.png** — mean daily kWh per month (5 kWp, horizontal & 35° tilt), with min–max range across 2005–2023. Shows seasonality + interannual spread; previews the tilt question.
3. **fig03_data_overview.png** (optional, cheap) — daily irradiation heatmap year × day-of-year; shows data completeness and clouds visually.
Selection logic for "clearest day" lives in `data.py` (`clearest_day(df, year, month)`), so the notebook and script share it.

### 6. Notebook `notebooks/00_first_look.ipynb`
Built with `nbformat` from a small builder snippet (not kept), then executed with `uv run jupyter nbconvert --to notebook --execute --inplace`. Sections: purpose → load cached data (`data.load_*`) → `quick_summary` tables → the 3 figures via `plots.*` → short notes on what the data says and what M1 does next. Registers kernel via ipykernel in project venv.

### 7. Tests `tests/test_data.py` (offline, fixtures)
- Fixtures: trimmed real responses (1 day PVGIS, 1 day Open-Meteo) saved under `tests/fixtures/`.
- `parse_pvgis_time` → UTC, minute 10; `load_*` column names/dtypes; `daily_energy` on fixture equals hand-computed sum; `clearest_day` picks expected date on synthetic frame; `quick_summary` detects an injected missing hour.
- Loaders accept a `path` argument so tests don't touch `data/raw/`.

### 8. Slides `reports/slides/hw1_idea.md` (Marp)
~9 slides: title (EN) → motivation (why Gjilan, household PV) → main question + sub-questions → data sources (PVGIS-SARAH3, Open-Meteo ERA5; modelled-data caveat) → math plan table (sub-question ↔ math ↔ syllabus week) → method pipeline diagram (text/arrow) → first results: fig01 + one-line takeaways (real numbers from data) → fig02 + PVGIS official yearly kWh / optimal tilt → milestone plan → thank you / questions.
Export: `npx -y @marp-team/marp-cli reports/slides/hw1_idea.md --html -o reports/slides/hw1_idea.html` (no browser needed). PDF needs Chromium: document `--pdf` command in README.

### 9. Docs upkeep
- `docs/ROADMAP.md`: tick M0 items done, M0 status ✅/🟨, decision log entries (package name, Marp, notebook).
- `CLAUDE.md`: real commands, package path `src/solar_gjilan/`, data file names, PVGIS `H_sun`/`Int` notes, Open-Meteo grid point 42.5/21.5.

## Data size / git note
Raw files estimated ~30–60 MB total. Not git-ignored (offline reproducibility), but mention size to user; user decides (they manage git).

## Verification
1. `uv sync` clean; `uv run python -c "import solar_gjilan"`.
2. `uv run python -m solar_gjilan.download` → files present; summary shows 2005-01-01…2023-12-31, 166,536 PVGIS rows (19 yr incl. 4 leap years), no missing hours; second run = all "cached, skipped" (no network).
3. Sanity: PVGIS PVcalc yearly kWh for 5 kWp ≈ 6,000–7,000 kWh (≈1,250–1,400 kWh/kWp, Kosovo typical); optimal tilt low-to-mid 30s; clear June day noon `H_sun` ≈ 70–71°.
4. `uv run python scripts/make_figures.py` → 3 PNGs; open and inspect each visually (Read tool).
5. `uv run pytest -q` all pass, offline.
6. Notebook executes top-to-bottom via nbconvert without errors.
7. Marp export produces HTML; check image paths resolve.
