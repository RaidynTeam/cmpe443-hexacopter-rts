# Hexacopter Motion Control (HMC) Real-Time System

CMPE443 Real-Time Systems Design, Fall 2026 term project.

Team: Furkan Nişancı, Selver Kıskaç, Kerem Boylu, Ekrem Cantürk

A real-time system for manual (keyboard) control of a simulated hexacopter,
with a first-person-view 3D scene, and an automatic PID controller (bonus).
The equations of motion are solved by our own Euler and Runge-Kutta 4 integrators.

## Run

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python main.py
```

## Tests

```bash
pytest -q
```

## Layout

| Path | Part | Owner |
|---|---|---|
| `hexacopter/common/` | Shared types, parameters, history (team contract) | everyone, change by agreement |
| `hexacopter/simulator/model.py, mixer.py, integrators.py` | Hexacopter simulator | Furkan |
| `hexacopter/simulator/engine.py`, `main.py` | Real-time loop and integration | Selver |
| `hexacopter/control/pid.py` | Automatic controller (bonus) | Selver |
| `hexacopter/visualization/` | FPV scene, HUD, last-10 table | Kerem |
| `hexacopter/ui/`, `hexacopter/control/manual.py` | Config panel, start/stop, keyboard | Ekrem |
| `report/` | Report and user guide | everyone |

**Start here:** `docs/STATUS.md`, then `docs/WORK_SPLIT.md`, then your own file in `docs/tasks/`.
Also see `docs/ARCHITECTURE.md` and `CONTRIBUTING.md`.
