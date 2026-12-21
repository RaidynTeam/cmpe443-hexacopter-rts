"""User interface for arranging the RTS before and during a run.

Owner: User interface.

Inputs: mass, arm length, inertias, thrust/drag factors, initial position
and velocity, time step for modelling, time step for controlling,
integrator (Euler / RK4), control mode (manual / auto PID).
Buttons: Start, Stop, Reset.

This part has no Ursina import: FIELDS describes every input and parse_values()
turns the typed texts into HexacopterParams and SimulationConfig, or raises
ValueError with a message for the status line. It can be tested without a window.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import isclose, isfinite

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import SimulationConfig

_PARAMS = HexacopterParams()
_CONFIG = SimulationConfig()


@dataclass(frozen=True)
class Field:
    """One input of the panel.

    name:    key in the texts dict (and the attribute it sets)
    label:   text shown in front of the input
    unit:    unit shown after the input ("" if none)
    default: value shown when the panel opens
    low, high: allowed range (numbers) - or choices: allowed words (choice fields)
    """

    name: str
    label: str
    unit: str
    default: float | str
    low: float | None = None
    high: float | None = None
    choices: tuple[str, ...] = ()

    @property
    def is_choice(self) -> bool:
        return bool(self.choices)


FIELDS = (
    # Hexacopter parameters (HexacopterParams)
    Field("mass", "Mass", "kg", _PARAMS.mass, 0.1, 10.0),
    Field("arm_length", "Arm length", "m", _PARAMS.arm_length, 0.05, 2.0),
    Field("ixx", "Inertia Ixx", "kg m^2", _PARAMS.ixx, 1e-4, 1.0),
    Field("iyy", "Inertia Iyy", "kg m^2", _PARAMS.iyy, 1e-4, 1.0),
    Field("izz", "Inertia Izz", "kg m^2", _PARAMS.izz, 1e-4, 1.0),
    Field("thrust_factor", "Thrust factor b", "N s^2", _PARAMS.thrust_factor, 1e-7, 1e-3),
    Field("drag_factor", "Drag factor d", "N m s^2", _PARAMS.drag_factor, 1e-8, 1e-4),
    # Initial state (SimulationConfig.initial_position / initial_velocity)
    Field("x0", "Initial x", "m", _CONFIG.initial_position[0], -1000.0, 1000.0),
    Field("y0", "Initial y", "m", _CONFIG.initial_position[1], -1000.0, 1000.0),
    Field("z0", "Initial z", "m", _CONFIG.initial_position[2], 0.0, 1000.0),
    Field("vx0", "Initial vx", "m/s", _CONFIG.initial_velocity[0], -50.0, 50.0),
    Field("vy0", "Initial vy", "m/s", _CONFIG.initial_velocity[1], -50.0, 50.0),
    Field("vz0", "Initial vz", "m/s", _CONFIG.initial_velocity[2], -50.0, 50.0),
    # Time steps and choices (SimulationConfig)
    Field("dt_model", "Modelling time step", "s", _CONFIG.dt_model, 1e-4, 0.05),
    Field("dt_control", "Controlling time step", "s", _CONFIG.dt_control, 1e-4, 1.0),
    Field("integrator", "Integrator", "", _CONFIG.integrator, choices=("euler", "rk4")),
    Field("control_mode", "Control mode", "", _CONFIG.control_mode, choices=("manual", "auto")),
)
FIELD_BY_NAME = {field.name: field for field in FIELDS}


def default_texts() -> dict[str, str]:
    """The texts the panel shows when it opens: every default, written out."""
    return {f.name: f.default if f.is_choice else f"{f.default:g}" for f in FIELDS}


def _number(field: Field, text: str) -> float:
    """Read one number field. A comma is accepted as decimal point (Turkish keyboard)."""
    cleaned = text.strip().replace(",", ".")
    try:
        value = float(cleaned)
    except ValueError:
        raise ValueError(f"{field.label}: '{text}' is not a number") from None
    if not isfinite(value):
        raise ValueError(f"{field.label}: '{text}' is not a finite number")
    if field.name == "z0" and value < 0:
        raise ValueError(f"{field.label} must not be below the ground (z >= 0), got {value:g}")
    if not field.low <= value <= field.high:
        unit = f" {field.unit}" if field.unit else ""
        raise ValueError(f"{field.label} must be between {field.low:g} and {field.high:g}{unit}, "
                         f"got {value:g}")
    return value


def _choice(field: Field, text: str) -> str:
    value = text.strip().lower()
    if value not in field.choices:
        raise ValueError(f"{field.label} must be one of {', '.join(field.choices)}, got '{text}'")
    return value


def parse_values(texts: dict[str, str]) -> tuple[HexacopterParams, SimulationConfig]:
    """Check the typed texts and turn them into the objects the engine needs.

    A field missing from texts keeps its default. Raises ValueError with one clear
    message (the first problem found). The time step rules are the same as in
    SimulationEngine.reset(), so a config accepted here is accepted by the engine.
    """
    values = {}
    for field in FIELDS:
        text = texts.get(field.name, default_texts()[field.name])
        values[field.name] = _choice(field, text) if field.is_choice else _number(field, text)

    params = replace(_PARAMS, mass=values["mass"], arm_length=values["arm_length"],
                     ixx=values["ixx"], iyy=values["iyy"], izz=values["izz"],
                     thrust_factor=values["thrust_factor"], drag_factor=values["drag_factor"])
    config = replace(_CONFIG,
                     initial_position=(values["x0"], values["y0"], values["z0"]),
                     initial_velocity=(values["vx0"], values["vy0"], values["vz0"]),
                     dt_model=values["dt_model"], dt_control=values["dt_control"],
                     integrator=values["integrator"], control_mode=values["control_mode"])

    # Same rules as SimulationEngine.reset() (hexacopter/simulator/engine.py).
    ratio = config.dt_control / config.dt_model
    if ratio < 1 or not isclose(ratio, round(ratio)):
        raise ValueError(f"Controlling time step ({config.dt_control:g} s) must be a whole "
                         f"multiple of the modelling time step ({config.dt_model:g} s)")
    if config.dt_visualization < config.dt_control:
        raise ValueError(f"Controlling time step ({config.dt_control:g} s) must not be longer "
                         f"than the screen period ({config.dt_visualization:g} s)")

    # The rotors must be able to carry the weight, or the vehicle can never take off.
    if params.hover_rotor_speed() >= params.max_rotor_speed:
        raise ValueError(f"The rotors cannot lift this vehicle: hovering needs "
                         f"{params.hover_rotor_speed():.0f} rad/s, the maximum is "
                         f"{params.max_rotor_speed:.0f} rad/s (lower the mass or raise b)")
    return params, config


class ConfigPanel:
    def __init__(self, on_start, on_stop, on_reset):
        self.on_start, self.on_stop, self.on_reset = on_start, on_stop, on_reset

    def read_values(self) -> tuple[HexacopterParams, SimulationConfig]:
        """Validate the input fields and return them as objects."""
        raise NotImplementedError("UI owner: implement the config panel")
