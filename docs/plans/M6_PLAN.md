# M6 Plan — Final presentation (weeks 14–15)

Two versions of one talk (decided 2026-12-06, see ROADMAP M6): the **interactive Streamlit
presentation** (third app page, Presentation) is the main one; **Marp slides → PDF**
(`reports/slides/final.md`) are the backup if the app fails live and the copy to hand in. Both
follow the storyline below, step n = slide n.

## Step 1 — Storyline (2026-12-06, approved)

### Decisions (asked 2026-12-06)

- **Audience:** professor + classmates. Each step explains the basics in one plain sentence
  (what kWp means, what a tilt is) before the math; math shown visually, not derived on screen.
- **Math depth:** 6 merged math steps; small topics (finite differences, temperature, Taylor near
  noon, random forest, Hessian) get one sentence or a backup slide for questions.
- **Extra with its own step:** Payback (chosen over Direction: more interesting for a mixed
  audience, everyone understands euros, and the math is easier, a geometric series instead of
  gradient + Hessian). Direction is still visible in step 7 as one sentence on the polar map.
- **Opening:** question first, build up step by step, household answer revealed at the end.
- **Time target:** 13 min spoken (buffer to 15). At most 4 sliders, each with a planned value.

### Steps

Each step: one idea · formula · picture · interaction · the number to say · syllabus label.
Pictures: `figNN` = `reports/figures/` (slides and app), `plots.app_*` / `plots.math_*` =
live app figure.

| # | Title (idea) | Formula on screen | Picture | Slider (planned move) | Number to say | Course | Time |
|---|---|---|---|---|---|---|---|
| 1 | **How much electricity can a house in Gjilan make?** The question; a 5 kWp system = about 12 panels on a roof | — | photo-free title, map pin 42.46° N | — | 5 kWp, Gjilan | — | 0:45 |
| 2 | **19 years of real data** Hourly sun and weather for Gjilan, and the holes we found in it | — | fig03 (irradiation heatmap) | — | 166,536 hours, 437 missing daylight hours repaired | data | 0:45 |
| 3 | **Where is the sun?** Its height over the day; it stops rising exactly at noon | sin α = sin φ sin δ + cos φ cos δ cos h; dα/dt = 0 at noon | `plots.math_elevation` / fig04 | day of year: 21 Jun → 21 Dec | noon height 71° in June, 24° in December | weeks 1, 4–5 | 1:15 |
| 4 | **When does the sun rise?** Newton's method: guess, follow the tangent, repeat | tₖ₊₁ = tₖ − f(tₖ)/f′(tₖ) | `plots.math_newton` / fig06 (iteration table) | — | from t₀ = 6 h: correct in 3–4 steps, digits double each step | week 6 | 1:00 |
| 5 | **How much sunlight hits the panel?** The angle between sun and panel, as a dot product | cos θ = S · N | fig10 (incidence + tilted irradiance) | — | tilted at 35° vs flat: +70–79 % in Dec/Jan, −2 to −6 % in May–July (PVGIS) | first lecture (vectors) | 1:00 |
| 6 | **From power to energy** Energy is the area under the power curve; Simpson beats the trapezoid on smooth curves, but sunrise kinks break that on real power curves | E = ∫ P(t) dt; trapezoid error ∝ h², Simpson ∝ h⁴ | fig12 (integration error) + fig13 (yearly energy) | — | 6,700 kWh per year at 35°, only 2.2 % from the official PVGIS estimate (after the temperature correction, one sentence) | weeks 8–9 | 1:15 |
| 7 | **What is the best angle?** Yearly energy as a function of tilt, studied through its derivative: increasing, one maximum, decreasing; concave | E(β) = A cos β + B sin β + C; E′ = 0 ⇔ tan β* = B/A; E″ < 0 | `plots.math_tilt` + sign table / fig23 + sign table | tilt: 0° → 60° → 30° | 30° facing south, +10.4 % vs flat; anything 22°–40° loses < 1 %; SE/SW roof −4 % | weeks 4–7 | 2:30 |
| 8 | **Can we predict tomorrow, and how often is it a bad day?** Least squares from the weather; bad days by month | min Σ (y − Xb)²; P(bad) = bad days / all days | fig15 (regression) + `plots.app_bad_days` / fig18 | month: July → January | R² 0.83 on a year the model never saw; 21 % bad days: 47 % in January, 2 % in July; they come in streaks | first lecture (regression, probability) | 1:30 |
| 9 | **Is it worth the money?** Each year saves a bit less (panels age, money now is worth more): a geometric series | PV = S · (1 − qⁿ)/(1 − q) | `plots.app_cash_flow` / fig21 | price: €860 → €1,200 per kWp | €4,300 system, €627 saved per year, pays back in 6.85 years (8.79 discounted), NPV €4,135 | weeks 8–9 (series) | 1:15 |
| 10 | **Can we trust it?** Checks against known values, and the limits | — | small table: sun height vs pvlib, kWh vs PVGIS | — | course sun formula within 0.32° of pvlib, energy within 2.2 %; data is satellite-modelled, not metered | validation | 0:45 |
| 11 | **The answer for a house in Gjilan** | — | household table (report § conclusions) | — | ~6,500 kWh/yr, 30° south, 6.9 years payback, 1 day in 5 is bad (mostly winter) | — | 0:45 |
| 12 | **Thank you — questions?** | — | — | — | — | — | 0:15 |
| | | | | | **Total** | | **13:00** |

Math part (steps 3–8): 8.5 min, the biggest share, because the course math is what is graded.

### Backup slides (only shown if asked)

- Finite differences: forward O(Δt) vs central O(Δt²) (fig08)
- Temperature: Faiman cell temperature, −4 % per year (fig19)
- Direction in detail: gradient and Hessian, 30.2° / 179.6° (fig20)
- Taylor near noon: parabola within 1 % for ±2.5 h (fig22)
- Random forest vs linear regression; Markov chain for streaks
- Exact integral (FTC) for the energy above the atmosphere

### Open points

- Ask the professor: is a file hand-in required, is 10–15 min strict.
- Step 1 picture: none; the title slide states the question and "5 kWp ≈ 12 panels" in text (decided while building the slides).

## Step 2 — Backup slides (2026-12-06, done)

`reports/slides/final.md` → `final.html`, `final.pdf` (Marp, same style as HW1–HW4, 19 pages:
12 storyline slides + 7 backup slides). Build:

```bash
npx @marp-team/marp-cli --no-stdin reports/slides/final.md --html -o reports/slides/final.html
CHROME_PATH=/usr/bin/brave npx @marp-team/marp-cli --no-stdin reports/slides/final.md --html --pdf --allow-local-files -o reports/slides/final.pdf
```

- Slide n = storyline step n. Every slide: title = the idea, formula line, one figure from
  `reports/figures/`, one caption with the number to say and the syllabus week.
- Slides with a slider in the app carry a blue "App: … slider …" note with the planned move, so the
  PDF tells where the live version would interact.
- **Speaker notes:** each slide has an HTML comment starting `Say:` with what to say in plain words
  and its time (Marp presenter notes; visible in the HTML presenter view, not in the PDF). Total
  13:00.
- Backup slides (grey background, after "Thank you"): finite differences (fig08), cell temperature
  (fig19), best tilt on hourly data and per month (fig14), direction with gradient and Hessian (fig20), Taylor near noon (fig22), regression in
  detail (fig15), yearly energy vs PVGIS (fig13).
- Changes from the storyline: step 6 shows only fig12 (fig13 moved to a backup slide, one figure per
  slide); step 6 says honestly that the kinks remove Simpson's advantage on real data (report
  § integrals); step 10's sun check uses the course formula vs pvlib (within 0.32°).
- Checked: every page rendered to PNG and inspected, no overflow; numbers copied from the report
  (which `tests/test_report.py` checks against the JSON summaries).

## Step 3 — Presentation page in the app (2026-12-06, done)

`app/views/presentation.py`, third page in `app/Home.py` (Results, Math, Presentation). Open with
`PYTHONPATH=src uv run streamlit run app/Home.py` → Presentation, or
`http://localhost:8501/presentation?step=7` to start at a given step.

- **Storyline as data:** `STEPS` = 12 `Step`s (title, text, number to say, formula, syllabus label, and
  either a PNG from `reports/figures/` or a live function). Same text and numbers as the slides.
- **Live steps (package calls only):** 3 sun (`sun.elevation_formula`, `plots.math_elevation`, day
  slider), 7 tilt (`optimize.tilt_steps`, `plots.math_tilt`, starts at 0°), 8 bad days
  (`probability_summary.json`, `plots.app_bad_days`, starts at July), 9 payback
  (`payback.economics_for` / `measures` / `cash_flows`, `plots.app_cash_flow`, price slider). Each
  shows its planned move as a caption. Steps 10–11 are tables.
- **Navigation:** Back / progress bar / Next on top of every step (never below the fold); sidebar
  "Go to step" (same session key); `?step=n` on first load.
- **Projector:** page-only CSS for larger text, formulas, metric values and tables.
- **Speed:** the ~3 s payback cache (`common.sweep_inputs`) is filled when the page opens, so step 9
  is instant during the talk.
- **Tests** (`tests/test_app.py`): walk all 12 steps with Next (distinct titles, Next disabled at the
  end, Back works); live values: noon 71.0° / 24.1°, slope ≈ 0 at 30°, January 47 %, payback and
  savings equal `payback_summary.json` at €860/kWp.
- **Checked** in a real browser (headless Brave, 1600 × 1000) on steps 1, 3, 6, 7, 9, 10, 11.

## Step 4 — Rehearse with a timer (tool ready 2026-12-06; runs by the student)

**Tool:** Presentation page → sidebar → **Rehearsal timer** (off by default). It starts the clock at
the current step and shows the total vs the plan at the end of the current step, and the time on
this step vs its budget (red = over). **Rehearsal results** (sidebar) lists planned vs actual per
step; going back to a step adds to that step. **Restart timer** starts a new run. Budgets are
`Step.seconds` in `app/views/presentation.py` (= the storyline table, 13:00). Turn the timer off
or collapse the sidebar for the real talk. A run may start at any step: the plan then counts from that
step (useful to practise one part).

**Verified 2026-12-06** in a real browser (headless Brave driven over the DevTools protocol): the
clock ticks every second (0:02 → 0:06), the step clock restarts on Next while the total keeps running,
the results table appears. Fixed on the way: a run started at step 3 was compared with the plan from
step 1.

**Script length check:** the `Say:` notes in `final.md` are 607 words ≈ 4:40 at 130 words/min, so
two thirds of each budget is for pointing at the figure, the formula and moving the slider. The
risk is over-explaining, not running out of words.

**Checkpoints** (where you should be when you click Next):

| After step | Plan |
|---|---|
| 2 (data) | 1:30 |
| 6 (integrals) | 6:00 |
| 9 (payback) | 11:15 |
| 12 (thank you) | 13:00 |

**Procedure (at least 2 timed runs, out loud, standing):**
1. Run 1 with the app, timer on, no stopping to fix wording. Note the Rehearsal results.
2. Fix only the steps that were over: cut a sentence or a slider move there; do not speak faster.
   Over 14:00 in total → cut a whole step's detail (first candidates: step 5 to one sentence, step 10
   to the limits line only).
3. Run 2 with the app; then one run from the PDF only (the crash plan), which should be ~1 min
   shorter (no sliders).
4. Write the totals below.

| Run | Date | Version | Total | Over-budget steps | Change made |
|---|---|---|---|---|---|
| 1 | | app | | | |
| 2 | | app | | | |
| 3 | | PDF | | | |

## Step 5 — Answers on the derivations (2026-12-06, done)

`docs/M6_QA.md`: for each presentation step the likely questions with a spoken answer (**Say**), the
derivation for the board (**Board**) and the follow-up (**If pushed**); then the backup topics
(cell temperature, Taylor near noon) and general questions (is it ML, own code vs libraries, real
data, next steps). Board derivations were re-checked numerically (noon height 70.99° / 24.09°,
β\* = 29.47°, 5° tilt error 17.1 kWh, payback log formula 8.80 ≈ 8.79, parabola area 29.7 kWh,
bisection 32 steps). New: the bad-day share against the threshold (20–40 % → 12.6–28.5 %).

## Step 6 — Day-before checklist (2026-12-06; tick the boxes on the day)

**Automatic part:** `uv run python scripts/preflight.py` checks the files (8 JSON summaries,
processed tables, the 14 figures used by the page and the slides, `final.pdf`/`final.html`), that the
PDF/HTML are newer than `final.md` and its figures, and walks all 12 Presentation steps in Streamlit's
AppTest with the time of each. Exit 0 = READY. Verified 2026-12-06 **without network**
(`unshare -rn`): READY in 9 s, page opens in 5.8 s (payback cache), every step ≤ 0.6 s. A stale PDF
is reported as FIX (tested by touching `final.md`).

**The day before**

- [ ] `uv run python scripts/preflight.py` → READY (again after any change to slides, figures or app)
- [ ] Timed rehearsals done (step 4)
- [ ] Read `docs/M6_QA.md` once, say the "Say" answers out loud
- [ ] `reports/slides/final.pdf` copied to a USB stick and to e-mail/cloud (if the laptop fails,
      present from any computer)
- [ ] Laptop charged; charger and HDMI / USB-C adapter packed
- [ ] Confirm with the professor: time slot, projector input, whether a file must be handed in

**In the room, 30 min before**

- [ ] Connect the projector, mirror the screen; zoom the browser (Ctrl + / −) so step 9 fits on one screen
- [ ] Do-not-disturb on, screen lock and sleep off, other apps and tabs closed
- [ ] Start the app: `PYTHONPATH=src uv run streamlit run app/Home.py` → **Presentation**
      (the first open loads the payback data, ~6 s)
- [ ] Click once through all 12 steps without moving a slider, then press **F5**: back at step 1 with
      every slider at its planned start (day 21 Jun, tilt 0°, month Jul, price €860)
- [ ] Rehearsal timer **off**, sidebar collapsed, browser full screen (F11)
- [ ] `final.pdf` open in a second window, at slide 1

**If something fails during the talk**

- App freezes or errors: switch to the PDF at the same number (step n = slide n) and keep talking.
- App closed or restarted: start it again and open `http://localhost:8501/presentation?step=n`.
- Slider in a strange state: F5 resets the page (then `?step=n` or the sidebar "Go to step").
