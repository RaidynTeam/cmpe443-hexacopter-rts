# Conclusion

## What was planned and what was achieved

| Planned (task document) | Achieved | Where |
|---|---|---|
| Mathematical model of the hexacopter, Euler and RK4 | Done: 6-DOF model, mixer, both integrators, selectable in the panel; after 2 s of flight the RK4 position error is below 2·10⁻⁹ m at all tested time steps, the Euler error about 0.1 m at a 20 ms step | sections 4.1, 4.2, 5.1 |
| Periodic real-time engine with user-set time steps | Done: 2 ms model step and 10 ms control period by default, both set in the panel; the engine runs in its own process; 0 deadline misses in 60 s with the 3D window open in manual mode, 1 in 6007 releases (0.02 %) in auto mode | sections 3.3, 4.3, 5.2 |
| Start / Stop / Reset, input checking | Done: settings panel with range and time step checks; Stop pauses, Start continues or starts a new run with changed values, Reset returns to the initial state | section 4.6 |
| FPV visualization, vehicle image, last-10 table, parameters, 20 Hz | Done: FPV camera on the nose, chase view of the vehicle, endless ground and clouds, last-10 table, parameter and timing boxes; mean screen period 50.00 ms | sections 4.5, 5.3 |
| Manual keyboard control | Done: angle mode (25° tilt, 90°/s yaw) with altitude hold (±2 m/s climb and descent) | section 4.6 |
| PID automatic control (bonus) | Done: cascaded position, height and attitude PID with anti-windup; flies to the target typed in the panel and holds it within 2 cm | sections 4.4, 5.5 |
| Windows build | Done: PyInstaller one-folder build `HexacopterRTS.exe`, started from the unpacked submission ZIP with no Python on the PATH; Start, flight, Stop, Reset and auto mode checked by hand | chapter 6 |

## Results

* **Timing.** With the engine in its own process and the 3D window open, a 60 s run gave
  0 of 6005 deadline misses in manual mode and 1 of 6007 (0.02 %) in auto mode. The jitter
  standard deviation was 0.32 ms and 0.33 ms, the worst execution time 4.56 ms and 4.92 ms,
  both well below the 10 ms period (Section 5.2). Before the fix the same runs missed 21.50 %
  and 31.93 % of the deadlines.
* **Integrated test.** The scripted run of the whole program (Section 5.5) made 2521 releases
  with 0 deadline misses; every phase (manual climb and forward flight, Stop/Start, auto mode
  with Euler and RK4, Reset) passed.
* **PID controller.** From the ground to (0, 0, 5) m the vehicle stays within 0.1 m after
  2.65 s; to (5, −3, 4) m within 0.2 m after 4.82 s and within 0.1 m after 5.51 s, with at most
  13.3° tilt, no horizontal overshoot and 1.7 cm error at 12 s (Section 4.4). Euler and RK4
  give the same flight.
* **Numerical methods.** Halving the time step divides the Euler error by 2 and the RK4 error
  by 16, as expected for first- and fourth-order methods (Section 5.1). One RK4 model step
  takes about 0.1 ms, 5 % of the 2 ms step.
* **Tests.** 147 automatic tests (`python -m pytest -q`), all passing, cover the model, the
  integrators, the mixer, the engine and its process version, the PID, the keyboard mapping,
  the settings panel and the visualization logic.

## Problems and lessons

* **The GIL.** The separate tests of every part met their deadlines, but the first run with
  the 3D window missed about 19 % of them, with a worst cycle of 41 ms. Python runs only one
  thread at a time, and the render loop held the interpreter for about 15 ms per frame.
  Shortening the thread switch interval to 1 ms did not help enough (19.66 % and 18.59 %
  misses). Moving the engine into its own process, with shared memory for the state, removed
  the problem. The lesson: timing must be measured on the integrated system, under the real
  load, not only on each part.
* **Usability of manual control.** The first keyboard mapping kept the throttle value, so the
  vehicle climbed or sank without stopping; direct torque commands would have been even harder
  to fly. A flight test led to angle mode with altitude hold, which a user can fly at once.
* **Shared contract first.** Fixing the shared types (state vector, pilot command, control
  input, settings) on the first day let four people work in parallel; every part could be
  tested alone, with fake data where needed, and joined to `main` through reviewed pull
  requests with all tests passing.
* **Sign conventions.** Rotor numbering and the sign of the yaw torque differ between the
  references; checking every formula against the equations of motion and with closed-loop
  tests avoided a controller that would turn the wrong way.

## Possible improvements

* Read flight commands from a gamepad as well as the keyboard, for smoother control.
* Add wind and sensor noise to the model, so the PID can be tested against disturbances.
* Let the user change the PID gains in the panel and show a live plot of the step response.
* Use a fixed-step real-time scheduler of the operating system (or a compiled engine) to
  remove the few remaining late wake-ups on Windows.
* Replace the Euler-angle attitude with quaternions, so the model also works at ±90° pitch.
