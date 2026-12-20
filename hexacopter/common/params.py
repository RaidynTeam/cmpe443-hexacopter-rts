"""Physical parameters of the hexacopter.

Main source, "Du": G.-X. Du, Q. Quan, K.-Y. Cai, "Controllability Analysis and
Degraded Control for a Class of Hexacopters Subject to Rotor Failures",
arXiv:1307.0276, Table I "Hexacopter parameters" (a real prototype).
Values that Table I does not give are derived or assumed, as explained below.
See docs/REFERENCES.md.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

GRAVITY = 9.81  # [m/s^2] standard value (Du Table I uses 9.80)


@dataclass
class HexacopterParams:
    # m [kg]: Du Table I.
    mass: float = 1.535
    # l [m], rotor to centre of mass: Du Table I ("d").
    arm_length: float = 0.275
    # Ixx, Iyy, Izz [kg*m^2]: Du Table I ("Jx", "Jy", "Jz").
    ixx: float = 0.0411
    iyy: float = 0.0478
    izz: float = 0.0599
    # b [N*s^2]: not in Du. Derived from the propeller formula
    # T = CT * rho * n^2 * D^4 with n = w / (2*pi), so b = CT * rho * D^4 / (4*pi^2).
    # Assumed: CT = 0.10, rho = 1.225 kg/m^3, D = 0.254 m (10 inch, the largest
    # common size that fits, because neighbouring rotors are l = 0.275 m apart).
    thrust_factor: float = 1.3e-5
    # d [N*m*s^2]: d = k_mu * b, with the torque-to-thrust ratio k_mu = 0.1 m
    # from Du Table I (the table prints no unit; torque / force is in metres).
    drag_factor: float = 1.3e-6
    # Jr [kg*m^2]: not in Du. Derived as a thin rod, Jr = M * D^2 / 12, with
    # D = 0.254 m and an assumed propeller mass M = 0.010 kg.
    rotor_inertia: float = 5.4e-5
    # [rad/s]: chosen so that the maximum total thrust is about 2 x the weight:
    # sqrt(2) * hover speed = sqrt(2) * 439 = 621. (Du's maximum lift of 6.125 N
    # per rotor would give 2.44 x the weight.)
    max_rotor_speed: float = 621.0
    # kd [N*s/m]: not in Du. Assumed. Linearised air drag kd = 0.5 * rho * Cd * A * v
    # with Cd = 1, frontal area A = 0.04 m^2 and speed v = 10 m/s.
    linear_drag: float = 0.25

    def as_dict(self) -> dict:
        return asdict(self)

    def hover_rotor_speed(self) -> float:
        """Rotor speed [rad/s] at which the six rotors exactly carry the weight."""
        return (self.mass * GRAVITY / (6.0 * self.thrust_factor)) ** 0.5
