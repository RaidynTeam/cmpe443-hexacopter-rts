# Project status - read this first

Last update: 20 Dec 2026, end of day 1. Deadline: Mon 28 Dec 2026, 14:30 (submission + live demo, CMPE230).

## What is in `main` now

| Part | Owner | State | Where |
|---|---|---|---|
| Hexacopter simulator: 6-DOF model, mixer, Euler, RK4, `simulate_step`, sourced default parameters | Furkan | **Done** (PR #1) | `hexacopter/simulator/model.py, mixer.py, integrators.py, step.py`, `hexacopter/common/params.py`, `docs/ROTOR_LAYOUT.md` |
| Real-time engine: periodic thread (10 ms control, 2 ms model steps), history of last 10 frames every 50 ms, timing stats, Start/Stop/Reset | Selver | **Phase 1 done** (PR #2) | `hexacopter/simulator/engine.py`, `main.py`, `docs/phase1-engine.md` |
| Visualization | Kerem | Not started in the repo | `hexacopter/visualization/` |
| User interface + keyboard | Ekrem | Not started in the repo | `hexacopter/ui/`, `hexacopter/control/manual.py` |
| PID automatic controller (bonus) | Selver | Phase 3 | `hexacopter/control/pid.py` |
| Report | everyone | Simulator sections drafted | `report/sections/` |

Checks on `main` (merged result): 31 tests pass. `python main.py --hover --method rk4` and
`--method euler` keep the vehicle at 5.000000 m for 5 s with 0 deadline misses
(worst execution time about 1.2-1.8 ms of the 10 ms period).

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
| **Ekrem** | Start with `control/manual.py` (`keys_to_command`, `command_to_control`): it is the missing link between keyboard and engine. Then the config panel. See `docs/tasks/4-ekrem-ui.md`. | `feature/ui` |
| **Kerem** | Window, sky, ground, clouds, FPV camera. You can now use the **real** engine instead of a fake one (`python main.py --hover` shows how to drive it). See `docs/tasks/3-kerem-visualization.md`. | `feature/visualization` |
| **Kerem + Ekrem** | Agree on where the panel and buttons sit in the Ursina window and how keys are read (`held_keys`). | |
| **Selver** | PID controller (bonus): altitude -> U1, roll/pitch/yaw -> U2..U4, hook it into `start()` for `control_mode == "auto"`. Report sections for the engine and timing. | `feature/integration` (or keep `feature/selver-engine`) |
| **Furkan** | Review incoming PRs, finish the simulator report sections, support integration. | `feature/simulator` |

## How to update your branch

```bash
git fetch origin
git checkout feature/<your-branch>
git merge origin/main
python -m pytest -q
```

Everyone: use the same Python version (3.11+; Ursina needs 3.12+, so 3.12-3.14 is the safe choice),
and open a pull request into `main` when your part works. Someone else reviews before merge.
