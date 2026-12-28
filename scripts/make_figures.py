"""Regenerate all M0–M4 figures into reports/figures/ from cached data.

    uv run python scripts/make_figures.py
"""

import matplotlib

matplotlib.use("Agg")

from solar_gjilan import config as cfg  # noqa: E402
from solar_gjilan import clean, data, energy, model, optimize, plots  # noqa: E402
from solar_gjilan import orientation as ori  # noqa: E402
from solar_gjilan import payback as pay  # noqa: E402
from solar_gjilan import temperature as temp  # noqa: E402
from solar_gjilan import probability as prob  # noqa: E402
from solar_gjilan import taylor  # noqa: E402

FIGURE_YEAR = 2023


def main() -> None:
    flat = data.load_pvgis_hourly(0)
    tilted = data.load_pvgis_hourly(cfg.REF_TILT)
    hourly = clean.load_hourly()
    daily = clean.load_daily()

    summer = data.sunniest_day(flat, FIGURE_YEAR, 6)
    winter = data.sunniest_day(flat, FIGURE_YEAR, 12)
    print(f"sunniest June day: {summer:%Y-%m-%d}, sunniest December day: {winter:%Y-%m-%d}")

    ds = model.daily_dataset(hourly, daily)
    cal = prob.calibrate(ds)
    opt = optimize.build_summary(hourly, daily)
    figures = {
        "fig01_summer_vs_winter_day": plots.summer_vs_winter_day(flat, summer, winter),
        "fig02_monthly_energy": plots.monthly_energy(flat, tilted, cfg.REF_TILT),
        "fig03_irradiation_heatmap": plots.irradiation_heatmap(flat),
        "fig04_sun_elevation_days": plots.sun_elevation_days(
            hourly, [f"{FIGURE_YEAR}-06-21", f"{FIGURE_YEAR}-03-21", f"{FIGURE_YEAR}-12-21"]
        ),
        "fig05_declination_eot": plots.declination_eot(FIGURE_YEAR),
        "fig06_newton_convergence": plots.newton_convergence(),
        "fig07_day_length": plots.day_length_year(FIGURE_YEAR),
        "fig08_derivatives": plots.derivatives_overview(hourly, daily, FIGURE_YEAR),
        "fig09_data_quality": plots.data_quality(hourly, daily),
        "fig10_incidence_poa": plots.incidence_poa(),
        "fig11_poa_validation": plots.poa_validation(hourly),
        "fig12_integration_error": plots.integration_error(),
        "fig13_yearly_energy": plots.yearly_energy(energy.validation(hourly, daily)),
        "fig14_tilt_optimization": plots.tilt_optimization(opt),
        "fig15_regression": plots.regression(model.predictions(ds), model.ablation(ds)),
        "fig16_clearsky_reference": plots.clearsky_reference(ds),
        "fig17_daily_distribution": plots.daily_distribution(cal, prob.beta_fits(cal)),
        "fig18_bad_days": plots.bad_days(cal),
        "fig19_temperature": plots.temperature_derating(temp.build_summary(hourly, daily), temp.hourly_frame(hourly)),
        "fig20_orientation": plots.orientation(ori.build_summary(hourly, daily)),
        "fig21_payback": plots.payback(pay.build_summary(hourly, daily)),
        "fig22_taylor_noon": plots.taylor_noon(taylor.build_summary()),
        "fig23_function_study": plots.function_study(opt),
    }
    for name, fig in figures.items():
        print(f"saved {plots.save(fig, name).relative_to(cfg.ROOT)}")


if __name__ == "__main__":
    main()
