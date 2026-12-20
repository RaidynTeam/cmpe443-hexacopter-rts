"""Hexacopter equations of motion (Newton-Euler, 6 DOF).

Owner: Simulator (see docs/WORK_SPLIT.md).
Sources: Ref. [1] ch. 3, Ref. [2] sec. 2-3, Ref. [3] sec. 2-4, Ref. [4] sec. 2.

Equation numbers in the comments ("LN eq. ...") are from D.-K. Le, T.-K. Nam,
"A study on the modeling of a hexacopter", J. Korean Soc. of Marine
Engineering 39(10), 2015, doi:10.5916/jkosme.2015.39.10.1023.

Rotor layout seen from above (x forward, y left, z up):

        6   1           rotors 1, 3, 5 spin clockwise
      5   +   2         rotors 2, 4, 6 spin counter-clockwise
        4   3
"""
from __future__ import annotations

import numpy as np

from hexacopter.common.params import GRAVITY, HexacopterParams


def rotor_forces(rotor_speeds: np.ndarray,
                 params: HexacopterParams) -> tuple[float, float, float, float]:
    """Return total thrust U1 [N] and body torques U2, U3, U4 [N*m]."""
    l = params.arm_length
    squared = np.asarray(rotor_speeds, dtype=float) ** 2
    t1, t2, t3, t4, t5, t6 = params.thrust_factor * squared  # T_i = b * w_i^2
    d1, d2, d3, d4, d5, d6 = params.drag_factor * squared    # D_i = d * w_i^2

    # Total thrust, along the body z axis (LN eq. 17).
    u1 = t1 + t2 + t3 + t4 + t5 + t6
    # Roll torque: left rotors (4, 5, 6) push the left side up (LN eq. 18).
    u2 = l * (-t2 + t5 + 0.5 * (-t1 - t3 + t4 + t6))
    # Pitch torque: rear rotors (3, 4) push the nose down (LN eq. 19).
    u3 = l * np.sqrt(3.0) / 2.0 * (-t1 + t3 + t4 - t6)
    # Yaw torque: the air pushes each rotor against its spin, so clockwise
    # rotors turn the body counter-clockwise (+). LN eq. 21 has the opposite
    # sign, which does not agree with its own Omega (LN eq. 22).
    u4 = d1 - d2 + d3 - d4 + d5 - d6
    return u1, u2, u3, u4


def state_derivative(x: np.ndarray, rotor_speeds: np.ndarray,
                     params: HexacopterParams) -> np.ndarray:
    """Return dx/dt for the 12-element state vector.

    x            -- state vector, layout in hexacopter.common.types
    rotor_speeds -- six rotor angular speeds [rad/s], numbered as in the
                    drawing at the top of this file
    Must be a pure function (no side effects) so Euler and RK4 can call it
    several times per step.
    """
    _, _, _, vx, vy, vz, phi, theta, psi, p, q, r = x
    m, kd = params.mass, params.linear_drag
    ixx, iyy, izz, jr = params.ixx, params.iyy, params.izz, params.rotor_inertia

    u1, u2, u3, u4 = rotor_forces(rotor_speeds, params)

    # Net rotor speed, counter-clockwise positive (LN eq. 22).
    w1, w2, w3, w4, w5, w6 = rotor_speeds
    omega = -w1 + w2 - w3 + w4 - w5 + w6

    sin_phi, cos_phi = np.sin(phi), np.cos(phi)
    sin_theta, cos_theta = np.sin(theta), np.cos(theta)
    sin_psi, cos_psi = np.sin(psi), np.cos(psi)

    # Translation in the E-frame: tilted thrust + gravity (LN eq. 25),
    # plus linear air drag, which is our addition to that equation.
    ax = (cos_phi * sin_theta * cos_psi + sin_phi * sin_psi) * u1 / m - kd * vx / m
    ay = (cos_phi * sin_theta * sin_psi - sin_phi * cos_psi) * u1 / m - kd * vy / m
    az = cos_phi * cos_theta * u1 / m - GRAVITY - kd * vz / m

    # Euler angle rates from body rates (LN eq. 5 and 6; the sign of the
    # q*sin(phi)/cos(theta) term there is a misprint, it must be +).
    # Not defined at theta = +-90 degrees, where cos(theta) = 0.
    phi_dot = p + (q * sin_phi + r * cos_phi) * np.tan(theta)
    theta_dot = q * cos_phi - r * sin_phi
    psi_dot = (q * sin_phi + r * cos_phi) / cos_theta

    # Rotation in the body frame (LN eq. 29):
    # inertia coupling + rotor gyroscopic effect + rotor torque.
    p_dot = ((iyy - izz) * q * r - jr * q * omega + u2) / ixx
    q_dot = ((izz - ixx) * p * r + jr * p * omega + u3) / iyy
    r_dot = ((ixx - iyy) * p * q + u4) / izz

    return np.array([vx, vy, vz, ax, ay, az,
                     phi_dot, theta_dot, psi_dot, p_dot, q_dot, r_dot])
