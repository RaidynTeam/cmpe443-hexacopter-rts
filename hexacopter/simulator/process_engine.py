"""The simulation engine in its own process, with the same API as SimulationEngine.

Why: Python lets only one thread run Python code at a time (the GIL). With the 3D
window open, Panda3D's renderFrame() keeps the GIL for about 15 ms per frame, so
the 10 ms engine thread misses deadlines (scripts/measure_timing.py). A second
process has its own interpreter and its own GIL, so rendering cannot delay it.

    parent process (window, keyboard, panel)      child process ("HMC engine")
    ProcessEngine.start/stop/reset  --- Pipe --->  SimulationEngine.start/stop/reset
    ProcessEngine.set_pilot_command --+            SimulationEngine thread, every 10 ms:
    ProcessEngine.snapshot()        <-+- shared -+   read the pilot command,
    ProcessEngine.history.snapshot()  |  memory  |   advance the model,
    ProcessEngine.timing_stats()    <-+- + Lock -+-  write state, history, stats

Shared memory is one array of doubles plus one text buffer, guarded by one
multiprocessing Lock. Commands go through a Pipe and wait for the answer, so an
error in the child (e.g. ValueError from reset) is raised again in the caller.
"""
from __future__ import annotations

import multiprocessing as mp
from copy import deepcopy
from threading import Lock

import numpy as np

from hexacopter.common.types import STATE_SIZE, HexacopterState, PilotCommand

HISTORY_SIZE = 10
FRAME = 1 + STATE_SIZE + 6            # time, state vector, rotor speeds
STATS = ("period", "jitter", "execution_time", "worst_execution_time",
         "deadline_misses", "cycles")
# Layout of the shared array of doubles.
STATE_AT = 0
HISTORY_COUNT_AT = STATE_AT + FRAME
HISTORY_AT = HISTORY_COUNT_AT + 1
STATS_AT = HISTORY_AT + HISTORY_SIZE * FRAME
COMMAND_AT = STATS_AT + len(STATS)
SIZE = COMMAND_AT + 4                 # throttle, roll, pitch, yaw
ERROR_BYTES = 256


class SharedBlock:
    """The shared memory and its lock. Both processes use these methods."""

    def __init__(self, ctx):
        self.lock = ctx.Lock()
        self.data = ctx.RawArray("d", SIZE)
        self.error = ctx.RawArray("c", ERROR_BYTES)

    # ---- written by the child (engine side)
    def publish(self, engine):
        state, rows, stats = engine.snapshot(), engine.history.snapshot(), engine.timing_stats()
        error = (stats["error"] or "").encode("utf-8")[:ERROR_BYTES - 1]
        with self.lock:
            self._put_frame(STATE_AT, state)
            self.data[HISTORY_COUNT_AT] = len(rows)
            for i, row in enumerate(rows):
                self._put_frame(HISTORY_AT + i * FRAME, row)
            for i, name in enumerate(STATS):
                self.data[STATS_AT + i] = stats[name]
            self.error.value = error

    def command(self) -> PilotCommand:
        with self.lock:
            return PilotCommand(*self.data[COMMAND_AT:COMMAND_AT + 4])

    # ---- written / read by the parent (window side)
    def set_command(self, command: PilotCommand):
        values = (command.throttle, command.roll, command.pitch, command.yaw)
        with self.lock:
            self.data[COMMAND_AT:COMMAND_AT + 4] = values

    def snapshot(self) -> HexacopterState:
        with self.lock:
            return self._get_frame(STATE_AT)

    def history(self) -> list[HexacopterState]:
        with self.lock:
            count = int(self.data[HISTORY_COUNT_AT])
            return [self._get_frame(HISTORY_AT + i * FRAME) for i in range(count)]

    def stats(self) -> dict:
        with self.lock:
            values = self.data[STATS_AT:STATS_AT + len(STATS)]
            error = self.error.value.decode("utf-8")
        stats = dict(zip(STATS, values))
        stats["deadline_misses"], stats["cycles"] = int(stats["deadline_misses"]), int(stats["cycles"])
        stats["error"] = error or None
        return stats

    # ---- one frame = time, 12 state values, 6 rotor speeds (call with the lock held)
    def _put_frame(self, at, state):
        self.data[at] = state.time
        self.data[at + 1:at + 1 + STATE_SIZE] = state.vector.tolist()
        self.data[at + 1 + STATE_SIZE:at + FRAME] = state.rotor_speeds.tolist()

    def _get_frame(self, at):
        values = self.data[at:at + FRAME]
        return HexacopterState(values[0], np.array(values[1:1 + STATE_SIZE]),
                               np.array(values[1 + STATE_SIZE:]))


def serve(conn, shared: SharedBlock, params, config):
    """Child process: own the SimulationEngine and answer the parent's commands."""
    from hexacopter.simulator.engine import SimulationEngine

    def cycle(engine):            # called by the engine thread at the end of every cycle
        shared.publish(engine)
        engine.set_pilot_command(shared.command())

    try:
        engine = SimulationEngine(params, config)
    except Exception as exc:
        conn.send(("error", exc))
        return
    engine.on_cycle = cycle
    shared.publish(engine)
    conn.send(("ok", None))
    while True:
        if not conn.poll(0.1):
            if engine.timing_stats()["error"]:   # the worker stopped: show its error
                shared.publish(engine)
            continue
        message, argument = conn.recv()
        try:
            result = None
            if message == "start":
                if argument and engine.release_log is None:
                    engine.release_log = []
                engine.set_pilot_command(shared.command())
                engine.start()
            elif message == "stop":
                engine.stop()
            elif message == "reset":
                engine.reset(*argument)
            elif message == "log":    # hand over the rows recorded so far
                result, engine.release_log = engine.release_log, []
            elif message == "quit":
                engine.stop()
                conn.send(("ok", None))
                return
            shared.publish(engine)
            conn.send(("ok", result))
        except Exception as exc:
            shared.publish(engine)
            conn.send(("error", exc))


class _History:
    def __init__(self, shared):
        self._shared = shared

    def snapshot(self) -> list[HexacopterState]:
        """Oldest first, newest last (same as StateHistory.snapshot)."""
        return self._shared.history()


class ProcessEngine:
    """Drop-in replacement for SimulationEngine that runs it in a child process.

    Call close() when done; the child is a daemon, so it also ends with the parent.
    """

    def __init__(self, params, config):
        ctx = mp.get_context("spawn")   # the only start method on Windows
        self._shared = SharedBlock(ctx)
        self._conn, child = ctx.Pipe()
        self._calls = Lock()            # one command at a time on the pipe
        self.history = _History(self._shared)
        self.release_log = None         # set to a list before start() to record releases
        self._process = ctx.Process(target=serve, args=(child, self._shared, params, config),
                                    name="HMC engine", daemon=True)
        self._process.start()
        self._answer()
        self.params, self.config = deepcopy(params), deepcopy(config)

    def _answer(self):
        # Wait for the child, but do not hang forever if it died (e.g. import error).
        while not self._conn.poll(0.1):
            if not self._process.is_alive():
                raise RuntimeError(f"The engine process ended (exit code {self._process.exitcode})")
        status, value = self._conn.recv()
        if status == "error":
            raise value
        return value

    def _call(self, message, argument=None):
        with self._calls:
            if not self._process.is_alive():
                raise RuntimeError("The engine process has ended")
            self._conn.send((message, argument))
            return self._answer()

    def reset(self, params, config):
        self._call("reset", (params, config))
        self.params, self.config = deepcopy(params), deepcopy(config)

    def start(self):
        self._call("start", self.release_log is not None)

    def stop(self):
        if not self._process.is_alive():
            return
        self._call("stop")
        if self.release_log is not None:
            self.release_log.extend(self._call("log"))

    def set_pilot_command(self, command: PilotCommand):
        self._shared.set_command(command)

    def snapshot(self) -> HexacopterState:
        return self._shared.snapshot()

    def timing_stats(self) -> dict:
        return self._shared.stats()

    def close(self):
        if self._process.is_alive():
            self.stop()
            self._call("quit")
        self._process.join(timeout=5)
