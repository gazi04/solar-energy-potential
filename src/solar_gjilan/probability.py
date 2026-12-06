"""How often are there bad solar days, and how long do bad streaks last? (milestone M3, step 3).

Course math: probability (first-lecture topic): histograms, a fitted distribution
(maximum likelihood), conditional probability, a two-state Markov chain.

1. **Clear-sky reference fix.** The Ineichen clear sky with the Linke climatology
   is too hazy for this site: measured / clear > 1 on 18 % of complete days. We
   rescale it per month: k_m = 95th percentile of measured / clear in month m
   ("only the clearest 5 % of days may beat clear sky"), placed at mid-month and
   linearly interpolated over the day of year (periodic, like pvlib's Linke
   interpolation). clear_cal = clear · k(doy). Bad day = kWh < 30 % of clear_cal,
   i.e. below 30 % of a *typical clear day for that month*.
2. **Distribution.** Clearness ratio r = kWh / clear_cal per season, fitted with a
   beta distribution by maximum likelihood (choose a, b that maximise
   Σ log f(rᵢ; a, b)). The KS statistic D = max |F_emp − F_fit| is reported as a
   distance only: the parameters come from the same data and days are dependent,
   so the textbook p-values would be wrong.
3. **Dependence between days.** P(bad | yesterday bad) is much larger than P(bad):
   a two-state first-order Markov chain with p11 = P(bad → bad), p01 = P(good → bad).
   Stationary share π = p01 / (p01 + 1 − p11); a bad run lasts ≥ k days with
   probability p11^(k−1) (geometric run lengths), vs P(bad)^(k−1) for independent days.

Run ``uv run python -m solar_gjilan.probability`` to print the summary and write
``data/processed/probability_summary.json``.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from solar_gjilan import config as cfg
from solar_gjilan import data, energy, model

SUMMARY_PATH = cfg.PROCESSED_DIR / "probability_summary.json"
BAD_THRESHOLD = 0.30
ENVELOPE_Q = 0.95
WINTER_MONTHS = (10, 11, 12, 1, 2, 3)
SEASON_ORDER = ("DJF", "MAM", "JJA", "SON")
MID_MONTH_DOY = np.array([pd.Timestamp(2023, m, 15).day_of_year for m in range(1, 13)], dtype=float)
CLIP = (1e-3, 1 - 1e-3)


# --- 1. Clear-sky reference ---------------------------------------------------------------


def clearsky_factor(ds: pd.DataFrame, q: float = ENVELOPE_Q) -> pd.Series:
    """k_m: q-quantile of measured / raw clear sky per calendar month (index 1–12)."""
    ratio = ds["kwh"] / ds["clear_kwh"]
    return ratio.groupby(data.time_index(ds).month).quantile(q).rename("k")


def factor_by_doy(k_month: pd.Series, doy: Any) -> np.ndarray:
    """k(doy): the 12 monthly factors at mid-month, linear in between, periodic over the year."""
    return np.interp(np.asarray(doy, dtype=float), MID_MONTH_DOY, k_month.reindex(range(1, 13)).to_numpy(), period=365)


def calibrate(ds: pd.DataFrame, q: float | None = ENVELOPE_Q, threshold: float = BAD_THRESHOLD) -> pd.DataFrame:
    """Add ``clear_cal``, clearness ratio ``r`` and the ``bad`` flag (q=None: no calibration)."""
    out = ds.copy()
    if q is None:
        k = np.ones(len(out))
    else:
        k = factor_by_doy(clearsky_factor(ds, q), data.time_index(ds).day_of_year)
    out["clear_cal"] = out["clear_kwh"] * k
    out["r"] = out["kwh"] / out["clear_cal"]
    out["bad"] = out["r"] < threshold
    return out


def sensitivity(ds: pd.DataFrame, qs: Sequence[float | None] = (None, 0.90, 0.95, 0.98)) -> pd.DataFrame:
    """P(bad) and share of days above clear sky for several envelope quantiles."""
    rows = []
    for q in qs:
        c = calibrate(ds, q)
        rows.append({"q": "none" if q is None else q, "p_bad": float(c["bad"].mean()),
                     "share_above_clear": float((c["r"] > 1).mean()), "max_ratio": float(c["r"].max())})
    return pd.DataFrame(rows).set_index("q")


def era5_clear_check(ds: pd.DataFrame, cloud_max: float = 10.0) -> pd.DataFrame:
    """Independent evidence: measured / raw clear sky on days ERA5 calls clear (cloud < 10 %)."""
    clear = ds[ds["cloud_era5_day"] < cloud_max]
    ratio = clear["kwh"] / clear["clear_kwh"]
    g = ratio.groupby(data.time_index(clear).month)
    return pd.DataFrame({"n_days": g.size(), "median_ratio": g.median()})


# --- 2. P(bad) per month, distribution ---------------------------------------------------------


def p_bad_by_month(cal: pd.DataFrame, min_days: int = 10) -> pd.DataFrame:
    """Empirical P(bad) per calendar month, with the spread of the 19 per-year values."""
    idx = data.time_index(cal)
    per_year = cal["bad"].groupby([idx.year, idx.month]).agg(["mean", "size"])
    per_year = per_year[per_year["size"] >= min_days]["mean"].unstack(0)  # month × year
    g = cal["bad"].groupby(idx.month)
    return pd.DataFrame({
        "p_bad": g.mean(),
        "n_days": g.size(),
        "year_min": per_year.min(axis=1),
        "year_median": per_year.median(axis=1),
        "year_max": per_year.max(axis=1),
        "bad_days_per_month": g.mean() * [pd.Period(year=2023, month=m, freq="M").days_in_month for m in g.mean().index],
    })


def beta_fit(r: Any, scale: float = 1.0) -> dict[str, float]:
    """Beta distribution on [0, scale] by maximum likelihood; KS distance D; fitted vs empirical P(r < 0.3)."""
    r = np.asarray(r, dtype=float)
    x = np.clip(r, CLIP[0], scale * CLIP[1])
    a, b, _, _ = stats.beta.fit(x, floc=0, fscale=scale)
    d = float(stats.kstest(x, "beta", args=(a, b, 0, scale)).statistic)
    return {"a": float(a), "b": float(b), "ks_d": d, "n": int(r.size),
            "p_bad_fit": float(stats.beta.cdf(BAD_THRESHOLD, a, b, 0, scale)),
            "p_bad_empirical": float((r < BAD_THRESHOLD).mean()),
            "share_clipped_at_1": float((r >= scale * CLIP[1]).mean())}


def beta_steps(r: Any, r0: float = BAD_THRESHOLD, fit: dict[str, float] | None = None,
               days: int = 30) -> dict[str, float]:
    """Every number of the beta model of the clearness ratio, for the step-by-step display (Math page).

    MLE: ℓ(a, b) = (a − 1)Σ ln r + (b − 1)Σ ln(1 − r) − n ln B(a, b). Setting ∂ℓ/∂a = ∂ℓ/∂b = 0 gives the
    score equations ψ(a) − ψ(a + b) = mean ln r and ψ(b) − ψ(a + b) = mean ln(1 − r) (ψ = digamma), which
    have no closed form; ``beta_fit`` solves them numerically (r clipped to ``CLIP`` because ln 0 is −∞).
    ``fit``: a result of ``beta_fit(r)`` (pass a cached one to avoid refitting).

    Keys: n, clip_share; a, b, mean (a/(a + b)); mom_a, mom_b (method of moments, the usual start values);
    score_a_lhs/rhs, score_b_lhs/rhs; ll (at the fit), ll_a, ll_b (a or b × 1.05); p_fit (beta CDF at r0),
    p_quad (numeric integral of the density), p_emp (share of days with r < r0); ks_d, ks_crit
    (1.36/√n, 5 % level); days_fit, days_emp (expected bad days in ``days`` days).
    """
    from scipy import integrate, special

    r = np.asarray(r, dtype=float)
    x = np.clip(r, CLIP[0], CLIP[1])
    fit = fit if fit is not None else beta_fit(r)
    a, b = fit["a"], fit["b"]
    m, v = float(x.mean()), float(x.var())
    k = m * (1 - m) / v - 1
    mean_ln, mean_ln1 = float(np.log(x).mean()), float(np.log1p(-x).mean())

    def ll(aa: float, bb: float) -> float:
        return float(x.size * ((aa - 1) * mean_ln + (bb - 1) * mean_ln1 - special.betaln(aa, bb)))

    p_fit = float(stats.beta.cdf(r0, a, b))
    p_emp = float((r < r0).mean())
    return {
        "n": int(r.size), "clip_share": float(((r <= CLIP[0]) | (r >= CLIP[1])).mean()),
        "a": a, "b": b, "mean": a / (a + b), "mom_a": m * k, "mom_b": (1 - m) * k,
        "score_a_lhs": float(special.digamma(a) - special.digamma(a + b)), "score_a_rhs": mean_ln,
        "score_b_lhs": float(special.digamma(b) - special.digamma(a + b)), "score_b_rhs": mean_ln1,
        "ll": ll(a, b), "ll_a": ll(1.05 * a, b), "ll_b": ll(a, 1.05 * b),
        "p_fit": p_fit, "p_quad": float(integrate.quad(lambda t: stats.beta.pdf(t, a, b), 0, r0)[0]),
        "p_emp": p_emp, "ks_d": fit["ks_d"], "ks_crit": 1.36 / float(np.sqrt(r.size)),
        "days_fit": days * p_fit, "days_emp": days * p_emp,
    }


def beta_fits(cal: pd.DataFrame) -> pd.DataFrame:
    """Beta fit of the calibrated clearness ratio per season, plus a scale-1.2 variant (DJF check)."""
    rows = {s: beta_fit(cal.loc[cal["season"] == s, "r"]) for s in SEASON_ORDER}
    rows["DJF (scale 1.2)"] = beta_fit(cal.loc[cal["season"] == "DJF", "r"], scale=1.2)
    return pd.DataFrame(rows).T


# --- 3. Markov chain and runs -------------------------------------------------------------------


def bad_series(cal: pd.DataFrame) -> pd.Series:
    """Bad flag on every calendar date (1.0 bad, 0.0 good, NaN = incomplete day)."""
    idx = data.time_index(cal)
    full = pd.date_range(idx.min(), idx.max(), freq="D", name="date")
    return cal["bad"].astype(float).reindex(full)


def markov(bad: pd.Series, months: Sequence[int] | None = None) -> dict[str, float]:
    """Transition probabilities p11 = P(bad today | bad yesterday), p01 = P(bad | good yesterday).

    Only pairs of two known consecutive days count; ``months`` restricts to transitions
    *into* those months. Also the stationary share π and the observed P(bad).
    """
    prev = bad.shift(1)
    ok = bad.notna() & prev.notna()
    if months is not None:
        ok &= data.time_index(bad).month.isin(months)
    today, yest = bad[ok], prev[ok]
    p11 = float(today[yest == 1].mean())
    p01 = float(today[yest == 0].mean())
    return {"p11": p11, "p01": p01, "n_after_bad": int((yest == 1).sum()), "n_after_good": int((yest == 0).sum()),
            "p_bad": float(today.mean()), "stationary": p01 / (p01 + 1 - p11)}


def runs(bad: pd.Series) -> pd.DataFrame:
    """Runs of consecutive bad days: start date and length. NaN (incomplete day) ends a run."""
    mask = bad.fillna(0).astype(bool)
    run_id = (mask != mask.shift()).cumsum()
    groups = mask.groupby(run_id)
    first = groups.first()
    starts = pd.Series(data.time_index(bad)).groupby(run_id.to_numpy()).first()
    length = groups.size()
    out = pd.DataFrame({"start": starts.to_numpy(), "length": length.to_numpy()})[first.to_numpy()]
    out["start"] = pd.DatetimeIndex(out["start"])
    return out.reset_index(drop=True)


def winter_of(t: pd.Timestamp) -> int:
    """Winter label: Oct 2005–Mar 2006 → 2005."""
    return t.year if t.month >= 10 else t.year - 1


def longest_per_winter(run_table: pd.DataFrame) -> pd.Series:
    """Longest bad run that starts in Oct–Mar, per winter; full winters 2005/06 … 2022/23 only."""
    w = run_table[run_table["start"].dt.month.isin(WINTER_MONTHS)]
    label = w["start"].map(winter_of)
    longest = w["length"].groupby(label.to_numpy()).max()
    return longest.reindex(range(cfg.START_YEAR, cfg.END_YEAR), fill_value=0).rename("longest_run_days")


def run_survival(lengths: Any, p11: float, p_bad: float, kmax: int = 15) -> pd.DataFrame:
    """P(run ≥ k): empirical, Markov p11^(k−1), independent days P(bad)^(k−1)."""
    lengths = np.asarray(lengths)
    k = np.arange(1, kmax + 1)
    return pd.DataFrame({"empirical": [(lengths >= i).mean() for i in k],
                         "markov": p11 ** (k - 1), "independent": p_bad ** (k - 1)}, index=pd.Index(k, name="k"))


# --- Summary / CLI ---------------------------------------------------------------------------------


def build_summary(ds: pd.DataFrame | None = None) -> dict[str, Any]:
    """Everything M3 step 3 reports, JSON-ready."""
    ds = model.daily_dataset() if ds is None else ds
    cal = calibrate(ds)
    bad = bad_series(cal)
    rt = runs(bad)
    winter_runs = rt[rt["start"].dt.month.isin(WINTER_MONTHS)]
    mk = {"all": markov(bad), "oct_mar": markov(bad, WINTER_MONTHS),
          "apr_sep": markov(bad, [m for m in range(1, 13) if m not in WINTER_MONTHS])}
    longest = longest_per_winter(rt)
    seasons = cal.groupby("season")["kwh"].describe().reindex(list(SEASON_ORDER))
    return energy._jsonable({
        "definition": {"threshold": BAD_THRESHOLD, "envelope_quantile": ENVELOPE_Q, "system": "5 kWp, 35°, own model"},
        "raw_reference": {"share_above_clear": float((ds["kwh"] / ds["clear_kwh"] > 1).mean()),
                          "q99": float((ds["kwh"] / ds["clear_kwh"]).quantile(0.99))},
        "k_month": clearsky_factor(ds),
        "era5_clear_days": era5_clear_check(ds),
        "sensitivity": sensitivity(ds),
        "p_bad": float(cal["bad"].mean()),
        "p_bad_by_month": p_bad_by_month(cal),
        "daily_kwh_by_season": seasons,
        "beta_fits": beta_fits(cal),
        "markov": mk,
        "runs": {"n": len(rt), "max": int(rt["length"].max()), "counts": rt["length"].value_counts().sort_index(),
                 "winter_n": len(winter_runs)},
        "run_survival_winter": run_survival(winter_runs["length"], mk["oct_mar"]["p11"], mk["oct_mar"]["p_bad"]),
        "longest_per_winter": longest,
        "longest_per_winter_median": float(longest.median()),
    })


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="M3: bad-day probabilities and streaks (offline).")
    parser.add_argument("--no-write", action="store_true", help="print the summary without writing the JSON")
    args = parser.parse_args(argv)
    s = build_summary()
    print(f"raw reference: {s['raw_reference']}; k_m {s['k_month']}")
    print(f"sensitivity: {s['sensitivity']}")
    print(f"P(bad) {s['p_bad']:.3f}; by month {s['p_bad_by_month']['p_bad']}")
    print(pd.DataFrame(s["beta_fits"]).round(3).to_string())
    print(f"markov {s['markov']}")
    print(f"runs n {s['runs']['n']}, max {s['runs']['max']}; longest per winter {s['longest_per_winter']} (median {s['longest_per_winter_median']})")
    if not args.no_write:
        SUMMARY_PATH.write_text(json.dumps(s, indent=2) + "\n")
        print(f"written: {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
