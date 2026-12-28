# Academic report plan (Albanian, IMRaD, Word)

A second report that presents the project in a professional academic format. It is an **addition**: the
English report (`reports/report.md` → `report.pdf`, M5) stays as it is.

Status: **written and built 2026-12-26** (28 pages). Text: `reports/report_sq.md`. Build: `uv run python scripts/build_report_sq.py` →
`Gazmend_Halili_Potenciali_Diellor_Gjilan.docx` (project root). Open: the student proofreads it and opens it in Word.

## 1. Decisions (student, 2026-12-26)

| Topic | Decision |
|---|---|
| Relation to the English report | Separate document, does not replace it; adds context (background, related work, discussion) |
| Structure | IMRaD: Introduction, Methods, Results, Discussion |
| Language | Albanian |
| Format | Word (`.docx`) |
| Rules from the professor | None on format (no template, page limit, font or citation style); content: see "Main topic" |
| Citation style | APA 7, author–year (student, 2026-12-26) |
| Deadline | Not fixed; does not drive the order of work |
| Main topic | The function E(β) and its properties through the derivative (professor's main expectation, 2026-12-26); all other topics support it. Study: [FUNCTION_STUDY_PLAN.md](FUNCTION_STUDY_PLAN.md) |

| | English report (M5) | Academic report (this plan) |
|---|---|---|
| Organised by | course topic: formula → result, one after the other | IMRaD: all methods, then all results |
| Purpose | show the course mathematics step by step | present the project as a study |
| Context and literature | short | extended: energy situation, related work, comparison with it |
| Output | PDF, English | Word, Albanian |

## 2. Structure

Source sections refer to `reports/report.md`. Rule: Methods holds formulas and reasons, no findings; Results
holds numbers and figures, little interpretation; interpretation goes to the Discussion.

| § | Heading (Albanian, draft) | Content | Source | Figures |
|---|---|---|---|---|
| – | Abstrakti | aim → methods → results → conclusion; keywords | abstract, reordered | – |
| **1** | **Hyrje** | | | |
| 1.1 | Konteksti | Kosovo's electricity, prices, prosumers, why solar | § 1 + **new** | – |
| 1.2 | Punime të ngjashme | satellite radiation data, sky and temperature models, studies for Kosovo and the region, the gap this work fills | citations in § 3 + **new** | – |
| 1.3 | Pyetja kërkimore | main question, sub-questions | § 1, Table 1 | – |
| 1.4 | Fushëveprimi | the 5 kWp default system, what is not covered | § 1 | – |
| **2** | **Metodologjia** | | | |
| 2.1 | Të dhënat dhe pastrimi | sources, alignment, gap rule, complete days | § 2 | – |
| 2.2 | Pozicioni i diellit dhe lindja | trigonometric functions, Newton | § 3.1, 3.2 | – |
| 2.3 | Shpejtësia e ndryshimit | derivatives, finite differences, Taylor | § 3.3, 3.12 | – |
| 2.4 | Rrezatimi mbi panel dhe fuqia | dot product, isotropic sky, cell temperature | § 3.4, 3.5 | – |
| 2.5 | Energjia | Fundamental Theorem, trapezoid, Simpson | § 3.6 | – |
| 2.6 | Orientimi optimal | **main method section:** E(β), domain, continuity, E′, monotonicity, E″, concavity; then gradient, Hessian | § 3.7, 3.8 | – |
| 2.7 | Parashikimi dhe ditët e këqija | least squares, random forest, beta distribution, Markov chain | § 3.9, 3.10 | – |
| 2.8 | Kthimi i investimit | geometric series, NPV, IRR, Newton | § 3.11 | – |
| 2.9 | Validimi dhe softueri | independent references, libraries, reproducibility | § 1, 4 | – |
| **3** | **Rezultatet** | | | |
| 3.1 | Cilësia e të dhënave | gaps found, filled, left out | § 2 | 09 |
| 3.2 | Saktësia e metodave numerike | sun position, Newton, differences, integration rules, Taylor | § 3.1–3.3, 3.6, 3.12, 4 | 05, 06, 08, 12, 22 |
| 3.3 | Energjia vjetore dhe temperatura | flat vs tilted, 6,977 → 6,700 kWh (35°, free-standing) | § 3.4–3.6 | 10, 19 |
| 3.4 | Pjerrësia dhe drejtimi optimal | **main results section:** sign table, maximum, minimum, no inflection or zeros; then 30° south, roof directions | § 3.7, 3.8 | 14, 20 |
| 3.5 | Parashikimi ditor dhe ditët e këqija | R² 0.83, 21 % | § 3.9, 3.10 | 15, 18 |
| 3.6 | Kthimi i investimit | 6.85 years, NPV, scenarios | § 3.11 | 21 |
| 3.7 | Krahasimi me PVGIS | +6.5 % at 25 °C, +2.2 % with temperature | § 4 | 13 |
| **4** | **Diskutimi** | | | |
| 4.1 | Përgjigjja për familjet | practical meaning of the results | § 6, Table 4 | – |
| 4.2 | Pse rezultatet dallojnë nga PVGIS | sky model, losses not modelled | § 4 | – |
| 4.3 | Krahasimi me punime të tjera | our numbers against the studies of 1.2 | **new** | – |
| 4.4 | Çfarë tregoi matematika | flat optimum, kinks break the error orders | § 6 | – |
| 4.5 | Kufizimet | data, physical model, statistics, economics | § 5 | – |
| 4.6 | Puna e ardhshme | what would improve the estimate | **new** | – |
| **5** | **Përfundimi** | short answer to the question of 1.3 | § 6 | – |
| – | Referencat | APA 7, alphabetical; 42 entries, checked 2026-12-26 | `references.bib` + **new** | – |
| A | Riprodhueshmëria | commands | Appendix A | – |
| B | Lidhja me programin e lëndës | syllabus week → section of this report | Appendix B, remapped | – |

4.3 was added after the structure was approved, because the student asked for more context: related work
described in 1.2 should be used again when the results are discussed.

### Material for the new sections (from the sources, pages in `literature/README.md`)

- **1.1 Konteksti:** 88 % of the 2025 production is thermal (lignite); demand is above production; PV was 0.22 % in
  2022; targets for 2031 are 600 MW PV and at least 100 MW prosumers; average household price rose from 7.39 to
  8.17 c/kWh; 671 (2024) and 283 (2025) self-consumption approvals; the Gjilan grid has voltage problems.
- **1.2 Punime të ngjashme:** tilt studies (Berisha, Buzra, Golubovska), Gjilan sites (Zeqiri), accuracy of the
  satellite data (Pfeifroth, Urraca), sky models (Manni, Reno). Gap: none of the studies read combines hourly data,
  temperature, orientation and payback for a household roof in Gjilan.
- **2.6 and 3.4 (main topic):** full function study from [FUNCTION_STUDY_PLAN.md](FUNCTION_STUDY_PLAN.md) § 3; keep
  regression, probability and payback shorter than this part.
- **2.8 Kthimi i investimit:** cite the tariff table of ERO 2025 (p. 52) instead of news articles.
- **4.1 Përgjigjja për familjet:** the official scheme is net billing, so give 6.85 / 8.79 years (net metering) and
  7.53 / 9.94 years (our net-billing scenario, assumed 40 % self-use and 85 % price) together.
- **4.2 Pse rezultatet dallojnë nga PVGIS:** isotropic sky (Manni); PVGIS itself differs from a real plant by about
  6 % per year and over 30 % in single months (Agronomy Research 2018).
- **4.3 Krahasimi me punime të tjera:** yield 1,340 vs 1,342.5 kWh/kWp (Global Solar Atlas, in Zeqiri); tilt 30° vs
  34.7° (Berisha), explained mostly by the diffuse share; clear sky 39° vs 37–39° (Buzra).
- **4.5 Kufizimet:** no measured data near Gjilan and no Balkan station in Urraca; the 14 % losses contain no separate
  inverter loss; net metering in the base case.
- **4.6 Puna e ardhshme:** compare with a metered roof system; anisotropic sky; real household consumption; map of roofs.

**Risk.** The professor looks first at the function and its derivative, and IMRaD separates a formula
from its result. Counter: every Results section points back to its Methods section, and Appendix B maps the
syllabus to both.

## 3. Rules for the text

- **Numbers:** only results that already exist in `data/processed/*_summary.json`; no new computation is
  planned. They are typed in the text and checked by a test, as in `tests/test_report.py`.
- **New context needs new sources.** Each one is opened and checked before it is cited (publisher or official
  page), then added to `references.bib`. Nothing is cited from memory. If no study for Kosovo is found, the
  text says so.
- **Citations** are typed (APA 7). `tests/test_report_sq.py` checks them against the list in both directions.
- **Terms:** reuse the Albanian terms of the app (`app/steps.py`, `app/views/`), e.g. *pjerrësia*, *azimuti*,
  *rrezatimi*, *lindja e diellit*, *katrorët më të vegjël*. A term without a common Albanian form gets the
  English one in brackets at first use.
- **App:** it has three pages (Results, Math, Presentation).

## 4. Build

Source `reports/report_sq.md` → `Gazmend_Halili_Potenciali_Diellor_Gjilan.docx`, offline, by `scripts/build_report_sq.py`:

1. pandoc's Word template gets the styles: A4, Times New Roman 12, page numbers, Albanian proofing language.
2. pandoc converts the text; `reports/crossref_sq.lua` numbers headings, figures and tables and links the references.
3. python-docx adds title page, contents list, APA table lines.
4. LibreOffice measures the page numbers for the contents list. Word breaks pages slightly differently: before
   handing in, right click on the list → Update field, then save.

Never edit the Word file: the next build overwrites it.

## 5. Steps

- [x] 1. Structure and decisions (2026-12-26)
- [x] 2. Sources for the new context: downloaded and read 2026-12-26, findings with page numbers in `literature/README.md` (long reports in part, books only located by topic); APA list written in the Word file and checked against the DOI registries; typed APA list, no `.bib`
- [x] 3. Build script for `report_sq.md` → Word, Albanian labels
- [x] 4. Methods and Results (mostly moved and translated)
- [x] 5. Introduction and Discussion (most of the new text)
- [x] 6. Conclusion, then abstract and keywords (last, from the finished text)
- [x] 7. Tests: quoted numbers, citations, cross-references, figures, build
- [ ] 8. Every page checked in LibreOffice (2026-12-26); open: check in Word, the student proofreads the Albanian
- [x] 9. README, ROADMAP and CLAUDE.md updated with the final commands

## 6. Open, with the default used if nothing else is decided

| Question | Default |
|---|---|
| Base case for payback: net metering or net billing | keep net metering as computed, show net billing beside it |
| Tilt comparison table (`literature/README.md`), computed once outside the code | describe the cause in words; quote its numbers only after it becomes a tested script |
| Figure labels are English (as in the Albanian app) | keep the English images, explain them in Albanian captions |
| Number format | English (6,977.5), as in the figures and the app |
| Layout | A4, Times New Roman 12 pt, page numbers, separate title page (as built) |
| Length | no target; the English report has 21 pages, this one will be longer |
