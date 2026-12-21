# Real-Time Engine

The real-time engine runs the hexacopter simulation as a periodic task. Every control
period it reads the pilot command or asks the PID controller, advances the model, publishes the
new state and measures its own timing. The code is in `hexacopter/simulator/engine.py`
(`SimulationEngine`) and `hexacopter/simulator/process_engine.py` (`ProcessEngine`, which runs
the same engine in its own process). Chapter 3 gives the periods (Figure 3.2) and the data flow
(Figure 3.1).

## Interface

The rest of the program uses only these methods. The window (Section 4.5) and the settings
panel (Section 4.6) call them; they never touch the simulator directly.

| Method | What it does |
|------------------------------|----------------------------------------------------------------------|
| `SimulationEngine(params, config)` | Checks the settings and builds the initial state; does not start |
| `start()` | Starts the periodic task; continues from the current state after `stop()` |
| `stop()` | Ends the periodic task and waits until it has ended; the state stays as it is |
| `reset(params, config)` | Stops, checks the new settings and starts again from the initial state |
| `set_pilot_command(cmd)` | Stores the latest keyboard command (throttle, roll, pitch, yaw) |
| `snapshot()` | A copy of the current state (position, velocity, attitude, rates, rotor speeds, time) |
| `history.snapshot()` | Copies of the last 10 states, one every 50 ms of simulated time |
| `timing_stats()` | Period, jitter, execution time, worst execution time, deadline misses, cycles, error |

`reset()` raises `ValueError` with a message when a setting is not allowed, and the panel
shows that message. The rules are: all three periods positive, `dt_control` a whole multiple of
`dt_model`, `dt_visualization` at least `dt_control`, the integrator `euler` or `rk4`, and the
control mode `manual` or `auto`. In auto mode the PID controller is created here, so it can
also refuse the settings (for example parameters that cannot lift the vehicle).

## The periodic task

`start()` creates one thread, named `HMC`, that runs `_run()`. The release times lie on a fixed
grid measured with the monotonic clock `time.perf_counter()`:

$$t_k = t_0 + k \cdot T, \qquad T = \texttt{dt\_control} = 10\ \text{ms}$$

Because every release is computed from the origin $t_0$ and not from the previous release,
errors do not add up and the task does not drift. Before each release the thread sleeps in
pieces of at most 10 ms until $t_k$ (`time.sleep` uses a high-resolution timer on Windows,
while `Event.wait` can round a short wait up to a full clock tick). The task of one release:

```python
start = perf_counter()
self._advance(controller)          # command -> control input -> 5 model steps -> publish
end = perf_counter()
```

`_advance()` takes copies of the state and the pilot command under the lock and computes the
control input outside the lock: `command_to_control` in manual mode (Section 4.6) or the PID
controller in auto mode (Section 4.4). Then it calls the simulator
`dt_control / dt_model` = 5 times with $\Delta t$ = 2 ms, holding the control input constant, as
a flight controller holds its outputs for one period. It publishes the new state under the
lock and pushes a copy into the history when the simulated time has passed the next 50 ms
frame boundary.

## Timing statistics and deadline misses

For each release the engine records:

| Value | Definition |
|----------------------|------------------------------------------------------------------------------|
| Period | Start of this release minus start of the previous one (the first uses $T$) |
| Jitter | Period minus $T$ (signed) |
| Execution time | `end - start`: command, control, five model steps and publishing |
| Worst execution time | The largest execution time since the last reset (measured, not a guaranteed bound) |
| Deadline misses | Releases that ended after their deadline $t_{k+1}$, plus release slots that were already over |
| Cycles | Number of releases that ran |

The deadline of release $k$ is the next release time $t_{k+1}$. If a release ends so late that
whole slots have passed, those slots are counted as misses and skipped, instead of running a
burst of late releases one after another. The simulated time then falls behind the wall-clock
time by those slots, which the screen shows. For the measurements of Section 5.2 the engine can
also record one row per release (`release_log`: release time, start, end, late, skipped).

An exception in the task (for example a bad value from a controller) does not kill the program
silently: the thread stores the message in `timing_stats()["error"]` and stops, the window shows
it, and `start()` refuses to run again until `reset()`.

## Shared data and locks

The engine thread writes the state; the window reads it 20 times per second; the keyboard
writes the pilot command. Three locks keep this consistent:

* `_lock` protects the state, the pilot command and the statistics. Every reader gets a copy
  (`snapshot()`, `timing_stats()`), so it never sees a half-written state, and the lock is held
  only for copying, never while the model is computed.
* The history (`StateHistory`) has its own lock.
* `_lifecycle` (a re-entrant lock) makes `start()`, `stop()` and `reset()` run one at a time, so a
  Reset pressed while the engine starts cannot leave two threads running.

`stop()` sets an event and joins the thread. The sleep loop checks the event at least every
10 ms, so Stop returns within one period. The simulator itself has no shared data and is called
only from the engine thread.

## The engine in its own process

With the 3D window open, the engine thread missed about 20-30 % of its deadlines (Section
5.2). The reason is Python's global interpreter lock: only one thread runs Python code at a
time, and Panda3D's `renderFrame()` keeps the lock for about 15 ms per frame, longer than the
10 ms period. A second process has its own interpreter and its own lock. `ProcessEngine` therefore
starts a child process that owns a normal `SimulationEngine` and offers the same methods as the
table above, so the window and the panel did not change.

| Data | Way | Written by | Read by |
|----------------------------------------|------------------|----------------------|--------------------|
| State (time, 12 state values, 6 rotor speeds) | shared memory | child, every cycle | window |
| Last 10 states and their number | shared memory | child, every cycle | window |
| Timing statistics, error text | shared memory | child, every cycle | window |
| Pilot command (4 values) | shared memory | window, every frame | child, every cycle |
| `start`, `stop`, `reset`, `quit` | pipe, with an answer | window | child |

The shared memory is one array of 220 numbers (`multiprocessing.RawArray`) plus a 256-byte
text buffer, guarded by one `multiprocessing.Lock`; the layout is defined once in
`process_engine.py` and used by both sides. At the end of every cycle the engine calls the hook
`on_cycle`, which copies the state, history and statistics out and takes the latest pilot
command in. This copy is inside the measured execution time. Start, Stop and Reset are sent
through a pipe, and the caller waits for the answer; an exception in the child, such as the
`ValueError` of a wrong setting, is sent back and raised again in the window, exactly as with
the thread version. If the child process ends unexpectedly, the caller gets an error instead of
waiting forever. `main.py` creates a `ProcessEngine` for the window and closes it when the
window closes; `multiprocessing.freeze_support()` lets the child process start in the
PyInstaller build. The console check `python main.py --hover` still uses `SimulationEngine`
directly.
