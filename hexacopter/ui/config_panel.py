"""User interface for arranging the RTS before and during a run.

Owner: User interface.

Inputs: mass, arm length, inertias, thrust/drag factors, initial position
and velocity, time step for modelling, time step for controlling,
integrator (Euler / RK4), control mode (manual / auto PID), PID target position.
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
    # Target of the automatic (PID) mode (SimulationConfig.target_position)
    Field("tx", "Target x", "m", _CONFIG.target_position[0], -1000.0, 1000.0),
    Field("ty", "Target y", "m", _CONFIG.target_position[1], -1000.0, 1000.0),
    Field("tz", "Target z", "m", _CONFIG.target_position[2], 0.0, 1000.0),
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
    if field.name in ("z0", "tz") and value < 0:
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
                     target_position=(values["tx"], values["ty"], values["tz"]),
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


class PanelLogic:
    """What the Start / Stop / Reset buttons do, without any Ursina code (testable).

    on_start(params, config), on_stop(), on_reset(params, config) are the callbacks.
    `running` locks the input fields; `status` / `status_is_error` feed the status line.
    """

    def __init__(self, on_start, on_stop, on_reset):
        self.on_start, self.on_stop, self.on_reset = on_start, on_stop, on_reset
        self.running = False
        self.status = "Press Start to fly"
        self.status_is_error = False

    def _say(self, text: str, error: bool = False) -> None:
        self.status, self.status_is_error = text, error

    def start(self, texts: dict[str, str]) -> bool:
        if self.running:
            return False
        try:
            params, config = parse_values(texts)
        except ValueError as exc:
            self._say(str(exc), error=True)
            return False
        try:
            self.on_start(params, config)
        except NotImplementedError as exc:  # auto mode before the PID is in the engine
            self._say(f"Auto mode is not available yet: {exc}", error=True)
            return False
        except Exception as exc:
            self._say(f"Could not start: {exc}", error=True)
            return False
        self.running = True
        self._say("Running - Stop to change values")
        return True

    def target_editable(self, control_mode: str) -> bool:
        """The target fields are used only in auto mode, and locked while running."""
        return control_mode == "auto" and not self.running

    def stop(self) -> None:
        if self.running:
            self.on_stop()
            self.running = False
        self._say("Stopped - Start continues, Reset goes back to the initial state")

    def reset(self, texts: dict[str, str]) -> bool:
        try:
            params, config = parse_values(texts)
        except ValueError as exc:
            self._say(str(exc), error=True)
            return False
        self.on_reset(params, config)
        self.running = False
        self._say("Reset - press Start to fly")
        return True


class EngineControls:
    """Callbacks that drive a SimulationEngine (start / stop / reset rules of engine.py).

    start: if the panel values differ from the engine's, begin a new run with them
           (engine.reset), otherwise continue where Stop paused it.
    """

    def __init__(self, engine):
        self.engine = engine

    def start(self, params: HexacopterParams, config: SimulationConfig) -> None:
        if params != self.engine.params or config != self.engine.config:
            self.engine.reset(params, config)
        self.engine.start()

    def stop(self) -> None:
        self.engine.stop()

    def reset(self, params: HexacopterParams, config: SimulationConfig) -> None:
        self.engine.reset(params, config)


# ------------------------------------------------------------------ Ursina panel
PANEL_KEY = "tab"         # opens / closes the panel
RESET_KEY = "r"           # same as the Reset button
ROW = 0.032               # row height [UI units, window height = 1]
# The panel fills the free band between the HUD boxes of app.py: below the
# parameters box (y = 0.28) and above the chase view (y = -0.15) and the table (y = -0.24).
TOP, BOTTOM = 0.275, -0.09
TARGET_FIELDS = ("tx", "ty", "tz")
# Rows of the two columns: a name is one field, a tuple is (label, three fields, unit).
LAYOUT = (
    ("mass", "arm_length", "ixx", "iyy", "izz", "thrust_factor", "drag_factor"),
    (("Initial position", ("x0", "y0", "z0"), "m"),
     ("Initial velocity", ("vx0", "vy0", "vz0"), "m/s"),
     ("Target (auto)", TARGET_FIELDS, "m"),
     "dt_model", "dt_control", "integrator", "control_mode"),
)
HINT_SCALE = 0.65        # text size of the one-line hint
FONT = "VeraMono.ttf"


class ConfigPanel:
    """Settings panel inside the Ursina window. Tab opens and closes it, R resets.

    It sits in the middle band of the screen, between the top HUD boxes and the
    bottom-left table; while it is closed only a one-line hint is shown.
    Create it after Ursina() and before the HUD that must stay on top.
    """

    def __init__(self, on_start, on_stop, on_reset, *, open_at_start: bool = True):
        from ursina import Button, ButtonGroup, Entity, InputField, Text, camera, color

        self.logic = PanelLogic(on_start, on_stop, on_reset)
        self._color = color
        # Created first, so its input() runs before the fields' input(): Tab pressed
        # inside a field then still sees is_typing == True and moves to the next field.
        self._keys = Entity(parent=camera.ui)
        self._keys.input = self._input

        self.root = Entity(parent=camera.ui)
        Entity(parent=self.root, model="quad", color=color.rgba32(0, 0, 0, 185),
               scale=(1.18, TOP - BOTTOM), y=(TOP + BOTTOM) / 2, z=1)
        Text("SETTINGS   (Tab: close,  R: reset,  Enter: leave a field)", parent=self.root,
             font=FONT, position=(-0.57, TOP - 0.008), scale=0.65)

        self.inputs: dict[str, InputField] = {}
        self.groups: dict[str, ButtonGroup] = {}
        for col, rows in enumerate(LAYOUT):
            x0 = -0.57 + col * 0.59
            for row, item in enumerate(rows):
                y = TOP - 0.06 - row * ROW
                if isinstance(item, tuple):               # x, y, z on one row
                    label, names, unit = item
                    self._label(Text, label, x0, y)
                    for i, name in enumerate(names):
                        self._box(InputField, name, x0 + 0.205 + i * 0.08, y, 0.072)
                    self._unit(Text, color, unit, x0 + 0.445, y)
                    continue
                field = FIELD_BY_NAME[item]
                self._label(Text, field.label, x0, y)
                if field.is_choice:
                    self.groups[item] = ButtonGroup(field.choices, default=field.default,
                                                    parent=self.root,
                                                    position=(x0 + 0.27, y + 0.014), scale=0.028)
                else:
                    self._box(InputField, item, x0 + 0.34, y, 0.15)
                    self._unit(Text, color, field.unit, x0 + 0.425, y)
        boxes = list(self.inputs.values())
        for box, following in zip(boxes, boxes[1:]):
            box.next_field = following                    # Tab inside a field: next field

        y = TOP - 0.06 - len(LAYOUT[0]) * ROW - 0.012
        self.buttons = {}
        for i, (name, action) in enumerate((("Start", self.start), ("Stop", self.stop),
                                            ("Reset", self.reset))):
            self.buttons[name] = Button(name, parent=self.root, position=(-0.2 + i * 0.2, y),
                                        scale=(0.16, 0.034), on_click=action)
        self.status_line = Text("", parent=self.root, font=FONT, origin=(0, 0),
                                position=(0, y - 0.037), scale=0.6)
        # Always visible, also while the panel is closed.
        self._hint_box = Entity(parent=camera.ui, model="quad", color=color.rgba32(0, 0, 0, 150),
                                position=(0, 0.33, 1), scale=(0.5, 0.032))
        self.hint = Text("", parent=camera.ui, font=FONT, origin=(0, 0), position=(0, 0.33),
                         scale=HINT_SCALE)
        self.root.enabled = open_at_start
        # Switching manual/auto greys the target fields in or out.
        self.groups["control_mode"].on_value_changed = self._show
        self._show()

    def _label(self, Text, text, x, y):
        Text(text, parent=self.root, font=FONT, position=(x, y), origin=(-0.5, 0), scale=0.62)

    def _unit(self, Text, color, unit, x, y):
        Text(unit, parent=self.root, font=FONT, position=(x, y), origin=(-0.5, 0), scale=0.55,
             color=color.light_gray)

    def _box(self, InputField, name, x, y, width):
        box = InputField(parent=self.root, default_value=default_texts()[name],
                         position=(x, y), scale=(width, 0.027), character_limit=12)
        box.limit_content_to = "0123456789.,-+eE"
        box.text_field.scale *= 0.8                       # text fits the lower box
        box.submit_on = ["enter"]
        box.on_submit = lambda: None                      # Enter just leaves the field
        self.inputs[name] = box

    # --- what the rest of the app needs
    @property
    def is_typing(self) -> bool:
        """True while a text field has the keyboard: flight keys must be ignored then."""
        return self.root.enabled and any(box.active for box in self.inputs.values())

    @property
    def is_open(self) -> bool:
        return self.root.enabled

    def texts(self) -> dict[str, str]:
        values = {name: box.text for name, box in self.inputs.items()}
        values.update({name: group.value for name, group in self.groups.items()})
        return values

    def read_values(self) -> tuple[HexacopterParams, SimulationConfig]:
        """Validate the input fields and return them as objects (ValueError if invalid)."""
        return parse_values(self.texts())

    # --- buttons and keys
    def start(self):
        self.logic.start(self.texts())
        self._show()

    def stop(self):
        self.logic.stop()
        self._show()

    def reset(self):
        self.logic.reset(self.texts())
        self._show()

    def toggle(self):
        for box in self.inputs.values():
            box.active = False
        self.root.enabled = not self.root.enabled
        self._show()

    def _input(self, key):
        if self.is_typing:
            return                                        # keys belong to the text field
        if key == PANEL_KEY:
            self.toggle()
        elif key == RESET_KEY:
            self.reset()

    def _show(self):
        """Lock the fields while running and refresh the status texts."""
        color = self._color
        locked = self.logic.running
        target_ok = self.logic.target_editable(self.groups["control_mode"].value)
        for name, box in self.inputs.items():
            off = locked or (name in TARGET_FIELDS and not target_ok)
            if off:
                box.active = False
            box.text_field.ignore_input = off
            box.disabled = off
            box.color = color.rgba32(60, 60, 60, 255) if off else color.black66
        for group in self.groups.values():
            group.ignore_input = locked
        self.buttons["Start"].disabled = locked
        self.buttons["Stop"].disabled = not locked
        for name, button in self.buttons.items():
            button.color = color.gray if button.disabled else color.azure.tint(-0.2)
        self.status_line.text = self.logic.status
        self.status_line.color = (color.rgb32(255, 120, 120) if self.logic.status_is_error
                                  else color.white)
        state = "RUNNING" if locked else "STOPPED"
        panel = "close" if self.root.enabled else "settings"
        message = "" if self.root.enabled else f"   |   {self.logic.status}"
        self.hint.text = f"[Tab] {panel}   [R] reset   {state}{message}"
        # Monospace font: one character is 0.6 of the line height (0.025 * scale) wide.
        self._hint_box.scale_x = len(self.hint.text) * 0.6 * 0.025 * HINT_SCALE + 0.03
        self.hint.color = (color.rgb32(255, 120, 120) if self.logic.status_is_error
                           and not self.root.enabled else color.white)
