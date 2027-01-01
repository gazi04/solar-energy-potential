# Project Context: Solar Energy Potential in Gjilan

> Handoff file for Claude Code. It summarizes a planning conversation about a master's course project. Read all of it before writing any code.

---

## 1. Who and what

- **Student:** Gazmend Halili (goes by Gazi). Master's student in **Control Systems and AI** at Public University "Kadri Zeka", Gjilan, Kosovo. Background: BSc Computer Science, backend developer (Python, FastAPI). Uses **Linux** daily.
- **Course:** *Mathematics for Machine Learning* (Matematika për mësimin e makinave), Master level, mandatory, 6 ECTS. Professor: Dr. Sc. Ekrem Alimi.
- **Professor's main requirement:** the project must show the math being **used in practice on real data in Python**, not theory and not equations solved on paper.
- **Main topic he looks for (told to the student, 2026-12-26):** the model (function) itself, its derivative, monotonicity, and all properties of the function found through the derivative. Everything else is a good plus. Our function: E(β), yearly energy by panel tilt; plan in `docs/plans/FUNCTION_STUDY_PLAN.md`.
- **Project status:** see `docs/ROADMAP.md` and the status line in `CLAUDE.md` (as of 2026-12-06: M0–M5 done, incl. the Streamlit app (Results, Math with step-by-step math in every tab, Presentation); M6 prepared: interactive Streamlit presentation + Marp PDF backup, Q&A sheet `docs/M6_QA.md`, day-before checklist; left: timed rehearsals and the talk). This file is the original background brief.

---

## 2. Course rules (from the syllabus and the first lecture)

### Grading (100 points)
| Component | Points |
|---|---|
| Homeworks (4 × 2.5) | 10 |
| Project | 40 |
| Attendance and class activity | 10 |
| Written test | 40 |

- Homeworks + project = 50% of the grade.
- **Critical rule:** homeworks, project and attendance only count if the student gets **at least 20/40 on the test**.
- Grades: 51–60 → 6, 61–70 → 7, 71–80 → 8, 81–90 → 9, 91–100 → 10.

### Timeline (15-week semester, started mid-October 2026)
| Week | Deliverable |
|---|---|
| 5 | **HW1:** project idea presentation. **Each student must have a unique idea.** |
| 6 | HW2: project v1.0 |
| 8 | HW3: project v2.0 |
| 9 | HW4: project v3.0 |
| 13 | Final project delivery (vFinal) |
| 14–15 | Project presentation and final evaluation |

- The work is **individual**.
- Final deliverables: **working project + project documentation + presentation**.
- The homeworks are **versions of the same project**, not separate assignments.

### Syllabus content (what the math should reflect)
The written syllabus is almost entirely **single-variable calculus** (textbook: Smith & Minton, *Calculus: Early Transcendental Functions*):
- Wk 1: polynomial, rational, trigonometric, exponential and log functions
- Wk 2–3: limits, continuity, asymptotes
- Wk 4–5: derivatives (rules, chain rule, trig/exp/log), implicit differentiation, Mean Value Theorem
- Wk 6: linear approximation, **Newton's method**, L'Hôpital, max/min, concavity
- Wk 7: curve sketching, **optimization**, related rates, rates of change
- Wk 8–9: antiderivatives, sums, definite integral, Fundamental Theorem, **numerical integration**
- Wk 11: integration techniques, improper integrals
- Wk 12: complex numbers
- Wk 13: area between curves, volumes, arc length
- Learning outcomes also mention differentials / error propagation and series expansion.

**Mismatch to keep in mind:** in the first lecture the professor described a project example with four parts (linear algebra; probability and analysis; calculus — derivatives and integrals; linear regression or random forest). The syllabus doesn't list linear algebra, probability or regression. The plan below covers **both**: calculus as the core, plus linear algebra, probability and regression.

### Open questions for the professor (not yet answered)
- Which applies: the syllabus (calculus only) or the topics from the first lecture?
- Does each homework need to cover a math topic, or is it just the next project version?
- Expected format: Jupyter notebook, written report, code repository?
- How is the "unique idea" rule enforced?

---

## 3. How the idea was chosen (decision history)

Requirement used for every idea: the data source must actually have enough data to answer a question or make a prediction.

| Idea | Outcome | Reason |
|---|---|---|
| Air quality forecasting in Kosovo (OpenAQ/EEA + Open-Meteo) | Dropped | Measured station data has gaps/outages; CAMS values are modelled |
| Electricity demand in Kosovo (ENTSO-E) | Dropped | Reliable Kosovo load data only from ~2024 |
| Apartment rents in Prishtina | Dropped | Would require scraping |
| Battery health (NASA Li-ion data) | Dropped | Student found it too dense on math |
| Jet engine remaining life (NASA C-MAPSS) | Dropped | Too simple, weak integral content, common benchmark |
| Formula 1 telemetry (FastF1) | Runner-up | Fun, but messy data, unofficial data source, likely to clash with the unique-idea rule |
| **Solar energy in Gjilan (PVGIS + Open-Meteo)** | **Chosen** | Real-world meaning, stable official data, strong calculus fit, unique to Gjilan |

---

## 4. The chosen project

### Title (English)
**Solar Energy Potential in Gjilan: Applying Calculus and Machine Learning to Real Radiation Data**

Alternatives:
- How Much Energy Can a Rooftop Solar System Produce in Gjilan? A Calculus-Based Analysis in Python
- Modeling, Optimizing and Predicting Solar Panel Output in Gjilan, Kosovo

### Titulli (shqip)
**Potenciali i energjisë diellore në Gjilan: Zbatimi i analizës matematikore dhe i mësimit të makinave në të dhëna reale**

Shorter: **Sa energji mund të prodhojnë panelet diellore në Gjilan? Një analizë matematikore në Python**

### Abstract (English, final, 2026-12-06)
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

### Abstrakti (shqip, version i shkurtër)
> Ky projekt vlerësoi sa energji elektrike do të prodhonte një sistem panelesh diellore në një shtëpi në Gjilan dhe si duhet të instalohet për të prodhuar sa më shumë, duke përdorur 19 vjet (2005–2023) të dhëna orare të rrezatimit diellor nga PVGIS dhe të dhëna moti nga Open-Meteo. Në Python u zbatuan funksionet trigonometrike për pozitën e diellit, metoda e Njutonit për lindjen e diellit, derivatet për ndryshimin e fuqisë, prodhimi skalar për rrezatimin mbi panelin e pjerrët dhe integrimi numerik (trapezi dhe Simpson) për energjinë ditore dhe vjetore. Një sistem 5 kWp në 35° u vlerësua në 6.700 kWh në vit (me efektin e temperaturës), 2,2 % mbi vlerësimin zyrtar të PVGIS. Optimizimi dha këndin më të mirë 30° me drejtim nga jugu, 10,4 % më shumë se një panel horizontal. Metoda e katrorëve më të vegjël parashikoi prodhimin ditor nga moti me R² 0,83, dhe 21 % e ditëve ishin "të këqija", kryesisht në dimër. Një sistem 5 kWp në çati do ta kthente investimin për 6,85 vjet (8,79 vjet me skontim 5 %).

### Main question
**How much electricity would solar panels produce on a house in Gjilan, and how should they be installed to produce the most?**

### Sub-questions → math
| Sub-question | Math |
|---|---|
| How high is the sun over Gjilan at each hour and season? | Trigonometric functions |
| When does the sun rise and set? | Newton's method |
| How many kWh does a system produce per day and per year? | Vectors (dot product) + numerical integration |
| At what angle should the panels be tilted? | Optimization |
| Can we predict tomorrow's production from the weather forecast? | Linear algebra (normal equations) + regression / random forest |
| How often is it a bad solar day? | Probability / distributions |

---

## 5. Data sources

| Source | What | Access |
|---|---|---|
| **PVGIS** (EU Joint Research Centre) | Hourly solar radiation (beam, diffuse, reflected) and modelled PV output, multi-year (roughly 2005–2023 depending on database) | Free, no key. REST API `https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=..&lon=..&startyear=..&endyear=..&components=1&outputformat=json`. Also `pvlib.iotools.get_pvgis_hourly()`. |
| **Open-Meteo** Historical Weather | Hourly temperature, cloud cover, humidity, wind, radiation (ERA5 reanalysis, 1940 onwards) | Free for non-commercial use, no key. `https://archive-api.open-meteo.com/v1/archive` |

- **Location (Gjilan):** latitude **42.46° N**, longitude **21.47° E**, time zone Europe/Belgrade (CET/CEST).
- **Caveat to state in the report:** PVGIS output is model-calculated from satellite data, not metered from a real panel.
- **Rule:** download once, save as CSV in `data/`, and do all the math locally. Don't call the API in loops (for example once per tilt angle).

---

## 6. Technical plan by milestone

Stack: Python 3, NumPy, pandas, SciPy, matplotlib, scikit-learn, Jupyter. pvlib is a normal dependency (sun position). The professor grades applying the math to a real problem and explaining it, not writing code from scratch (updated 2026-11-05): use existing library functions wherever they exist, write own code only for project-specific glue.

### HW1 (week 5) — idea presentation
Title, main question, data sources, math plan (table above), milestone plan, a first plot of real PVGIS data for a summer day.

### HW2 (week 6) — v1.0: data + sun geometry
- Download and clean PVGIS and Open-Meteo data, align time zones (PVGIS timestamps are UTC).
- **Sun position** (trigonometry), with day of year `n` and solar time `t` in hours:
  - Declination: `δ = 23.45° · sin(360/365 · (284 + n))`
  - Hour angle: `h = 15° · (t − 12)`
  - Elevation: `sin α = sin φ · sin δ + cos φ · cos δ · cos h` (φ = latitude)
  - Plot elevation for 21 June vs 21 December. Expected noon elevation about 71° in June and about 24° in December.
- **Sunrise / sunset with Newton's method:** solve `f(t) = sin α(t) = 0`, with `f'(t) = −cos φ · cos δ · sin(h) · (15π/180)`. Show the iteration table and compare with the exact formula `cos h₀ = −tan φ · tan δ`. Expected 21 June sunrise ≈ 4.44 h solar time.
- Derivatives: rate of change of power (dP/dt) around sunrise, noon and passing clouds (`np.gradient`).

### HW3 (week 8) — v2.0: power and integrals
- **Sun vector** (East, North, Up):
  - `E = −cos δ · sin h`
  - `N = sin δ · cos φ − cos δ · cos h · sin φ`
  - `U = sin δ · sin φ + cos δ · cos h · cos φ`
- **Panel normal** for a south-facing panel with tilt β: `n = (0, −sin β, cos β)`. Incidence: `cos θ = sun · n` (dot product, clipped at 0).
- **Power:** plane-of-array irradiance from PVGIS beam + diffuse components (or a clear-sky model for comparison), then `P = P_peak · POA / 1000 · losses`. Default system: **5 kWp**, losses about 14%.
- **Energy = ∫ P dt:** daily and yearly kWh with `scipy.integrate.trapezoid` and `simpson`, compared against a fine-resolution reference. Discuss the error.
- Validate yearly kWh against PVGIS's own PV estimate (`PVcalc` endpoint).

### HW4 (week 9) — v3.0: optimization, regression, probability
- **Optimal tilt:** yearly energy E(β) for β in 0–90°, maximized with `scipy.optimize.minimize_scalar` (and a grid search for the plot). Report the gain compared with a flat panel. Must be **vectorized with NumPy**: 91 angles × 365 days × 96 steps ≈ 3 million evaluations, under 1 s vectorized and 10–30 s with plain loops.
- **Regression:** predict daily energy from weather (cloud cover, temperature, clear-sky energy, day of year). Fit with scikit-learn `LinearRegression` and explain the least-squares solution it computes, the normal equations `β = (XᵀX)⁻¹Xᵀy`; compare with `RandomForestRegressor`. Use a train/test split by time (e.g. train on earlier years, test on the last year). Report R² and RMSE.
- **Probability:** distribution of daily energy (histogram, fitted distribution), P(day < threshold kWh), seasonal differences.

### Approved extras (decided 2026-10-31, do after core milestones)
- **Azimuth optimization:** maximize E(β, γ) over tilt β and azimuth γ (2D). Partial derivatives, gradient, contour plot of E(β, γ).
- **Temperature derating:** cell temperature from Open-Meteo air temperature + irradiance; power loss ≈ −0.4 %/°C above 25 °C.
- **Economic payback:** yearly kWh × KESCO household tariff vs. system cost → payback years; sensitivity to price.

### Interactive app (planned 2026-11-28, part of the final version)
One Streamlit app, run offline for the presentation (two pages planned; a third, Presentation, added for M6):
- **Results:** tilt and azimuth sliders → yearly kWh and gain vs flat; system size and price → payback years; month → probability of a bad day.
- **Math:** one interactive section per course topic (derivatives and tangent line, numerical differences, Newton's method, antiderivative/FTC, trapezoid vs Simpson, optimization, regression, probability), each as formula → slider → live plot → interpretation. Doubles as revision for the written test.

The app only calls the `solar_gjilan` package and `plots.py`. Per-homework presentations stay as Marp slides. For M6 a third page, **Presentation**, carries the final talk (see below).

### Decisions (2026-10-31)
- Language: English for code, notebook, report, slides. Exception (2026-12-26): a second, academic report in Albanian (IMRaD, Word), see [plans/ACADEMIC_REPORT_PLAN.md](plans/ACADEMIC_REPORT_PLAN.md).
- Deadlines/format: free choice, no fixed format required by professor.
- Environment: `uv`.
- Data: PVGIS-SARAH3 (2005–2023) for radiation, Open-Meteo ERA5 for weather.

### Optional extras (only if time allows)
- Error propagation with differentials (how an error in tilt or irradiance changes the energy).
- Taylor / linear approximation of power near noon.

### Final (week 13) and presentation (weeks 14–15)
Notebook + documentation (report) + presentation, 10–15 minute talk built around the charts. Decided 2026-12-06: the talk runs as an interactive presentation in the Streamlit app (third page, Presentation, step by step with Next/Back); Marp slides with the same steps, exported to PDF, are the backup if the app fails live and the copy to hand in.

---

## 7. Expected results (sanity checks)

From a simplified clear-sky model computed during planning. Real PVGIS data will give lower absolute energy because of clouds.
- Noon sun elevation: ~71.0° (21 June), ~24.1° (21 December)
- Sunrise 21 June: ~4:26 solar time (Newton converges in about 3–4 iterations from t₀ = 6)
- Clear June day, 5 kWp at 35° tilt: ~33 kWh
- Optimal tilt: ~34° (gain ≈ +19% over flat, clear-sky). Real-data optimum for this latitude is typically in the low-to-mid 30s.

---

## 8. Repository layout

```
solar_energy_potential_in_gjilan/
├── data/
│   ├── raw/                 # PVGIS + Open-Meteo downloads (CSV/JSON + .meta.json)
│   └── processed/           # hourly and daily tables, *_summary.json
├── notebooks/               # 00–04, one per milestone; README.md = run guide + syllabus map
├── src/solar_gjilan/        # package: config, download, data, sun, clean, derivatives, power, energy,
│                            #   optimize, model, probability, temperature, orientation, payback, taylor, plots
├── app/                     # Streamlit app: Results, Math, Presentation (English and Albanian)
├── scripts/                 # figures, both report builds, preflight check
├── tests/
├── reports/
│   ├── report.md → report.pdf   # main report (English)
│   ├── report_sq.md             # text of the academic report (Albanian, IMRaD)
│   ├── figures/
│   └── slides/                  # HW1–HW4 and final (Marp)
├── literature/              # sources for the academic report
├── docs/                    # this file, ROADMAP.md, M6_QA.md, plans/
├── Gazmend_Halili_Potenciali_Diellor_Gjilan.docx   # built from report_sq.md
├── pyproject.toml, uv.lock
└── README.md
```

### Documentation outline
1. The question and why it matters for Gjilan
2. Data sources and cleaning
3. One section per math topic: formula → code → result → interpretation
4. Validation against known values (exact sunrise formula, PVGIS estimate)
5. Limitations (modelled data, simplified assumptions)
6. Conclusions and practical answer for households

---

## 9. Working guidelines for Claude Code

- The goal is **applying the math to a real problem and being able to explain it**. Use existing libraries (pvlib, SciPy, sklearn) instead of re-implementing; explain the formulas and methods in the notebook (formula → library call → result → interpretation).
- Keep each math topic clearly visible and labelled in the notebook (which syllabus week it maps to).
- Cache all downloads; the project must run offline once data is downloaded.
- Prefer vectorized NumPy over Python loops.
- Every number shown should be traceable to code and data; validate wherever a known reference exists.
- Build in milestones (v1.0 → v2.0 → v3.0) matching the homework schedule.
- The student must also pass the 40-point written calculus test, so clear explanations of the math in the notebook help double as study material.
