# Conceptual Design

## Idea of the approach

The system is split into four parts that can be built and tested on their own and meet only
at small, fixed interfaces:

* the **simulator** is pure physics: it gets a state and the control inputs and returns the
  state one time step later. It has no threads, no locks and no screen;
* the **real-time engine** owns the state. It runs the control and the simulator periodically
  on its own thread and measures its timing;
* the **visualization** only reads the engine and draws;
* the **user interface** turns keys into a pilot command and the settings panel into
  parameters, and calls Start, Stop and Reset.

The shared data types (state, pilot command, control input, parameters, configuration) are
defined once in `hexacopter/common/` and used by all parts. They were agreed at the start, so
each member could work in parallel against the same contract, with fake stand-ins where a
part was not ready yet (for example the fake engine of the visualization).

## Parts and their links

![Figure 3.1. The parts of the system and the data between them.](../figures/architecture_data_flow.png){width=100%}

| Part | Gives | Takes | Interface |
|-------------------|---------------------|--------------------|----------------------------------------|
| Keyboard (`manual.py`) | `PilotCommand` (throttle, roll, pitch, yaw) | held keys | `keys_to_command(held_keys, previous)` |
| Manual control law (`manual.py`) | `ControlInput` ($U_1 \dots U_4$) | `PilotCommand`, state, parameters | `command_to_control(cmd, state, params)`, called by the engine |
| Settings panel (`config_panel`) | parameters and configuration (objects), Start/Stop/Reset | typed values | `parse_values(texts)`, `EngineControls` |
| Real-time engine (`engine.py`) | state, history, timing | parameters, configuration, pilot command | `start()`, `stop()`, `reset(params, config)`, `set_pilot_command(cmd)`, `snapshot()`, `history`, `timing_stats()` |
| Simulator (`step.py`) | next state | state, `ControlInput`, parameters, `dt`, method | `simulate_step(state, control, params, dt, method)` |
| Visualization (`app.py`) | the window | everything above, read only | `run(engine, params, config)` |

The interaction during a flight:

1. The user sets the values in the settings panel and presses **Start**. The panel checks the
   values; if they differ from the engine's, the engine is reset with them, then started.
2. Every 0.05 s the screen task reads the held keys, turns them into a `PilotCommand` and
   gives it to the engine (`set_pilot_command`).
3. Every `dt_control` the engine thread takes the latest command, computes $U_1 \dots U_4$
   (manual control law, or the PID controller in automatic mode), and calls the simulator
   `dt_control / dt_model` times. It then publishes the new state.
4. Every 0.05 s of simulated time the engine stores the state in the history (last 10).
5. Every 0.05 s the screen task reads the state, the history and the timing and redraws the
   scene and the texts.
6. **Stop** ends the engine thread; **Start** continues from the same state. **Reset** puts
   the state back to the initial values from the panel.

## Threads and periods

![Figure 3.2. Periodic tasks on the two threads with the default periods (first 100 ms).](../figures/threads_and_periods.png){width=100%}

| Task | Period (default) | Thread | Deadline |
|---|---|---|---|
| Control: command $\rightarrow U_1 \dots U_4$ | `dt_control` = 10 ms | engine thread | next release |
| Model: `simulate_step` | `dt_model` = 2 ms of simulated time, 5 steps per control period, computed one after another | engine thread | within the control period |
| History push | 50 ms of simulated time | engine thread | within the control period |
| Screen task: keys, scene, texts | `dt_visualization` = 50 ms (20 Hz) | main thread (Ursina) | next screen release |

* **Engine thread.** Releases are on an absolute grid, origin + $k \cdot$ `dt_control`, measured
  with `time.perf_counter()`, so errors do not add up. A release that ends after the next
  release time is a deadline miss. Release slots that have fully expired are counted as misses
  and skipped, instead of running a burst of late releases.
* **Main thread.** Ursina calls `update()` once per rendered frame (about 60 Hz). A screen
  timer lets the screen task run only on a fixed 0.05 s grid and skips slots that are already
  over.
* **Shared data.** The engine's state and pilot command are protected by one lock, the history
  by its own lock. Readers get copies (`snapshot()`), so a reader never sees a half-written
  state. The simulator itself has no shared data and is only called from the engine thread.

Because the model step (2 ms) is shorter than the control period (10 ms), the model steps of
one period are computed one after another at the start of the period. The simulated time
advances by exactly `dt_control` per release; the real-time requirement is that this
computation ends before the next release.

## Design decisions and known limits

* **Python threads and the GIL.** Python runs one thread at a time (the global interpreter
  lock). Without the window the engine meets its deadlines: 0 misses in 500 releases with
  Euler and with RK4, worst execution time 1.67 ms and 1.77 ms (`docs/phase1-engine.md`).
  With the 3D window open, a first measurement showed about 19 % deadline misses and a worst
  execution time of 41 ms, because the render loop holds the interpreter. Panda3D's
  `renderFrame()` keeps it for about 15 ms per frame, longer than the 10 ms period. The fix
  runs the engine in its own process with its own interpreter (`ProcessEngine`, Section 4.3),
  with the same methods, shared memory for the state and a pipe for Start, Stop and Reset. In
  60 s runs with the window the misses fell from 21.50 % to 0.00 % in manual mode and from
  31.93 % to 0.02 % in auto mode, and the worst execution time from 16.5-20.7 ms to 4.6-4.9 ms
  (Section 5.2).
* **Control input held during the control period.** The rotor speeds are constant during each
  control period, as in a real flight controller that updates its outputs once per period.
* **Ground.** The simulator keeps the vehicle at $z \ge 0$; on the ground with less thrust than
  weight the vehicle rests level.
