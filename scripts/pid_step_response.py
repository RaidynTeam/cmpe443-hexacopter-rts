"""PID flight from the ground to a target with the real simulator (no window, no threads).

    python scripts/pid_step_response.py

The same loop as the engine: control every 10 ms, five 2 ms RK4 model steps. Prints the
numbers used in the report (Section 4.4) and draws report/figures/pid_flight.png.
"""
import sys
from math import degrees
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hexacopter.common.params import HexacopterParams  # noqa: E402
from hexacopter.common.types import SimulationConfig  # noqa: E402
from hexacopter.control.pid import PositionController  # noqa: E402
from hexacopter.simulator.step import simulate_step  # noqa: E402

DT, STEPS, SECONDS = 0.01, 5, 12.0
COLORS = ("#257de0", "#f47230", "#00b894")       # categorical slots 1-3
TEXT, GRID = "#191919", "#dddddd"


def fly(target, method="rk4"):
    params = HexacopterParams()
    state = SimulationConfig().initial_state()
    pid = PositionController(params)
    rows = []
    for k in range(round(SECONDS / DT)):
        u = pid.compute(state, target, DT)
        for _ in range(STEPS):
            state = simulate_step(state, u, params, DT / STEPS, method)
        rows.append([state.time, *state.position, *np.degrees(state.attitude[:2]), u.thrust])
    return np.array(rows)


def settle(rows, target, tolerance):
    error = np.linalg.norm(rows[:, 1:4] - target, axis=1)
    outside = np.nonzero(error > tolerance)[0]
    return rows[outside[-1] + 1, 0] if len(outside) else 0.0, error


def report(target):
    target = np.array(target, float)
    rows = fly(target)
    t01, error = settle(rows, target, .1)
    t02, _ = settle(rows, target, .2)
    over = [max(0.0, (rows[:, 1 + i] - target[i]).max() if target[i] >= 0
                else (target[i] - rows[:, 1 + i]).max()) for i in range(3)]
    euler = fly(target, "euler")
    print(f"target {tuple(target.tolist())}: within 0.2 m for good after {t02:.2f} s, within 0.1 m after "
          f"{t01:.2f} s; error at {SECONDS:g} s {error[-1] * 100:.1f} cm; largest tilt "
          f"{np.abs(rows[:, 4:6]).max():.1f} deg; overshoot x/y/z {over[0] * 100:.1f}/"
          f"{over[1] * 100:.1f}/{over[2] * 100:.1f} cm; largest thrust {rows[:, 6].max():.2f} N; "
          f"Euler-RK4 end difference {np.linalg.norm(euler[-1, 1:4] - rows[-1, 1:4]) * 1000:.3f} mm")
    return rows, t01


def main():
    report((0, 0, 5))
    rows, t01 = report((5, -3, 4))
    plt.rcParams.update({"font.size": 9, "text.color": TEXT, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT})
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 2]})
    for i, (name, goal) in enumerate(zip("xyz", (5, -3, 4))):
        top.plot(rows[:, 0], rows[:, 1 + i], color=COLORS[i], linewidth=2)
        top.axhline(goal, color=COLORS[i], linewidth=1, linestyle=":")
        top.text(SECONDS + .1, rows[-1, 1 + i], f"{name} (target {goal:+g} m)", va="center",
                 color=TEXT)
    top.axvline(t01, color="#666666", linestyle="--", linewidth=1)
    top.text(t01 + .1, 1.0, f"within 0.1 m\nfrom {t01:.2f} s", color="#666666", fontsize=8)
    top.set_ylabel("position (m)")
    bottom.plot(rows[:, 0], rows[:, 4], color=COLORS[0], linewidth=2, label="roll")
    bottom.plot(rows[:, 0], rows[:, 5], color=COLORS[1], linewidth=2, label="pitch")
    bottom.set_ylabel("angle (deg)")
    bottom.set_xlabel("simulated time (s)")
    bottom.legend(frameon=False, loc="upper right")
    for ax in (top, bottom):
        ax.grid(axis="y", color=GRID, linewidth=.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    top.set_xlim(0, SECONDS)
    fig.tight_layout(rect=(0, 0, .84, 1))
    out = ROOT / "report" / "figures" / "pid_flight.png"
    fig.savefig(out, dpi=200)
    print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
