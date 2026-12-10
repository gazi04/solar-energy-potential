"""Two app languages: English (default) and Albanian. Page text only; figures stay in English.

Text lives next to the code as pairs, ``tr("Tilt (°)", "Pjerrësia (°)")``, so both versions share one f-string
of numbers. The language is the sidebar widget ``lang`` in ``Home.py`` (``?lang=sq`` in the URL selects Albanian
on first load). Numbers keep the English format (6,500.5) in both languages, like the figures.
"""

from collections.abc import Callable, Iterable
from typing import Any

import streamlit as st

KEY = "lang"
LANGS = {"en": "English", "sq": "Shqip"}
MONTHS_SQ = ["Jan", "Shk", "Mar", "Pri", "Maj", "Qer", "Korr", "Gush", "Sht", "Tet", "Nën", "Dhj"]
_MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def lang() -> str:
    """Current language code, "en" or "sq"."""
    return st.session_state.get(KEY, "en")


def tr(en: str, sq: str) -> str:
    """The text in the current language."""
    return sq if lang() == "sq" else en


def labels(options: Iterable[Any], fn: Callable[[Any], str]) -> Callable[[Any], str]:
    """``format_func`` for a widget: the shown labels, resolved now (in the script run, where the language is
    known), not when Streamlit or AppTest later calls the function."""
    shown = {o: fn(o) for o in options}
    return shown.__getitem__


def month(name: str) -> str:
    """English month abbreviation (``plots.MONTHS``, also the widget value) → shown name."""
    return MONTHS_SQ[_MONTHS_EN.index(name)] if lang() == "sq" else name
