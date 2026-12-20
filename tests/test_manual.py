"""Tests for manual (keyboard) control."""
import math
from collections import defaultdict

import pytest

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import PHI, VZ, Z, PilotCommand, SimulationConfig
from hexacopter.control.manual import (MAX_CLIMB_RATE, MAX_TILT, command_to_control,
                                       keys_to_command)
from hexacopter.simulator.step import simulate_step


def fly(state, params, command, seconds):
    """Run the real simulator with a fixed command: 10 ms control, 5 model steps of 2 ms."""
    control = None
    for _ in range(round(seconds / 0.01)):
        control = command_to_control(command, state, params)
        for _ in range(5):
            state = simulate_step(state, control, params, 0.002, "rk4")
    return state, control


# --- keys_to_command ---


def test_no_keys_gives_hold_throttle_and_zero_axes():
    cmd = keys_to_command({}, PilotCommand(throttle=0.9))
    assert cmd.throttle == 0.5
    assert (cmd.roll, cmd.pitch, cmd.yaw) == (0.0, 0.0, 0.0)


@pytest.mark.parametrize("keys, throttle", [
    ({"space": 1}, 1.0),
    ({"shift": 1}, 0.0),
    ({"space": 1, "left shift": 1}, 0.5),
    ({"space": 0, "shift": 0}, 0.5),
])
def test_throttle_only_while_held(keys, throttle):
    assert keys_to_command(keys, PilotCommand()).throttle == throttle


@pytest.mark.parametrize("key, field, value", [
    ("w", "pitch", 1.0), ("s", "pitch", -1.0),
    ("d", "roll", 1.0), ("a", "roll", -1.0),
    ("q", "yaw", 1.0), ("e", "yaw", -1.0),
])
def test_each_axis_key(key, field, value):
    cmd = keys_to_command({key: 1}, PilotCommand())
    assert getattr(cmd, field) == value


def test_opposite_keys_cancel():
    cmd = keys_to_command({"w": 1, "s": 1, "a": 1, "d": 1}, PilotCommand())
    assert cmd.pitch == 0.0 and cmd.roll == 0.0


def test_released_key_returns_to_zero():
    held = keys_to_command({"d": 1, "space": 1}, PilotCommand())
    released = keys_to_command({"d": 0, "space": 0}, held)
    assert (held.roll, held.throttle) == (1.0, 1.0)
    assert (released.roll, released.throttle) == (0.0, 0.5)


def test_call_like_visualization_app():
    """app.py calls keys_to_command(held_keys, previous) with no dt, once per 0.05 s frame."""
    held_keys = defaultdict(lambda: 0)  # Ursina's held_keys is a defaultdict like this
    held_keys["space"] = 1
    held_keys["w"] = 1
    cmd = None
    for _ in range(3):
        cmd = keys_to_command(held_keys, cmd or PilotCommand())
    assert (cmd.throttle, cmd.pitch) == (1.0, 1.0)
    assert keys_to_command({}, cmd, dt=0.01).throttle == 0.5  # dt still accepted


@pytest.mark.parametrize("shift_name", ["shift", "left shift", "right shift"])
def test_every_ursina_shift_name_means_descend(shift_name):
    assert keys_to_command({shift_name: 1}, PilotCommand()).throttle == 0.0


# --- command_to_control: thrust (vertical speed loop) ---


def test_hold_at_altitude_gives_weight_and_no_torque():
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0)).initial_state()
    u = command_to_control(PilotCommand(throttle=0.5), state, params)
    assert u.thrust == pytest.approx(params.mass * GRAVITY)
    assert (u.tau_roll, u.tau_pitch, u.tau_yaw) == (0.0, 0.0, 0.0)


def test_climb_and_descend_commands_change_thrust():
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0)).initial_state()
    weight = params.mass * GRAVITY
    assert command_to_control(PilotCommand(throttle=1.0), state, params).thrust > weight
    assert command_to_control(PilotCommand(throttle=0.0), state, params).thrust < weight


def test_thrust_stays_within_limits():
    params = HexacopterParams()
    maximum = 6 * params.thrust_factor * params.max_rotor_speed ** 2
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0),
                             initial_velocity=(0.0, 0.0, -20.0)).initial_state()
    assert command_to_control(PilotCommand(throttle=1.0), state, params).thrust == pytest.approx(maximum)
    state.vector[VZ] = 20.0
    assert command_to_control(PilotCommand(throttle=0.0), state, params).thrust == 0.0


def test_motors_idle_on_the_ground_unless_climbing():
    params = HexacopterParams()
    state = SimulationConfig().initial_state()  # z = 0
    assert command_to_control(PilotCommand(throttle=0.5), state, params).thrust == 0.0
    assert command_to_control(PilotCommand(throttle=0.0), state, params).thrust == 0.0
    assert command_to_control(PilotCommand(throttle=1.0), state, params).thrust > 0.0


def test_tilt_compensation_keeps_vertical_thrust():
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0),
                             initial_attitude=(math.radians(20), 0.0, 0.0)).initial_state()
    u = command_to_control(PilotCommand(throttle=0.5), state, params)
    assert u.thrust * math.cos(math.radians(20)) == pytest.approx(params.mass * GRAVITY)


def test_closed_loop_climb_then_hold():
    """Hold Space for 2 s from 3 m, then release and watch the altitude for 3 s."""
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0)).initial_state()
    state, _ = fly(state, params, PilotCommand(throttle=1.0), 2.0)
    # 2 s at 2 m/s would be 4 m; the loop needs ~0.25 s to reach the speed and
    # air drag keeps it slightly below 2 m/s, so it climbs about 3.4 m.
    assert state.vector[Z] - 3.0 == pytest.approx(3.4, abs=0.3)
    assert state.vector[VZ] == pytest.approx(MAX_CLIMB_RATE, abs=0.15)
    released_at = state.vector[Z]
    state, _ = fly(state, params, PilotCommand(throttle=0.5), 0.5)
    stopped_at = state.vector[Z]
    assert 0.0 < stopped_at - released_at < 0.5  # it coasts up about vz / K_VZ = 0.5 m
    heights = []
    for _ in range(25):  # the next 2.5 s
        state, _ = fly(state, params, PilotCommand(throttle=0.5), 0.1)
        heights.append(state.vector[Z])
    assert max(heights) - min(heights) < 0.2
    assert abs(state.vector[VZ]) < 0.05


def test_closed_loop_descend_lands_and_idles():
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0)).initial_state()
    state, _ = fly(state, params, PilotCommand(throttle=0.0), 1.0)
    assert state.vector[VZ] == pytest.approx(-MAX_CLIMB_RATE, abs=0.15)
    state, control = fly(state, params, PilotCommand(throttle=0.0), 2.0)
    assert state.vector[Z] == 0.0 and control.thrust == 0.0
    state, control = fly(state, params, PilotCommand(throttle=0.5), 1.0)  # Shift released
    assert state.vector[Z] == 0.0 and control.thrust == 0.0


# --- command_to_control: angle mode ---


def test_command_signs_give_torque_signs():
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 3.0)).initial_state()
    u = command_to_control(PilotCommand(throttle=0.5, roll=1, pitch=1, yaw=1), state, params)
    assert u.tau_roll > 0 and u.tau_pitch > 0 and u.tau_yaw > 0
    u = command_to_control(PilotCommand(throttle=0.5, roll=-1, pitch=-1, yaw=-1), state, params)
    assert u.tau_roll < 0 and u.tau_pitch < 0 and u.tau_yaw < 0


def test_closed_loop_roll_settles_and_returns():
    """Hold roll for 1 s, then release for 1 s, with the real simulator."""
    params = HexacopterParams()
    state = SimulationConfig(initial_position=(0.0, 0.0, 10.0)).initial_state()
    peak = 0.0
    for k in range(200):  # 10 ms control steps
        cmd = PilotCommand(throttle=0.5, roll=1.0 if k < 100 else 0.0)
        state, _ = fly(state, params, cmd, 0.01)
        if k < 100:
            peak = max(peak, state.vector[PHI])
        if k == 99:
            assert state.vector[PHI] == pytest.approx(MAX_TILT, abs=math.radians(1.0))
    assert peak < MAX_TILT + math.radians(2.0)          # no big overshoot
    assert abs(state.vector[PHI]) < math.radians(1.0)   # back to level
    assert state.position[2] == pytest.approx(10.0, abs=0.05)  # altitude held
