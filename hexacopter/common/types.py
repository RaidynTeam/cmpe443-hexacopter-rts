"""Shared data types used by every part of the system.

These classes are the contract between the simulator, the user interface,
the visualization and the controllers. Change them only after the whole team
agrees, because every branch depends on them.

Coordinate convention (Earth frame, E-frame):
    x - north/forward, y - west/left, z - up (altitude, metres).
Angles are in radians: phi = roll, theta = pitch, psi = yaw.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

STATE_SIZE = 12

# Indices into the 12-element state vector.
X, Y, Z = 0, 1, 2            # position in E-frame [m]
VX, VY, VZ = 3, 4, 5         # linear velocity in E-frame [m/s]
PHI, THETA, PSI = 6, 7, 8    # Euler angles roll, pitch, yaw [rad]
P, Q, R = 9, 10, 11          # body angular rates [rad/s]


@dataclass
class HexacopterState:
    """Full rigid-body state at one moment of simulated time."""

    time: float = 0.0
    vector: np.ndarray = field(default_factory=lambda: np.zeros(STATE_SIZE))
    rotor_speeds: np.ndarray = field(default_factory=lambda: np.zeros(6))  # [rad/s]

    @property
    def position(self) -> np.ndarray:
        return self.vector[X:Z + 1]

    @property
    def velocity(self) -> np.ndarray:
        return self.vector[VX:VZ + 1]

    @property
    def attitude(self) -> np.ndarray:
        return self.vector[PHI:PSI + 1]

    @property
    def angular_rates(self) -> np.ndarray:
        return self.vector[P:R + 1]

    def copy(self) -> "HexacopterState":
        return HexacopterState(self.time, self.vector.copy(), self.rotor_speeds.copy())


@dataclass
class PilotCommand:
    """What the pilot asks for, produced from the keyboard.

    All values are normalised to [-1, 1] (throttle to [0, 1]).
    """

    throttle: float = 0.0
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0


@dataclass
class ControlInput:
    """Physical inputs to the model: total thrust and the three body torques.

    U1 = total thrust [N], U2 = roll torque, U3 = pitch torque,
    U4 = yaw torque [N*m]. The mixer turns these into six rotor speeds.
    """

    thrust: float = 0.0
    tau_roll: float = 0.0
    tau_pitch: float = 0.0
    tau_yaw: float = 0.0


@dataclass
class SimulationConfig:
    """Everything the user can set in the user interface before Start."""

    integrator: str = "rk4"             # "euler" or "rk4"
    dt_model: float = 0.002             # time step for modelling [s]
    dt_control: float = 0.01            # time step for controlling [s]
    dt_visualization: float = 0.05      # screen refresh period [s] (20 Hz)
    control_mode: str = "manual"        # "manual" or "auto" (PID bonus)
    initial_position: tuple = (0.0, 0.0, 0.0)
    initial_velocity: tuple = (0.0, 0.0, 0.0)
    initial_attitude: tuple = (0.0, 0.0, 0.0)
    target_position: tuple = (0.0, 0.0, 5.0)  # used only in "auto" mode

    def initial_state(self) -> HexacopterState:
        state = HexacopterState()
        state.vector[X:Z + 1] = self.initial_position
        state.vector[VX:VZ + 1] = self.initial_velocity
        state.vector[PHI:PSI + 1] = self.initial_attitude
        return state
