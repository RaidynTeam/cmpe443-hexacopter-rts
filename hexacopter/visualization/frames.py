"""Pure geometry for the visualization. No Ursina import, so it can be unit-tested.

E-frame (our simulator, see hexacopter/common/types.py):
    x forward/north, y left/west, z up. Right-handed.
Ursina world frame:
    x right, y up, z forward. Left-handed.

So a point (x, y, z) in the E-frame is (-y, z, x) in Ursina.

Angles. Checked with an Ursina window (rotation of +30 deg about each axis):
    rotation_x > 0  -> the nose goes down   = pitch theta > 0
    rotation_y > 0  -> the nose turns right = yaw psi < 0 (psi > 0 turns left)
    rotation_z > 0  -> the right side goes down = roll phi > 0 (left side up)
The simulator uses the Z-Y-X order (yaw, then pitch, then roll). The app keeps that
order by nesting three entities: yaw pivot -> pitch pivot -> roll pivot.
"""
from __future__ import annotations

import math

# Rotor arm angles from body x towards body y [deg], rotors 1..6 (docs/ROTOR_LAYOUT.md).
ROTOR_ARM_ANGLES_DEG = (-30.0, -90.0, -150.0, 150.0, 90.0, 30.0)
# Spin seen from above: +1 = counter-clockwise, -1 = clockwise (docs/ROTOR_LAYOUT.md).
ROTOR_SPIN = (-1, +1, -1, +1, -1, +1)


def position_to_ursina(position) -> tuple[float, float, float]:
    """E-frame position [m] -> Ursina world position."""
    x, y, z = (float(v) for v in position)
    return (-y, z, x)


def attitude_to_ursina(attitude) -> tuple[float, float, float]:
    """(phi, theta, psi) [rad] -> (yaw_deg, pitch_deg, roll_deg) for the Ursina pivots.

    yaw goes to rotation_y, pitch to rotation_x, roll to rotation_z.
    """
    phi, theta, psi = (float(v) for v in attitude)
    return (-math.degrees(psi), math.degrees(theta), math.degrees(phi))


def rotor_positions_ursina(arm_length: float) -> list[tuple[float, float, float]]:
    """Rotor centres in the vehicle's local Ursina frame (x right, y up, z forward)."""
    result = []
    for angle in ROTOR_ARM_ANGLES_DEG:
        a = math.radians(angle)
        body_x, body_y = arm_length * math.cos(a), arm_length * math.sin(a)
        result.append((-body_y, 0.0, body_x))
    return result


def snap(value: float, tile: float) -> float:
    """Nearest multiple of tile. Moving the ground in whole tiles keeps its pattern still."""
    return round(value / tile) * tile


def wrap_around(base: float, centre: float, extent: float) -> float:
    """Copy of base that lies in [centre - extent/2, centre + extent/2).

    Clouds use it: a cloud that falls behind the vehicle comes back in front,
    so the sky never runs out however far the vehicle flies.
    """
    return centre + (base - centre + extent / 2.0) % extent - extent / 2.0


def rotor_visual_rate(rotor_speed: float, max_rotor_speed: float,
                      max_visual_deg_per_s: float = 1440.0) -> float:
    """Spin rate for the drawing [deg/s].

    Real rotors turn at about 440 rad/s (70 turns per second). Drawn at that rate a
    20 Hz screen would show them standing still or turning backwards (aliasing), so
    the drawing turns proportionally slower: 4 turns per second at full speed.
    """
    if max_rotor_speed <= 0:
        return 0.0
    ratio = min(max(rotor_speed / max_rotor_speed, 0.0), 1.0)
    return ratio * max_visual_deg_per_s
