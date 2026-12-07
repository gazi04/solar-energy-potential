"""Day-before check for the M6 presentation: everything the talk needs is there, fresh and works offline.

    uv run python scripts/preflight.py

1. files: JSON summaries and processed tables (app), the figures used by the Presentation page and the
   slides, the backup slides PDF/HTML;
2. freshness: the PDF/HTML are newer than final.md and every figure they show;
3. app: the Presentation page opens and all 12 steps render without an error (Streamlit AppTest, the
   same engine as tests/test_app.py), with the time for each step.

Exit code 0 = ready, 1 = something to fix (listed). Run it once more after any change to the slides,
figures or app. It needs no network; `unshare -rn uv run python scripts/preflight.py` proves that.
"""

import re
import sys
import time
from pathlib import Path

from solar_gjilan import config as cfg

ROOT = cfg.ROOT
SLIDES = ROOT / "reports" / "slides"
PAGE = ROOT / "app" / "views" / "presentation.py"
SUMMARIES = ("energy", "optimize", "temperature", "orientation", "payback", "probability", "model", "taylor")
N_STEPS = 12

problems: list[str] = []


def check(ok: bool, what: str) -> None:
    print(f"  {'ok ' if ok else 'FIX'}  {what}")
    if not ok:
        problems.append(what)


def files() -> None:
    print("1. Files")
    for name in SUMMARIES:
        check((cfg.PROCESSED_DIR / f"{name}_summary.json").is_file(), f"data/processed/{name}_summary.json")
    for name in ("hourly_2005_2023.csv", "daily_2005_2023.csv"):
        check((cfg.PROCESSED_DIR / name).is_file(), f"data/processed/{name}")
    figs = set(re.findall(r'figure="(fig\w+\.png)"', PAGE.read_text()))
    figs |= set(re.findall(r"\.\./figures/(fig\w+\.png)", (SLIDES / "final.md").read_text()))
    missing = sorted(f for f in figs if not (cfg.FIG_DIR / f).is_file())
    check(not missing, f"{len(figs)} figures used by the page and slides" + (f" (missing: {missing})" if missing else ""))
    for name in ("final.pdf", "final.html"):
        check((SLIDES / name).is_file(), f"reports/slides/{name}")


def freshness() -> None:
    print("2. Freshness (rebuild the slides if a FIX appears: see README, Slides)")
    md = SLIDES / "final.md"
    sources = [md, *(cfg.FIG_DIR / f for f in re.findall(r"\.\./figures/(fig\w+\.png)", md.read_text()))]
    newest = max(p.stat().st_mtime for p in sources if p.is_file())
    for name in ("final.pdf", "final.html"):
        out = SLIDES / name
        check(out.is_file() and out.stat().st_mtime >= newest, f"{name} newer than final.md and its figures")


def app() -> None:
    print("3. App: Presentation page, all steps")
    from streamlit.testing.v1 import AppTest

    t0 = time.perf_counter()
    at = AppTest.from_file(str(ROOT / "app" / "Home.py"), default_timeout=120).run()
    at = at.switch_page("views/presentation.py").run()
    check(not at.exception, f"page opens (incl. warming the payback cache): {time.perf_counter() - t0:.1f} s")
    titles = []
    for k in range(N_STEPS):
        t = time.perf_counter()
        if k:
            next(b for b in at.button if b.key == "p_next").click().run()
        title = at.title[0].value if at.title else "?"
        titles.append(title)
        check(not at.exception, f"step {k + 1:2d} {title[:48]:<48} {time.perf_counter() - t:4.1f} s")
    check(len(set(titles)) == N_STEPS, f"{N_STEPS} distinct steps")


def main() -> int:
    files()
    freshness()
    if not problems:  # the app check needs the files
        app()
    print()
    if problems:
        print(f"NOT READY: {len(problems)} to fix:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("READY. Now the manual part of the checklist: docs/plans/M6_PLAN.md, step 6.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
