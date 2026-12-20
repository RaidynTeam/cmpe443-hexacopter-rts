"""Manual control: keyboard keys -> PilotCommand -> ControlInput.

Owner: User interface.

Key map (also goes into the user guide):
    W / S          pitch forward / back
    A / D          roll left / right
    Q / E          yaw left / right
    Space / Shift  climb / descend (hold); neither: hold altitude

Throttle meaning (PilotCommand.throttle, altitude-hold):
    1.0  climb at MAX_CLIMB_RATE        (Space held)
    0.5  hold the current altitude      (neither or both held)
    0.0  descend at MAX_CLIMB_RATE      (Shift held)

Sign convention (docs/ROTOR_LAYOUT.md, E-frame x forward, y left, z up):
    pitch > 0  nose down, the vehicle moves forward (+x)  -> W gives +1
    roll  > 0  left side up, the vehicle moves right (-y) -> D gives +1
    yaw   > 0  turn left (counter-clockwise from above)   -> Q gives +1
"""
from __future__ import annotations

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import ControlInput, HexacopterState, PilotCommand

# Key names as Ursina's held_keys uses them.
THROTTLE_UP_KEYS = ("space",)
THROTTLE_DOWN_KEYS = ("shift", "left shift", "right shift")


def _held(held_keys: dict, names) -> bool:
    """True if any of the named keys is held. Missing keys count as not held."""
    return any(held_keys.get(name, 0) for name in names)


def _axis_names(held_keys: dict, positive, negative) -> float:
    """+1 if only a positive key is held, -1 if only a negative one, else 0."""
    return float(_held(held_keys, positive)) - float(_held(held_keys, negative))


def _axis(held_keys: dict, positive: str, negative: str) -> float:
    """The same for one key on each side."""
    return _axis_names(held_keys, (positive,), (negative,))


def keys_to_command(held_keys: dict, previous: PilotCommand) -> PilotCommand:
    """Build a PilotCommand from the keys held at this moment.

    held_keys: key name -> 0/1, like Ursina's held_keys.
    previous:  the command of the last call (not used).
    Every value depends only on the keys held now, and goes back when they are released:
    throttle 1.0 (Space), 0.0 (Shift), 0.5 (neither or both); roll, pitch, yaw -1, 0, +1.
    """
    throttle = 0.5 + 0.5 * _axis_names(held_keys, THROTTLE_UP_KEYS, THROTTLE_DOWN_KEYS)
    return PilotCommand(
        throttle=throttle,
        roll=_axis(held_keys, "d", "a"),
        pitch=_axis(held_keys, "w", "s"),
        yaw=_axis(held_keys, "q", "e"),
    )


def command_to_control(cmd: PilotCommand, state: HexacopterState,
                       params: HexacopterParams) -> ControlInput:
    """Turn the pilot's normalised command into thrust and torques."""
    raise NotImplementedError("UI owner: implement manual command scaling")
