"""Make the submission ZIP: report, user's guide, source code, built program with its libraries.

    python scripts/make_submission.py                 # uses the built report and program
    python scripts/make_submission.py --build         # builds both first (takes a few minutes)

The group comes from the title page (report/sections/title.md, "Cover Group"), like the
report's file name; it is "GroupXX" until the team fills it in.

Layout of CMSE443-GroupXX-Submission.zip (what the task document asks for, nothing else;
no wrapper folder, so the program is the first thing seen when the ZIP is opened):
        HexacopterRTS.exe                   the program (scripts/build_windows.py), no Python needed
        _internal/                          its libraries (Python, NumPy, Ursina, Panda3D)
        RTS-TermProject-Report-GroupXX.docx the report (scripts/build_report.py)
        User-Guide-GroupXX.docx             the user's guide (chapter 6 of the report)
        source/                             main.py, hexacopter/, tests/, scripts/ (Python files only,
                                            without the report tools)
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_report import GROUP, GUIDE_OUTPUT as GUIDE, OUTPUT as REPORT  # noqa: E402
PROGRAM = ROOT / "dist" / "HexacopterRTS"
SOURCE_DIRS = ("hexacopter", "tests", "scripts")
# Tools that only make the report and this ZIP: they need the repository, not the program.
REPORT_TOOLS = {"scripts/build_report.py", "scripts/make_submission.py",
                "scripts/draw_report_diagrams.py"}


def source_files():
    """The program's source as in git: main.py and the .py files of SOURCE_DIRS."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True,
                         capture_output=True).stdout.decode("utf-8")
    names = [n for n in out.split("\0") if n]
    keep = [n for n in names if n == "main.py"
            or (n.split("/")[0] in SOURCE_DIRS and n.endswith(".py") and n not in REPORT_TOOLS)]
    return [ROOT / n for n in keep]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--build", action="store_true", help="build the report and the program first")
    args = parser.parse_args()
    if args.build:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_report.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_windows.py")], check=True)
    for path, how in ((REPORT, "python scripts/build_report.py"),
                      (GUIDE, "python scripts/build_report.py"),
                      (PROGRAM / "HexacopterRTS.exe", "python scripts/build_windows.py")):
        if not path.exists():
            sys.exit(f"missing {path.relative_to(ROOT)}: run {how} (or use --build)")

    top = f"CMSE443-{GROUP}-Submission"
    target = ROOT / f"{top}.zip"
    entries = [(REPORT, REPORT.name), (GUIDE, GUIDE.name)]
    entries += [(p, p.relative_to(PROGRAM).as_posix())
                for p in sorted(PROGRAM.rglob("*")) if p.is_file()]
    entries += [(p, "source/" + p.relative_to(ROOT).as_posix()) for p in source_files()]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path, name in entries:
            archive.write(path, name)
    size = target.stat().st_size / 2**20
    print(f"wrote {target.name}: {len(entries)} files, {size:.0f} MB")


if __name__ == "__main__":
    main()
