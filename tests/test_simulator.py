import numpy as np

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import P, Q, R, STATE_SIZE, VX, VY, VZ
from hexacopter.simulator.model import state_derivative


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
