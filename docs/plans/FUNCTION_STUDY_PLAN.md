# Function study plan: E(β) and its properties through the derivative

Status: all steps done 2026-12-26.

## 1. Why

The professor told the student what he expects from the projects: the main topic is **the model (function)
itself, its derivative, its monotonicity, and so all properties of the function found through the derivative**.
Everything else is a good plus.

The project already has most of this for the tilt function, but as one section among many. Monotonicity is never
named, and some properties are missing.

## 2. Decisions (student, 2026-12-26)

| Topic | Decision |
|---|---|
| How many functions | One: E(β), yearly energy as a function of the panel tilt |
| Place in the app | Its own tab on the Math page, not inside the Optimization tab |
| Existing topics | Nothing is deleted; they support the main topic |
| Length of the talk | Ignored, not a constraint for this work |

One tab (not several) named "Function study", first on the Math page (plan approved 2026-12-26). The Optimization
tab keeps the numerical search and the tilt + direction part.

## 3. The study

$$E(\beta) = A\cos\beta + B\sin\beta + C = R\cos(\beta-\beta^*) + C, \qquad 0° \le \beta \le 90°$$

A = 4,385, B = 2,478, C = 1,953, R = √(A² + B²) = 5,037 kWh (5 kWp, south, 25 °C; `optimize_summary.json`,
`closed_form_year`).

| Property | Result | In the project before step 1 |
|---|---|---|
| Domain | [0°, 90°]: flat roof to wall | no |
| Continuity | continuous and smooth (sum of sine, cosine, constant) | no |
| Zeros, sign | no zeros in the domain (nearest 142.3°), E > 0 | no |
| First derivative | E′(β) = −A sin β + B cos β | yes |
| Critical point | E′ = 0 ⇔ tan β\* = B/A, β\* = 29.5° | yes |
| Monotonicity | E′ > 0: increasing on (0°, 29.5°); E′ < 0: decreasing on (29.5°, 90°) | no |
| Maximum | E(β\*) = R + C = 6,990 kWh, global | yes |
| Minimum | endpoints: E(0°) = A + C = 6,338, E(90°) = B + C = 4,430 kWh; global minimum at 90° | no |
| Second derivative | E″(β) = −A cos β − B sin β = −(E − C) | yes |
| Concavity | E″ < 0 on the whole domain: concave (β − β\* stays between −29.5° and 60.5°, so its cosine is positive) | yes |
| Inflection | none in the domain (E″ = 0 at β\* + 90° = 119.5°) | no |

Sign table:

| β | 0° | (0°, 29.5°) | 29.5° | (29.5°, 90°) | 90° |
|---|---|---|---|---|---|
| E′ | + | + | 0 | − | − |
| E″ | − | − | − | − | − |
| E | 6,338 | increasing | 6,990 (max) | decreasing | 4,430 (min) |

Slopes per degree (factor π/180): E′(0°) = +43.2, E′(90°) = −76.5 kWh/°; E″(β\*) = −1.53 kWh/°².

**Always say which curve is meant.** The formula ignores the clip (sun behind the panel). The full hourly
calculation has its maximum at 30° with 6,996 kWh, and gives 6,338 at 0° and 4,540 at 90°. On the 1° grid it
also increases up to 30° and decreases after it, and it is concave. The two curves differ most for steep panels
(110 kWh at 90°).

## 4. Where it goes, in this order

- [x] 1. **Notebook 03, § 2.1–2.4**: the missing properties, the sign table, fig23 with E, E′ and E″ under each
      other, the same questions for the hourly curve. Other places reuse `optimize.function_study`,
      `optimize.curve_check` and `plots.function_study`.
- [x] 2. **English report, § 3.7** (`reports/report.md`): properties with reasons, sign table, fig23, proved vs
      checked; also abstract, Table 1, limitations, conclusions, Appendix B; PDF rebuilt (21 pages).
- [x] 3. **Albanian Word report:** the full study as the main part of § 2.6 (method) and § 3.4 (results), see
      [ACADEMIC_REPORT_PLAN.md](ACADEMIC_REPORT_PLAN.md).
- [x] 4. **App, Math page, new tab "Function study"** (English and Albanian):
      1. the function: formula, domain, continuity, zeros and sign
      2. first derivative: critical point, monotonicity, maximum and minimum
      3. second derivative: concavity, inflection
      4. summary: sign table, graph of E, E′ and E″ with a slider for β
- [x] 5. **Talk, "What is the best angle?"** (Presentation page and `reports/slides/final.md`): the sign table; one
      monotonicity question in `docs/M6_QA.md`.
- [x] 6. Tests for the new numbers and the new tab; CLAUDE.md, README and ROADMAP updated (the Math page then has 9 tabs).

The student should be able to derive the whole study on the board without notes.
