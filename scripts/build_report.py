"""Build the Word report from the Markdown files in report/sections/.

Run from the repository root:  python scripts/build_report.py
Output: report/RTS-TermProject-Report-<group>.docx (and .pdf when Word is installed);
the group is read from the title page, report/sections/title.md.

What it does:
  * puts the section files in the order of OUTLINE (the order of the task document),
    adds the chapter titles of chapters 4 and 5 and moves the headings of their files
    one level down, so every part becomes a numbered section (4.1, 4.2, ...);
  * a section file that does not exist becomes a visible "TODO: <file> (owner)" page;
  * $...$ and $$...$$ (LaTeX) become real Word equations, figures are embedded
    (pandoc, bundled with the pypandoc_binary package);
  * adds the references from docs/REFERENCES.md and, as the appendix, every .py file
    under hexacopter/ and main.py in a monospace font, each with its path as heading;
  * looks like the team template report/template/reference.docx (Kerem's formatted
    report): pandoc takes its styles, A4 page, header and "Page X of Y" footer, and
    finish_docx() adds what pandoc cannot copy (title page, justified text, heading
    numbers "4." / "4.1", table and caption look, code colour).

The order and the owners are also listed in report/README.md; keep both the same.
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

import pypandoc

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = ROOT / "report" / "sections"
TEMPLATE = ROOT / "report" / "template" / "reference.docx"


def group_name() -> str:
    """The group as written on the title page (the "Cover Group" line of title.md)."""
    title = (SECTIONS / "title.md").read_text(encoding="utf-8")
    match = re.search(r'custom-style="Cover Group"\}\s*\n(.+?)\s*\n', title)
    return match.group(1).strip().replace(" ", "") if match else "GroupXX"


GROUP = group_name()                                   # e.g. Group07
OUTPUT = ROOT / "report" / f"RTS-TermProject-Report-{GROUP}.docx"
GUIDE_OUTPUT = ROOT / "report" / f"User-Guide-{GROUP}.docx"

# ("chapter", title)          a chapter title written by this script (chapters 4 and 5)
# ("file", name, owner, title) a section file; title is used only for the TODO page
OUTLINE = [
    ("file", "introduction.md", "Furkan", "Introduction"),
    ("file", "task_definition.md", "Furkan", "Task Definition"),
    ("file", "conceptual_design.md", "Furkan", "Conceptual Design"),
    ("chapter", "Description of the Program Implementation"),
    ("file", "mathematical_model.md", "Furkan", "Mathematical Model"),
    ("file", "simulator_implementation.md", "Furkan", "Simulator Implementation"),
    ("file", "engine_implementation.md", "Selver", "Real-Time Engine"),
    ("file", "pid_controller.md", "Selver", "PID Controller"),
    ("file", "visualization_design_and_implementation.md", "Kerem", "Visualization"),
    ("file", "user_interface.md", "Ekrem", "User Interface and Keyboard Control"),
    ("chapter", "Description of Testing"),
    ("file", "simulator_testing.md", "Furkan", "Simulator Tests"),
    ("file", "engine_timing_analysis.md", "Selver", "Engine Tests and Timing Analysis"),
    ("file", "visualization_testing.md", "Kerem", "Visualization Tests"),
    ("file", "user_interface_testing.md", "Ekrem", "User Interface Tests"),
    ("file", "integrated_testing.md", "Selver", "Integration and Integrated Testing"),
    ("file", "user_guide.md", "Ekrem, Selver", "Instruction to a User"),
    ("file", "conclusion.md", "Furkan", "Conclusion"),
]

# Table of contents as a Word field, placed after the title page. If Microsoft Word is
# installed (and pywin32), fill_with_word() fills it; otherwise Word asks to update it when
# the file is opened, or press F9.
TOC = """
```{=openxml}
<w:p><w:pPr><w:pStyle w:val="TOCHeading"/><w:pageBreakBefore/></w:pPr><w:r><w:t>Contents</w:t></w:r></w:p>
<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Update this table in Word: right-click, Update Field (or F9).</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
```
"""
CODE_SIZE = 16  # half-points: 8 pt, so lines of about 100 characters fit the page


def shift_headings(text: str, levels: int) -> str:
    """Add `levels` '#' to every Markdown heading outside code blocks."""
    out, in_code = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"#{1,5} ", line):
            line = "#" * levels + line
        out.append(line)
    return "\n".join(out)


def section(name: str, owner: str, title: str, level: int) -> tuple[str, bool]:
    """Text of one section file, or a TODO page if it is missing. Returns (text, found)."""
    path = SECTIONS / name
    if not path.exists():
        heading = "#" * level + " " + title
        return (f"{heading}\n\n**TODO: `{name}` ({owner})** - this section has not been "
                f"written yet. See report/README.md.\n"), False
    text = path.read_text(encoding="utf-8")
    return (shift_headings(text, level - 1) if level > 1 else text), True


def references() -> str:
    """The numbered list of docs/REFERENCES.md, without the notes for the team."""
    entries, current = [], None
    for line in (ROOT / "docs" / "REFERENCES.md").read_text(encoding="utf-8").splitlines():
        match = re.match(r"\* (\[\d+\].*)", line)
        if match:
            current = [match.group(1)]
            entries.append(current)
        elif current is not None and line.startswith("  ") and not line.strip().startswith("Used for"):
            current.append(line.strip())
        else:
            current = None
    body = "\n\n".join(" ".join(parts) for parts in entries)
    return "# References {-}\n\n" + body + "\n"


def appendix() -> str:
    files = sorted((ROOT / "hexacopter").rglob("*.py")) + [ROOT / "main.py"]
    parts = ["# Appendix: Source Code {-}\n",
             "Every Python file of the program, in the order of the folders. "
             "The tests are in the `tests/` folder of the submission.\n"]
    for path in files:
        code = path.read_text(encoding="utf-8").rstrip()
        if not code:
            continue  # empty __init__.py
        rel = path.relative_to(ROOT).as_posix()
        fence = "````" if "```" in code else "```"
        parts.append(f"## `{rel}` {{-}}\n\n{fence}python\n{code}\n{fence}\n")
    return "\n".join(parts)


def build() -> tuple[list[str], int | None]:
    """Write the .docx file. Returns the missing section files and the page count
    (None if Word was not available to fill the table of contents)."""
    title = (SECTIONS / "title.md").read_text(encoding="utf-8")
    pieces, missing, level = [title, TOC], [], 1
    for entry in OUTLINE:
        if entry[0] == "chapter":
            pieces.append(f"# {entry[1]}\n")
            level = 2
            continue
        _, name, owner, heading = entry
        if name in ("user_guide.md", "conclusion.md"):
            level = 1                            # chapters 6 and 7 are single files again
        text, found = section(name, owner, heading, level)
        if not found:
            missing.append(f"{name} ({owner})")
        pieces.append(text)
    pieces += [references(), appendix()]
    markdown = "\n\n".join(pieces)

    pypandoc.convert_text(
        markdown, "docx", format="markdown", outputfile=str(OUTPUT),
        extra_args=["--number-sections", f"--resource-path={SECTIONS}",
                    f"--reference-doc={TEMPLATE}"])
    finish_docx(OUTPUT)
    pages = fill_with_word(OUTPUT)
    if pages is None:
        ask_word_to_update(OUTPUT)
    return missing, pages


def build_user_guide() -> None:
    """Write chapter 6 (user_guide.md) as a separate user's guide with the same look."""
    text = (SECTIONS / "user_guide.md").read_text(encoding="utf-8")
    text = re.sub(r"^# .*$", "# User's Guide", text, count=1, flags=re.M)
    heading = ("::: {custom-style=\"Cover Course\"}\nCMPE 443 Real-Time Systems Design\n:::\n\n"
               "::: {custom-style=\"Title\"}\nHexacopter Motion Control (HMC) RTS\n:::\n\n")
    pypandoc.convert_text(
        heading + text, "docx", format="markdown", outputfile=str(GUIDE_OUTPUT),
        extra_args=[f"--resource-path={SECTIONS}", f"--reference-doc={TEMPLATE}"])
    finish_docx(GUIDE_OUTPUT)
    import docx
    guide = docx.Document(str(GUIDE_OUTPUT))
    guide.styles["Heading 1"].paragraph_format.page_break_before = False   # short document
    guide.save(str(GUIDE_OUTPUT))


# Colours and sizes of the team template (Kerem's report).
INK, NAVY, BLUE, GREY, CODE_INK, LINE, HEAD_FILL = (
    "222222", "1F3864", "2E4A6B", "536578", "213750", "9DB2CE", "E8EEF5")
# Title page lines (custom styles of title.md): size, bold, colour, space before (pt).
COVER = {
    "Cover University": (15, True, NAVY, 30), "Cover Line": (12, False, INK, 0),
    "Cover Course": (13, False, GREY, 36), "Cover Report": (13, True, GREY, 3),
    "Title": (20, True, NAVY, 9), "Cover Team": (11, True, INK, 46),
    "Cover Group": (12, True, NAVY, 30), "Cover Semester": (11, False, INK, 22),
}
TEAM_COLUMNS = (4422, 2041)   # width of the team table columns [twips], as in the template


def finish_docx(path: Path) -> None:
    """Give the pandoc output the look of the team template.

    pandoc copies the template's styles, page, header and footer. The template also has
    formatting that is not in its styles; it is added here to the styles (so every
    paragraph gets it) or, for tables and headings, to each element.
    """
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    document = docx.Document(str(path))
    styles = {s.name: s for s in document.styles}

    def style(name, size=None, bold=None, italic=None, color=None, align=None, before=None,
              after=None, line=None, exact=None, font=None, keep_next=None, page_break=None):
        s = styles.get(name)
        if s is None:
            return
        f = getattr(s, "font", None)
        if f is not None:
            if size is not None:
                f.size = Pt(size)
            if bold is not None:
                f.bold = bold
            if italic is not None:
                f.italic = italic
            if color is not None:
                f.color.rgb = RGBColor.from_string(color)
            if font is not None:
                f.name = font
        pf = getattr(s, "paragraph_format", None)
        if pf is None:
            return
        if align is not None:
            pf.alignment = align
        if before is not None:
            pf.space_before = Pt(before)
        if after is not None:
            pf.space_after = Pt(after)
        if line is not None:
            pf.line_spacing = line
        if exact is not None:
            pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            pf.line_spacing = Pt(exact)
        if keep_next is not None:
            pf.keep_with_next = keep_next
        if page_break is not None:
            pf.page_break_before = page_break

    justify, center, left = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    for name in ("Body Text", "First Paragraph"):
        style(name, align=justify, before=1, after=6, line=1.14)
    style("Compact", align=left, before=1, after=4, line=1.1)
    style("Heading 1", before=0, after=6, keep_next=True, page_break=True)
    for name in ("Heading 2", "Heading 3"):
        style(name, before=10, after=6, keep_next=True, page_break=False)
    style("Captioned Figure", align=center, before=6, after=2, keep_next=True)
    style("Image Caption", size=9.5, italic=True, color=GREY, align=center, before=2, after=8)
    style("Source Code", size=CODE_SIZE / 2, font="Consolas", color=CODE_INK, before=3, after=6,
          exact=9.6)
    for s in document.styles:          # code highlighting: one colour, like the template
        if s.name.endswith("Tok"):
            style(s.name, size=CODE_SIZE / 2, bold=False, italic=False, color=CODE_INK)
    for name, (size, bold, color, before) in COVER.items():
        style(name, size=size, bold=bold, color=color, align=center, before=before, after=4)

    # Heading numbers: pandoc writes "4<tab>Title"; the template has "4. Title", "4.1 Title".
    for paragraph in document.paragraphs:
        if not paragraph.style.name.startswith("Heading"):
            continue
        for run in paragraph._p.findall(qn("w:r")):
            rstyle = run.find(qn("w:rPr") + "/" + qn("w:rStyle"))
            if rstyle is None or rstyle.get(qn("w:val")) != "SectionNumber":
                continue
            rstyle.getparent().remove(rstyle)     # the number looks like the heading text
            text = run.find(qn("w:t"))
            if paragraph.style.name == "Heading 1":
                text.text += "."
            tab_run = run.getnext()
            if tab_run is not None and tab_run.find(qn("w:tab")) is not None:
                tab = tab_run.find(qn("w:tab"))
                space = OxmlElement("w:t")
                space.set(qn("xml:space"), "preserve")
                space.text = " "
                tab_run.replace(tab, space)
            break

    # Tables: thin blue-grey grid, light header row that repeats on a new page, 9.5 pt text.
    for index, table in enumerate(document.tables):
        tbl_pr = table._tbl.tblPr
        for tag in ("w:jc", "w:tblBorders", "w:tblCellMar"):
            old = tbl_pr.find(qn(tag))
            if old is not None:
                tbl_pr.remove(old)
        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "center")
        tbl_pr.append(jc)
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            edge = OxmlElement(f"w:{side}")
            for key, value in (("val", "single"), ("sz", "5"), ("space", "0"), ("color", LINE)):
                edge.set(qn(f"w:{key}"), value)
            borders.append(edge)
        tbl_pr.append(borders)
        margins = OxmlElement("w:tblCellMar")
        for side, width in (("top", 64), ("left", 82), ("bottom", 64), ("right", 82)):
            edge = OxmlElement(f"w:{side}")
            edge.set(qn("w:w"), str(width))
            edge.set(qn("w:type"), "dxa")
            margins.append(edge)
        tbl_pr.append(margins)
        for r, row in enumerate(table.rows):
            if r == 0:
                tr_pr = row._tr.get_or_add_trPr()
                for tag in ("w:tblHeader", "w:cantSplit"):
                    if tr_pr.find(qn(tag)) is None:
                        tr_pr.append(OxmlElement(tag))
            for cell in row.cells:
                if r == 0:
                    shade = OxmlElement("w:shd")
                    for key, value in (("val", "clear"), ("color", "auto"), ("fill", HEAD_FILL)):
                        shade.set(qn(f"w:{key}"), value)
                    cell._tc.get_or_add_tcPr().append(shade)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.alignment = left
                    for run in p.runs:
                        run.font.size = Pt(9.5)
                        if r == 0:
                            run.font.bold = True
        if index == 0:   # the team table of the title page: narrow, IDs centred
            width = tbl_pr.find(qn("w:tblW"))
            if width is None:
                width = OxmlElement("w:tblW")
                tbl_pr.append(width)
            width.set(qn("w:w"), str(sum(TEAM_COLUMNS)))
            width.set(qn("w:type"), "dxa")
            for col, grid in zip(TEAM_COLUMNS, table._tbl.tblGrid.findall(qn("w:gridCol"))):
                grid.set(qn("w:w"), str(col))
            for row in table.rows:
                for col, cell in zip(TEAM_COLUMNS, row.cells):
                    cell.width = col * 635          # twips -> EMU
                row.cells[1].paragraphs[0].paragraph_format.alignment = center

    # Header: the template says "GroupXX"; write the group of the title page.
    for section in document.sections:
        for paragraph in section.header.paragraphs:
            for run in paragraph.runs:
                if "GroupXX" in run.text:
                    run.text = run.text.replace("GroupXX", GROUP)
    document.save(str(path))


def _write_zip(path: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)


def fill_with_word(path: Path) -> int | None:
    """Open the file in Microsoft Word, update the table of contents and save it.

    Needs Windows, Word and pywin32 (pip install pywin32, optional). Returns the page
    count, or None if Word cannot be used; the file is then left as pandoc wrote it.
    """
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        return None
    pythoncom.CoInitialize()
    word = None
    try:
        word = win32com.client.DispatchEx("Word.Application")  # own instance, not the user's
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(path.resolve()), False, False)
        for toc in doc.TablesOfContents:
            toc.Update()
        pages = doc.ComputeStatistics(2)  # wdStatisticPages
        doc.Save()
        doc.Close(0)
        return pages
    except Exception as exc:  # Word missing or failed: keep the pandoc file
        print(f"Word could not update the table of contents ({exc})")
        return None
    finally:
        if word is not None:
            word.Quit()
        pythoncom.CoUninitialize()


def ask_word_to_update(path: Path) -> None:
    """Without Word here: make Word ask to update the table of contents when it opens the file."""
    with zipfile.ZipFile(path) as z:
        files = {name: z.read(name) for name in z.namelist()}
    settings = files["word/settings.xml"].decode("utf-8")
    if "updateFields" not in settings:
        settings = settings.replace("</w:settings>", '<w:updateFields w:val="true" /></w:settings>')
    files["word/settings.xml"] = settings.encode("utf-8")
    _write_zip(path, files)


if __name__ == "__main__":
    missing_files, page_count = build()
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    build_user_guide()
    print(f"wrote {GUIDE_OUTPUT.relative_to(ROOT)}")
    if page_count is None:
        print("Table of contents not filled (no Word/pywin32 here): press F9 in Word.")
    else:
        print(f"Table of contents filled by Word, {page_count} pages.")
    if missing_files:
        print(f"{len(missing_files)} sections are still TODO pages:")
        for item in missing_files:
            print("  -", item)
    sys.exit(0)
