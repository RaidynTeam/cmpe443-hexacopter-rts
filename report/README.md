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

The look (title page, fonts, header "CMPE 443 ... · Group · ...", "Page X of Y" footer, tables,
captions, code) comes from the team template `report/template/reference.docx`, a copy of
Kerem's formatted report. Change the look there or in `finish_docx()` of the build script,
never in the built file. The group in the header and in the file name is read from `title.md`.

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
| | 4.2 Simulator implementation | `simulator_implementation.md` | Furkan | done |
| | 4.3 Real-time engine | `engine_implementation.md` | Selver | done |
| | 4.4 PID controller | `pid_controller.md` | Selver | done |
| | 4.5 Visualization | `visualization_design_and_implementation.md` | Kerem | done |
| | 4.6 User interface and keyboard control | `user_interface.md` | Ekrem | done |
| 5 Description of testing | 5.1 Simulator tests | `simulator_testing.md` | Furkan | done |
| | 5.2 Engine tests and timing analysis | `engine_timing_analysis.md` | Selver | done |
| | 5.3 Visualization tests | `visualization_testing.md` | Kerem | done |
| | 5.4 User interface tests | `user_interface_testing.md` | Ekrem | done |
| | 5.5 Integration and integrated testing | `integrated_testing.md` | Selver, with everyone | done |
| 6 Instruction to a user | | `user_guide.md` | Ekrem (use, key map); Selver (installation, Windows build) | done |
| 7 Conclusion | | `conclusion.md` | Furkan (everyone gives their numbers) | draft (final numbers are TODO) |
| References | | generated from `docs/REFERENCES.md` | Furkan | done |
| Appendix: source code | | generated from `hexacopter/**/*.py` and `main.py` | - | done |

### Still missing

None: every section file exists.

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
| `integrator_error.png` | `scripts/compare_integrators.py` | 5.1 |
| `visualization_fake_circle.png`, `visualization_flight.png` | screenshots (Kerem) | 4.5 (Figures 4.1, 4.2) |
| `visualization_real_engine_hover.png` | screenshot (Kerem) | 5.3 (Figure 5.2) |
| `config_panel.png`, `manual_flight.png` | screenshots (Ekrem) | 4.6 (Figures 4.3, 4.4) |
| `pid_flight.png` | `scripts/pid_step_response.py` | 4.4 (Figure 4.5) |
| `timing_histograms.png`, `timing_table.md`, `timing_table_battery.md` | `scripts/measure_timing.py`, then `scripts/plot_timing.py` | 5.2 (Figure 5.3) |
| `integrated_manual.png`, `integrated_auto.png` | `scripts/integrated_test.py` (screenshots of the real window) | 5.5 (Figures 5.4, 5.5) |
