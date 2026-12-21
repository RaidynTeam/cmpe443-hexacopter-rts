# Project status - read this first

Last update: 21 Dec 2026, night of day 1-2. Deadline: Mon 28 Dec 2026, 14:30 (submission + live demo, CMPE230).

## Open pull requests

| PR | Who | What | Waiting for |
|---|---|---|---|
| #6 | Ekrem | Settings panel with Start/Stop/Reset, inside the window (Tab opens/closes) | **Kerem's review of the 14-line `app.py` change**, then merge |

## Most urgent problem - Selver (with Kerem)

With the 3D window open, the engine misses about **19 % of its 10 ms deadlines** (worst cycle 41 ms).
Without the window: 0 misses. Likely cause: Python's GIL. The Ursina render loop and the engine
thread run in the same process, so the engine thread waits for the interpreter lock.
This is exactly what the teacher will ask about in an RTS course, so fix and measure it before the PID:

1. Measure first: misses, worst period, jitter with the window open, 60 s flight, RK4 (script, numbers into the report).
2. Try the cheap fix: `sys.setswitchinterval(0.001)` (default 0.005 s) at start-up. Measure again.
3. Check what the render loop costs per frame (Kerem): fewer entities (trees, cloud spheres), no per-frame work
   that is not needed, `application.target_fps` limit.
4. If still bad: run the engine in its own process (`multiprocessing`) and share the state through a
   `multiprocessing.shared_memory` / `Array` + `Lock`, commands through a `Queue`. Then the GIL no longer matters.
5. Write the before/after table into the report (timing analysis section). It is a strong point for the demo.

## What is in `main` now

| Part | Owner | State | Where |
|---|---|---|---|
| Hexacopter simulator: 6-DOF model, mixer, Euler, RK4, `simulate_step`, sourced default parameters | Furkan | **Done** (PR #1) | `hexacopter/simulator/model.py, mixer.py, integrators.py, step.py`, `hexacopter/common/params.py`, `docs/ROTOR_LAYOUT.md` |
| Real-time engine: periodic thread (10 ms control, 2 ms model steps), history of last 10 frames every 50 ms, timing stats, Start/Stop/Reset | Selver | **Phase 1 done** (PR #2) | `hexacopter/simulator/engine.py`, `main.py`, `docs/phase1-engine.md` |
| Visualization: FPV view, chase view, endless ground and clouds, last-10 table, 20 Hz HUD | Kerem | **Done** (PR #4) | `hexacopter/visualization/` |
| Keyboard control: angle mode (W/S/A/D 25 deg tilt, Q/E 90 deg/s turn) + altitude hold (Space climb, Shift descend, nothing = hold) | Ekrem | **Done** (PR #5) | `hexacopter/control/manual.py` |
| Settings panel + Start/Stop/Reset | Ekrem | PR #6 open | `hexacopter/ui/config_panel.py` |
| PID automatic controller (bonus) | Selver | Phase 3 | `hexacopter/control/pid.py` |
| Report | everyone | Simulator and visualization sections drafted | `report/sections/` |

Checks on `main` + PR #6: 106 tests pass. `python main.py` opens the window; Start in the panel, then fly.

## Changed defaults (important for everyone)

`HexacopterParams()` now holds a real hexacopter (Du, Quan & Cai, Table I):
mass 1.535 kg, arm 0.275 m, hover rotor speed about 439 rad/s, max 621 rad/s (max thrust = 2 x weight).
Hover thrust is `params.mass * GRAVITY`, never a hard-coded number.

## What you can use from your part (the contract)

```python
engine = SimulationEngine(params, config)   # hexacopter/simulator/engine.py
engine.start(); engine.stop(); engine.reset(params, config)   # UI buttons
engine.set_pilot_command(PilotCommand(throttle=..., roll=..., pitch=..., yaw=...))  # keyboard, every frame
state = engine.snapshot()          # position, velocity, attitude, rotor_speeds, time
rows  = engine.history.snapshot()  # last 10 frames (one per 0.05 s), oldest first
stats = engine.timing_stats()      # period, jitter, execution_time, worst_execution_time, deadline_misses, cycles, error
```

Rules from the engine: `dt_control` must be a whole multiple of `dt_model`, and
`dt_visualization` must be at least `dt_control`. `reset()` raises `ValueError` otherwise,
so the UI should show that message. In manual mode `start()` uses
`hexacopter.control.manual.command_to_control`, so the engine needs Ekrem's function to fly.

## Next steps

| Who | Next | Branch |
|---|---|---|
| **Selver** | 1) Deadline misses with the window open (see above). 2) PID controller (bonus): `control_mode == "auto"`, altitude -> U1, roll/pitch/yaw -> U2..U4, outer x/y loop to `config.target_position`. 3) Report: engine, timing analysis, PID. | `feature/integration` |
| **Kerem** | Review PR #6 (`app.py` part). Help Selver with the render-loop cost. Show the control mode and a "MISSES" warning in the HUD. | `feature/visualization` |
| **Ekrem** | After the PID exists: target position fields in the panel. User guide (installation + key map) and the UI report section. | `feature/ui` |
| **Furkan** | Report assembly: title, introduction with responsibilities, task definition, conceptual design, conclusion; script that builds the Word file from `report/sections/`. | `feature/report` |

## How to update your branch

```bash
git fetch origin
git checkout feature/<your-branch>
git merge origin/main
python -m pytest -q
```

Everyone: use the same Python version (3.11+; Ursina needs 3.12+, so 3.12-3.14 is the safe choice),
and open a pull request into `main` when your part works. Someone else reviews before merge.
