"""Build the final report: reports/report.md → reports/report.typ → reports/report.pdf (offline).

    uv run python scripts/build_report.py

pandoc (bundled in `pypandoc-binary`) converts the Markdown to Typst; the Lua filter
`reports/crossref.lua` turns @fig:/@tbl:/@sec:/@eq: into Typst cross-references (all other
@keys stay citations of `reports/references.bib`). Typst (the `typst` Python package, its own
bundled fonts only, so the PDF does not depend on the machine) numbers figures and tables and
prints the bibliography.
"""

import re
import sys
from pathlib import Path

import pypandoc
import typst

REPORTS = Path(__file__).resolve().parents[1] / "reports"
SOURCE = REPORTS / "report.md"
FILTER = REPORTS / "crossref.lua"


def page_count(pdf: bytes) -> int:
    """Pages in a Typst PDF (its page tree root is written uncompressed: /Type/Pages/Count n)."""
    match = re.search(rb"/Type\s*/Pages\s*/Count (\d+)", pdf)
    if match is None:
        raise ValueError("no page tree found")
    return int(match.group(1))


def build(pdf_path: Path | None = None) -> tuple[Path, int, list[str]]:
    """Convert and compile; return (pdf path, page count, Typst warnings)."""
    pdf_path = pdf_path or REPORTS / "report.pdf"
    typ_path = REPORTS / "report.typ"  # next to report.md so figures/… and references.bib resolve
    pypandoc.convert_file(
        str(SOURCE),
        "typst",
        outputfile=str(typ_path),
        extra_args=["--standalone", f"--lua-filter={FILTER}"],
    )
    pdf, warnings = typst.compile_with_warnings(str(typ_path), ignore_system_fonts=True)
    pdf_path.write_bytes(pdf)
    return pdf_path, page_count(pdf), [str(w) for w in warnings]


def main() -> None:
    path, pages, warnings = build()
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    print(f"{path.relative_to(REPORTS.parent)}: {pages} pages, {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
