"""Real-time simulation engine: the periodic task that advances the model.

Owner: Integration / real-time core.

Runs in its own thread. Every dt_control it reads the latest pilot command
(or the PID output in auto mode), turns it into rotor speeds, and integrates
the model in dt_model sub-steps. It publishes a copy of the state for the
visualization, which reads it every dt_visualization (0.05 s).
It also measures period jitter and deadline misses for the report.
"""
from __future__ import annotations

import threading

from hexacopter.common.history import StateHistory
from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import HexacopterState, PilotCommand, SimulationConfig


class SimulationEngine:
    def __init__(self, params: HexacopterParams, config: SimulationConfig):
        self.params = params
        self.config = config
        self.history = StateHistory(size=10)
        self._lock = threading.Lock()
        self._state = config.initial_state()
        self._command = PilotCommand()

    # --- called by the user interface -----------------------------------
    def start(self) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def reset(self, params: HexacopterParams, config: SimulationConfig) -> None:
        raise NotImplementedError

    def set_pilot_command(self, command: PilotCommand) -> None:
        with self._lock:
            self._command = command

    # --- called by the visualization -------------------------------------
    def snapshot(self) -> HexacopterState:
        with self._lock:
            return self._state.copy()

    def timing_stats(self) -> dict:
        """Period, jitter, worst execution time, deadline misses."""
        raise NotImplementedError
