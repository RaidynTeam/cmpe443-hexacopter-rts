# Architecture

```
 keyboard ──> UI / manual control ──PilotCommand──┐
                                                  v
 config panel ──Params, Config──> SimulationEngine (thread, every dt_control)
                                    │  manual: command_to_control()
                                    │  auto:   PositionController (PID)
                                    │  mixer -> 6 rotor speeds
                                    │  model + Euler/RK4, dt_model sub-steps
                                    v
                          state snapshot + StateHistory (last 10)
                                    │
                                    v
             Visualization (main thread, every 0.05 s = 20 Hz)
             FPV scene, vehicle image, last-10 table, parameters, timing
```

## Periodic tasks

| Task | Period | Thread |
|---|---|---|
| Model integration | `dt_model` (default 2 ms) | engine |
| Control (manual or PID) | `dt_control` (default 10 ms) | engine |
| Screen refresh | 50 ms (20 Hz) | main (Ursina) |

The engine and the renderer share data only through `SimulationEngine.snapshot()`,
`set_pilot_command()` and `StateHistory`, all protected by locks.

## State vector

`[x, y, z, vx, vy, vz, phi, theta, psi, p, q, r]`, E-frame with z up.
Indices are in `hexacopter/common/types.py`.
