"""A stand-in for SimulationEngine that flies a circle, for developing the window.

It has the methods the visualization uses (start, stop, reset, snapshot, history,
timing_stats, set_pilot_command, params, config), so app.run() cannot tell it
from the real engine. The state comes from a formula, not from the simulator:

    position  x = R cos(w t), y = R sin(w t), z = h + a sin(2 w t)
    heading   psi = w t + pi/2           (nose along the velocity, turning left)
    roll      phi = -atan(v^2 / (R g))   (coordinated turn: bank into the circle)
    pitch     theta = small constant     (nose down to fly forward)
"""
from __future__ import annotations

import math
from threading import Event, Lock, Thread
from time import perf_counter

from hexacopter.common.history import StateHistory
from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import HexacopterState, PilotCommand, SimulationConfig


def circle_state(t: float, params: HexacopterParams, radius: float = 20.0,
                 altitude: float = 10.0, speed: float = 6.0) -> HexacopterState:
    """State on the circle at time t [s]."""
    w = speed / radius                       # angular rate around the centre [rad/s]
    a = w * t
    bob = 0.5                                # altitude change [m]
    state = HexacopterState(time=t)
    v = state.vector
    v[0:3] = (radius * math.cos(a), radius * math.sin(a), altitude + bob * math.sin(2 * a))
    v[3:6] = (-speed * math.sin(a), speed * math.cos(a), 2 * w * bob * math.cos(2 * a))
    phi = -math.atan(speed ** 2 / (radius * GRAVITY))
    theta = math.radians(4.0)
    v[6:9] = (phi, theta, a + math.pi / 2)
    v[9:12] = (0.0, 0.0, w)
    # Thrust must carry the weight and the turn: T = m g / (cos phi cos theta).
    hover = params.hover_rotor_speed() / math.sqrt(math.cos(phi) * math.cos(theta))
    wobble = (0.04 * math.sin(3 * t + i) for i in range(6))
    state.rotor_speeds[:] = [min(hover * (1 + d), params.max_rotor_speed) for d in wobble]
    return state


class FakeEngine:
    def __init__(self, params: HexacopterParams, config: SimulationConfig):
        self.history = StateHistory(size=10)
        self._lock = Lock()
        self._stop = Event()
        self._thread = None
        self.reset(params, config)

    def reset(self, params, config):
        self.stop()
        with self._lock:
            self.params, self.config = params, config
            self._state = circle_state(0.0, params)
            self._command = PilotCommand()
            self._sim_time = 0.0
            self._frame = 1
            self.history.clear()
            self._stats = dict(period=0.0, jitter=0.0, execution_time=0.0,
                               worst_execution_time=0.0, deadline_misses=0,
                               cycles=0, error=None)

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = Thread(target=self._run, name="FakeHMC", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join()
            self._thread = None

    def set_pilot_command(self, command: PilotCommand):
        with self._lock:
            self._command = command

    def snapshot(self) -> HexacopterState:
        with self._lock:
            return self._state.copy()

    def timing_stats(self) -> dict:
        with self._lock:
            return self._stats.copy()

    def advance(self):
        """One control period: move the time on and record history every dt_visualization."""
        cfg = self.config
        start = perf_counter()
        with self._lock:
            self._sim_time += cfg.dt_control
            self._state = circle_state(self._sim_time, self.params)
            if self._sim_time + 1e-10 >= self._frame * cfg.dt_visualization:
                self.history.push(self._state)
                self._frame += 1
        return perf_counter() - start

    def _run(self):
        period = self.config.dt_control
        origin = perf_counter()
        previous = None
        index = 0
        while not self._stop.is_set():
            release = origin + index * period
            if self._stop.wait(max(0.0, release - perf_counter())):
                break
            now = perf_counter()
            execution = self.advance()
            actual = now - previous if previous is not None else period
            previous = now
            index += 1
            with self._lock:
                s = self._stats
                s.update(period=actual, jitter=actual - period, execution_time=execution,
                         worst_execution_time=max(s["worst_execution_time"], execution))
                s["cycles"] += 1
