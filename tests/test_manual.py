"""Tests for manual (keyboard) control."""
import pytest

from hexacopter.common.types import PilotCommand
from hexacopter.control.manual import keys_to_command


# --- keys_to_command ---


def test_no_keys_gives_hold_throttle_and_zero_axes():
    cmd = keys_to_command({}, PilotCommand(throttle=0.9))
    assert cmd.throttle == 0.5
    assert (cmd.roll, cmd.pitch, cmd.yaw) == (0.0, 0.0, 0.0)


@pytest.mark.parametrize("keys, throttle", [
    ({"space": 1}, 1.0),
    ({"shift": 1}, 0.0),
    ({"space": 1, "left shift": 1}, 0.5),
    ({"space": 0, "shift": 0}, 0.5),
])
def test_throttle_only_while_held(keys, throttle):
    assert keys_to_command(keys, PilotCommand()).throttle == throttle


@pytest.mark.parametrize("key, field, value", [
    ("w", "pitch", 1.0), ("s", "pitch", -1.0),
    ("d", "roll", 1.0), ("a", "roll", -1.0),
    ("q", "yaw", 1.0), ("e", "yaw", -1.0),
])
def test_each_axis_key(key, field, value):
    cmd = keys_to_command({key: 1}, PilotCommand())
    assert getattr(cmd, field) == value


def test_opposite_keys_cancel():
    cmd = keys_to_command({"w": 1, "s": 1, "a": 1, "d": 1}, PilotCommand())
    assert cmd.pitch == 0.0 and cmd.roll == 0.0


def test_released_key_returns_to_zero():
    held = keys_to_command({"d": 1, "space": 1}, PilotCommand())
    released = keys_to_command({"d": 0, "space": 0}, held)
    assert (held.roll, held.throttle) == (1.0, 1.0)
    assert (released.roll, released.throttle) == (0.0, 0.5)

