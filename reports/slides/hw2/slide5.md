## Image 3

**Title:** Error shrinks as O(Δt) forward, O(Δt²) central

### 1. Finite difference: what it is

A computer cannot differentiate a table of numbers with the chain rule, so it
**estimates** the derivative from nearby points: change in value divided by the step.

- **Forward:** uses the point now and one step ahead.
  f′(t) ≈ [f(t + Δt) − f(t)] / Δt
- **Central:** uses one step back and one step ahead.
  f′(t) ≈ [f(t + Δt) − f(t − Δt)] / (2Δt)

**Role in the project:** the PV power is hourly data with no formula. Finite
differences give dP/dt, how fast the power rises and falls (e.g. sudden jumps when
a cloud passes).

### 2. Taylor series: what it does here

The Taylor series writes a function near a point as a sum of its derivatives.
It is used to **predict how big the error** of each method is.

- Forward: error ∝ Δt (**order 1**)
- Central: error ∝ Δt² (**order 2**), because in the central formula one error term cancels out

### 3. Results: 0.99 and 1.98

Both methods were tested on the sun formula, where the exact derivative is known
(chain rule), with steps from 60 down to 1 minute. On a log-log plot the error is a
straight line; its slope tells how fast the error shrinks.

| Method  | Slope        | Meaning                                    |
|---------|--------------|--------------------------------------------|
| Forward | **0.99 ≈ 1** | step 2× smaller → error **2×** smaller     |
| Central | **1.98 ≈ 2** | step 2× smaller → error **4×** smaller     |

The measured slopes match the Taylor prediction (1 and 2), so the theory is confirmed.

### 4. Which method is best

**Central is the best:**

1. Lower error at every step size. At the real data step (60 min) it is about
   **6× more accurate** (0.65 vs 3.8 °/h).
2. Its error shrinks faster when the step gets smaller.

That is why the central difference (`np.gradient`) is used on the hourly PV data.

### 5. Worked example: where order 1 and order 2 come from

Example that can be checked by hand: **f(t) = t³ at t = 1**.

**Step 1: Definitions**

- Forward difference: D₊ = [f(t + Δt) − f(t)] / Δt
- Central difference: D₀ = [f(t + Δt) − f(t − Δt)] / (2Δt)
- **Error = estimate − true value**

**Step 2: True value**

Power rule (tⁿ)′ = n·tⁿ⁻¹ → f′(t) = 3t² → **f′(1) = 3**.
This is the exact answer both methods try to reach.

**Step 3: Expand the neighbour points**

Binomial formula (a + b)³ = a³ + 3a²b + 3ab² + b³:

- f(1 + Δt) = (1 + Δt)³ = 1 + 3Δt + 3Δt² + Δt³
- f(1 − Δt) = (1 − Δt)³ = 1 − 3Δt + 3Δt² − Δt³
- f(1) = 1

The **3Δt²** term has a **+ sign in both**, because (−Δt)² = +Δt².

**Step 4: Forward difference**

- Numerator: f(1 + Δt) − f(1) = (1 + 3Δt + 3Δt² + Δt³) − 1 = 3Δt + 3Δt² + Δt³
- Divide by Δt: D₊ = 3 + 3Δt + Δt²
- Error: (3 + 3Δt + Δt²) − 3 = **3Δt + Δt²**
- For small Δt, Δt² ≪ Δt, so error ≈ 3Δt → **error ∝ Δt (order 1)**

**Step 5: Central difference**

Subtract the two expansions term by term:

| Term     | f(1 + Δt) | f(1 − Δt) | Difference          |
|----------|-----------|-----------|---------------------|
| constant | 1         | 1         | **0**               |
| Δt       | +3Δt      | −3Δt      | **6Δt**             |
| Δt²      | +3Δt²     | +3Δt²     | **0 ← cancels**     |
| Δt³      | +Δt³      | −Δt³      | **2Δt³**            |

- Numerator: f(1 + Δt) − f(1 − Δt) = 6Δt + 2Δt³
- Divide by 2Δt: D₀ = 3 + Δt²
- Error: (3 + Δt²) − 3 = **Δt²** → **error ∝ Δt² (order 2)**

**Step 6: Check with numbers**

| Δt   | Forward estimate                  | Forward error | Central estimate                          | Central error |
|------|-----------------------------------|---------------|-------------------------------------------|---------------|
| 0.1  | (1.331 − 1)/0.1 = **3.31**        | 0.31          | (1.331 − 0.729)/0.2 = **3.01**            | 0.01          |
| 0.05 | (1.157625 − 1)/0.05 = **3.1525**  | 0.1525        | (1.157625 − 0.857375)/0.1 = **3.0025**    | 0.0025        |

Halving the step (0.1 → 0.05): forward error ≈ **2× smaller** (order 1),
central error **4× smaller** (order 2). The formulas match the numbers.

**Step 7: Why central wins**

- **Forward:** the Δt² term of the expansion is divided by Δt and stays as an error of size **Δt**.
- **Central:** the Δt² term has the same sign in both points, so it **cancels**;
  the first remaining error is one power smaller, **Δt²**.

**Step 8: From t³ to any function (Taylor series)**

For t³ ordinary algebra was enough. For any smooth function, such as the sun
elevation α(t), the **Taylor series** gives the same kind of expansion:

f(t ± Δt) = f ± f′·Δt + f″·Δt²/2 ± f‴·Δt³/6 + …

Same pattern: the Δt² term has the same sign on both sides and cancels in central. In general:

- Forward: error ≈ (f″/2) · Δt → **order 1**
- Central: error ≈ (f‴/6) · Δt² → **order 2**

Check with t³: f″(1) = 6, f‴ = 6 → forward error ≈ 6/2 · Δt = **3Δt** ✓,
central error = 6/6 · Δt² = **Δt²** ✓

**Step 9: Result in the project**

The same test on the sun formula α(t) (steps 60 → 1 min, log-log plot) gives
forward slope **0.99 ≈ 1** and central slope **1.98 ≈ 2**, confirming the theory.
So the central difference (`np.gradient`) is used on the hourly PV data.

### Likely questions

- **Why not just use the formula?** Real power data has no formula; clouds are random.
- **Why test on the sun?** There the exact answer is known, so the error can be measured.
- **Why not exactly 1 and 2?** The theory describes small steps; with real numbers
  and finite steps there are tiny extra terms, so 0.99 and 1.98 are as close as expected.

## Image 4

Using the backward difference with a one-hour step, I counted the daylight hours
where power changed by more than 1 kW: 1.3 % in winter, 8.4 % in spring.

### Math steps

**Step 1: Unit conversion**

PVGIS gives power in watts: P(t) [kW] = P(t) [W] / 1000

**Step 2: Backward difference (Δt = 1 h)**

ΔP(t) = [P(t) − P(t − 1)] / Δt = P(t) − P(t − 1)   [kW/h]

Example, 10 June 2023 at 13:00: ΔP = 0.61 − 2.97 = **−2.36 kW/h** (a cloud arrives).

**Step 3: Keep only daylight hours**

Keep hours where sun elevation α > 0°. Night is always 0 kW (ΔP = 0) and would push
the share down. Hours next to data gaps are removed. **N = 83,329 hours** remain.

**Step 4: Absolute value**

|ΔP(t)| is the size of the change without direction, so rises (+) and drops (−) count the same.

**Step 5: Test against the threshold (indicator function)**

I(t) = 1 if |ΔP(t)| > 1 kW/h, otherwise 0

1 kW/h = 20 % of the 5 kW peak.

**Step 6: Share = mean of the indicator**

Share = (1/N) · Σ I(t) × 100 % = (number of hours with I = 1) / N × 100 %

Done per season (Winter = Dec–Feb, Spring = Mar–May, Summer = Jun–Aug, Autumn = Sep–Nov):

| Season   | Calculation          | Share     |
|----------|----------------------|-----------|
| Winter   | 222 / 16,560         | **1.3 %** |
| Spring   | 1,921 / 22,872       | **8.4 %** |
| Summer   |                      | **7.7 %** |
| Autumn   |                      | **3.2 %** |
| All year | N = 83,329           | **5.6 %** |

**Step 7: Maximum**

max |ΔP(t)| over all daylight hours = **3.3 kW/h**

### What the result means

- **Mostly calm:** in about 94 % of daylight hours the power changes by less than 1 kW per hour.
- **About 1 hour in 18** of daylight is a fast swing; these hours are the hardest to predict.
- **Season matters:**
  - Winter (1.3 %): low sun, small power, so big jumps are rare.
  - Spring and summer (8.4 % and 7.7 %): strong sun and changing clouds, so a passing
    cloud removes many kW at once.
- **Extreme case:** 3.3 kW in one hour, about 2/3 of the system's peak, gone or back within an hour.
- **Practical meaning:** a house or grid relying on this PV system must handle sudden
  changes, mostly in spring and summer (batteries, backup).
- **Limitation:** hourly data averages within the hour; real changes over a few minutes
  are faster and are not visible here.

**One sentence:** Solar power in Gjilan is mostly smooth, but in spring and summer
passing clouds cause sudden swings.

Code: `derivatives.power_rate` (column `step`) and `derivatives.ramp_stats`.
