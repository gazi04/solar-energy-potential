"""Entry point of the app (Results, Math, Presentation): `PYTHONPATH=src uv run streamlit run app/Home.py` (from the project root;
PYTHONPATH=src lets Streamlit reload edited modules of the package, otherwise restart after changing src/)."""

import streamlit as st

from i18n import KEY, LANGS, tr
from solar_gjilan import config as cfg

st.set_page_config(page_title="Solar Gjilan", page_icon=":material/solar_power:", layout="wide")

if KEY not in st.session_state:  # first load: ?lang=sq opens the app in Albanian
    st.session_state[KEY] = st.query_params.get("lang", "en") if st.query_params.get("lang") in LANGS else "en"

with st.sidebar:
    st.radio("Language / Gjuha", list(LANGS), format_func=LANGS.get, key=KEY, horizontal=True)
    st.caption(tr(
        f"Gjilan, Kosovo ({cfg.LAT}° N, {cfg.LON}° E) · PVGIS-SARAH3 hourly data "
        f"{cfg.START_YEAR}–{cfg.END_YEAR} · {cfg.PEAK_KWP:g} kWp system, {cfg.LOSS_PCT:g} % losses",
        f"Gjilan, Kosovë ({cfg.LAT}° V, {cfg.LON}° L) · të dhëna orare PVGIS-SARAH3 "
        f"{cfg.START_YEAR}–{cfg.END_YEAR} · sistem {cfg.PEAK_KWP:g} kWp, {cfg.LOSS_PCT:g} % humbje",
    ))

pages = [
    st.Page("views/results.py", title=tr("Results", "Rezultatet"), icon=":material/bar_chart:", default=True),
    st.Page("views/math.py", title=tr("Math", "Matematika"), icon=":material/functions:"),
    st.Page("views/presentation.py", title=tr("Presentation", "Prezantimi"), icon=":material/co_present:"),
]
st.navigation(pages).run()
