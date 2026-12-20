"""Automatic controller (BONUS +10%): PID as in Ref. [3] sec. 4 / Ref. [4] sec. 4.

Owner: Integration / real-time core.
"""
from __future__ import annotations

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import ControlInput, HexacopterState


class PID:
    def __init__(self, kp: float, ki: float, kd: float, limit: float | None = None):
        self.kp, self.ki, self.kd, self.limit = kp, ki, kd, limit

    def update(self, error: float, dt: float) -> float:
        raise NotImplementedError

    def reset(self) -> None:
        raise NotImplementedError


class PositionController:
    """Altitude + attitude (and optionally x/y position) PID cascade."""

    def __init__(self, params: HexacopterParams):
        self.params = params

    def compute(self, state: HexacopterState, target: tuple, dt: float) -> ControlInput:
        raise NotImplementedError
