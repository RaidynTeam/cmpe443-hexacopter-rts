"""Hexacopter equations of motion (Newton-Euler, 6 DOF).

Owner: Simulator (see docs/WORK_SPLIT.md).
Sources: Ref. [1] ch. 3, Ref. [2] sec. 2-3, Ref. [3] sec. 2-4, Ref. [4] sec. 2.
"""
from __future__ import annotations

import numpy as np

from hexacopter.common.params import HexacopterParams


def state_derivative(x: np.ndarray, rotor_speeds: np.ndarray,
                     params: HexacopterParams) -> np.ndarray:
    """Return dx/dt for the 12-element state vector.

    x            -- state vector, layout in hexacopter.common.types
    rotor_speeds -- six rotor angular speeds [rad/s], numbered as in Ref. [3]
    Must be a pure function (no side effects) so Euler and RK4 can call it
    several times per step.
    """
    raise NotImplementedError("Simulator owner: implement the 6-DOF model")
