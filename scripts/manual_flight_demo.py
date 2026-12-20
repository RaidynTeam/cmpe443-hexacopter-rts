"""Headless manual flight: the real SimulationEngine flown by a scripted key sequence.

Run from the repository root:  python scripts/manual_flight_demo.py
The same path as in the game: held keys -> keys_to_command -> engine.set_pilot_command,
and the engine calls command_to_control every 10 ms.
Prints altitude, speed and attitude every 0.5 s of simulated time.
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hexacopter.common.params import HexacopterParams  # noqa: E402
from hexacopter.common.types import PilotCommand, SimulationConfig  # noqa: E402
from hexacopter.control.manual import keys_to_command  # noqa: E402
from hexacopter.simulator.engine import SimulationEngine  # noqa: E402

DURATION = 5.0  # [s] simulated time
PRINT_EVERY = 0.5  # [s]

# (start [s], end [s], key). Space = climb at 2 m/s, no key = hold altitude.
KEY_SCRIPT = [
    (0.00, 1.50, "space"),  # take off and climb for 1.5 s
    (2.50, 3.50, "w"),      # hover, then pitch forward for 1 s, then release
]


def keys_at(t: float) -> dict:
    """The keys held at simulated time t, as a held_keys-like dict."""
    return {key: 1 for start, end, key in KEY_SCRIPT if start <= t < end}


def main() -> None:
    params = HexacopterParams()
    engine = SimulationEngine(params, SimulationConfig())
    command = PilotCommand()
    last_time = 0.0
    next_print = PRINT_EVERY
    print(f"{'t [s]':>6} {'throttle':>8} {'z [m]':>7} {'speed [m/s]':>11} "
          f"{'vx':>6} {'vz':>6} {'roll':>6} {'pitch':>6} {'yaw':>6}   keys")
    engine.start()
    try:
        deadline = time.perf_counter() + 2 * DURATION + 5
        while True:
            state = engine.snapshot()
            error = engine.timing_stats()["error"]
            if error:
                raise RuntimeError(error)
            if state.time > last_time:  # the engine has moved on: new key reading
                keys = keys_at(state.time)
                command = keys_to_command(keys, command, dt=state.time - last_time)
                engine.set_pilot_command(command)
                last_time = state.time
            if state.time >= next_print - 1e-9:
                roll, pitch, yaw = (math.degrees(a) for a in state.attitude)
                print(f"{state.time:6.2f} {command.throttle:8.2f} {state.position[2]:7.2f} "
                      f"{math.hypot(*state.velocity):11.2f} {state.velocity[0]:6.2f} "
                      f"{state.velocity[2]:6.2f} {roll:6.1f} {pitch:6.1f} {yaw:6.1f}   "
                      f"{' '.join(sorted(keys_at(state.time))) or '-'}")
                next_print += PRINT_EVERY
            if state.time >= DURATION - 1e-9:
                break
            if time.perf_counter() > deadline:
                raise TimeoutError("The engine did not reach the end time")
            time.sleep(0.002)
    finally:
        engine.stop()
    stats = engine.timing_stats()
    print(f"cycles={stats['cycles']}  deadline misses={stats['deadline_misses']}  "
          f"worst execution time={stats['worst_execution_time'] * 1e3:.2f} ms")


if __name__ == "__main__":
    main()
