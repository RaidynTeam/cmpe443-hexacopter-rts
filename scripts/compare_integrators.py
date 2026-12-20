"""Compare Euler and RK4, plot the error, and time one simulation step.

Run from the repository root: python scripts/compare_integrators.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hexacopter.common.params import GRAVITY, HexacopterParams  # noqa: E402
from hexacopter.common.types import STATE_SIZE, X, Z, ControlInput, HexacopterState  # noqa: E402
from hexacopter.simulator.integrators import INTEGRATORS  # noqa: E402
from hexacopter.simulator.mixer import control_to_rotor_speeds  # noqa: E402
from hexacopter.simulator.model import state_derivative  # noqa: E402
from hexacopter.simulator.step import simulate_step  # noqa: E402

TIME_STEPS = [0.001, 0.002, 0.005, 0.01, 0.02]  # [s]
REFERENCE_DT = 1e-5  # [s]
DURATION = 2.0       # [s]


def final_state(method: str, dt: float) -> np.ndarray:
    """Fly the test scenario: hover thrust, small roll and pitch torque."""
    params = HexacopterParams()
    control = ControlInput(thrust=params.mass * GRAVITY, tau_roll=0.01, tau_pitch=0.01)
    # The control is constant, so the mixer is needed only once. No ground here.
    rotor_speeds = control_to_rotor_speeds(control, params)

    def f(x):
        return state_derivative(x, rotor_speeds, params)

    x = np.zeros(STATE_SIZE)
    x[Z] = 10.0
    for _ in range(round(DURATION / dt)):
        x = INTEGRATORS[method](f, x, dt)
    return x


def error_table() -> list[tuple[float, float, float]]:
    """Rows (dt, Euler error, RK4 error): distance in position [m] after 2 s."""
    reference = final_state("rk4", REFERENCE_DT)

    def error(method: str, dt: float) -> float:
        difference = final_state(method, dt) - reference
        return float(np.linalg.norm(difference[X:Z + 1]))

    return [(dt, error("euler", dt), error("rk4", dt)) for dt in TIME_STEPS]


def print_table(rows: list[tuple[float, float, float]]) -> None:
    print(f"\n{'dt [s]':>8} {'Euler error [m]':>17} {'RK4 error [m]':>15}")
    for dt, euler, rk4 in rows:
        print(f"{dt:8.3f} {euler:17.3e} {rk4:15.3e}")


def average_step_time(calls: int = 20000) -> float:
    """Average time of one RK4 simulate_step call [s]."""
    params = HexacopterParams()
    control = ControlInput(thrust=params.mass * GRAVITY, tau_roll=0.001)
    state = HexacopterState()
    state.vector[Z] = 10.0
    start = time.perf_counter()
    for _ in range(calls):
        simulate_step(state, control, params, 0.002, "rk4")
    return (time.perf_counter() - start) / calls


def save_plot(rows: list[tuple[float, float, float]], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")  # write a file, do not open a window
    import matplotlib.pyplot as plt

    dt, euler, rk4 = np.array(rows).T
    figure, axes = plt.subplots(figsize=(7, 4.5))
    axes.loglog(dt, euler, "o-", color="#c2410c", label="Euler")
    axes.loglog(dt, rk4, "s-", color="#1d4ed8", label="RK4")
    axes.set_xlabel("Time step dt [s]")
    axes.set_ylabel("Position error after 2 s [m]")
    axes.set_title("Integration error against RK4 with dt = 1e-5 s")
    axes.set_xticks(dt, [f"{value:g}" for value in dt])
    axes.minorticks_off()
    axes.grid(True, alpha=0.3)
    axes.legend()
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=200)


def main() -> None:
    print(f"Average RK4 simulate_step time: {average_step_time() * 1e6:.1f} us")
    rows = error_table()
    print_table(rows)
    path = ROOT / "report" / "figures" / "integrator_error.png"
    save_plot(rows, path)
    print(f"\nSaved {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
