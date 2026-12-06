"""Offline tests for taylor.py (M4 step 5): derivatives at noon, Taylor polynomials, remainder bound, parabola area."""

import numpy as np
import pytest
from scipy import integrate

from solar_gjilan import taylor as ty


def test_noon_derivatives_of_cos_model():
    """p = a + b cos(π s / 12): p′(0) = 0, p″(0) = −b(π/12)², p⁗(0) = b(π/12)⁴."""
    a, b, k = 100.0, 4000.0, np.pi / 12
    s = np.arange(-6, 6 + 1e-9, 1 / 60)
    d = ty.noon_derivatives(s, a + b * np.cos(k * s))
    assert d["p0"] == pytest.approx(a + b)
    assert abs(d["p1"]) < 1e-6
    assert d["p2"] == pytest.approx(-b * k**2, rel=1e-4)
    assert d["p4"] == pytest.approx(b * k**4, rel=1e-2)


def test_taylor_poly_and_validity_window():
    d = {"p0": 4000.0, "p1": 0.0, "p2": -300.0, "p3": 0.0, "p4": 20.0}
    s = np.linspace(-3, 3, 601)
    np.testing.assert_allclose(ty.taylor_poly(s, d, 2), 4000 - 150 * s**2)
    np.testing.assert_allclose(ty.taylor_poly(s, d, 4), 4000 - 150 * s**2 + 20 / 24 * s**4)
    exact = ty.taylor_poly(s, d, 4)
    w = ty.validity_window(s, exact, ty.taylor_poly(s, d, 2), d["p0"], 0.01)
    assert (20 / 24) * w**4 == pytest.approx(40.0, rel=0.02)  # error s⁴·p4/24 reaches 1 % of 4000 W


def test_cos_taylor_error_within_remainder_bound():
    h = np.linspace(-np.pi / 2, np.pi / 2, 401)
    for order in (2, 4):
        err = np.abs(ty.cos_taylor(h, order) - np.cos(h))
        assert np.all(err <= ty.cos_remainder_bound(h, order) + 1e-15)


def test_parabola_energy_equals_integral():
    p0, p2 = 4192.0, -296.4
    out = ty.parabola_energy(p0, p2)
    area = integrate.quad(lambda s: p0 + 0.5 * p2 * s**2, -out["s0_h"], out["s0_h"])[0] / 1000
    assert out["kwh"] == pytest.approx(area, rel=1e-10)
    assert p0 + 0.5 * p2 * out["s0_h"] ** 2 == pytest.approx(0.0, abs=1e-8)


def test_clear_june_day_near_noon():
    """Real clear-sky curve (pvlib, offline): maximum at solar noon, ~±2.5 h within 1 %, parabola ≈ 91 % of the day."""
    d = ty.day_summary("2023-06-21")
    assert abs(d["p1"]) < 0.01 * d["p0"]
    assert abs(d["argmax_minus_noon_min"]) < 2
    assert d["p2"] == pytest.approx(-296.4, rel=0.01)
    assert 2.3 < d["window_h"]["order2_1pct"] < 2.7
    assert 0.88 < d["parabola_ratio"] < 0.94
    assert d["p2_over_p0"] < d["cos_model"]["p2_over_p0"] < 0  # atmosphere bends the curve more
    cm = d["cos_model"]
    for order in (2, 4):
        assert cm["max_rel_error_3h"][order] <= cm["bound_3h"][order] + 1e-12


def test_step_numbers_june():
    d = ty.step_numbers("2023-06-21", 2, 3.0)
    assert d["c2"] == pytest.approx(d["p2"] / 2) and d["c4"] == pytest.approx(d["p4"] / 24)
    assert d["cos_err"] <= d["cos_bound"]  # remainder bound holds
    assert d["parabola_kwh"] == pytest.approx(4 / 3 * d["p0"] * d["s0"] / 1000)
    assert d["ratio_real"] < d["ratio_cos"] < 0  # real clear sky bends more than the cos model
    assert d["err"] == d["err2"] and d["err4"] < d["err2"]
    assert d["sunrise_s"] < -d["s0"] < 0 < d["s0"] < d["sunset_s"]


def test_step_numbers_december_order4_worse():
    d = ty.step_numbers("2023-12-21", 4, 4.0)
    assert d["err4"] > d["err2"]  # kink at sunset: higher order is not better
    assert d["cos_err"] <= d["cos_bound"]
