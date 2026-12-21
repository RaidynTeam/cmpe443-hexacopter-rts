"""ProcessEngine: the same contract as SimulationEngine, with the engine in a child process."""
import multiprocessing as mp
import time
import unittest

import numpy as np

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import HexacopterState, PilotCommand, SimulationConfig
from hexacopter.simulator.engine import SimulationEngine
from hexacopter.simulator.process_engine import FRAME, HISTORY_AT, SharedBlock, ProcessEngine


def run_until(engine, sim_time, wall_limit=15):
    engine.start()
    limit = time.perf_counter() + wall_limit
    while engine.snapshot().time < sim_time:
        if engine.timing_stats()["error"]:
            raise RuntimeError(engine.timing_stats()["error"])
        if time.perf_counter() > limit:
            raise TimeoutError("engine too slow")
        time.sleep(.02)
    engine.stop()


class SharedBlockTests(unittest.TestCase):
    """The memory layout, without a second process."""

    def test_frame_round_trip(self):
        block = SharedBlock(mp.get_context("spawn"))
        state = HexacopterState(1.25, np.arange(12.), np.arange(6.) + 100)
        with block.lock:
            block._put_frame(HISTORY_AT + FRAME, state)
            back = block._get_frame(HISTORY_AT + FRAME)
        self.assertEqual(back.time, 1.25)
        np.testing.assert_array_equal(back.vector, state.vector)
        np.testing.assert_array_equal(back.rotor_speeds, state.rotor_speeds)

    def test_command_round_trip(self):
        block = SharedBlock(mp.get_context("spawn"))
        block.set_command(PilotCommand(throttle=.7, roll=-1, pitch=.5, yaw=.25))
        self.assertEqual(block.command(), PilotCommand(.7, -1, .5, .25))


class ProcessEngineTests(unittest.TestCase):
    def setUp(self):
        self.params = HexacopterParams()
        self.config = SimulationConfig(initial_position=(0., 0., 5.))   # manual mode
        self.engine = ProcessEngine(self.params, self.config)
        self.addCleanup(self.engine.close)

    def test_same_api_and_initial_state(self):
        for name in ("start", "stop", "reset", "set_pilot_command", "snapshot", "timing_stats"):
            self.assertTrue(callable(getattr(self.engine, name)))
        state = self.engine.snapshot()
        np.testing.assert_array_equal(state.vector, self.config.initial_state().vector)
        self.assertEqual(self.engine.history.snapshot(), [])
        reference = SimulationEngine(self.params, self.config).timing_stats()
        self.assertEqual(self.engine.timing_stats(), reference)
        self.assertEqual((self.engine.params, self.engine.config), (self.params, self.config))

    def test_errors_from_the_child_are_raised_here(self):
        with self.assertRaisesRegex(ValueError, "whole multiple"):
            self.engine.reset(self.params, SimulationConfig(dt_model=.003))
        self.assertEqual(self.engine.config, self.config)   # unchanged after the error

    def test_pilot_command_reaches_the_child(self):
        self.engine.set_pilot_command(PilotCommand(throttle=1.))   # full climb
        run_until(self.engine, 1.)
        state = self.engine.snapshot()
        self.assertGreater(state.position[2], 5.5)
        self.assertGreater(state.velocity[2], 1.)
        self.assertEqual(len(self.engine.history.snapshot()), 10)
        rows = self.engine.history.snapshot()
        self.assertTrue(all(a.time < b.time for a, b in zip(rows, rows[1:])))

    def test_stop_start_continues_and_reset_restarts(self):
        run_until(self.engine, .3)
        paused = self.engine.snapshot().time
        time.sleep(.2)
        self.assertEqual(self.engine.snapshot().time, paused)   # stopped: no progress
        run_until(self.engine, paused + .3)
        self.engine.reset(self.params, self.config)
        self.assertEqual(self.engine.snapshot().time, 0)
        self.assertEqual(self.engine.timing_stats()["cycles"], 0)

    def test_release_log(self):
        self.engine.release_log = []
        run_until(self.engine, .5)
        log = self.engine.release_log
        self.assertGreaterEqual(len(log), 50)
        self.assertEqual(len(log[0]), 6)                        # index, release, start, end, late, skipped
        self.assertEqual([row[0] for row in log[:3]], [0, 1, 2])

    def test_auto_mode_in_the_child(self):
        config = SimulationConfig(control_mode="auto", target_position=(0., 0., 5.))
        self.engine.reset(self.params, config)
        run_until(self.engine, 4.5)
        state, stats = self.engine.snapshot(), self.engine.timing_stats()
        self.assertLess(np.linalg.norm(state.position - [0, 0, 5]), .1)
        self.assertIsNone(stats["error"])
        self.assertGreater(stats["cycles"], 400)

    def test_close_ends_the_process(self):
        self.engine.close()
        self.assertFalse(self.engine._process.is_alive())
        with self.assertRaises(RuntimeError):
            self.engine.start()


if __name__ == "__main__":
    unittest.main()
