# Notebooks

Five notebooks tell the project story in order. Notebook 0*n* belongs to milestone M*n*
(M1–M3 were the homework versions HW2–HW4; M4 the approved extras). All computation lives in
the package `solar_gjilan`; the notebooks only call it and explain formula → code → result → interpretation.

| Notebook | Content | Run time |
|---|---|---|
| `00_first_look` | raw data, completeness, first charts (no course math) | ~10 s |
| `01_sun_geometry_and_cleaning` | sun position, Newton sunrise, derivatives, data cleaning | ~15 s |
| `02_power_and_integrals` | dot product, tilted irradiance, power, FTC, trapezoid/Simpson, yearly kWh | ~30 s |
| `03_optimization_regression_probability` | optimal tilt, least squares / random forest, bad-day probability | ~30 s |
| `04_temperature_azimuth_payback` | A temperature, B azimuth, C payback, D Taylor near noon | ~2 min |

## Running

Prerequisites (once): `uv sync`, the cached data in `data/raw/` (`uv run python -m solar_gjilan.download`)
and the processed tables (`uv run python -m solar_gjilan.clean`). After that everything runs offline.

The kernel is `solar_energy_potential_in_gjilan` (a user kernel pointing to this `.venv`; set in each
notebook's metadata). Re-run a notebook top to bottom and save its outputs:

```bash
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/02_power_and_integrals.ipynb
```

Run this before committing a notebook: `tests/test_notebooks.py` checks that the saved file comes
from one clean run (execution counts 1…n, no errors), uses the project kernel, and that every
numbered section carries a syllabus label.

## Section labels

Every numbered section names what it maps to, in brackets after the title:
`(week 6: Newton's method)` for the syllabus (Smith & Minton), `(first lecture: …)` for the topics
from the first lecture that the syllabus does not list (linear algebra, probability, regression),
`(learning outcome: …)` for differentials / series expansion, and `(data, no course math)` for pure
data work. Summary, Limitations and One-line answers sections carry no label.

## Syllabus coverage

| Syllabus week | Topic | Where (notebook § ) | Result |
|---|---|---|---|
| 1 | trigonometric functions | 01 § 2; 02 § 1–2; 04 § 10 | sun elevation within 0.32° of pvlib SPA (course formulas); cos θ, POA |
| 1 | polynomial, rational, log functions | 02 § 3; 04 § 1, 18, 19 | linear power model; cell temperature vs wind; payback T = C/(E·v); log closed form |
| 2–3 | limits, asymptotes | 04 § 1, 19 | cell temperature asymptote; series limit S/(1 + r − g) |
| 2–3, 4–5 | continuity, Mean Value Theorem | 03 § 2.1–2.2 | E(β) is continuous on [0°, 90°]; sign of E′ ⇒ monotonicity |
| 4–5 | derivatives, chain rule, implicit differentiation | 01 § 4; 03 § 2; 04 § 2, 12, 18, 26 | dα/dt = 0 at noon; dE/dβ; ∂T/∂G, ∂T/∂W; Hessian |
| 6 | Newton's method | 01 § 3; 04 § 20 | sunrise in 3 iterations; payback year in 4 |
| 6 | linear approximation, L'Hôpital | 04 § 3, 19, 25 | tangent line γ; q → 1 limit; cos ≈ 1 − h²/2 |
| 6 | Extreme Value Theorem, max/min, critical points, monotonicity, concavity, inflection | 03 § 1–2 (full function study: 2.1–2.4); 04 § 12, 26 | E(β) increasing to 29.5°, then decreasing; E″ < 0; second-derivative test; P″ = −296 W/h² at noon |
| 7 | curve sketching | 03 § 2.1–2.4 | sign table of E′, E″ and E; figure 23 |
| 7 | optimization | 03 § 1, 3; 04 § 7, 11, 14 | best tilt 30° (+10.4 % vs flat); 30.2° / 179.6° |
| 8–9 | antiderivatives, Fundamental Theorem | 02 § 4; 04 § 28 | exact H0; parabola area (4/3)·P₀·s₀ |
| 8–9 | numerical integration, sums | 02 § 5–7; 04 § 4, 5, 17, 21 | trapezoid O(h²) vs Simpson O(h⁴); 6,977 kWh/yr at 35° |
| 8–9 | geometric series | 04 § 19 | discounted payback 8.79 yr |
| learning outcome | differentials, error propagation | 04 § 6, 13, 22 | +1 °C → −28 kWh/yr; 5° tilt error −17 kWh |
| learning outcome | Taylor / series expansion | 01 § 4; 04 § 13, 25, 27 | difference error orders 1 and 2; parabola within 1 % for ±2.5 h |
| first lecture | linear algebra | 02 § 1 | cos θ = S Nᵀ as one matrix product |
| first lecture | probability and analysis | 03 § 4, 6 | P(bad day) ≈ 21 %; beta MLE; Markov chain |
| first lecture | linear regression, random forest | 03 § 5 | linear R² 0.83 on 2023 |

Not covered: week 11 (integration techniques, improper integrals), week 12 (complex numbers),
and week 13 (area between curves, volumes, arc length).
