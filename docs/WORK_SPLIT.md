# Work split

| Member | Part (task document, "What must be done") | Branch | Task file |
|---|---|---|---|
| Furkan Nişancı | Hexacopter simulator: 6-DOF model, mixer, Euler and RK4, default parameters | `feature/simulator` | [tasks/1-furkan-simulator.md](tasks/1-furkan-simulator.md) |
| Selver Kıska | Real-time engine and integration: periodic simulation thread, timing (jitter, WCET, deadline misses), Start/Stop/Reset, PID automatic controller (bonus), `main.py`, Windows build | `feature/integration` | [tasks/2-selver-engine.md](tasks/2-selver-engine.md) |
| Kerem Boylu | Hexacopter visualization system: FPV scene (earth, sky, clouds), vehicle image, last-10 table, current parameters, 20 Hz refresh | `feature/visualization` | [tasks/3-kerem-visualization.md](tasks/3-kerem-visualization.md) |
| Ekrem Cantürk | User interface: parameter input, initial position and velocity, time steps, Start/Stop/Reset buttons, keyboard control | `feature/ui` | [tasks/4-ekrem-ui.md](tasks/4-ekrem-ui.md) |

## Who depends on whom

```
Furkan (simulator) <== tight ==> Selver (engine) <-- loose --> Kerem (visualization) <== tight ==> Ekrem (UI)
```

* Furkan and Selver: the engine calls the simulator every model step. State layout,
  units and the integrator choice must match exactly. Work side by side.
* Kerem and Ekrem: the UI panel and the keyboard live inside the visualization window.
  Agree on the window structure first.
* The two pairs meet only at `SimulationEngine` (`snapshot()`, `history`,
  `set_pilot_command()`, `start()/stop()/reset()`), already defined in the skeleton.
  Until the engine is ready, Kerem and Ekrem use fake data.

## Schedule (deadline: Mon 28 Dec 2026, 14:30, submission and live demo in CMPE230)

| Phase | Dates | Goal |
|---|---|---|
| 1 | 20-22 Dec | Pairs work in parallel. Furkan + Selver: hexacopter hovers in a console test. Kerem + Ekrem: window, scene and panel run on fake data |
| 2 | 23-24 Dec | Merge into `main`: real engine drives the window, first keyboard flight |
| 3 | 25-27 Dec | PID auto mode, integrated testing, screenshots, report, Windows build, ZIP `CMSE443-GroupXX-Submission.zip` |
| 4 | 28 Dec | Submit before 14:30, demo |

Every member writes the report sections for their own part (conceptual design of the part,
implementation, testing with screenshots). In the demo each member is asked about
their own code, so make sure you understand every line you push.
