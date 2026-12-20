"""Headless reference flight for the engine: hover with a short roll pulse.

Run from the repository root: python scripts/hover_demo.py

Hover thrust for 5 s. From t = 1.0 s to 1.1 s a roll torque of 0.02 N*m is
added. Nothing stops the roll afterwards (there is no controller here), so the
vehicle keeps rolling slowly, moves to the right (-y) and loses some height.
The engine should give the same numbers for the same inputs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hexacopter.common.params import GRAVITY, HexacopterParams  # noqa: E402
from hexacopter.common.types import ControlInput, SimulationConfig  # noqa: E402
from hexacopter.simulator.step import simulate_step  # noqa: E402

DT = 0.002           # model step [s]
STEPS = 2500         # 2500 * 0.002 s = 5 s
PRINT_EVERY = 25     # 25 * 0.002 s = 0.05 s
PULSE_START = 500    # step number at t = 1.0 s
PULSE_END = 550      # step number at t = 1.1 s
PULSE_TORQUE = 0.02  # [N*m]


def print_state(state) -> None:
    x, y, z = state.position
    vx, vy, vz = state.velocity
    roll, pitch, yaw = np.degrees(state.attitude)
    print(f"{state.time:5.2f} | {x:7.3f} {y:7.3f} {z:7.3f} | "
          f"{vx:7.3f} {vy:7.3f} {vz:7.3f} | {roll:7.2f} {pitch:7.2f} {yaw:7.2f}")


def main() -> None:
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 5.0)).initial_state()
    weight = params.mass * GRAVITY

    print("    t |       x       y       z |      vx      vy      vz |    roll   pitch     yaw")
    print("  [s] |                     [m] |                   [m/s] |                   [deg]")
    print_state(state)
    for step in range(STEPS):
        pulse = PULSE_TORQUE if PULSE_START <= step < PULSE_END else 0.0
        control = ControlInput(thrust=weight, tau_roll=pulse)
        state = simulate_step(state, control, params, DT, "rk4")
        if (step + 1) % PRINT_EVERY == 0:
            print_state(state)


if __name__ == "__main__":
    main()
