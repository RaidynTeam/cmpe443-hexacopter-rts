# Integration and Integrated Testing

Each part was built and tested on its own branch against the shared types in
`hexacopter/common/` (state, pilot command, control input, settings), which were fixed on the
first day. A part was joined to `main` through a pull request on GitHub, and every pull request
had to pass all automatic tests of the merged result.

## Order of integration

| PR | Date | Part | What it joined |
|---------|------------|-----------------------|--------------------------------------------------------|
| #1 | 20 Dec | Simulator (Furkan) | Model, mixer, Euler and RK4, `simulate_step` |
| #2 | 20 Dec | Engine (Selver) | Periodic thread, history, timing, Start/Stop/Reset on top of `simulate_step`; hover checked in the console (`main.py --hover`) |
| #4 | 21 Dec | Visualization (Kerem) | Window, FPV and chase views, HUD, last-10 table, reading the real engine |
| #5 | 21 Dec | Keyboard control (Ekrem) | `keys_to_command` and `command_to_control`: first flight with the keyboard |
| #6 | 21 Dec | Settings panel (Ekrem) | Panel in the window, Start/Stop/Reset to the engine |
| #8 | 21 Dec | Report (Furkan) | Report sections and build script |
| #9 | 21 Dec | Target position fields (Ekrem) | Target $x, y, z$ for auto mode in the panel |
| #11-#13 | 21 Dec | Visualization tests (Kerem) | Mode line, miss-rate alarm in the timing box, demo without panel |
| #10 | 21 Dec | PID controller (Selver) | Auto mode: the engine flies to the target |
| #14 | 21 Dec | Timing fix (Selver) | Engine in its own process |
| #15 | 21 Dec | Build and report (Selver) | Windows build, submission ZIP, engine/PID/timing/integration sections |
| #16 | 21 Dec | Final report (Furkan) | Report built with the team template |

Pull requests #3 and #7 only updated the project status file. Problems found while joining the
parts:

* **Keyboard and window (#5).** The first version of `keys_to_command` needed a time step that
  the window did not pass; it was made an optional keyword argument, so the window's call works
  unchanged.
* **Panel and engine (#6).** When the user changes a value and presses Start, the engine must
  start a new run with the new values, but after a plain Stop it must continue. `EngineControls`
  compares the panel values with the engine's and calls `reset()` only when they differ.
* **Auto mode before the PID.** Until #10, the engine refused auto mode with
  `NotImplementedError`; the panel catches it and shows "Auto mode is not available yet".
* **Timing with the window.** Joining the window and the engine showed about 19 % deadline
  misses (Ekrem's first measurement: 481 of 2513 releases, Section 5.4), which never appeared in
  the separate tests. Section 5.2 finds the cause and the fix (#14). Because `ProcessEngine` has
  the same methods as `SimulationEngine`, the fix needed no change in the window or the panel.

## Integrated test of the whole program

`scripts/integrated_test.py` tests the complete program as a user would use it. It opens the
real window exactly as `main.py` does (engine in its own process, settings panel), and a script
plays the user: it presses Start, Stop and Reset on the panel, changes panel fields, and holds
flight keys through Ursina's `held_keys`, the same table the keyboard fills. Each phase checks
its result and the engine's timing. The phases and the results of the last run:

| Phase | What the script does | Expected | Measured | Result |
|-------------|-----------------------|-------------------|----------------------------------|-----------|
| 1 Manual climb | Start (defaults: manual, RK4, on the ground); hold Space 2 s, release | Climbs above 2 m, then holds the height | 3.31 m at 1.92 m/s when released; 2 s later 3.82 m, vertical speed 0 | Pass |
| 2 Manual forward | Hold W 1.5 s, release, wait 2 s | Pitches forward and flies forward, then levels at the same height | Pitch 25.0° (the limit), 5.15 m/s; 2 s later pitch 0°, height 3.82 m | Pass |
| 3 Stop / Start | Stop, wait 1 s, Start, wait 1 s | Time and state frozen while stopped; continues from the same state | State identical after 1 s (t = 8.11 s); after Start t = 9.15 s, moved 4.5 m at its speed of 4.7 m/s | Pass |
| 4 Auto, Euler | Stop; set auto, target (5, −3, 4), Euler; Start; wait 8 s | New run from the ground with Euler; reaches the target | 1.97 cm from the target at 8.03 s, integrator `euler` | Pass |
| 5 Reset | Stop, Reset | Back to the initial state | t = 0, position (0, 0, 0) | Pass |
| 6 Auto, RK4 | Integrator RK4; Start; wait 8 s | Same flight with RK4 | 1.97 cm from the target at 8.03 s, integrator `rk4` | Pass |
| Euler and RK4 | Compare the end positions of 4 and 6 | Same place | Equal to the millimetre | Pass |

In phase 2 the vehicle keeps flying forward at 4.7 m/s after W is released: in manual mode the
keys set the attitude, not the speed (Section 4.6), so a level vehicle keeps its speed and only
air drag slows it. Phase 6 also shows that changing the integrator in the panel takes effect:
the panel resets the engine with the new setting before it starts.

**Timing during the test.** In the last run the engine made 2521 releases over the whole test
with **0 deadline misses**; the worst execution time per phase was 2.8 ms (manual), 1.6 ms
(Euler) and 2.4 ms (RK4). Saving a screenshot blocks the window for 99-131 ms, and no miss
happened near the screenshots. An earlier run of the same script had 10 misses in the 794
releases of phase 6 (1.3 %), with a worst execution time of 5.4 ms, so these were late
starts, not long executions; the release log was added to find them, and they did not happen
again in the next run. This shows that a few late wake-ups are still possible on Windows
(Section 5.2).

![Figure 5.4. Integrated test, phase 2: W held, the vehicle pitches 24° forward at 3.82 m in manual mode. Timing box: 0 misses in 529 cycles, WCET 2.8 ms.](../figures/integrated_manual.png){width=100%}

![Figure 5.5. Integrated test, phase 6: auto mode with RK4, 2.47 s after Start, on the way to the target (5, −3, 4). The OSD shows the mode and the target; 0 misses in 246 cycles.](../figures/integrated_auto.png){width=100%}

## Tests by hand

Some checks need a person at the keyboard. They were made by Selver with `python main.py`:

* Auto mode on the PID branch: Tab, auto, target (5, −3, 4), Start. The vehicle flew to the
  target and stayed there.
* With the engine in its own process: flying with the keys in manual mode, the same auto
  flight, and Start, Stop and Reset. Everything worked as before, and the timing box showed no
  misses.
* The Windows build (`scripts/build_windows.py`, Chapter 6): the program folder was copied to
  another folder and started with no Python on the search path. The window and the engine
  process started, the flights above worked, and closing the window ended both processes.
