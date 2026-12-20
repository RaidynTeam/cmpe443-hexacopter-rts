"""Phase 1 tests. The last test uses PR #1 when available."""
import time
import unittest
from importlib.util import find_spec

from hexacopter.common.params import HexacopterParams, GRAVITY
from hexacopter.common.types import PilotCommand, SimulationConfig, ControlInput
from hexacopter.simulator.engine import SimulationEngine


def hover(cmd, state, params):
    return ControlInput(thrust=params.mass * GRAVITY)


def tick(state, control, params, dt, method):
    state.time += dt
    return state


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.p = HexacopterParams()
        self.c = SimulationConfig(initial_position=(0., 0., 5.))
        self.e = SimulationEngine(self.p, self.c, controller=hover, step=tick)
        self.addCleanup(self.e.stop)

    def test_free_fall_and_hover_stub(self):
        from main import vertical_step
        for method in ("euler", "rk4"):
            self.c.integrator = method
            engine = SimulationEngine(self.p, self.c, step=vertical_step)
            for _ in range(50):
                engine._advance(hover)
            self.assertAlmostEqual(engine.snapshot().position[2], 5)
            for _ in range(50):
                engine._advance(lambda *_: ControlInput())
            state = engine.snapshot()
            self.assertAlmostEqual(state.velocity[2], -.5 * GRAVITY)
            offset = self.c.dt_model if method == "euler" else 0
            self.assertAlmostEqual(state.position[2], 5 - .25 * GRAVITY * (.5 - offset))

    def test_substeps_and_history(self):
        calls = []
        def record(state, control, params, dt, method):
            calls.append((dt, method))
            return tick(state, control, params, dt, method)
        self.e._step = record
        for _ in range(60):
            self.e._advance(hover)
        self.assertEqual(calls, [(0.002, "rk4")] * 300)
        frames = self.e.history.snapshot()
        self.assertEqual(len(frames), 10)
        for i, frame in enumerate(frames):
            self.assertAlmostEqual(frame.time, .15 + i * .05)

    def test_copies(self):
        cmd = PilotCommand(throttle=.4)
        self.e.set_pilot_command(cmd)
        cmd.throttle = 0
        self.e.snapshot().vector[2] = 100
        def inspect(command, state, params):
            self.assertEqual(command.throttle, .4)
            self.assertEqual(state.position[2], 5)
            return hover(command, state, params)
        self.e._advance(inspect)

    def test_invalid_period(self):
        for value in (0, -1, .003, float("nan")):
            with self.assertRaises(ValueError):
                self.e.reset(self.p, SimulationConfig(dt_model=value))

    def test_restart_and_reset(self):
        for _ in range(2):
            before = self.e.snapshot().time
            self.e.start()
            self.e.start()
            self.wait_for(lambda: self.e.snapshot().time > before + .05)
            self.e.stop()
            t = self.e.snapshot().time
            time.sleep(.02)
            self.assertEqual(self.e.snapshot().time, t)
        self.assertGreater(self.e.timing_stats()["worst_execution_time"], 0)
        self.e.reset(self.p, SimulationConfig())
        self.assertEqual(self.e.snapshot().position[2], 0)
        self.assertEqual(self.e.history.snapshot(), [])
        self.assertEqual(self.e.timing_stats()["cycles"], 0)

    def wait_for(self, condition):
        limit = time.perf_counter() + 2
        while not condition():
            self.assertLess(time.perf_counter(), limit, self.e.timing_stats())
            time.sleep(.002)

    def test_deadline(self):
        def slow(*args):
            time.sleep(.025)
            return hover(*args)
        self.e._controller = slow
        self.e.start()
        self.wait_for(lambda: self.e.timing_stats()["deadline_misses"] > 0)

    def test_worker_error(self):
        def fail(*args):
            raise ValueError("bad command")
        self.e._controller = fail
        self.e.start()
        self.wait_for(lambda: self.e.timing_stats()["error"])
        self.assertIn("bad command", self.e.timing_stats()["error"])

    @unittest.skipUnless(find_spec("hexacopter.simulator.step"), "Requires simulator PR #1")
    def test_roll_pulse_matches_reference(self):
        """Check substep ordering against the simulator's standalone pulse demo."""
        import numpy as np
        from hexacopter.simulator.step import simulate_step
        from scripts.hover_demo import DT, PULSE_START, PULSE_END, PULSE_TORQUE, STEPS

        engine = SimulationEngine(self.p, self.c, step=simulate_step)
        reference = self.c.initial_state()
        weight = self.p.mass * GRAVITY
        for i in range(STEPS):
            torque = PULSE_TORQUE if PULSE_START <= i < PULSE_END else 0.
            control = ControlInput(thrust=weight, tau_roll=torque)
            reference = simulate_step(reference, control, self.p, DT, "rk4")
            if i % 5 == 0:
                engine.set_pilot_command(PilotCommand(roll=torque / PULSE_TORQUE))
                engine._advance(lambda cmd, *_: ControlInput(
                    thrust=weight, tau_roll=cmd.roll * PULSE_TORQUE))
            if (i + 1) % 25 == 0:
                frame = engine.history.snapshot()[-1]
                self.assertAlmostEqual(frame.time, reference.time)
                np.testing.assert_allclose(frame.vector, reference.vector, atol=1e-10)

    @unittest.skipUnless(find_spec("hexacopter.simulator.step"), "Requires simulator PR #1")
    def test_simulator_hover(self):
        from hexacopter.simulator.step import simulate_step
        for method in ("euler", "rk4"):
            self.c.integrator = method
            engine = SimulationEngine(self.p, self.c, step=simulate_step)
            for _ in range(500):
                engine._advance(hover)
            state = engine.snapshot()
            self.assertAlmostEqual(state.time, 5.)
            for actual, expected in zip(state.vector, self.c.initial_state().vector):
                self.assertAlmostEqual(actual, expected, places=5)
