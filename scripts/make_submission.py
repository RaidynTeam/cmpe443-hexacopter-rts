"""Make the submission ZIP: report, source code, built program, requirements, user guide.

    python scripts/make_submission.py                 # uses the built report and program
    python scripts/make_submission.py --build         # builds both first (takes a few minutes)

The group comes from the title page (report/sections/title.md, "Cover Group"), like the
report's file name; it is "GroupXX" until the team fills it in.

Layout inside CMSE443-GroupXX-Submission.zip:
    CMSE443-GroupXX-Submission/
        RTS-TermProject-Report-GroupXX.docx    scripts/build_report.py
        README.md, USER_GUIDE.md, requirements.txt
        program/HexacopterRTS/HexacopterRTS.exe  scripts/build_windows.py (no Python needed)
        source/                                every file tracked by git (no .venv, no build)
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_report import GROUP, OUTPUT as REPORT  # noqa: E402  same group and name as the report
PROGRAM = ROOT / "dist" / "HexacopterRTS"
USER_GUIDE = ROOT / "report" / "sections" / "user_guide.md"


def tracked_files():
    """The source as in git: what a teammate gets with git clone."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True,
                         capture_output=True).stdout.decode("utf-8")
    return [ROOT / name for name in out.split("\0") if name]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--build", action="store_true", help="build the report and the program first")
    args = parser.parse_args()
    if args.build:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_report.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_windows.py")], check=True)
    for path, how in ((REPORT, "python scripts/build_report.py"),
                      (PROGRAM / "HexacopterRTS.exe", "python scripts/build_windows.py")):
        if not path.exists():
            sys.exit(f"missing {path.relative_to(ROOT)}: run {how} (or use --build)")

    top = f"CMSE443-{GROUP}-Submission"
    target = ROOT / f"{top}.zip"
    entries = [
        (REPORT, REPORT.name),
        (ROOT / "README.md", "README.md"),
        (USER_GUIDE, "USER_GUIDE.md"),
        (ROOT / "requirements.txt", "requirements.txt"),
    ]
    entries += [(p, "program/" + p.relative_to(PROGRAM.parent).as_posix())
                for p in sorted(PROGRAM.rglob("*")) if p.is_file()]
    entries += [(p, "source/" + p.relative_to(ROOT).as_posix())
                for p in tracked_files() if p.is_file()]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path, name in entries:
            archive.write(path, f"{top}/{name}")
    size = target.stat().st_size / 2**20
    print(f"wrote {target.name}: {len(entries)} files, {size:.0f} MB")


if __name__ == "__main__":
    main()
