"""PID tests: one loop, the position controller, closed loop and the engine in auto mode."""
import math
import time
import unittest
from importlib.util import find_spec

import numpy as np

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import ControlInput, SimulationConfig
from hexacopter.control.manual import MAX_TILT
from hexacopter.control.pid import PID, PositionController
from hexacopter.simulator.engine import SimulationEngine

HAS_SIMULATOR = find_spec("hexacopter.simulator.step") is not None
DT = 0.01   # the engine's dt_control


class PIDTests(unittest.TestCase):
    def test_p_term(self):
        self.assertAlmostEqual(PID(2, 0, 0).update(3, DT), 6)

    def test_i_term_adds_up(self):
        pid = PID(0, 1, 0)
        self.assertAlmostEqual(pid.update(2, .1), .2)
        self.assertAlmostEqual(pid.update(2, .1), .4)

    def test_d_term_from_error_or_given_rate(self):
        pid = PID(0, 0, 1)
        self.assertEqual(pid.update(0, .1), 0)        # first call: no rate yet
        self.assertAlmostEqual(pid.update(1, .1), 10)  # (1 - 0) / 0.1
        self.assertAlmostEqual(pid.update(1, .1, rate=-3), -3)

    def test_output_limit(self):
        pid = PID(10, 0, 0, limit=2)
        self.assertEqual(pid.update(5, DT), 2)
        self.assertEqual(pid.update(-5, DT), -2)

    def test_anti_windup(self):
        pid = PID(0, 1, 0, limit=1)
        for _ in range(100):
            self.assertEqual(pid.update(10, .1), 1)
        self.assertAlmostEqual(pid._integral, 1)       # frozen at the limit, not 100
        self.assertAlmostEqual(pid.update(-1, .1), .9)  # reacts at once when the error turns

    def test_reset(self):
        pid = PID(0, 1, 1)
        pid.update(5, .1)
        pid.reset()
        self.assertEqual(pid.update(0, .1), 0)

    def test_invalid_input(self):
        for args in ((-1, 0, 0), (math.nan, 0, 0), (1, 0, 0, 0), (1, 0, 0, math.inf)):
            with self.assertRaises(ValueError):
                PID(*args)
        for error, dt in ((1, 0), (1, -DT), (math.nan, DT)):
            with self.assertRaises(ValueError):
                PID(1, 0, 0).update(error, dt)


class PositionControllerTests(unittest.TestCase):
    def setUp(self):
        self.p = HexacopterParams()

    def state(self, position=(0, 0, 5), yaw=0.0):
        return SimulationConfig(initial_position=position,
                                initial_attitude=(0, 0, yaw)).initial_state()

    def test_hover_at_target(self):
        u = PositionController(self.p).compute(self.state(), (0, 0, 5), DT)
        self.assertAlmostEqual(u.thrust, self.p.mass * GRAVITY)
        self.assertEqual((u.tau_roll, u.tau_pitch, u.tau_yaw), (0, 0, 0))

    def test_tilt_direction(self):
        # Target ahead (+x): nose down = positive pitch torque.
        # Target to the left (+y): negative roll torque (positive roll flies right).
        u = PositionController(self.p).compute(self.state(), (5, 0, 5), DT)
        self.assertGreater(u.tau_pitch, 0)
        u = PositionController(self.p).compute(self.state(), (0, 5, 5), DT)
        self.assertLess(u.tau_roll, 0)

    def test_yaw_hold_turns_the_short_way(self):
        pid = PositionController(self.p, yaw_target=.5)
        self.assertGreater(pid.compute(self.state(), (0, 0, 5), DT).tau_yaw, 0)
        # Target just left of +180 deg, yaw just right of -180 deg: 0.2 rad, not 6.08.
        pid.reset(yaw_target=math.pi - .1)
        u = pid.compute(self.state(yaw=-math.pi + .1), (0, 0, 5), DT)
        self.assertLess(u.tau_yaw, 0)

    def test_reset_clears_integrators(self):
        pid = PositionController(self.p)
        for _ in range(50):
            pid.compute(self.state(position=(0, 0, 4)), (0, 0, 5), DT)
        pid.reset()
        for loop in (pid.height, pid.roll, pid.pitch, pid.yaw):
            self.assertEqual(loop._integral, 0)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            PositionController(HexacopterParams(max_rotor_speed=300))   # cannot lift off
        pid = PositionController(self.p)
        for target in ((0, 0, -1), (0, math.nan, 5)):
            with self.assertRaises(ValueError):
                pid.compute(self.state(), target, DT)


def fly(target, seconds, method="rk4"):
    """Closed loop with the real simulator, as in the engine: control every 10 ms, 5 model steps."""
    from hexacopter.simulator.step import simulate_step
    params = HexacopterParams()
    state = SimulationConfig().initial_state()     # on the ground at the origin
    pid = PositionController(params)
    errors, tilts = [], []
    for _ in range(round(seconds / DT)):
        control = pid.compute(state, target, DT)
        for _ in range(5):
            state = simulate_step(state, control, params, .002, method)
        errors.append(float(np.linalg.norm(state.position - np.array(target))))
        tilts.append(max(abs(state.attitude[0]), abs(state.attitude[1])))
    return np.array(errors), np.array(tilts)


@unittest.skipUnless(HAS_SIMULATOR, "needs the simulator (PR #1)")
class ClosedLoopTests(unittest.TestCase):
    def test_climb_to_5_m(self):
        errors, _ = fly((0, 0, 5), 15)
        # Measured: inside 0.1 m for good after 2.64 s.
        self.assertTrue(np.all(errors[round(4 / DT):] < .1))

    def test_fly_to_5_minus3_4(self):
        for method in ("rk4", "euler"):
            errors, tilts = fly((5, -3, 4), 15, method)
            # Measured: inside 0.2 m for good after 4.81 s, largest tilt 13.3 deg.
            self.assertTrue(np.all(errors[round(7 / DT):] < .2), method)
            self.assertLess(tilts.max(), MAX_TILT, method)


@unittest.skipUnless(HAS_SIMULATOR, "needs the simulator (PR #1)")
class EngineAutoTests(unittest.TestCase):
    def setUp(self):
        self.config = SimulationConfig(control_mode="auto", target_position=(0., 0., 5.))
        self.engine = SimulationEngine(HexacopterParams(), self.config)
        self.addCleanup(self.engine.stop)

    def test_real_thread_reaches_target(self):
        self.engine.start()
        limit = time.perf_counter() + 15
        while self.engine.snapshot().time < 4.5:
            self.assertIsNone(self.engine.timing_stats()["error"])
            self.assertLess(time.perf_counter(), limit, "engine too slow")
            time.sleep(.02)
        self.engine.stop()
        state, stats = self.engine.snapshot(), self.engine.timing_stats()
        self.assertLess(np.linalg.norm(state.position - [0, 0, 5]), .1)
        self.assertIsNone(stats["error"])
        self.assertGreater(stats["cycles"], 400)

    def test_reset_builds_a_new_controller(self):
        first = self.engine._pid
        self.engine.reset(HexacopterParams(), self.config)
        self.assertIsNot(self.engine._pid, first)
        manual = SimulationConfig()
        self.engine.reset(HexacopterParams(), manual)
        self.assertIsNone(self.engine._pid)

    def test_yaw_held_at_start(self):
        config = SimulationConfig(control_mode="auto", initial_attitude=(0, 0, .7))
        engine = SimulationEngine(HexacopterParams(), config)
        self.addCleanup(engine.stop)
        engine.start()
        engine.stop()
        self.assertAlmostEqual(engine._pid.yaw_target, .7, places=3)

    def test_unknown_mode(self):
        with self.assertRaises(ValueError):
            self.engine.reset(HexacopterParams(), SimulationConfig(control_mode="pid"))


if __name__ == "__main__":
    unittest.main()
