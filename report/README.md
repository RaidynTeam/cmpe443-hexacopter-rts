# Report

The report is written as Markdown files in `report/sections/`, one file per section, and
built into one Word file:

```
python scripts/build_report.py      # -> report/RTS-TermProject-Report-GroupXX.docx
```

The build puts the files in the order below, adds the chapter titles, numbers the chapters
and sections, turns `$...$` equations into Word equations, adds the references from
`docs/REFERENCES.md` and the source code as an appendix. A file that does not exist yet
becomes a page "TODO: <file> (owner)", so nothing disappears without notice.
The order is defined in `scripts/build_report.py` (`OUTLINE`); keep this table the same.

## Section order and owners

Owners follow `docs/WORK_SPLIT.md` and the "Report sections" part of each file in `docs/tasks/`.
Status: **done** = complete, **draft** = written but numbers or parts still TODO,
**missing** = file does not exist yet.

| Chapter | Section | File | Owner | Status |
|---|---|---|---|---|
| Title page | | `title.md` | Furkan | draft (department name and student IDs are `[...]`) |
| 1 Introduction | | `introduction.md` | Furkan | done |
| 2 Task definition | | `task_definition.md` | Furkan | draft (PyInstaller build is TODO) |
| 3 Conceptual design | | `conceptual_design.md` | Furkan (Selver reviews and adds the final timing) | draft |
| 4 Description of the program implementation | 4.1 Mathematical model | `mathematical_model.md` | Furkan | done |
| | 4.2 Simulator implementation | `simulator_implementation_and_testing.md` | Furkan | done (contains the simulator tests too, see below) |
| | 4.3 Real-time engine | `engine_implementation.md` | Selver | **missing** |
| | 4.4 PID controller | `pid_controller.md` | Selver | **missing** |
| | 4.5 Visualization | `visualization_design_and_implementation.md` | Kerem | done (contains the visualization tests too, see below) |
| | 4.6 User interface and keyboard control | `user_interface.md` | Ekrem | **missing** |
| 5 Description of testing | 5.1 Simulator tests | `simulator_testing.md` | Furkan | **missing** (now inside 4.2) |
| | 5.2 Engine tests and timing analysis | `engine_timing_analysis.md` | Selver | **missing** |
| | 5.3 Visualization tests | `visualization_testing.md` | Kerem | **missing** (now inside 4.5) |
| | 5.4 User interface tests | `user_interface_testing.md` | Ekrem | **missing** |
| | 5.5 Integration and integrated testing | `integrated_testing.md` | Selver, with everyone | **missing** |
| 6 Instruction to a user | | `user_guide.md` | Ekrem (use, key map); Selver (installation, Windows build) | **missing** |
| 7 Conclusion | | `conclusion.md` | Furkan (everyone gives their numbers) | draft (final numbers are TODO) |
| References | | generated from `docs/REFERENCES.md` | Furkan | done |
| Appendix: source code | | generated from `hexacopter/**/*.py` and `main.py` | - | done |

### Still missing

| File | Owner | Content |
|---|---|---|
| `engine_implementation.md` | Selver | Engine thread, release schedule, locks, history, timing statistics, Start/Stop/Reset |
| `pid_controller.md` | Selver | Cascaded PID: structure, gains, anti-windup (bonus) |
| `engine_timing_analysis.md` | Selver | Engine tests; period, jitter, execution time, worst execution time and deadline misses with and without the window, before and after the fix (the 19 % problem) |
| `integrated_testing.md` | Selver, with everyone | How the parts were joined (PRs #1-#7), what was tried on the whole system, results, screenshots |
| `user_interface.md` | Ekrem | Settings panel and keyboard control: design, `keys_to_command`, `command_to_control` (angle mode, altitude hold), gains |
| `user_interface_testing.md` | Ekrem | `tests/test_manual.py`, `tests/test_ui.py`, manual flight and panel tests, `manual_flight.png`, `config_panel.png` |
| `user_guide.md` | Ekrem + Selver | Installation and start on Windows, the panel, the key map, error messages |
| `simulator_testing.md` | Furkan | Move "Tests", "Euler and RK4 comparison" and "Execution time" out of `simulator_implementation_and_testing.md` |
| `visualization_testing.md` | Kerem | Move "Testing" out of `visualization_design_and_implementation.md` |

## Rules for section files

* One file = one section. Start with a level-1 heading (`# Real-Time Engine`), without a
  number: the build numbers chapters and sections and moves the headings of chapter 4 and 5
  files one level down.
* Figures: put the PNG in `report/figures/` and link it as
  `![Caption](../figures/name.png)`.
* Equations: `$...$` inline, `$$...$$` on their own lines (LaTeX). They become Word equations.
* Tables: Markdown pipe tables.
* Cite as [1]-[8], the numbers of `docs/REFERENCES.md`. Add new sources there.
* Write only results that come from the repository or from a run you made; say which.
* Code: short pieces in ```` ``` ```` blocks. The full source is in the appendix
  automatically, so do not paste whole files.
* Write in English.

## Figures

| File | Made by | Used in |
|---|---|---|
| `architecture_data_flow.png` | `scripts/draw_report_diagrams.py` | 3 Conceptual design |
| `threads_and_periods.png` | `scripts/draw_report_diagrams.py` | 3 Conceptual design |
| `integrator_error.png` | `scripts/compare_integrators.py` | 4.2 / 5.1 |
| `visualization_fake_circle.png`, `visualization_real_engine_hover.png` | screenshots (Kerem) | 4.5 |
| `manual_flight.png`, `config_panel.png` | screenshots (Ekrem) | 4.6 / 5.4 (not yet referenced) |
