"""Entry point of the app (Results, Math, Presentation): `PYTHONPATH=src uv run streamlit run app/Home.py` (from the project root;
PYTHONPATH=src lets Streamlit reload edited modules of the package, otherwise restart after changing src/)."""

import streamlit as st

from solar_gjilan import config as cfg

st.set_page_config(page_title="Solar Gjilan", page_icon=":material/solar_power:", layout="wide")

with st.sidebar:
    st.caption(
        f"Gjilan, Kosovo ({cfg.LAT}° N, {cfg.LON}° E) · PVGIS-SARAH3 hourly data "
        f"{cfg.START_YEAR}–{cfg.END_YEAR} · {cfg.PEAK_KWP:g} kWp system, {cfg.LOSS_PCT:g} % losses"
    )

pages = [
    st.Page("views/results.py", title="Results", icon=":material/bar_chart:", default=True),
    st.Page("views/math.py", title="Math", icon=":material/functions:"),
    st.Page("views/presentation.py", title="Presentation", icon=":material/co_present:"),
]
st.navigation(pages).run()
