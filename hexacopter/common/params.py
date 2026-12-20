"""Physical parameters of the hexacopter.

TODO(simulator owner): replace every default below with the values from
Ref. [1] (Singh 2018, Table 2 "Parameter values considered for simulation",
p. 34) and cite the source in the report. The numbers below are only
placeholders so the program can run before that is done.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

GRAVITY = 9.81  # [m/s^2]


@dataclass
class HexacopterParams:
    mass: float = 2.0           # m   [kg]                      PLACEHOLDER
    arm_length: float = 0.30    # l   [m]                       PLACEHOLDER
    ixx: float = 0.02           # Ixx [kg*m^2]                  PLACEHOLDER
    iyy: float = 0.02           # Iyy [kg*m^2]                  PLACEHOLDER
    izz: float = 0.04           # Izz [kg*m^2]                  PLACEHOLDER
    thrust_factor: float = 3e-5  # b (or k) [N*s^2]             PLACEHOLDER
    drag_factor: float = 7e-7   # d [N*m*s^2]                   PLACEHOLDER
    rotor_inertia: float = 6e-5  # Jr [kg*m^2]                  PLACEHOLDER
    max_rotor_speed: float = 900.0  # [rad/s]                   PLACEHOLDER
    linear_drag: float = 0.25   # translational drag coefficient PLACEHOLDER

    def as_dict(self) -> dict:
        return asdict(self)

    def hover_rotor_speed(self) -> float:
        """Rotor speed at which the six rotors exactly carry the weight."""
        return (self.mass * GRAVITY / (6.0 * self.thrust_factor)) ** 0.5
