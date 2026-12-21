"""Periodic simulation worker. All times are in seconds."""
from copy import deepcopy
from math import isclose, isfinite
from threading import Event, Lock, RLock, Thread
from time import perf_counter, sleep

from hexacopter.common.history import StateHistory
from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import HexacopterState, PilotCommand, SimulationConfig
from hexacopter.control.pid import PositionController


class SimulationEngine:
    def __init__(self, params: HexacopterParams, config: SimulationConfig,
                 *, controller=None, step=None):
        self.history = StateHistory(size=10)
        self._lock = Lock()
        self._lifecycle = RLock()
        self._stop = Event()
        self._thread = None
        self._controller = controller
        self._step = step
        # Timing measurements: set to a list before start() to record one row per
        # release: (index, release, start, end, late, skipped). Times are perf_counter() s.
        self.release_log = None
        # Called by the worker as on_cycle(engine) at the end of every cycle, inside
        # the measured execution time (process_engine.py copies the state out here).
        self.on_cycle = None
        self.reset(params, config)

    def reset(self, params, config):
        params, config = deepcopy(params), deepcopy(config)
        dt, period, frame = config.dt_model, config.dt_control, config.dt_visualization
        if not all(isfinite(x) and x > 0 for x in (dt, period, frame)):
            raise ValueError("Periods must be positive and finite")
        ratio = period / dt
        if not isfinite(ratio) or ratio < 1 or not isclose(ratio, round(ratio)):
            raise ValueError("dt_control must be a whole multiple of dt_model")
        if frame < period:
            raise ValueError("dt_visualization must be at least dt_control")
        if config.integrator not in ("rk4", "euler"):
            raise ValueError("Unknown integration method")
        if config.control_mode not in ("manual", "auto"):
            raise ValueError("Unknown control mode")
        state = config.initial_state()
        # Auto mode: a new controller, so all PID integrators start at zero.
        pid = PositionController(params, yaw_target=state.attitude[2]) \
            if config.control_mode == "auto" else None
        with self._lifecycle:
            self.stop()
            with self._lock:
                self.params, self.config = params, config
                self._substeps = round(ratio)
                self._state = state
                self._pid = pid
                self._command = PilotCommand()
                self._frame = 1
                self.history.clear()
                self._stats = dict(period=0.0, jitter=0.0, execution_time=0.0,
                                   worst_execution_time=0.0, deadline_misses=0,
                                   cycles=0, error=None)

    def start(self):
        with self._lifecycle:
            if self._thread and self._thread.is_alive():
                return
            if self.timing_stats()["error"]:
                raise RuntimeError("Reset the engine after a worker error")
            if self._step is None:
                from hexacopter.simulator.step import simulate_step
                self._step = simulate_step
            if self._controller is not None:
                controller = self._controller
            elif self._pid is not None:
                controller = self._auto_controller()
            else:
                from hexacopter.control.manual import command_to_control
                controller = command_to_control
            self._stop.clear()
            self._thread = Thread(target=self._run, args=(controller,), name="HMC")
            self._thread.start()

    def _auto_controller(self):
        """Auto mode: the PID flies to config.target_position.

        The heading to hold is the yaw at this start. The integrators keep their
        values over Stop/Start and are cleared only by reset().
        """
        pid, target, period = self._pid, self.config.target_position, self.config.dt_control
        pid.yaw_target = self.snapshot().attitude[2]

        def auto(command, state, params):
            return pid.compute(state, target, period)
        return auto

    def stop(self):
        with self._lifecycle:
            self._stop.set()
            if self._thread:
                self._thread.join()
                self._thread = None

    def set_pilot_command(self, command: PilotCommand):
        with self._lock:
            self._command = deepcopy(command)

    def snapshot(self) -> HexacopterState:
        with self._lock:
            return self._state.copy()

    def timing_stats(self) -> dict:
        with self._lock:
            return self._stats.copy()

    def _advance(self, controller):
        with self._lock:
            state, command = self._state.copy(), deepcopy(self._command)
        cfg = self.config
        control = controller(command, state, self.params)
        for _ in range(self._substeps):
            state = self._step(state, control, self.params, cfg.dt_model, cfg.integrator)
        with self._lock:
            self._state = state
            if state.time + 1e-10 >= self._frame * cfg.dt_visualization:
                self.history.push(state)
                self._frame += 1
        if self.on_cycle is not None:
            self.on_cycle(self)

    def _run(self, controller):
        period = self.config.dt_control
        origin = perf_counter()
        previous = None
        index = 0
        log = self.release_log
        try:
            while not self._stop.is_set():
                release = origin + index * period
                # On Windows, Event.wait can round short waits to a full clock
                # tick. Python 3.11 sleep uses a high-resolution timer.
                while not self._stop.is_set():
                    remaining = release - perf_counter()
                    if remaining <= 0:
                        break
                    sleep(min(remaining, .01))
                if self._stop.is_set():
                    break
                start = perf_counter()
                self._advance(controller)
                end = perf_counter()
                actual = start - previous if previous is not None else period
                previous = start
                index += 1
                # Skip expired slots instead of running an unbounded catch-up burst.
                skipped = max(0, int((end - origin) / period) - index)
                with self._lock:
                    s = self._stats
                    s.update(period=actual, jitter=actual - period,
                             execution_time=end - start,
                             worst_execution_time=max(s["worst_execution_time"], end - start))
                    s["cycles"] += 1
                    late = int(end > origin + index * period)
                    s["deadline_misses"] += late + skipped
                if log is not None:
                    log.append((index - 1, release, start, end, late, skipped))
                index += skipped
        except Exception as exc:
            with self._lock:
                self._stats["error"] = f"{type(exc).__name__}: {exc}"
            self._stop.set()
