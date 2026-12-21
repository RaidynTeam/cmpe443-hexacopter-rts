"""Logic of the visualization: geometry, texts, screen timer, fake engine.

None of these modules import Ursina, so the tests run without a window.
"""
import math
import unittest

import numpy as np

from hexacopter.common.history import StateHistory
from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import HexacopterState, SimulationConfig
from hexacopter.visualization import frames, hud
from hexacopter.visualization.fake_engine import FakeEngine, circle_state


def state_at(t, position=(0, 0, 0), velocity=(0, 0, 0), attitude=(0, 0, 0)):
    s = HexacopterState(time=t)
    s.vector[0:3], s.vector[3:6], s.vector[6:9] = position, velocity, attitude
    return s


class FrameTests(unittest.TestCase):
    def test_position_axes(self):
        # forward (x) -> Ursina z, left (y) -> Ursina -x, up (z) -> Ursina y
        self.assertEqual(frames.position_to_ursina((1, 0, 0)), (0, 0, 1))
        self.assertEqual(frames.position_to_ursina((0, 1, 0)), (-1, 0, 0))
        self.assertEqual(frames.position_to_ursina((0, 0, 1)), (0, 1, 0))

    def test_attitude_signs(self):
        yaw, pitch, roll = frames.attitude_to_ursina((0.1, 0.2, 0.3))
        self.assertAlmostEqual(roll, math.degrees(0.1))    # phi > 0: right side down
        self.assertAlmostEqual(pitch, math.degrees(0.2))   # theta > 0: nose down
        self.assertAlmostEqual(yaw, -math.degrees(0.3))    # psi > 0: turn left

    def test_rotor_positions_follow_layout(self):
        rotors = frames.rotor_positions_ursina(1.0)
        # rotor 1 front right, rotor 2 right, rotor 4 rear left, rotor 6 front left
        self.assertGreater(rotors[0][0], 0)
        self.assertGreater(rotors[0][2], 0)
        np.testing.assert_allclose(rotors[1], (1, 0, 0), atol=1e-12)
        self.assertLess(rotors[3][0], 0)
        self.assertLess(rotors[3][2], 0)
        self.assertLess(rotors[5][0], 0)
        self.assertGreater(rotors[5][2], 0)
        for x, _, z in rotors:
            self.assertAlmostEqual(math.hypot(x, z), 1.0)

    def test_snap_keeps_ground_on_whole_tiles(self):
        self.assertEqual(frames.snap(12.4, 5), 10)
        self.assertEqual(frames.snap(12.6, 5), 15)
        self.assertEqual(frames.snap(-7.6, 5), -10)

    def test_wrap_stays_around_the_vehicle(self):
        for centre in (-1234.5, 0.0, 77.0, 98765.0):
            for base in (-500.0, 0.0, 123.0, 399.0):
                value = frames.wrap_around(base, centre, 300.0)
                self.assertGreaterEqual(value, centre - 150.0)
                self.assertLess(value, centre + 150.0)
                # Only whole copies are moved, so the pattern does not change.
                self.assertAlmostEqual(((value - base) / 300.0) % 1.0, 0.0, places=9)

    def test_rotor_visual_rate(self):
        self.assertEqual(frames.rotor_visual_rate(0, 600), 0)
        self.assertEqual(frames.rotor_visual_rate(600, 600), 1440)
        self.assertEqual(frames.rotor_visual_rate(900, 600), 1440)   # clipped
        self.assertEqual(frames.rotor_visual_rate(-5, 600), 0)
        self.assertEqual(frames.rotor_visual_rate(100, 0), 0)


class HudTests(unittest.TestCase):
    def test_table_newest_first_with_fixed_size(self):
        history = [state_at(0.05 * (i + 1), position=(i, 0, 0)) for i in range(3)]
        lines = hud.format_history_table(history).split("\n")
        self.assertEqual(len(lines), 2 + hud.TABLE_ROWS)
        self.assertTrue(lines[2].strip().startswith("0.15"))   # newest first
        self.assertTrue(lines[4].strip().startswith("0.05"))
        self.assertTrue(set(lines[5].split()) == {"-"})        # empty rows are dashes
        widths = {len(line) for line in lines[1:]}
        self.assertEqual(len(widths), 1)                       # columns line up

    def test_table_shows_only_last_ten(self):
        history = [state_at(0.05 * i) for i in range(1, 16)]
        rows = hud.format_history_table(history).split("\n")[2:]
        self.assertEqual(len(rows), 10)
        self.assertTrue(rows[0].strip().startswith("0.75"))
        self.assertTrue(rows[-1].strip().startswith("0.30"))

    def test_table_values(self):
        s = state_at(1.0, position=(1.234, -5.0, 10.0), velocity=(0.5, -0.25, 2.0))
        row = hud.format_history_table([s]).split("\n")[2].split()
        self.assertEqual(row, ["1.00", "1.23", "-5.00", "10.00", "0.50", "-0.25", "2.00"])

    def test_parameters_text(self):
        params = HexacopterParams()
        config = SimulationConfig(integrator="euler", control_mode="auto")
        text = hud.format_parameters(params, config)
        for expected in ("1.535 kg", "0.275 m", "EULER", "AUTO", "2.0 ms", "10.0 ms", "50.0 ms"):
            self.assertIn(expected, text)

    def test_osd_text(self):
        params = HexacopterParams()
        s = state_at(2.0, position=(1, 2, 12.5), velocity=(3, 4, -1),
                     attitude=(math.radians(10), math.radians(-5), math.radians(90)))
        s.rotor_speeds[:] = params.max_rotor_speed
        text = hud.format_osd(s, params)
        self.assertIn("ALT   12.50 m", text)
        self.assertIn("VS  -1.00", text)
        self.assertIn("GS   5.00", text)          # hypot(3, 4)
        self.assertIn("ROLL  +10.0", text)
        self.assertIn("PITCH   -5.0", text)
        self.assertIn("HDG 270.0", text)          # yaw +90 (left) = heading west
        self.assertIn("THRUST 100.0 %", text)

    def test_timing_text(self):
        stats = dict(period=0.0101, jitter=0.0001, execution_time=0.0003,
                     worst_execution_time=0.002, deadline_misses=3, cycles=500, error=None)
        text = hud.format_timing(stats, dict(period=0.05, jitter=0.0, frames=7))
        self.assertIn("10.10 ms", text)
        self.assertIn("misses           3", text)
        self.assertIn("TIMING (screen)", text)


class HudModeAndAlarmTests(unittest.TestCase):
    def test_mode_line_manual(self):
        text = hud.format_mode(SimulationConfig(control_mode="manual", integrator="rk4"))
        self.assertEqual(text, "MODE MANUAL | RK4")
        self.assertNotIn("TARGET", text)

    def test_mode_line_auto_shows_target(self):
        config = SimulationConfig(control_mode="auto", integrator="euler",
                                  target_position=(10.0, -2.5, 5.0))
        self.assertEqual(hud.format_mode(config),
                         "MODE AUTO | EULER | TARGET +10.0 -2.5 +5.0 m")

    def test_mode_line_fits_the_osd_box(self):
        # The OSD box is sized once from the first text, so the longest mode line
        # (targets at the panel limits) must not be wider than the widest OSD line.
        widest = max(len(line) for line in
                     hud.format_osd(HexacopterState(), HexacopterParams()).split("\n"))
        config = SimulationConfig(control_mode="auto", integrator="euler",
                                  target_position=(-1000.0, -1000.0, 1000.0))
        self.assertLessEqual(len(hud.format_mode(config)), widest)

    def test_osd_has_mode_line_only_with_config(self):
        state, params = HexacopterState(), HexacopterParams()
        self.assertEqual(len(hud.format_osd(state, params).split("\n")), 4)
        lines = hud.format_osd(state, params, SimulationConfig()).split("\n")
        self.assertEqual(lines[-1], "MODE MANUAL | RK4")

    def test_miss_percentage(self):
        self.assertEqual(hud.miss_percentage({}), 0.0)                       # before cycle 1
        self.assertEqual(hud.miss_percentage(dict(cycles=0, deadline_misses=0)), 0.0)
        self.assertAlmostEqual(hud.miss_percentage(dict(cycles=1000, deadline_misses=19)), 1.9)

    def test_alarm_above_one_percent(self):
        self.assertFalse(hud.timing_alarm(dict(cycles=1000, deadline_misses=10)))   # exactly 1 %
        self.assertTrue(hud.timing_alarm(dict(cycles=1000, deadline_misses=11)))    # 1.1 %
        self.assertFalse(hud.timing_alarm(dict(cycles=0, deadline_misses=0)))
        self.assertTrue(hud.timing_alarm(dict(cycles=100, deadline_misses=3), limit=2.0))

    def test_timing_text_shows_miss_rate(self):
        text = hud.format_timing(dict(cycles=1000, deadline_misses=19))
        self.assertIn("miss rate     1.90 %", text)
        lines = {line[:9]: line for line in text.split("\n")}
        # the number ends in the same column as the misses and cycles counts
        self.assertEqual(len(lines["miss rate"].removesuffix(" %")), len(lines["cycles   "]))


class ScreenTimerTests(unittest.TestCase):
    def test_releases_on_a_fixed_grid(self):
        timer = hud.ScreenTimer(0.05)
        released = [t for t in np.arange(0.0, 1.0, 0.01) if timer.tick(round(t, 10))]
        np.testing.assert_allclose(released, np.arange(0.0, 1.0, 0.05), atol=1e-9)
        self.assertEqual(timer.frames, 20)

    def test_skips_slots_after_a_long_frame(self):
        timer = hud.ScreenTimer(0.05)
        self.assertTrue(timer.tick(0.0))
        self.assertTrue(timer.tick(0.23))     # late: slots at .05 .. .20 are gone
        self.assertFalse(timer.tick(0.24))
        self.assertTrue(timer.tick(0.25))     # back on the grid
        self.assertAlmostEqual(timer.stats()["period"], 0.02)

    def test_rejects_bad_period(self):
        with self.assertRaises(ValueError):
            hud.ScreenTimer(0)


class FakeEngineTests(unittest.TestCase):
    def setUp(self):
        self.params = HexacopterParams()

    def test_velocity_is_the_derivative_of_position(self):
        h = 1e-5
        for t in (0.0, 1.3, 7.7):
            a, b, s = (circle_state(t - h, self.params), circle_state(t + h, self.params),
                       circle_state(t, self.params))
            np.testing.assert_allclose((b.position - a.position) / (2 * h), s.velocity, atol=1e-5)

    def test_coordinated_left_turn(self):
        s = circle_state(3.0, self.params, radius=20.0, speed=6.0)
        self.assertLess(s.attitude[0], 0)     # left turn: left side down (phi < 0)
        self.assertAlmostEqual(math.tan(-s.attitude[0]), 36 / (20 * GRAVITY))
        heading = math.atan2(s.velocity[1], s.velocity[0])
        self.assertAlmostEqual(math.cos(heading - s.attitude[2]), 1.0)
        self.assertTrue(np.all(s.rotor_speeds > self.params.hover_rotor_speed() * 0.9))
        self.assertTrue(np.all(s.rotor_speeds <= self.params.max_rotor_speed))

    def test_history_every_visualization_period(self):
        engine = FakeEngine(self.params, SimulationConfig())
        self.assertIsInstance(engine.history, StateHistory)
        for _ in range(100):                  # 100 x 10 ms = 1 s
            engine.advance()
        times = [s.time for s in engine.history.snapshot()]
        self.assertEqual(len(times), 10)
        np.testing.assert_allclose(times, np.arange(0.55, 1.01, 0.05), atol=1e-9)
        self.assertAlmostEqual(engine.snapshot().time, 1.0)

    def test_start_stop_reset(self):
        engine = FakeEngine(self.params, SimulationConfig())
        self.addCleanup(engine.stop)
        engine.start()
        import time
        time.sleep(0.15)
        engine.stop()
        stats = engine.timing_stats()
        self.assertGreater(stats["cycles"], 5)
        self.assertGreater(engine.snapshot().time, 0)
        engine.reset(self.params, SimulationConfig())
        self.assertEqual(engine.snapshot().time, 0)
        self.assertEqual(engine.history.snapshot(), [])


if __name__ == "__main__":
    unittest.main()
