"""Build the Windows program: one folder that runs without Python installed.

    python scripts/build_windows.py

Result: dist/HexacopterRTS/HexacopterRTS.exe (start it by double-click; keep the
folder together, the .exe needs the _internal folder next to it).

PyInstaller follows the imports of main.py. Ursina and Panda3D also load files
at run time (models, textures, fonts, the Panda3D config and its OpenGL plug-in),
which PyInstaller cannot see, so their whole packages are collected.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "HexacopterRTS"


def main():
    command = [
        sys.executable, "-m", "PyInstaller", str(ROOT / "main.py"),
        "--name", NAME,
        "--onedir",                 # a folder: starts fast, assets stay as files
        "--windowed",               # no console window behind the 3D window
        "--noconfirm", "--clean",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        "--collect-all", "ursina",  # models, textures, fonts, shaders
        "--collect-all", "panda3d",  # Config.prc, libpandagl (OpenGL), DLLs
        "--collect-all", "direct",
        # Imported only inside functions or by the child process:
        "--hidden-import", "hexacopter.simulator.process_engine",
        "--hidden-import", "hexacopter.simulator.step",
        "--hidden-import", "hexacopter.control.manual",
        "--hidden-import", "hexacopter.control.pid",
        "--hidden-import", "hexacopter.visualization.app",
        "--hidden-import", "hexacopter.ui.config_panel",
        # Not used by the program, only by scripts and tests: keep the build small.
        "--exclude-module", "matplotlib",
        "--exclude-module", "pytest",
        "--exclude-module", "pypandoc",
    ]
    subprocess.run(command, check=True, cwd=ROOT)
    print("built", ROOT / "dist" / NAME / f"{NAME}.exe")


if __name__ == "__main__":
    main()
