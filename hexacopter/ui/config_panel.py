"""User interface for arranging the RTS before and during a run.

Owner: User interface.

Inputs: mass, arm length, inertias, thrust/drag factors, initial position
and velocity, time step for modelling, time step for controlling,
integrator (Euler / RK4), control mode (manual / auto PID).
Buttons: Start, Stop, Reset.
"""
from __future__ import annotations

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import SimulationConfig


class ConfigPanel:
    def __init__(self, on_start, on_stop, on_reset):
        self.on_start, self.on_stop, self.on_reset = on_start, on_stop, on_reset

    def read_values(self) -> tuple[HexacopterParams, SimulationConfig]:
        """Validate the input fields and return them as objects."""
        raise NotImplementedError("UI owner: implement the config panel")
