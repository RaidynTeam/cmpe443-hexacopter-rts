import numpy as np
import pytest

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import (P, PHI, PSI, Q, R, STATE_SIZE, THETA, VX, VY, VZ, Z,
                                     ControlInput, HexacopterState)
from hexacopter.simulator.mixer import control_to_rotor_speeds, rotor_speeds_to_control
from hexacopter.simulator.model import state_derivative
from hexacopter.simulator.step import simulate_step
from scripts.compare_integrators import error_table, print_table


def fly(state, control, params, dt, duration, method):
    for _ in range(round(duration / dt)):
        state = simulate_step(state, control, params, dt, method)
    return state


def state_at(height):
    state = HexacopterState()
    state.vector[Z] = height
    return state


# --- equations of motion ---------------------------------------------------

def test_hover_has_no_acceleration():
    params = HexacopterParams()
    level = np.zeros(STATE_SIZE)
    rotors = np.full(6, params.hover_rotor_speed())

    dx = state_derivative(level, rotors, params)

    assert np.allclose(dx[VX:VZ + 1], 0.0, atol=1e-9)
    assert np.allclose(dx[P:R + 1], 0.0, atol=1e-9)


def test_rotors_off_is_free_fall():
    dx = state_derivative(np.zeros(STATE_SIZE), np.zeros(6), HexacopterParams())

    assert np.isclose(dx[VZ], -GRAVITY)
    assert np.allclose(dx[[VX, VY, P, Q, R]], 0.0)


def test_small_roll_torque_gives_positive_p_dot():
    params = HexacopterParams()
    hover = params.hover_rotor_speed()
    # Left rotors (4, 5, 6) a little faster, right rotors (1, 2, 3) slower.
    rotors = np.array([hover - 1, hover - 1, hover - 1, hover + 1, hover + 1, hover + 1])

    dx = state_derivative(np.zeros(STATE_SIZE), rotors, params)

    assert dx[P] > 0.0
    assert np.isclose(dx[Q], 0.0, atol=1e-9)


# --- parameters and mixer --------------------------------------------------

def test_max_thrust_is_about_twice_the_weight():
    params = HexacopterParams()
    max_thrust = 6 * params.thrust_factor * params.max_rotor_speed ** 2
    assert max_thrust / (params.mass * GRAVITY) == pytest.approx(2.0, abs=0.05)


@pytest.mark.parametrize("torques", [(0, 0, 0), (0.2, 0, 0), (0, -0.2, 0),
                                     (0, 0, 0.1), (0.1, 0.2, -0.1)])
def test_mixer_round_trip(torques):
    params = HexacopterParams()
    wanted = ControlInput(params.mass * GRAVITY, *torques)

    result = rotor_speeds_to_control(control_to_rotor_speeds(wanted, params), params)

    assert result.thrust == pytest.approx(wanted.thrust)
    assert result.tau_roll == pytest.approx(wanted.tau_roll, abs=1e-9)
    assert result.tau_pitch == pytest.approx(wanted.tau_pitch, abs=1e-9)
    assert result.tau_yaw == pytest.approx(wanted.tau_yaw, abs=1e-9)


def test_mixer_respects_rotor_limits():
    params = HexacopterParams()
    for control in (ControlInput(thrust=1000.0), ControlInput(thrust=-5.0),
                    ControlInput(thrust=1.0, tau_roll=5.0)):
        speeds = control_to_rotor_speeds(control, params)
        assert np.all(speeds >= 0.0) and np.all(speeds <= params.max_rotor_speed)


# --- simulate_step ---------------------------------------------------------

@pytest.mark.parametrize("method", ["euler", "rk4"])
def test_hover_stays_still_for_5_seconds(method):
    params = HexacopterParams()
    start = state_at(5.0)
    hover = ControlInput(thrust=params.mass * GRAVITY)

    end = fly(start, hover, params, 0.002, 5.0, method)

    assert np.linalg.norm(end.position - start.position) < 1e-3
    assert end.time == pytest.approx(5.0)
    assert np.allclose(end.rotor_speeds, params.hover_rotor_speed())
    assert start.time == 0.0 and start.position[2] == 5.0  # input not changed


def test_free_fall_without_drag():
    params = HexacopterParams(linear_drag=0.0)
    dt, duration = 0.002, 1.0
    exact = 100.0 - GRAVITY * duration ** 2 / 2

    rk4 = fly(state_at(100.0), ControlInput(), params, dt, duration, "rk4")
    euler = fly(state_at(100.0), ControlInput(), params, dt, duration, "euler")

    assert rk4.position[2] == pytest.approx(exact, abs=1e-9)
    # Euler uses the old velocity in each step, so it ends g*t*dt/2 too high.
    assert euler.position[2] - exact == pytest.approx(GRAVITY * duration * dt / 2)


@pytest.mark.parametrize("method", ["euler", "rk4"])
def test_rotors_off_on_the_ground_stays_at_zero(method):
    state = state_at(0.0)
    for _ in range(500):
        state = simulate_step(state, ControlInput(), HexacopterParams(), 0.002, method)
        assert np.all(state.vector == 0.0)


def test_landing_stops_the_vehicle():
    state = state_at(0.5)
    state.vector[VX] = 1.0
    state.vector[P] = 0.1

    end = fly(state, ControlInput(), HexacopterParams(), 0.002, 1.0, "rk4")

    assert end.position[2] == 0.0
    assert np.all(end.velocity == 0.0) and np.all(end.angular_rates == 0.0)


def test_tilted_landing_comes_to_rest_level():
    state = state_at(0.5)
    state.vector[[PHI, THETA, PSI]] = 0.2, -0.1, 0.7

    end = fly(state, ControlInput(), HexacopterParams(), 0.002, 1.0, "rk4")

    assert end.position[2] == 0.0
    assert end.vector[PHI] == 0.0 and end.vector[THETA] == 0.0
    assert end.vector[PSI] == pytest.approx(0.7)  # the heading is kept


def test_lifts_off_from_the_ground():
    params = HexacopterParams()
    control = ControlInput(thrust=1.2 * params.mass * GRAVITY)
    assert fly(state_at(0.0), control, params, 0.002, 1.0, "rk4").position[2] > 0.5


# --- Euler against RK4 (about 10 s because of the dt = 1e-5 reference) ------

def test_rk4_is_more_accurate_than_euler():
    rows = error_table()
    print_table(rows)  # visible with: pytest -s

    for _, euler, rk4 in rows:
        assert rk4 < euler / 1000
    # Euler is a first-order method: a 20 times larger dt gives about 20 times more error.
    assert rows[-1][1] / rows[0][1] == pytest.approx(20.0, rel=0.1)
