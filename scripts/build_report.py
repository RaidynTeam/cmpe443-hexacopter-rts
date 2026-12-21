"""Build the Word report from the Markdown files in report/sections/.

Run from the repository root:  python scripts/build_report.py
Output: report/RTS-TermProject-Report-GroupXX.docx

What it does:
  * puts the section files in the order of OUTLINE (the order of the task document),
    adds the chapter titles of chapters 4 and 5 and moves the headings of their files
    one level down, so every part becomes a numbered section (4.1, 4.2, ...);
  * a section file that does not exist becomes a visible "TODO: <file> (owner)" page;
  * $...$ and $$...$$ (LaTeX) become real Word equations, figures are embedded
    (pandoc, bundled with the pypandoc_binary package);
  * adds the references from docs/REFERENCES.md and, as the appendix, every .py file
    under hexacopter/ and main.py in a monospace font, each with its path as heading.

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
OUTPUT = ROOT / "report" / "RTS-TermProject-Report-GroupXX.docx"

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
<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>Contents</w:t></w:r></w:p>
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
        extra_args=["--number-sections", f"--resource-path={SECTIONS}"])
    finish_docx(OUTPUT)
    pages = fill_with_word(OUTPUT)
    if pages is None:
        ask_word_to_update(OUTPUT)
    return missing, pages


def finish_docx(path: Path) -> None:
    """Small changes to the Word styles that pandoc has no option for.

    * every chapter (Heading 1) starts on a new page;
    * code (the *Tok character styles of the code blocks) is 8 pt;
    * tables get thin grid lines.
    """
    with zipfile.ZipFile(path) as z:
        files = {name: z.read(name) for name in z.namelist()}
    styles = files["word/styles.xml"].decode("utf-8")
    styles = re.sub(r'(<w:style [^>]*w:styleId="Heading1".*?<w:pPr>)',
                    r"\1<w:pageBreakBefore />", styles, count=1, flags=re.S)

    def small(match: re.Match) -> str:
        style = re.sub(r"<w:sz [^>]*/>", "", match.group(0))
        if "<w:rPr>" in style:
            return style.replace("<w:rPr>", f'<w:rPr><w:sz w:val="{CODE_SIZE}" />', 1)
        return style.replace("</w:style>", f'<w:rPr><w:sz w:val="{CODE_SIZE}" /></w:rPr></w:style>')

    styles = re.sub(r'<w:style [^>]*w:styleId="\w+Tok".*?</w:style>', small, styles, flags=re.S)
    # Thin grid lines around every table cell (pandoc's table style has only one line).
    borders = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="999999" />'
                      for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    styles = re.sub(r'(<w:style [^>]*w:styleId="Table".*?<w:tblPr>)',
                    rf"\1<w:tblBorders>{borders}</w:tblBorders>", styles, count=1, flags=re.S)
    files["word/styles.xml"] = styles.encode("utf-8")
    _write_zip(path, files)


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
    if page_count is None:
        print("Table of contents not filled (no Word/pywin32 here): press F9 in Word.")
    else:
        print(f"Table of contents filled by Word, {page_count} pages.")
    if missing_files:
        print(f"{len(missing_files)} sections are still TODO pages:")
        for item in missing_files:
            print("  -", item)
    sys.exit(0)
