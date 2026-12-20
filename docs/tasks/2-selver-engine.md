# Task 2 - Real-time engine, integration and PID bonus (Selver Kıska)

Branch: `feature/integration`

## Goal

Make the system run in real time: a periodic task that advances the simulator,
measures its own timing, and shares the state safely with the screen.
This is the part that makes the project a real-time system.

## Files you own

* `hexacopter/simulator/engine.py` - `SimulationEngine`
* `hexacopter/control/pid.py` - `PID`, `PositionController` (bonus)
* `main.py`
* `tests/test_engine.py`, `tests/test_pid.py`
* Windows build (PyInstaller) and the final ZIP

## Steps

1. **Use Furkan's step function.** It is ready in `hexacopter/simulator/step.py`.
   This signature is the contract, change it only together:

   ```python
   from hexacopter.simulator.step import simulate_step

   simulate_step(state: HexacopterState, control: ControlInput, params: HexacopterParams,
                 dt: float, method: str = "rk4") -> HexacopterState
   ```

   * It does mixer -> integrator (rotor speeds constant during `dt`) -> ground constraint
     (z never below 0; on the ground with thrust < weight the vehicle stops and rests level).
   * It returns a new state with `time += dt` and `rotor_speeds` set. The input state is not changed.
   * `method` is `"euler"` or `"rk4"`, the same values as `SimulationConfig.integrator`.
   * Units: `dt` in s, thrust in N, torques in N*m, angles in rad, rotor speeds in rad/s.
   * It has no lock and no shared data, so call it only from the engine thread.
   * Reference behaviour to compare with: `python scripts/hover_demo.py`.
2. **Periodic thread.** `start()` launches a thread. Every `dt_control` (default 10 ms):
   read the latest `PilotCommand` (manual) or ask the PID (auto) -> `ControlInput`;
   call `simulate_step` `dt_control / dt_model` times; publish the new state under the lock;
   push it into `history` every `dt_visualization` (0.05 s) so the table shows the last 10 frames.
   Use `time.perf_counter()` and sleep until the next release time (absolute schedule, no drift).
3. **Timing analysis.** For each period record: actual period, jitter (actual - nominal),
   execution time, worst execution time, number of deadline misses. Return them from
   `timing_stats()`. These go on the screen and into the report.
4. **Start / Stop / Reset.** `stop()` stops the thread cleanly; `reset(params, config)`
   rebuilds the state from the new UI values.
5. **PID (bonus, phase 3).** Altitude PID -> U1; roll, pitch, yaw PIDs -> U2..U4;
   optional outer x/y position loop giving roll/pitch set-points (Ref. [3] sec. 4, Ref. [4] sec. 4).
   Test: from z = 0 reach `target_position` and stay within 0.1 m.
6. **Integration.** `main.py` builds params, config and the engine and opens Kerem's window
   with Ekrem's panel. Make a PyInstaller build that runs on a clean Windows PC.

## Report sections

Conceptual design (threads, periods, data flow diagram), timing analysis results,
PID controller, integration and integrated testing, installation instructions.
