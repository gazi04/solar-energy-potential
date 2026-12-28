"""Build the academic report in Albanian: reports/report_sq.md → Word file in the project root (offline).

    uv run python scripts/build_report_sq.py

1. pandoc's default Word template gets our styles (A4, Times New Roman 12, page numbers, Albanian).
2. pandoc (bundled in `pypandoc-binary`) converts the Markdown: equations become native Word equations, the Lua
   filter `reports/crossref_sq.lua` numbers headings, figures and tables and links the references to them.
3. python-docx adds what pandoc cannot: title page, contents list, table borders.
4. The contents list needs page numbers. LibreOffice (`soffice`) and `pdftotext` measure them; without these
   programs the list has no numbers. Word breaks pages slightly differently, so update the list once in Word:
   right click → Update field.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pypandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
SOURCE = REPORTS / "report_sq.md"
FILTER = REPORTS / "crossref_sq.lua"
OUTPUT = ROOT / "Gazmend_Halili_Potenciali_Diellor_Gjilan.docx"

FONT = "Times New Roman"
TEXT_WIDTH = Cm(21 - 2 * 2.54)
TITLE = "Potenciali i energjisë diellore në Gjilan"
SUBTITLE = ("Vlerësimi i prodhimit vjetor dhe i orientimit optimal të paneleve fotovoltaike në çati, "
            "me të dhëna të viteve 2005–2023")
CENTER = WD_ALIGN_PARAGRAPH.CENTER


def element(tag: str, **attributes: str) -> Any:
    el = OxmlElement(tag)
    for key, value in attributes.items():
        el.set(qn(f"w:{key}"), value)
    return el


# --- 1. styles ------------------------------------------------------------------------------------


def set_style(doc: Any, name: str, size: float, *, before: float = 0, after: float = 6, bold: bool | None = None,
              italic: bool | None = None, font: str = FONT, align: Any = None, keep_next: bool | None = None) -> Any:
    names = {s.name for s in doc.styles}
    style = doc.styles[name] if name in names else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.font.name, style.font.size = font, Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.font.bold, style.font.italic = bold, italic
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for key in [k for k in fonts.attrib if "Theme" in k]:  # theme fonts would win over the font name
        del fonts.attrib[key]
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn(f"w:{key}"), font)
    if style.type == WD_STYLE_TYPE.PARAGRAPH:
        p = style.paragraph_format
        p.space_before, p.space_after = Pt(before), Pt(after)
        if align is not None:
            p.alignment = align
        if keep_next is not None:
            p.keep_with_next = keep_next
    return style


def template(path: Path) -> None:
    """pandoc's default reference.docx with the look of the report."""
    pandoc = pypandoc.get_pandoc_path()
    path.write_bytes(subprocess.run([pandoc, "--print-default-data-file", "reference.docx"], check=True,
                                    capture_output=True).stdout)
    doc: Any = Document(str(path))
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = Cm(2.54)
    section.header_distance = section.footer_distance = Cm(1.25)
    section.gutter = Cm(0)
    section.different_first_page_header_footer = True  # no page number on the title page
    footer = section.footer.paragraphs[0]
    footer.alignment = CENTER
    add_field(footer, "PAGE", "1")

    for name in ("Normal", "Body Text", "First Paragraph"):
        set_style(doc, name, 12).paragraph_format.line_spacing = 1.15
    set_style(doc, "Compact", 12, after=2)
    set_style(doc, "Heading 1", 14, before=18, bold=True, keep_next=True)
    set_style(doc, "Heading 2", 12, before=12, after=4, bold=True, keep_next=True)
    set_style(doc, "Heading 3", 12, before=8, after=3, bold=True, italic=True, keep_next=True)
    set_style(doc, "Title", 20, before=130, after=10, bold=True, align=CENTER)
    subtitle = set_style(doc, "Subtitle", 13, bold=False, italic=True, align=CENTER)
    for spacing in subtitle.element.rPr.findall(qn("w:spacing")):  # pandoc's template stretches the letters
        subtitle.element.rPr.remove(spacing)
    set_style(doc, "Captioned Figure", 12, before=8, after=2, align=CENTER, keep_next=True)
    set_style(doc, "Image Caption", 10, after=12, align=CENTER)
    set_style(doc, "Table Caption", 10, before=10, after=4, keep_next=True)
    set_style(doc, "Tabela", 10, after=1)
    set_style(doc, "Source Code", 9, after=8, font="Courier New")
    set_style(doc, "Verbatim Char", 9.5, font="Courier New")
    bibliography = set_style(doc, "Bibliografia", 12, after=0).paragraph_format  # APA: hanging indent, double spacing
    bibliography.left_indent, bibliography.first_line_indent = Cm(1.27), Cm(-1.27)
    bibliography.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    for level, indent in ((1, 0.0), (2, 0.6)):
        toc = set_style(doc, f"TOC {level}", 12, after=2, before=4 if level == 1 else 0).paragraph_format
        toc.left_indent = Cm(indent)
        toc.tab_stops.add_tab_stop(TEXT_WIDTH, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    for lang in doc.styles.element.iter(qn("w:lang")):
        lang.set(qn("w:val"), "sq-AL")
    doc.save(str(path))


# --- 3. title page, contents, tables ---------------------------------------------------------------


def add_field(paragraph: Any, code: str, shown: str) -> None:
    for kind in ("begin", None, "separate", "text", "end"):
        run = paragraph.add_run(shown if kind == "text" else "")
        if kind is None:
            instruction = element("w:instrText")
            instruction.text = f" {code} "
            run._r.append(instruction)
        elif kind != "text":
            run._r.append(element("w:fldChar", fldCharType=kind))


def title_page(first: Any) -> None:
    def line(text: str, before: float = 0, bold: bool = False, size: float = 12, style: str = "Normal") -> None:
        p = first.insert_paragraph_before(text, style=style)
        if style == "Normal":
            p.alignment, p.paragraph_format.space_before = CENTER, Pt(before)
            p.runs[0].bold, p.runs[0].font.size = bold, Pt(size)

    line("Universiteti Publik “Kadri Zeka”, Gjilan", 30, True, 14)
    line("Studimet master · Lënda: Matematika për mësimin e makinave")
    line(TITLE, style="Title")
    line(SUBTITLE, style="Subtitle")
    line("Raport akademik", 24)
    line("Studenti: Gazmend Halili", 130)
    line("Profesori: Dr. Sc. Ekrem Alimi")
    line("Gjilan, dhjetor 2026", 30)


def headings(doc: Any) -> list[tuple[int, str, str]]:
    """(level, text, bookmark) of every heading of level 1 and 2; pandoc puts the bookmark next to the heading."""
    found = []
    for p in doc.paragraphs:
        if p.style.name in ("Heading 1", "Heading 2"):
            marks = [*p._p.iter(qn("w:bookmarkStart"))]
            before = p._p.getprevious()
            while not marks and before is not None and before.tag == qn("w:bookmarkStart"):
                marks, before = [before], before.getprevious()
            found.append((int(p.style.name[-1]), p.text, marks[0].get(qn("w:name")) if marks else ""))
    return found


def contents(doc: Any, before: Any, pages: dict[str, int]) -> None:
    """A real Word contents field (Update field works), already filled in."""
    entries = headings(doc)
    title = before.insert_paragraph_before("Përmbajtja", style="Normal")
    title.runs[0].bold, title.runs[0].font.size = True, Pt(14)
    title.paragraph_format.page_break_before = True
    for i, (level, text, mark) in enumerate(entries):
        p = before.insert_paragraph_before("", style=f"TOC {level}")
        if i == 0:
            p.add_run()._r.append(element("w:fldChar", fldCharType="begin"))
            code = element("w:instrText")
            code.text = ' TOC \\o "1-2" \\h \\z \\u '
            p.add_run()._r.append(code)
            p.add_run()._r.append(element("w:fldChar", fldCharType="separate"))
        link = element("w:hyperlink", anchor=mark, history="1")
        run = p.add_run(f"{text}\t{pages.get(text, '') if pages else 0}")
        link.append(run._r)
        p._p.append(link)
        if i == len(entries) - 1:
            p.add_run()._r.append(element("w:fldChar", fldCharType="end"))


def format_tables(doc: Any) -> None:
    """APA tables: horizontal lines only (top, under the header, bottom), 10 pt, rows stay together."""
    for table in doc.tables:
        following = table._tbl.getnext()
        if following is not None and following.tag == qn("w:p"):  # some air under the table
            paragraph = Paragraph(following, doc)
            if (paragraph.style and paragraph.style.name) in ("Body Text", "First Paragraph"):
                paragraph.paragraph_format.space_before = Pt(10)
        borders = element("w:tblBorders")
        for side in ("top", "bottom"):
            borders.append(element(f"w:{side}", val="single", sz="8", space="0", color="000000"))
        old = table._tbl.tblPr.find(qn("w:tblBorders"))
        if old is not None:
            table._tbl.tblPr.remove(old)
        shading_or_later = [c for c in table._tbl.tblPr if c.tag in {qn(f"w:{t}") for t in (
            "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription")}]
        if shading_or_later:  # the schema fixes the order of these children
            shading_or_later[0].addprevious(borders)
        else:
            table._tbl.tblPr.append(borders)
        for i, row in enumerate(table.rows):
            row._tr.get_or_add_trPr().insert(0, element("w:cantSplit"))
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.style = doc.styles["Tabela"]
                    p.paragraph_format.keep_with_next = i < len(table.rows) - 1
                    if i == 0:
                        for run in p.runs:
                            run.bold = True
                if i == 0:
                    pr = cell._tc.get_or_add_tcPr()
                    for prior in pr.findall(qn("w:tcBorders")):
                        pr.remove(prior)
                    line = element("w:tcBorders")
                    line.append(element("w:bottom", val="single", sz="4", space="0", color="000000"))
                    later = [c for c in pr if c.tag in {qn(f"w:{t}") for t in ("shd", "noWrap", "tcMar", "vAlign")}]
                    if later:
                        later[0].addprevious(line)
                    else:
                        pr.append(line)


def finish(source: Path, target: Path, pages: dict[str, int]) -> None:
    doc: Any = Document(str(source))
    first = next(p for p in doc.paragraphs if p.style.name == "Heading 1")
    intro = next(p for p in doc.paragraphs if p.text == "1. Hyrje")
    title_page(first)
    contents(doc, intro, pages)
    for p in (first, intro, next(p for p in doc.paragraphs if p.text == "Literatura")):
        p.paragraph_format.page_break_before = True
    format_tables(doc)
    for picture in doc.inline_shapes:  # never wider than the text
        if picture.width > TEXT_WIDTH * 0.98:
            scale = TEXT_WIDTH * 0.98 / picture.width
            picture.width, picture.height = int(picture.width * scale), int(picture.height * scale)
    math = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
    for upright in list(doc.element.body.iter(f"{math}nor")):  # pandoc adds a style that Word's schema forbids here
        for style in upright.getparent().findall(f"{math}sty"):
            upright.getparent().remove(style)
    properties = doc.core_properties
    properties.title, properties.author, properties.language = TITLE, "Gazmend Halili", "sq-AL"
    doc.save(str(target))


# --- 4. page numbers for the contents list ----------------------------------------------------------


def measure_pages(docx: Path, folder: Path) -> tuple[dict[str, int], int]:
    """({heading: page}, number of pages) from a PDF made by LibreOffice; ({}, 0) if the programs are missing."""
    if not (shutil.which("soffice") and shutil.which("pdftotext")):
        return {}, 0
    subprocess.run(["soffice", f"-env:UserInstallation=file://{folder}/lo", "--headless", "--convert-to", "pdf",
                    "--outdir", str(folder), str(docx)], check=True, capture_output=True, timeout=180)
    text = subprocess.run(["pdftotext", "-layout", str(folder / f"{docx.stem}.pdf"), "-"], check=True,
                          capture_output=True, text=True).stdout
    sheets = [{" ".join(line.split()) for line in page.splitlines()} for page in text.split("\f")[:-1]]
    pages: dict[str, int] = {}
    at = 0
    for _, heading, _ in headings(Document(str(docx))):  # in order, so a repeated title finds its own page
        at = next((n for n in range(at, len(sheets)) if " ".join(heading.split()) in sheets[n]), at)
        pages[heading] = at + 1
    return pages, len(sheets)


def build(target: Path = OUTPUT) -> tuple[Path, int, list[str]]:
    """Build the Word file; return (path, pages in LibreOffice or 0, pandoc warnings)."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        reference, raw, draft = folder / "reference.docx", folder / "raw.docx", folder / "draft.docx"
        template(reference)
        run = subprocess.run(
            [pypandoc.get_pandoc_path(), str(SOURCE), "-o", str(raw), f"--reference-doc={reference}",
             f"--lua-filter={FILTER}", f"--resource-path={REPORTS}", "--syntax-highlighting=none"],
            check=True, capture_output=True, text=True)
        finish(raw, draft, {})
        pages, count = measure_pages(draft, folder)
        finish(raw, target, pages)
    return target, count, [w for w in re.split(r"\n(?=\[)", run.stderr.strip()) if w]


def main() -> None:
    path, pages, warnings = build()
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    note = f"{pages} pages in LibreOffice" if pages else "contents list without page numbers (LibreOffice not found)"
    print(f"{path.name}: {note}, {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
