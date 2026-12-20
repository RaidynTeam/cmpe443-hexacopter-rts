# Task 3 - Hexacopter visualization system (Kerem Boylu)

Branch: `feature/visualization`

## Goal

A 3D window that shows the flight as the pilot would see it (first person view),
refreshed about 20 times per second.

## Files you own

* `hexacopter/visualization/` (`app.py` and any helper modules)
* `tests/test_visualization.py` (logic only, e.g. table formatting)

Library: [Ursina](https://www.ursinaengine.org/) (`pip install ursina`), runs on Windows.

## Must show (task document)

* FPV scene: ground (grid or texture so motion is visible), sky, clouds; the camera follows
  the vehicle position and attitude. Motion is not limited by the window: the ground and
  clouds repeat or move with the vehicle.
* A vehicle image that matches its state (small third-person or mini-map view of a
  six-arm hexacopter, tilted with roll/pitch, rotors spinning faster with more thrust).
* Table of the last 10 positions and velocities (from `engine.history.snapshot()`).
* Current parameters of the system (mass, arm length, dt, integrator, mode) and an OSD
  like an FPV drone: altitude, speed, attitude, timing stats from the engine.
* Refresh every 0.05 s.

## Steps

1. Window, sky, ground and clouds with a camera you can move by hand.
2. A **fake engine** (same methods as `SimulationEngine`: `snapshot()`, `history`,
   `timing_stats()`) that flies a circle, so you do not wait for Furkan and Selver.
3. Camera follows the fake state (position + roll, pitch, yaw).
4. HUD/OSD texts and the last-10 table, updated every 0.05 s.
5. Hexacopter model drawn from simple shapes (body, 6 arms, 6 rotors).
6. **Agree with Ekrem** where the parameter panel and Start/Stop buttons sit in the window,
   and how keys are read (Ursina `held_keys`).
7. Phase 2: replace the fake engine with the real one.

## Report sections

Visualization design, implementation, screenshots.
