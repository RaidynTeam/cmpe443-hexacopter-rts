"""Tests for the config panel logic (no Ursina window needed)."""
from dataclasses import replace

import pytest

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import ControlInput, SimulationConfig
from hexacopter.simulator.engine import SimulationEngine
from hexacopter.simulator.step import simulate_step
from hexacopter.ui.config_panel import (FIELDS, LAYOUT, EngineControls, PanelLogic,
                                        default_texts, parse_values)


def texts_with(**changes):
    texts = default_texts()
    texts.update(changes)
    return texts


def test_every_required_field_is_there():
    names = [f.name for f in FIELDS]
    assert names == ["mass", "arm_length", "ixx", "iyy", "izz", "thrust_factor", "drag_factor",
                     "x0", "y0", "z0", "vx0", "vy0", "vz0", "tx", "ty", "tz",
                     "dt_model", "dt_control", "integrator", "control_mode"]
    for f in FIELDS:
        assert f.is_choice or f.low <= f.default <= f.high


def test_defaults_parse_back_to_the_defaults():
    params, config = parse_values(default_texts())
    assert params == HexacopterParams()
    assert config == SimulationConfig()


def test_missing_fields_keep_their_defaults():
    params, config = parse_values({"mass": "2.0"})
    assert params.mass == 2.0
    assert params.arm_length == HexacopterParams().arm_length
    assert config == SimulationConfig()


def test_target_position_default_and_values():
    assert parse_values(default_texts())[1].target_position == (0.0, 0.0, 5.0)
    config = parse_values(texts_with(tx="10", ty="-3,5", tz="0", control_mode="auto"))[1]
    assert config.target_position == (10.0, -3.5, 0.0)


def test_layout_shows_every_field_once():
    names = []
    for column in LAYOUT:
        for item in column:
            names += list(item[1]) if isinstance(item, tuple) else [item]
    assert sorted(names) == sorted(f.name for f in FIELDS)


def test_values_are_read_into_the_objects():
    params, config = parse_values(texts_with(
        mass=" 2,5 ", z0="3", vx0="-1.5", dt_model="0.001", dt_control="0.02",
        integrator="Euler", control_mode="AUTO"))
    assert params.mass == 2.5                      # comma accepted, spaces ignored
    assert config.initial_position == (0.0, 0.0, 3.0)
    assert config.initial_velocity == (-1.5, 0.0, 0.0)
    assert (config.dt_model, config.dt_control) == (0.001, 0.02)
    assert (config.integrator, config.control_mode) == ("euler", "auto")


@pytest.mark.parametrize("changes, message", [
    ({"mass": "abc"}, "Mass: 'abc' is not a number"),
    ({"mass": ""}, "Mass: '' is not a number"),
    ({"ixx": "nan"}, "Inertia Ixx: 'nan' is not a finite number"),
    ({"mass": "-1"}, "Mass must be between 0.1 and 10 kg, got -1"),
    ({"arm_length": "0"}, "Arm length must be between 0.05 and 2 m, got 0"),
    ({"dt_model": "0"}, "Modelling time step must be between 0.0001 and 0.05 s, got 0"),
    ({"dt_control": "-0.01"}, "Controlling time step must be between 0.0001 and 1 s, got -0.01"),
    ({"z0": "-2"}, "Initial z must not be below the ground (z >= 0), got -2"),
    ({"tz": "-1"}, "Target z must not be below the ground (z >= 0), got -1"),
    ({"tx": "inf"}, "Target x: 'inf' is not a finite number"),
    ({"ty": "2000"}, "Target y must be between -1000 and 1000 m, got 2000"),
    ({"dt_control": "0.005", "dt_model": "0.002"},
     "Controlling time step (0.005 s) must be a whole multiple of the modelling time step (0.002 s)"),
    ({"dt_control": "0.001", "dt_model": "0.002"},
     "Controlling time step (0.001 s) must be a whole multiple of the modelling time step (0.002 s)"),
    ({"dt_control": "0.1", "dt_model": "0.002"},
     "Controlling time step (0.1 s) must not be longer than the screen period (0.05 s)"),
    ({"integrator": "rk2"}, "Integrator must be one of euler, rk4, got 'rk2'"),
    ({"control_mode": "pid"}, "Control mode must be one of manual, auto, got 'pid'"),
    ({"mass": "5"}, "The rotors cannot lift this vehicle"),
])
def test_invalid_input_gives_its_message(changes, message):
    with pytest.raises(ValueError) as error:
        parse_values(texts_with(**changes))
    assert str(error.value).startswith(message)


@pytest.mark.parametrize("dt_model, dt_control", [
    ("0.002", "0.01"), ("0.001", "0.003"), ("0.002", "0.005"), ("0.01", "0.01"),
    ("0.002", "0.05"), ("0.002", "0.06"), ("0.0001", "0.0007"),
])
def test_same_time_step_rules_as_the_engine(dt_model, dt_control):
    """parse_values accepts a time step pair exactly when SimulationEngine.reset() does."""
    try:
        params, config = parse_values(texts_with(dt_model=dt_model, dt_control=dt_control))
        panel_ok = True
    except ValueError:
        panel_ok = False
        params = HexacopterParams()
        config = SimulationConfig(dt_model=float(dt_model), dt_control=float(dt_control))
    engine = SimulationEngine(HexacopterParams(), SimulationConfig())
    try:
        engine.reset(params, config)
        engine_ok = True
    except ValueError:
        engine_ok = False
    assert panel_ok == engine_ok


# --- PanelLogic: what Start / Stop / Reset do ---

class Recorder:
    def __init__(self, fail_start=None):
        self.calls = []
        self.fail_start = fail_start

    def start(self, params, config):
        if self.fail_start:
            raise self.fail_start
        self.calls.append(("start", params.mass))

    def stop(self):
        self.calls.append(("stop",))

    def reset(self, params, config):
        self.calls.append(("reset", params.mass))


def make_logic(**kwargs):
    rec = Recorder(**kwargs)
    return PanelLogic(rec.start, rec.stop, rec.reset), rec


def test_start_with_valid_values_calls_on_start_and_locks():
    logic, rec = make_logic()
    assert logic.start(texts_with(mass="2"))
    assert rec.calls == [("start", 2.0)] and logic.running and not logic.status_is_error
    assert not logic.start(texts_with(mass="2"))        # second Start while running: ignored
    assert rec.calls == [("start", 2.0)]


def test_invalid_values_do_not_start():
    logic, rec = make_logic()
    assert not logic.start(texts_with(mass="-1"))
    assert rec.calls == [] and not logic.running
    assert logic.status_is_error and logic.status.startswith("Mass must be between")


def test_engine_refusing_to_start_is_shown():
    logic, rec = make_logic(fail_start=NotImplementedError("Automatic control is scheduled for phase 3"))
    assert not logic.start(texts_with(control_mode="auto"))
    assert not logic.running
    assert logic.status == "Auto mode is not available yet: Automatic control is scheduled for phase 3"


def test_other_engine_errors_are_shown_too():
    logic, rec = make_logic(fail_start=ValueError("dt_control must be a whole multiple of dt_model"))
    assert not logic.start(default_texts())
    assert logic.status == "Could not start: dt_control must be a whole multiple of dt_model"
    assert logic.status_is_error and not logic.running


def test_target_fields_only_in_auto_mode_and_not_while_running():
    logic, rec = make_logic()
    assert not logic.target_editable("manual")
    assert logic.target_editable("auto")
    logic.start(texts_with(control_mode="auto"))
    assert logic.running and not logic.target_editable("auto")


def test_stop_unlocks_and_reset_uses_the_fields():
    logic, rec = make_logic()
    logic.start(default_texts())
    logic.stop()
    assert not logic.running and rec.calls[-1] == ("stop",)
    assert logic.reset(texts_with(mass="1.2"))
    assert rec.calls[-1] == ("reset", 1.2) and not logic.running
    assert not logic.reset(texts_with(dt_model="0"))   # invalid: no reset
    assert rec.calls[-1] == ("reset", 1.2) and logic.status_is_error


# --- EngineControls: the callbacks the window gives to the panel ---


def hover(cmd, state, params):
    return ControlInput(thrust=params.mass * GRAVITY)


def test_engine_controls_resume_or_restart():
    engine = SimulationEngine(HexacopterParams(), SimulationConfig(), controller=hover,
                              step=simulate_step)
    controls = EngineControls(engine)
    try:
        for _ in range(10):
            engine._advance(hover)                       # 0.1 s of flight, no thread
        params, config = parse_values(default_texts())
        controls.start(params, config)                   # same values: continue
        controls.stop()
        assert engine.snapshot().time >= 0.1 - 1e-9
        heavier = replace(params, mass=2.0)
        controls.start(heavier, config)                  # new values: new run from t = 0
        controls.stop()
        assert engine.params.mass == 2.0
        assert engine.snapshot().time < 0.1
        controls.reset(params, config)
        assert engine.snapshot().time == 0.0 and engine.params.mass == params.mass
    finally:
        engine.stop()
