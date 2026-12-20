"""Mixer: (thrust, roll, pitch, yaw torques) -> six rotor speeds.

Owner: Simulator. Rotor numbers, arm angles and spin directions are
documented in docs/ROTOR_LAYOUT.md.
"""
from __future__ import annotations

import numpy as np

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import ControlInput
from hexacopter.simulator.model import rotor_forces

# Arm angle of rotors 1..6, measured from forward (x) towards the left (y).
ARM_ANGLES = np.radians([-30.0, -90.0, -150.0, 150.0, 90.0, 30.0])
# Spin direction seen from above: +1 = counter-clockwise, -1 = clockwise.
SPIN = np.array([-1.0, 1.0, -1.0, 1.0, -1.0, 1.0])


def allocation_matrix(params: HexacopterParams) -> np.ndarray:
    """Return the 4x6 matrix A with [U1, U2, U3, U4] = A @ [w1^2 .. w6^2]."""
    b, d, l = params.thrust_factor, params.drag_factor, params.arm_length
    return np.array([
        b * np.ones(6),                # U1: every rotor lifts
        b * l * np.sin(ARM_ANGLES),    # U2: left rotors roll the body to +
        -b * l * np.cos(ARM_ANGLES),   # U3: rear rotors pitch the nose down (+)
        -d * SPIN,                     # U4: reaction torque, opposite to the spin
    ])


def control_to_rotor_speeds(u: ControlInput, params: HexacopterParams) -> np.ndarray:
    """Solve for the six rotor speeds [rad/s], clipped to [0, max_rotor_speed]."""
    wanted = np.array([u.thrust, u.tau_roll, u.tau_pitch, u.tau_yaw])
    # 6 unknowns, 4 equations: the pseudo-inverse picks the smallest solution.
    squared = np.linalg.pinv(allocation_matrix(params)) @ wanted
    squared = np.maximum(squared, 0.0)  # a rotor cannot pull downwards
    return np.minimum(np.sqrt(squared), params.max_rotor_speed)


def rotor_speeds_to_control(rotor_speeds: np.ndarray,
                            params: HexacopterParams) -> ControlInput:
    """Thrust and torques that the rotors really produce (inverse of the mixer).

    Uses the same rotor_forces() as the equations of motion, so a round trip
    U -> w -> U also checks that the mixer matrix agrees with the model.
    """
    return ControlInput(*(float(value) for value in rotor_forces(rotor_speeds, params)))
