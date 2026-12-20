"""Manual control: keyboard keys -> PilotCommand -> ControlInput.

Owner: User interface.

Suggested key map (final map goes into the user guide):
    W/S  pitch forward/back      A/D  roll left/right
    Q/E  yaw left/right          Space / Shift  throttle up/down
"""
from __future__ import annotations

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import ControlInput, HexacopterState, PilotCommand


def keys_to_command(held_keys: dict, previous: PilotCommand) -> PilotCommand:
    """Build a PilotCommand from the keys held at this moment."""
    raise NotImplementedError("UI owner: implement the keyboard mapping")


def command_to_control(cmd: PilotCommand, state: HexacopterState,
                       params: HexacopterParams) -> ControlInput:
    """Turn the pilot's normalised command into thrust and torques."""
    raise NotImplementedError("UI owner: implement manual command scaling")
