"""Open the visualization window without the keyboard part.

Run from the repository root:
    python scripts/visualization_demo.py            # fake engine flies a circle
    python scripts/visualization_demo.py --hover    # real engine, hover thrust only

--hover uses the real SimulationEngine and simulator with a constant hover thrust
(m * g) and an initial horizontal velocity, so the vehicle drifts and slows down
through air drag. It needs no keyboard mapping (hexacopter/control/manual.py).

Both start the engine by themselves and show no settings panel: the panel's Start
would reset the engine to the panel's default values and lose the demo's initial state.
Use python main.py for the full program with the panel.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hexacopter.common.params import GRAVITY, HexacopterParams  # noqa: E402
from hexacopter.common.types import ControlInput, SimulationConfig  # noqa: E402
from hexacopter.visualization import app  # noqa: E402


def hover(command, state, params):
    return ControlInput(thrust=params.mass * GRAVITY)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hover", action="store_true", help="real engine, hover thrust")
    parser.add_argument("--method", choices=["euler", "rk4"], default="rk4")
    args = parser.parse_args()
    params = HexacopterParams()
    if args.hover:
        from hexacopter.simulator.engine import SimulationEngine
        config = SimulationConfig(integrator=args.method, initial_position=(0.0, 0.0, 3.0),
                                  initial_velocity=(4.0, 1.0, 0.0))
        engine = SimulationEngine(params, config, controller=hover)
    else:
        from hexacopter.visualization.fake_engine import FakeEngine
        config = SimulationConfig(integrator=args.method)
        engine = FakeEngine(params, config)
    try:
        app.run(engine, params, config, start=True, panel=False)
    finally:
        engine.stop()


if __name__ == "__main__":
    main()
