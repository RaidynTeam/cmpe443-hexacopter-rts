"""Use python main.py --hover for the phase 1 console check."""
import argparse
import multiprocessing
import time

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import ControlInput, SimulationConfig
from hexacopter.simulator.engine import SimulationEngine


def hover(command, state, params):
    return ControlInput(thrust=params.mass * GRAVITY)


def vertical_step(state, control, params, dt, method):
    """Temporary test double for vertical thrust and gravity only."""
    result = state.copy()
    acceleration = control.thrust / params.mass - GRAVITY
    result.position[2] += state.velocity[2] * dt
    if method == "rk4":
        # Exact constant-acceleration solution, equal to RK4 in this case.
        result.position[2] += .5 * acceleration * dt**2
    result.velocity[2] += acceleration * dt
    result.time += dt
    return result


def check_hover(method, stub=False):
    config = SimulationConfig(initial_position=(0., 0., 5.), integrator=method)
    print("TEST STUB: vertical motion only" if stub else "Full simulator")
    engine = SimulationEngine(HexacopterParams(), config, controller=hover,
                              step=vertical_step if stub else None)
    limit = time.perf_counter() + 10
    engine.start()
    try:
        display = 0
        while True:
            state = engine.snapshot()
            error = engine.timing_stats()["error"]
            if error:
                raise RuntimeError(error)
            if state.time >= display - 1e-9:
                print(f"{state.time:.2f} s   z={state.position[2]:.6f} m")
                display += 1
            if state.time >= 5 - 1e-9:
                break
            if time.perf_counter() >= limit:
                raise TimeoutError("Hover did not finish in 10 seconds")
            time.sleep(.005)
    finally:
        engine.stop()
    print(engine.timing_stats())
    if not all(abs(v - ref) < 1e-5 for v, ref in
               zip(state.vector, config.initial_state().vector)):
        raise RuntimeError("Unexpected drift at hover")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hover", action="store_true")
    parser.add_argument("--stub", action="store_true", help="Vertical test model only")
    parser.add_argument("--method", choices=["euler", "rk4"], default="rk4")
    args = parser.parse_args()
    if args.stub and not args.hover:
        parser.error("--stub requires --hover")
    if args.hover:
        if not args.stub:
            from importlib.util import find_spec
            if not find_spec("hexacopter.simulator.step"):
                parser.error("PR #1 is missing. Use --hover --stub for a vertical check.")
        check_hover(args.method, args.stub)
        return
    from hexacopter.simulator.process_engine import ProcessEngine
    from hexacopter.visualization import app
    params = HexacopterParams()
    config = SimulationConfig(integrator=args.method)
    # The engine runs in its own process: in this process Panda3D's renderFrame()
    # holds the GIL for about 15 ms per frame, longer than the 10 ms period.
    engine = ProcessEngine(params, config)
    try:
        app.run(engine, params, config)
    finally:
        engine.close()


if __name__ == "__main__":
    multiprocessing.freeze_support()   # needed by the PyInstaller build (child process)
    main()
