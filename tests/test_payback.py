"""Offline tests for payback.py (M4 step 3): tariff windows, geometric-series payback, NPV/IRR/LCOE."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from solar_gjilan import clean, data, optimize
from solar_gjilan import config as cfg
from solar_gjilan import payback as pay

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cleaned_fixture() -> tuple[pd.DataFrame, pd.DataFrame]:
    pvgis = data.load_pvgis_hourly(path=FIX / "pvgis_hourly_sample.csv")
    pvgis35 = data.load_pvgis_hourly(35, path=FIX / "pvgis_tilt35_sample.csv")
    era5 = data.load_openmeteo_hourly(path=FIX / "openmeteo_hourly_sample.csv")
    df = clean.add_geometry(clean.align(*clean.rename_and_convert(pvgis, pvgis35, era5)))
    hourly = clean.fill_short_gaps(clean.apply_gaps(df, clean.detect_gaps(df)))
    return hourly, clean.build_daily(hourly)


# --- tariff ----------------------------------------------------------------------------------------


def test_high_tariff_windows_by_season():
    local = pd.DatetimeIndex(["2024-01-15 06:00", "2024-01-15 07:00", "2024-01-15 21:00", "2024-01-15 22:00",
                              "2024-07-15 07:00", "2024-07-15 08:00", "2024-07-15 22:00", "2024-07-15 23:00",
                              "2024-03-31 07:00", "2024-04-01 07:00", "2024-09-30 22:00", "2024-10-01 22:00"],
                             tz=cfg.TZ)
    expected = [False, True, True, False, False, True, True, False, True, False, True, False]
    np.testing.assert_array_equal(pay.high_tariff(local.tz_convert("UTC")), expected)
    prices = pay.tariff_prices(local.tz_convert("UTC")[:2])
    np.testing.assert_allclose(prices, [cfg.TARIFF_NIGHT * 1.08, cfg.TARIFF_DAY * 1.08])


def test_money_sweep_equals_weighted_price_sum(cleaned_fixture):
    hourly, daily = cleaned_fixture
    inp, money = pay.value_inputs(hourly, daily)
    tilts, azs = np.array([0.0, 30.0, 45.0]), np.array([180.0, 90.0, 270.0])
    eur = pay.yearly(money, tilts, azs)
    kwh = pay.yearly(inp, tilts, azs)
    # by hand: per-row kWh (one row's weight at a time), then Σ price · kWh
    for k, (b, g) in enumerate(zip(tilts, azs)):
        one = dict(inp, month=np.ones_like(inp["month"]))
        per_row = np.array([optimize.monthly_kwh(dict(one, w=np.where(np.arange(inp["w"].size) == i, inp["w"], 0.0)),
                                                 [b], [g], mounting=pay.MOUNTING)[0, 0]
                            for i in range(inp["w"].size)])
        assert eur[k] == pytest.approx(float(per_row @ inp["price"]), rel=1e-10)
        assert kwh[k] == pytest.approx(float(per_row.sum()), rel=1e-10)


# --- geometric series ------------------------------------------------------------------------------


def test_closed_form_matches_brute_force_sum():
    s, d, e, r = 600.0, 0.005, 0.02, 0.05
    t = np.arange(1, 31)
    brute = np.cumsum(s * ((1 + e) * (1 - d)) ** (t - 1) / (1 + r) ** t)
    np.testing.assert_allclose(pay.discounted_savings(t, s, d, e, r), brute, rtol=1e-12)
    n = pay.payback_closed(5000.0, s, d, e, r)
    k = int(np.ceil(n))
    assert brute[k - 2] < 5000.0 <= brute[k - 1]
    assert float(pay.discounted_savings(n, s, d, e, r)) == pytest.approx(5000.0, rel=1e-12)


def test_newton_equals_closed_form():
    for d, e, r in ((0.005, 0.0, 0.05), (0.005, 0.02, 0.05), (0.0, 0.0, 0.03)):
        nb = pay.payback_newton(4300.0, 627.0, d, e, r)
        assert nb["converged"]
        assert nb["n"] == pytest.approx(pay.payback_closed(4300.0, 627.0, d, e, r), abs=1e-8)


def test_q_equal_one_gives_simple_payback():
    assert pay.ratio_q(0.0, 0.0, 0.0) == 1.0
    assert pay.payback_closed(4300.0, 627.0) == pytest.approx(4300.0 / 627.0)
    # L'Hôpital: as q → 1 the closed form tends to C/S
    assert pay.payback_closed(4300.0, 627.0, degradation=1e-7) == pytest.approx(4300.0 / 627.0, rel=1e-5)


def test_no_payback_above_the_limit():
    s, d, r = 100.0, 0.005, 0.05
    lim = pay.savings_limit(s, d, 0.0, r)
    assert lim == pytest.approx(s / (1 + r - (1 - d)))
    assert np.isfinite(pay.payback_closed(0.99 * lim, s, d, 0.0, r))
    assert pay.payback_closed(1.01 * lim, s, d, 0.0, r) == np.inf


# --- NPV / IRR / LCOE / measures ------------------------------------------------------------------


def test_npv_irr_lcoe():
    ec = pay.Economics(kwh=6000.0, savings=600.0, kwp=5.0, cost_per_kwp=800.0)
    rate = pay.irr(ec)
    assert rate is not None and pay.npv(ec, rate) == pytest.approx(0.0, abs=1e-6)
    t = np.arange(1, ec.lifetime + 1)
    assert pay.npv(ec) == pytest.approx(float(np.sum(600 * 0.995 ** (t - 1) / 1.05**t)) - 4000.0)
    # LCOE: selling every kWh at the LCOE gives NPV 0
    at_lcoe = replace(ec, savings=ec.kwh * pay.lcoe(ec))
    assert pay.npv(at_lcoe) == pytest.approx(0.0, abs=1e-6)
    assert pay.irr(replace(ec, savings=1.0)) is None or pay.npv(replace(ec, savings=1.0)) < 0


def test_measures_with_extra_cost_use_cash_flows():
    ec = pay.Economics(kwh=6000.0, savings=600.0, kwp=5.0, cost_per_kwp=800.0)
    m0 = pay.measures(ec)
    assert m0["discounted_years"] == pytest.approx(pay.payback_from_flows(ec), abs=0.05)  # linear vs series
    late = replace(ec, extra_costs=((3, 2000.0),))
    assert pay.measures(late)["discounted_years"] > m0["discounted_years"]
    never = replace(ec, savings=50.0)
    assert pay.measures(never)["discounted_years"] == np.inf


def test_differentials_and_grid():
    ec = pay.Economics(kwh=6000.0, savings=600.0, kwp=5.0, cost_per_kwp=800.0)
    dd = pay.differentials(ec)
    assert dd["dT_linear_plus_100"] == pytest.approx(dd["dT_exact_plus_100"])  # T linear in C
    assert dd["dT_exact_minus_1c"] > dd["dT_linear_minus_1c"] > 0  # T convex in v
    g = pay.sensitivity_grid(6000.0, np.array([0.05, 0.10]), np.array([800.0]), kwp=5.0)
    np.testing.assert_allclose(g["simple"][:, 0], [4000 / 300, 4000 / 600])
    assert g["discounted"][1, 0] == pytest.approx(pay.payback_closed(4000.0, 600.0, cfg.DEGRADATION, 0.0,
                                                                     cfg.DISCOUNT_RATE))


# --- app helper ------------------------------------------------------------------------------------


def test_economics_for_scales_with_size(cleaned_fixture):
    hourly, daily = cleaned_fixture
    inp, money = pay.value_inputs(hourly, daily)
    base = pay.economics_for(inp, money, 30.0, 180.0)
    assert base.kwh == pytest.approx(float(pay.yearly(inp, 30.0, 180.0)[0]), rel=1e-12)
    assert base.savings == pytest.approx(float(pay.yearly(money, 30.0, 180.0)[0]), rel=1e-12)
    for kwp in (2.5, 7.0):
        ec = pay.economics_for(inp, money, 30.0, 180.0, kwp=kwp, cost_per_kwp=700.0)
        assert ec.kwh == pytest.approx(base.kwh * kwp / cfg.PEAK_KWP, rel=1e-12)
        assert ec.savings == pytest.approx(base.savings * kwp / cfg.PEAK_KWP, rel=1e-12)
        assert pay.simple_payback(ec.cost, ec.savings) == pytest.approx(
            pay.simple_payback(700.0 * cfg.PEAK_KWP, base.savings), rel=1e-12)
