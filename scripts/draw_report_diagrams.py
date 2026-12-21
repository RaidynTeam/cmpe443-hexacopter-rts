"""Draw the two design diagrams of the report into report/figures/.

Run from the repository root:  python scripts/draw_report_diagrams.py

  architecture_data_flow.png - the parts, the data between them and who calls whom
  threads_and_periods.png    - the two threads and their periodic tasks on a time axis

The numbers (10 ms, 2 ms, 50 ms) are the defaults of SimulationConfig.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

FIGURES = Path(__file__).resolve().parent.parent / "report" / "figures"

ENGINE = "#dbe9f6"
UI = "#fde9c9"
VIS = "#dff0d8"
SIM = "#e8e0f3"
SHARED = "#f2f2f2"


def box(ax, x, y, w, h, title, lines=(), color="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=color, edgecolor="#333333", linewidth=1.2))
    ax.text(x + w / 2, y + h - 0.17, title, ha="center", va="top", fontsize=10.5, weight="bold")
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.5 - i * 0.27, line, ha="center", va="top", fontsize=8.5,
                family="monospace")


def arrow(ax, start, end, label="", offset=(0, 0.12), rad=0.0, both=False):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=13, linewidth=1.2, color="#333333",
                                 connectionstyle=f"arc3,rad={rad}"))
    if label:
        mx, my = (start[0] + end[0]) / 2 + offset[0], (start[1] + end[1]) / 2 + offset[1]
        ax.text(mx, my, label, ha="center", va="bottom", fontsize=8.3, family="monospace",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.0))


def architecture() -> Path:
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 7)
    ax.axis("off")

    box(ax, 0.2, 4.6, 2.9, 2.0, "Keyboard", ["held_keys (Ursina)", "W/S A/D Q/E", "Space / Shift"],
        UI)
    box(ax, 0.2, 1.4, 2.9, 2.6, "Settings panel", ["ui/config_panel.py", "parse_values()",
                                                    "Start / Stop / Reset", "EngineControls"], UI)
    box(ax, 4.0, 1.4, 3.1, 5.2, "SimulationEngine", ["simulator/engine.py", "engine thread",
                                                     "every dt_control:", "command_to_control()",
                                                     "  (manual) or PID (auto)",
                                                     "every dt_model:", "simulate_step()",
                                                     "timing_stats()"], ENGINE)
    box(ax, 4.0, 0.1, 3.1, 1.0, "StateHistory (last 10)", [], SHARED)
    box(ax, 8.0, 3.6, 2.8, 3.0, "Simulator", ["simulator/step.py", "mixer.py", "model.py",
                                              "integrators.py", "(Euler / RK4)"], SIM)
    box(ax, 8.0, 0.1, 2.8, 3.1, "Visualization", ["visualization/app.py", "main thread",
                                                  "every 0.05 s:", "FPV + chase view",
                                                  "OSD, table, timing"], VIS)

    arrow(ax, (3.1, 5.6), (4.0, 5.6), "PilotCommand", offset=(0, 0.1))
    ax.text(3.55, 5.45, "keys_to_command()\nset_pilot_command()", ha="center", va="top",
            fontsize=6.8, family="monospace")
    arrow(ax, (3.1, 2.7), (4.0, 2.7), "params,config", offset=(0, 0.1))
    ax.text(3.55, 2.55, "start()\nstop()\nreset()", ha="center", va="top", fontsize=6.8,
            family="monospace")
    arrow(ax, (7.1, 5.4), (8.0, 5.4), "state, U1..U4", offset=(0, 0.1))
    arrow(ax, (8.0, 4.4), (7.1, 4.4), "new state", offset=(0, 0.1))
    arrow(ax, (5.55, 1.4), (5.55, 1.1), "")
    ax.text(5.65, 1.25, "push every 0.05 s", ha="left", va="center", fontsize=7.5,
            family="monospace")
    arrow(ax, (7.1, 2.3), (8.0, 2.3), "snapshot()", offset=(0, 0.1))
    arrow(ax, (7.1, 0.6), (8.0, 0.6), "history", offset=(0, 0.1))
    ax.text(5.5, 6.85, "Data flow between the parts (arrows: data; shared data is protected by the "
            "engine's locks)", ha="center", fontsize=10)

    out = FIGURES / "architecture_data_flow.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out


def threads() -> Path:
    fig, ax = plt.subplots(figsize=(11, 4.6))
    span = 0.1  # 100 ms shown
    ax.set_xlim(-0.022, span + 0.002)
    ax.set_ylim(0, 4.4)
    ax.set_yticks([])
    ax.set_xticks([i * 0.01 for i in range(11)])
    ax.set_xticklabels([f"{i * 10}" for i in range(11)])
    ax.set_xlabel("time [ms]")
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)

    rows = {"model": 3.3, "control": 2.4, "history": 1.5, "screen": 0.6}
    labels = {"model": "engine thread:\nmodel step (2 ms)", "control": "engine thread:\ncontrol (10 ms)",
              "history": "engine thread:\nhistory push (50 ms)", "screen": "main thread:\nscreen task (50 ms)"}
    for key, y in rows.items():
        ax.text(-0.0215, y + 0.3, labels[key], ha="left", va="center", fontsize=8.5)

    for k in range(10):  # control releases every 10 ms
        t = k * 0.01
        ax.add_patch(Rectangle((t, rows["control"]), 0.0012, 0.6, facecolor=ENGINE,
                               edgecolor="#1f4e79"))
        ax.axvline(t, color="#bbbbbb", linewidth=0.6, zorder=0)
        for j in range(5):  # five 2 ms model steps per control period, computed at once
            ax.add_patch(Rectangle((t + 0.0012 + j * 0.0002, rows["model"]), 0.0002, 0.6,
                                   facecolor=SIM, edgecolor="#5b3f8c", linewidth=0.6))
    # The release at 40 ms computes simulated time 40 -> 50 ms, so it pushes the 50 ms frame.
    for t in (0.04, 0.09):
        ax.add_patch(Rectangle((t + 0.0022, rows["history"]), 0.0008, 0.6, facecolor=SHARED,
                               edgecolor="#555555"))
    for t in (0.0, 0.05):
        ax.add_patch(Rectangle((t + 0.003, rows["screen"]), 0.008, 0.6, facecolor=VIS,
                               edgecolor="#2e6b2e"))
    ax.text(0.0005, 4.15, "Release at k x 10 ms: read command -> U1..U4 -> 5 model steps of 2 ms "
            "simulated time (RK4 or Euler) -> publish state under the lock. Deadline = next release.",
            fontsize=8.3)
    ax.text(0.0005, 3.95, "Widths are not to scale (execution about 0.5-2 ms per release "
            "without the window).", fontsize=8.0, color="#555555")

    out = FIGURES / "threads_and_periods.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out


if __name__ == "__main__":
    for path in (architecture(), threads()):
        print("wrote", path)
