from hexacopter.common.history import StateHistory
from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import SimulationConfig


def test_history_keeps_last_ten():
    history = StateHistory(size=10)
    state = SimulationConfig().initial_state()
    for i in range(15):
        state.time = i * 0.05
        history.push(state)
    items = history.snapshot()
    assert len(items) == 10
    assert items[0].time == 5 * 0.05 and items[-1].time == 14 * 0.05


def test_hover_speed_balances_weight():
    p = HexacopterParams()
    w = p.hover_rotor_speed()
    assert abs(6 * p.thrust_factor * w ** 2 - p.mass * GRAVITY) < 1e-9


def test_initial_state_from_config():
    cfg = SimulationConfig(initial_position=(1, 2, 3), initial_velocity=(0, 0, 1))
    s = cfg.initial_state()
    assert list(s.position) == [1, 2, 3] and list(s.velocity) == [0, 0, 1]
