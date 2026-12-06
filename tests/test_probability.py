"""Offline tests for probability.py (M3 step 3): envelope, beta MLE, Markov chain, runs (synthetic)."""

import numpy as np
import pandas as pd
import pytest

from solar_gjilan import probability as prob


def _ds(ratio: np.ndarray, start: str = "2019-01-01") -> pd.DataFrame:
    idx = pd.date_range(start, periods=len(ratio), freq="D", name="date")
    clear = np.full(len(ratio), 20.0)
    ds = pd.DataFrame({"kwh": clear * ratio, "clear_kwh": clear}, index=idx)
    ds["season"] = idx.month.map({12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
                                  6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"})
    return ds


def test_factor_by_doy_hits_mid_month_and_is_periodic():
    k = pd.Series(np.linspace(1.0, 1.11, 12), index=range(1, 13))
    np.testing.assert_allclose(prob.factor_by_doy(k, prob.MID_MONTH_DOY), k.to_numpy())
    # across New Year the curve is continuous (Dec 31 ≈ Jan 1), no jump from 1.11 to 1.00
    assert abs(prob.factor_by_doy(k, [365.0])[0] - prob.factor_by_doy(k, [1.0])[0]) < 0.01


def test_envelope_leaves_one_minus_q_above_clear_sky():
    rng = np.random.default_rng(3)
    ds = _ds(rng.uniform(0.0, 1.2, 365 * 5))
    cal = prob.calibrate(ds, 0.95)
    assert (cal["r"] > 1).mean() == pytest.approx(0.05, abs=0.01)
    assert prob.calibrate(ds, None)["clear_cal"].equals(ds["clear_kwh"])


def test_beta_fit_recovers_parameters():
    rng = np.random.default_rng(4)
    r = rng.beta(2.0, 5.0, 5000)
    f = prob.beta_fit(r)
    assert f["a"] == pytest.approx(2.0, rel=0.05)
    assert f["b"] == pytest.approx(5.0, rel=0.05)
    assert f["ks_d"] < 0.03
    assert f["p_bad_fit"] == pytest.approx(f["p_bad_empirical"], abs=0.02)


def test_markov_recovers_transitions_and_stationary_share():
    rng = np.random.default_rng(5)
    p11, p01, n = 0.5, 0.15, 30000
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = rng.random() < (p11 if x[i - 1] else p01)
    bad = pd.Series(x, index=pd.date_range("1950-01-01", periods=n, freq="D"))
    m = prob.markov(bad)
    assert m["p11"] == pytest.approx(p11, abs=3 * np.sqrt(p11 * (1 - p11) / m["n_after_bad"]))
    assert m["p01"] == pytest.approx(p01, abs=3 * np.sqrt(p01 * (1 - p01) / m["n_after_good"]))
    assert m["stationary"] == pytest.approx(m["p_bad"], abs=0.01)
    assert m["stationary"] == pytest.approx(p01 / (p01 + 1 - p11), abs=0.02)


def test_runs_break_at_missing_days():
    vals = [1, 1, 0, 1, np.nan, 1, 1, 1, 0]
    bad = pd.Series(vals, index=pd.date_range("2020-01-01", periods=len(vals), freq="D"), dtype=float)
    rt = prob.runs(bad)
    assert rt["length"].tolist() == [2, 1, 3]
    assert rt["start"].tolist() == [pd.Timestamp("2020-01-01"), pd.Timestamp("2020-01-04"), pd.Timestamp("2020-01-06")]


def test_longest_per_winter_labels():
    rt = pd.DataFrame({"start": pd.DatetimeIndex(["2006-01-10", "2005-11-01", "2006-07-01"]), "length": [4, 6, 9]})
    lw = prob.longest_per_winter(rt)
    assert lw[2005] == 6  # Nov 2005 and Jan 2006 both belong to winter 2005/06; July is not winter
    assert lw[2010] == 0


def test_run_survival_starts_at_one():
    s = prob.run_survival([1, 1, 2, 4], p11=0.5, p_bad=0.2, kmax=4)
    assert list(s.loc[1]) == [1.0, 1.0, 1.0]
    assert s.loc[3, "markov"] == pytest.approx(0.25)
    assert s.loc[2, "empirical"] == pytest.approx(0.5)


def test_beta_steps_score_equations_and_probability():
    from scipy import stats

    r = stats.beta.rvs(2.4, 0.6, size=2000, random_state=1)
    d = prob.beta_steps(r, 0.3)
    assert d["score_a_lhs"] == pytest.approx(d["score_a_rhs"], abs=1e-4)  # MLE: ∂ℓ/∂a = 0
    assert d["score_b_lhs"] == pytest.approx(d["score_b_rhs"], abs=1e-4)
    assert d["ll"] > d["ll_a"] and d["ll"] > d["ll_b"]  # maximum
    assert d["p_quad"] == pytest.approx(d["p_fit"], abs=1e-8)
    assert d["ks_crit"] == pytest.approx(1.36 / np.sqrt(2000))
    assert d["a"] == pytest.approx(2.4, rel=0.15) and d["b"] == pytest.approx(0.6, rel=0.15)
