"""Mixer: (thrust, roll, pitch, yaw torques) -> six rotor speeds.

Owner: Simulator. Rotor geometry: six arms 60 degrees apart, alternating
spin directions, as in Ref. [3] Fig. 1.
"""
from __future__ import annotations

import numpy as np

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import ControlInput


def control_to_rotor_speeds(u: ControlInput, params: HexacopterParams) -> np.ndarray:
    """Solve for the six rotor speeds [rad/s], clipped to [0, max_rotor_speed]."""
    raise NotImplementedError("Simulator owner: implement the hexacopter mixer")
