"""Project-wide constants: location, period, system defaults, paths, API endpoints."""

from pathlib import Path

# --- Location: Gjilan, Kosovo ---------------------------------------------
LAT = 42.46  # degrees north
LON = 21.47  # degrees east
TZ = "Europe/Belgrade"  # CET (UTC+1) / CEST (UTC+2)

# --- Study period (PVGIS-SARAH3 coverage) ----------------------------------
START_YEAR = 2005
END_YEAR = 2023

# --- Default residential PV system ----------------------------------------
PEAK_KWP = 5.0  # installed peak power, kWp
LOSS_PCT = 14.0  # total system losses, % (PVGIS default)
REF_TILT = 35  # reference tilt for validation series, degrees
AZIMUTH = 0  # PVGIS convention: 0 = south, -90 = east, 90 = west
PVLIB_AZIMUTH = 180 + AZIMUTH  # pvlib convention: clockwise from north, 180 = south
ALBEDO = 0.2  # ground reflectance rho (grass; M2 decision E6)
ALTITUDE_M = 515  # site altitude [m], from PVGIS PVcalc; used by the clear-sky model
GAMMA_PDC = -0.004  # power temperature coefficient [1/°C] around 25 °C (STC); M4 decision G4

# --- Economics (M4 step 3, decisions J1–J9; sources in docs/plans/M4_PLAN.md) ----------
# Household tariff, block <= 800 kWh/month, from 1 May 2025 (ERO), reported unchanged for 2026
# (KosovaPress, Gazeta Express news reports). EUR per kWh, excl. VAT.
TARIFF_DAY = 0.0905  # high tariff
TARIFF_NIGHT = 0.0388  # low tariff
TARIFF_DAY_ABOVE_800 = 0.1543  # block > 800 kWh/month (scenario)
TARIFF_NIGHT_ABOVE_800 = 0.0728
TARIFF_AVG_2025 = 0.0817  # ERO Annual Report 2025: average household price, excl. VAT
TARIFF_2023 = 0.06  # user, from KESCO (history scenario)
# High-tariff hours, local clock time (KESCO FAQ): [start, end) by season
HIGH_TARIFF_WINTER = (7, 22)  # 1 Oct - 31 Mar
HIGH_TARIFF_SUMMER = (8, 23)  # 1 Apr - 30 Sep
VAT = 0.08  # reduced VAT rate on electricity (Law 05/L-037 on VAT, Art. 26(2))
COST_PER_KWP = 860.0  # EUR/kWp, 7 kW on-grid ~ EUR 6,000 (installer quote, Prishtina Insight 21 Jul 2025)
COST_PER_KWP_LOW = 600.0  # EUR/kWp, 5 kW for EUR 3,000 (Nov 2024 household, same article)
SUBSIDY_PER_KWP = 250.0  # EUR/kWp, 2024 Ministry of Economy scheme (closed; scenario)
DEGRADATION = 0.005  # per year (Jordan & Kurtz 2013, median)
DISCOUNT_RATE = 0.05  # per year (assumption)
LIFETIME_YEARS = 25  # typical module warranty (assumption)
MAX_HOUSEHOLD_KW = 7.0  # rooftop connection without building permit (Balkan Green Energy News)

# --- Paths -----------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FIG_DIR = ROOT / "reports" / "figures"

# --- APIs ------------------------------------------------------------------
PVGIS_BASE = "https://re.jrc.ec.europa.eu/api/v5_3"
PVGIS_DB = "PVGIS-SARAH3"
OPENMETEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
OPENMETEO_HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "cloud_cover",
    "wind_speed_10m",
    "shortwave_radiation",
    "direct_radiation",
    "diffuse_radiation",
]
