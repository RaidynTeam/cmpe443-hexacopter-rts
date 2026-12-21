"""Tests for the config panel logic (no Ursina window needed)."""
import pytest

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import SimulationConfig
from hexacopter.simulator.engine import SimulationEngine
from hexacopter.ui.config_panel import FIELDS, default_texts, parse_values


def texts_with(**changes):
    texts = default_texts()
    texts.update(changes)
    return texts


def test_every_required_field_is_there():
    names = [f.name for f in FIELDS]
    assert names == ["mass", "arm_length", "ixx", "iyy", "izz", "thrust_factor", "drag_factor",
                     "x0", "y0", "z0", "vx0", "vy0", "vz0", "dt_model", "dt_control",
                     "integrator", "control_mode"]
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

