"""Entry point: python main.py

Wires the parts together. Owner: Integration / real-time core.
"""
from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import SimulationConfig
from hexacopter.simulator.engine import SimulationEngine
from hexacopter.visualization import app


def main() -> None:
    params = HexacopterParams()
    config = SimulationConfig()
    engine = SimulationEngine(params, config)
    app.run(engine, params, config)


if __name__ == "__main__":
    main()
