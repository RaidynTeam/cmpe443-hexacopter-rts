"""Before/after timing table and histograms from the runs of scripts/measure_timing.py.

    python scripts/plot_timing.py

Reads measurements/<label>_<mode>_<headless|window>.json and .csv for the labels
before (engine thread in the window process, Python's 5 ms switch interval),
fix_a (the same with a 1 ms switch interval) and after (ProcessEngine) and writes
    report/figures/timing_histograms.png   periods and execution times, with the window
    report/figures/timing_table.md         the before/after table (pipe table)
    report/figures/timing_table_battery.md the same on battery power (labels battery_*)
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "measurements"
FIGURES = ROOT / "report" / "figures"
LABELS = {"before": "Before: engine thread", "fix_a": "Fix a: switch interval 1 ms",
          "after": "After: engine process"}
RUNS = [("manual", "headless"), ("auto", "headless"), ("manual", "window"), ("auto", "window")]
COLORS = {"before": "#257de0", "after": "#f47230"}       # categorical slots 1 and 2
TEXT, GRID = "#191919", "#dddddd"
PERIOD_MS = 10.0


def summary(label, mode, view):
    with open(DATA / f"{label}_{mode}_{view}.json") as f:
        return json.load(f)


def column(label, mode, view, name):
    with open(DATA / f"{label}_{mode}_{view}.csv") as f:
        rows = list(csv.DictReader(f))
    values = np.array([float(r[name]) for r in rows])
    return values[1:] if name == "period" else values   # first period is nominal


def table():
    lines = ["| Run | Version | Misses | Mean / worst period (ms) | Jitter std (ms) "
             "| Mean exec. / WCET (ms) | Frames/s |",
             "|-------------|---------------|-----------------|--------------|------"
             "|---------------|-----|"]
    for mode, view in RUNS:
        for label in LABELS:
            s = summary(label, mode, view)
            fps = f"{s['render_fps']:.0f}" if s.get("render_fps") else "-"
            lines.append(
                f"| {mode}, {view} | {LABELS[label]} | {s['deadline_misses']} of {s['releases']} "
                f"({s['miss_percent']:.2f} %) | {s['mean_period_ms']:.2f} / {s['worst_period_ms']:.2f} "
                f"| {s['jitter_std_ms']:.2f} | {s['mean_execution_ms']:.2f} / {s['wcet_ms']:.2f} "
                f"| {fps} |")
    return "\n".join(lines) + "\n"


def battery_table():
    """The same comparison on battery power (Windows "Silent" plan: slower CPU and GPU)."""
    lines = ["| Run | Version | Misses | Worst period (ms) | Jitter std (ms) | WCET (ms) "
             "| renderFrame median / 99 % (ms) | Frames/s |",
             "|-------------|---------------|-----------------|------|------|------|----------|-----|"]
    for mode in ("manual", "auto"):
        for label, name in (("battery_before", "Engine thread"), ("battery_after", "Engine process")):
            s = summary(label, mode, "window")
            lines.append(
                f"| {mode}, window | {name} | {s['deadline_misses']} of {s['releases']} "
                f"({s['miss_percent']:.2f} %) | {s['worst_period_ms']:.2f} | {s['jitter_std_ms']:.2f} "
                f"| {s['wcet_ms']:.2f} | {s['render_median_ms']:.1f} / {s['render_p99_ms']:.1f} "
                f"| {s['render_fps']:.0f} |")
    return "\n".join(lines) + "\n"


def histograms():
    plt.rcParams.update({"font.size": 9, "text.color": TEXT, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT})
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.6), sharex="row", sharey="row")
    bins = {"period": np.arange(0, 31, .5), "execution": np.arange(0, 31, .5)}
    titles = {"period": "Period between releases", "execution": "Execution time per cycle"}
    for row, name in enumerate(("period", "execution")):
        for col, mode in enumerate(("manual", "auto")):
            ax = axes[row, col]
            for label in ("before", "after"):
                values = np.clip(column(label, mode, "window", name), 0, 30)
                ax.hist(values, bins=bins[name], histtype="step", linewidth=2,
                        color=COLORS[label], label=LABELS[label])
            ax.axvline(PERIOD_MS, color="#666666", linestyle="--", linewidth=1)
            ax.set_yscale("log")
            ax.set_ylim(.8, 2e4)
            ax.grid(axis="y", color=GRID, linewidth=.6)
            ax.set_axisbelow(True)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.set_title(f"{titles[name]}, {mode} mode, window open", fontsize=9)
            if row == 1:
                ax.set_xlabel("ms (values above 30 ms counted at 30 ms)")
            if col == 0:
                ax.set_ylabel("cycles (log scale)")
            ax.text(PERIOD_MS + .5, 1e4, "10 ms period\n= deadline" if row else "10 ms period",
                    fontsize=8, color="#666666", va="top")
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(FIGURES / "timing_histograms.png", dpi=200)


def main():
    (FIGURES / "timing_table.md").write_text(table(), encoding="utf-8")
    (FIGURES / "timing_table_battery.md").write_text(battery_table(), encoding="utf-8")
    histograms()
    print(table())
    print(battery_table())
    print("wrote", FIGURES / "timing_histograms.png", "and timing_table.md")


if __name__ == "__main__":
    main()
