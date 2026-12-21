# User Interface Tests

The user interface was tested in three ways: automatic tests without a window, closed-loop
runs of the manual control law with the real simulator, and flights with the keyboard in the
real window. All numbers below come from these runs.

## Automatic tests

`tests/test_manual.py` (26 tests) and `tests/test_ui.py` (37 tests) run with `pytest` and do not
need Ursina or a window. All of them pass.

## Automatic tests: keyboard mapping (`keys_to_command`)

| Test | What it proves |
|---|---|
| No keys → throttle 0.5, roll = pitch = yaw = 0 | Releasing everything means "hold altitude, level", whatever the previous command was |
| Space → 1.0, Shift → 0.0, both or none → 0.5 (4 cases) | The throttle acts only while a key is held |
| W, S, D, A, Q, E → +1 / −1 on the right axis (6 cases) | Every key has the sign of the simulator's convention |
| Opposite keys together → 0 | No axis gets a value from two conflicting keys |
| Released key → back to 0 | No key "sticks" |
| Call exactly like `app.py`: Ursina-like `defaultdict`, two positional arguments | The window's call works unchanged; `dt` is still accepted |
| `shift`, `left shift`, `right shift` → descend (3 cases) | All names Ursina uses for Shift work |

## Automatic tests: thrust and torques (`command_to_control`)

| Test | What it proves |
|---|---|
| At 3 m, no keys, $v_z = 0$ → thrust $= m g$, all torques 0 | Altitude hold is exact in the steady state |
| Climb command → thrust $> m g$; descend → thrust $< m g$ | The vertical speed loop acts in the right direction |
| Falling at 20 m/s with climb → maximum thrust; rising at 20 m/s with descend → 0 | The thrust never leaves $[0,\ 6 b \omega_{max}^2]$ |
| On the ground: throttle 0.5 or 0 → thrust 0; throttle 1 → thrust $> 0$ | Motors idle on the ground until the pilot climbs |
| At 20° roll: thrust $\cdot \cos 20° = m g$ | Tilt compensation keeps the vertical part of the thrust |
| +1 commands → positive torques, −1 → negative | The torque signs match the command signs |

## Automatic tests: closed loop with the real simulator

These tests run `command_to_control` every 10 ms and `simulate_step` (RK4) five times per
period, as the engine does. The measured values (same scenarios, run separately) are:

| Scenario | Result |
|---|---|
| Hold D (roll +1) for 1 s at 10 m, then release for 1 s | 90 % of 25° after 0.48 s; 24.92° after 1 s; highest value 24.92° (no overshoot); 0.08° one second after release; altitude stays 10.000 m; largest roll torque 1.15 N·m |
| Hold Space for 2 s from 3 m, then release | climbs 3.39 m, $v_z$ = 1.92 m/s at release; coasts 0.40 m after release; then stays within 0.035 m for 2.5 s, $v_z$ back to 0 |
| Hold Shift from 3 m | $v_z$ = −1.89 m/s after 1 s; touches the ground at 1.80 s; then thrust 0, stays at $z = 0$, also after Shift is released |

The climb is 3.39 m and not 2 s · 2 m/s = 4 m because the loop needs about 0.25 s to reach the
speed, and the air drag keeps the speed slightly below 2 m/s (the proportional loop leaves a
small error). The vehicle coasts about $v_z / K_{vz} \approx 0.5$ m after release because the
loop controls the speed, not the height.

## Automatic tests: settings panel (`parse_values`, `PanelLogic`, `EngineControls`)

| Test | What it proves |
|---|---|
| All 20 fields exist, each default is inside its own range, `LAYOUT` shows every field once | Nothing is missing or shown twice |
| Default texts → exactly `HexacopterParams()` and `SimulationConfig()` | The panel starts with the real defaults |
| Missing fields keep their defaults; "2,5", "Euler", "AUTO" and spaces are read correctly | Typing mistakes that are not errors are accepted |
| Target position: default (0, 0, 5); typed values are read | Auto mode gets the target from the panel |
| 17 invalid inputs, each with its own message (not a number, empty, nan, inf, negative mass, zero arm length, zero or negative time step, z below ground, target out of range, wrong time step ratio, control step longer than the screen period, unknown integrator or mode, rotors too weak) | Every invalid input is refused with a clear message |
| 7 time step pairs: the panel accepts a pair exactly when `SimulationEngine.reset()` does | The panel and the engine use the same rules |
| Start with valid values locks the fields; a second Start is ignored | No double start |
| Invalid values do not start | Invalid input never reaches the engine |
| Engine refuses to start → "Auto mode is not available yet: …" or "Could not start: …" | Engine errors reach the user |
| Target fields editable only in auto mode and not while running | Matches what the panel shows |
| Stop unlocks; Reset uses the fields; an invalid Reset does nothing | The buttons do what the user guide says |
| `EngineControls` with the real engine: same values continue after Stop, new values start a new run at $t = 0$, Reset goes back to $t = 0$ | Start / Stop / Reset work on the real engine |

## Headless flight with the real engine

`scripts/manual_flight_demo.py` runs the real `SimulationEngine` in real time for 5 s, without
a window, and presses keys by a script through the same path as the window
(`keys_to_command` → `set_pilot_command`):

```
 t [s] throttle   z [m] speed [m/s]     vx     vz   roll  pitch    yaw   keys
  0.50     1.00    0.55        1.68   0.00   1.68    0.0    0.0    0.0   space
  1.00     1.00    1.46        1.89   0.00   1.89   -0.0    0.0    0.0   space
  1.50     0.50    2.41        1.92   0.00   1.92   -0.0    0.0    0.0   -
  2.00     0.50    2.81        0.23   0.00   0.23   -0.0    0.0    0.0   -
  2.50     0.50    2.86        0.03   0.00   0.03    0.0    0.0    0.0   -
  3.00     0.50    2.86        1.11   1.11   0.00    0.0   22.7   -0.0   w
  3.50     0.50    2.86        3.16   3.16  -0.00    0.0   24.9   -0.0   w
  4.00     0.50    2.86        3.92   3.92   0.00   -0.0    2.3   -0.0   -
  4.50     0.50    2.86        3.67   3.67   0.00   -0.0    0.1    0.0   -
  5.00     0.50    2.86        3.38   3.38   0.00   -0.0    0.0    0.0   -
cycles=500  deadline misses=0  worst execution time=1.34 ms
```

Space for 1.5 s lifts the vehicle off and it stops at 2.86 m. During the 1 s of W it tilts to
24.9° and accelerates forward while the altitude stays at 2.86 m (tilt compensation). After
release it is level again and slows down only through air drag: angle mode does not brake.

## Flights with the keyboard in the window

**First version: throttle that keeps its value.** In the first design Space and Shift moved
the throttle up and down by 0.5 per second, and the throttle kept its value after release,
with 0.5 = hover thrust. In the real flight test this felt wrong: one tap of Space made the
vehicle climb forever and one tap of Shift made it fall to the ground, because any value above
or below 0.5 keeps accelerating it. The headless demo of that version showed the same: after a
throttle dip the vehicle reached 2.76 m and then kept sinking (2.29 m at 5 s) with no key held.

**Second version: altitude hold.** The throttle was redesigned as a wanted vertical speed
(chapter 4.6): climb only while Space is held, descend only while Shift is held, hold the
altitude otherwise. The second flight test felt right and no constant was changed afterwards.
Figure 4.4 is a screenshot from this flight (hovering at 11.05 m, vertical speed 0).

**Settings panel.** In the window the following was done by hand: change the mass, Start, fly,
Stop, change the time steps, Reset, Start again. Everything worked as described in chapter 4.6.
After this test the panel got its final, more compact layout and the target fields; that version
was checked by saving a frame of the real window (Figure 4.3), not by a second flight.

## Observation: deadline misses with the window open

During the keyboard flight the timing box of the window showed that the engine missed many
deadlines. I read it twice, about 25 s apart (after about 106 s of flight):

| Reading | Cycles | Deadline misses | Worst execution time |
|---|---|---|---|
| First | 10 626 | 4 368 | 41.4 ms |
| About 25 s later | 13 139 | 4 849 | 41.4 ms |

Between the two readings 481 of 2 513 releases (about 19 %) missed their deadline. The same
code without the window (the headless demo above) has 0 misses, and the timing box showed an
execution time of only 0.6-1.0 ms for a whole release (control law and five RK4 steps), so the
misses are not caused by the work done in a release.
The likely cause is that the window's render loop and the engine thread share the Python
interpreter (GIL). This observation was measured by me during the flight test; the analysis and
the fix are by Selver, in chapter 5.2.
