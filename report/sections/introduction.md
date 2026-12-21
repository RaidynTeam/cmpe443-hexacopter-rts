# Introduction

This report describes the term project of CMPE443 Real-Time Systems Design: a real-time
system that simulates a hexacopter (a drone with six rotors), lets a user fly it with the
keyboard while watching a first-person view, and, as a bonus, flies it automatically with a
PID controller.

The work is done to practise the design of a real-time system on a realistic example:

* a physical process (the hexacopter) is described by differential equations and solved
  step by step with our own Euler and Runge-Kutta 4 integrators;
* the simulation and the control run as periodic tasks with fixed periods (2 ms model step,
  10 ms control period) on their own thread, while the screen is refreshed every 0.05 s on
  another thread;
* the timing of the periodic task is measured (period, jitter, execution time, worst
  execution time, deadline misses) and shown on the screen;
* data shared between the threads (state, pilot command, history of the last 10 states) is
  protected by locks.

The system is written in Python. The 3D window uses the Ursina engine. Everything runs on
Windows, the target platform of the course.

## Responsibilities

The work was split into four parts with clear interfaces between them
(`docs/WORK_SPLIT.md`). Each member wrote the report sections of their own part.

| Member | Responsibility | Main files |
|---|---|---|
| Furkan Nişancı | Simulator: 6-DOF mathematical model, mixer, Euler and RK4 integrators, default parameters | `hexacopter/simulator/model.py`, `mixer.py`, `integrators.py`, `step.py`, `hexacopter/common/params.py` |
| Selver Kıska | Real-time engine, timing, PID controller, integration | `hexacopter/simulator/engine.py`, `hexacopter/control/pid.py`, `main.py` |
| Kerem Boylu | Visualization | `hexacopter/visualization/` |
| Ekrem Cantürk | User interface and keyboard control | `hexacopter/ui/config_panel.py`, `hexacopter/control/manual.py` |

The report is organised as the task document asks: task definition (chapter 2), conceptual
design (chapter 3), program implementation (chapter 4), testing (chapter 5), instructions to a
user (chapter 6) and conclusion (chapter 7). The source code is in the appendix.
