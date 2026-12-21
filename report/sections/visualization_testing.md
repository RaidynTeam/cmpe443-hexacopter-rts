# Visualization Tests

The visualization was tested in three ways. Automatic tests check the parts that have no
window: geometry, texts and the screen timer. A fake engine checks the window before the
real engine existed. Runs of the real window measure the 20 Hz screen task. All numbers
below come from these tests and runs.

## Automatic tests

`tests/test_visualization.py` has 26 tests. They run with `pytest` and need neither Ursina
nor a window, because `frames.py`, `hud.py` and `fake_engine.py` do not import Ursina.
All of them pass.

## Automatic tests: geometry (`frames.py`)

| Test | What it proves |
|---|---|
| `test_position_axes`: forward, left and up unit vectors of the E-frame | x goes to Ursina z, y to Ursina −x, z to Ursina y, so the vehicle is drawn where the simulator puts it |
| `test_attitude_signs`: roll 0.1, pitch 0.2, yaw 0.3 rad | Roll and pitch keep their sign and yaw changes sign. These signs were measured once in an Ursina window by rotating an object 30° about each axis |
| `test_rotor_positions_follow_layout` | Rotor 1 is front right, rotor 2 right, rotor 4 rear left, rotor 6 front left, all at arm length from the centre, as in `docs/ROTOR_LAYOUT.md` |
| `test_snap_keeps_ground_on_whole_tiles`: 12.4, 12.6, −7.6 m with 5 m tiles | The ground plane only moves in whole tiles, so the grid under the vehicle looks still |
| `test_wrap_stays_around_the_vehicle`: 4 vehicle positions up to 98 765 m × 4 object positions | A wrapped tree or cloud is always within half an extent of the vehicle, and only whole copies are moved, so the pattern does not change however far the vehicle flies |
| `test_rotor_visual_rate`: 0, full, over the maximum, negative speed, maximum speed 0 | The drawn spin rate is proportional to the rotor speed, limited to 4 turns per second, and never negative or a division by zero |

## Automatic tests: HUD texts and the last-10 table (`hud.py`)

| Test | What it proves |
|---|---|
| `test_table_newest_first_with_fixed_size`: 3 states | The table always has a title, a header and 10 rows. The newest state comes first, missing rows are dashes, and every line has the same width, so the columns line up in the monospace font |
| `test_table_shows_only_last_ten`: 15 states | Only the last 10 are shown, from 0.75 s down to 0.30 s |
| `test_table_values` | Time, position and velocity are printed with two decimals, in the right columns and with their signs |
| `test_parameters_text`: Euler, auto mode | Mass, arm length, integrator, control mode and the three time steps appear with their units |
| `test_osd_text`: altitude 12.5 m, velocity (3, 4, −1) m/s, roll 10°, pitch −5°, yaw 90°, all rotors at maximum speed | Altitude, vertical speed and ground speed (5 m/s = hypot(3, 4)) are correct. Roll and pitch are in degrees. Yaw +90° (a left turn) is shown as compass heading 270° (west). The thrust share at maximum rotor speed is 100 % |
| `test_timing_text` | The engine's period, misses and the screen task's timing are printed in milliseconds |

## Automatic tests: mode line and deadline alarm (`hud.py`)

| Test | What it proves |
|---|---|
| `test_mode_line_manual` | Manual mode shows the mode (`MODE MANUAL`) and the integrator (`RK4`), without a target |
| `test_mode_line_auto_shows_target`: target (10, −2.5, 5) m, Euler | Auto mode shows the integrator and the target position with signs |
| `test_mode_line_fits_the_osd_box`: target at the panel limits (−1000, −1000, 1000) m | The longest mode line (52 characters) is not wider than the widest OSD line. The box behind the OSD is sized once when the window opens, so a longer line would stick out |
| `test_osd_has_mode_line_only_with_config` | The OSD gets the mode line as its fifth line when the window passes the configuration |
| `test_miss_percentage`: no cycles yet, 19 misses in 1000 cycles | The miss rate is 1.9 %, and 0 before the first cycle (no division by zero) |
| `test_alarm_above_one_percent`: 10, 11 misses in 1000 cycles, another limit | The box turns red only above 1 % (1.0 % is not an alarm, 1.1 % is), and the limit can be changed |
| `test_timing_text_shows_miss_rate` | The miss rate is printed with two decimals, in the same column as the misses and cycles |

## Automatic tests: the 20 Hz screen timer (`ScreenTimer`)

| Test | What it proves |
|---|---|
| `test_releases_on_a_fixed_grid`: a frame every 10 ms for 1 s | Exactly 20 releases, at 0.00, 0.05, ..., 0.95 s. A first version added the period again and again, so rounding errors piled up and moved some releases one frame late (0.16 s instead of 0.15 s). This test found it. The timer now computes every release as start + k · 0.05 s |
| `test_skips_slots_after_a_long_frame`: a frame 0.23 s late | The slots that are already over are skipped instead of run one after another, and the next release is back on the grid at 0.25 s |
| `test_rejects_bad_period` | A period of 0 is refused |

## Automatic tests: fake engine (`FakeEngine`)

| Test | What it proves |
|---|---|
| `test_velocity_is_the_derivative_of_position`: t = 0, 1.3, 7.7 s | The velocity of the circle is the numerical derivative of its position (error below $10^{-5}$ m/s), so the table and the OSD show consistent numbers |
| `test_coordinated_left_turn` | In the left turn the left side is down ($\phi < 0$) with $\tan(-\phi) = v^2 / (R g)$, the nose points along the velocity, and the rotor speeds are near hover and never above the maximum |
| `test_history_every_visualization_period`: 100 control periods of 10 ms | The history holds exactly 10 states, one every 0.05 s, from 0.55 s to 1.00 s, as the real engine does |
| `test_start_stop_reset` | The fake engine's thread runs, stops and is reset to time 0 with an empty history |

## Runs of the window

The window was run with both engines on the development machine (Apple M2, macOS 27.3,
Python 3.12.16, Ursina 8.3.0, window 1440 × 900). For each run the screen task's release
times were recorded for 30 s. The first 10 periods, while the window was still opening,
were left out. The engine was started 0.25 s after the window opened.

* **Fake engine:** a circle of radius 20 m at 6 m/s and 10 m altitude.
* **Real engine:** `SimulationEngine` with the real simulator (RK4, 2 ms model step, 10 ms
  control step), a constant hover thrust $m g$, start at 3 m with a velocity of (4, 1, 0) m/s.

| Run | Screen periods | Mean period | Shortest / longest | Standard deviation | Periods over 55 ms | Engine deadline misses |
|---|---|---|---|---|---|---|
| Fake engine | 525 | 50.00 ms | 42.90 / 59.62 ms | 0.72 ms | 1 | 0 of 2657 |
| Real engine, hover | 569 | 50.00 ms | 48.68 / 51.67 ms | 0.52 ms | 0 | 0 of 2880 |

The mean period is 50.00 ms in both runs, as required. Each period varies because Ursina draws
about 60 frames per second: the screen task can only run on a frame, so a release falls on the
first frame after its time. That is up to one frame, 16.7 ms, late. Because releases stay on the
fixed grid, a late release does not move the next ones, and the mean stays at exactly 50 ms.
The one long period with the fake engine (59.62 ms) was followed by a short one (42.90 ms) that
brought the task back on the grid.

On this machine the engine missed no deadline with the window open. With the full program
(`main.py` with the settings panel) the team measured many more deadline misses; they are
analysed in section 5.2.

In the real-engine run the window shows what the simulator computes. The altitude stays at
3.00 m and the vertical speed at 0.00 m/s under hover thrust. The horizontal speed falls through
air drag: in the last-10 table of the figure below, $v_x$ goes from 3.48 m/s at 0.85 s to
3.24 m/s at 1.30 s. The figure was taken before the keyboard control and the settings panel
were merged, so the status line still says that keyboard control is not available.

![Figure 5.2. Real engine at hover thrust, 1.30 s after the start. The last-10 table shows the horizontal speed falling through air drag while the altitude stays at 3.00 m.](../figures/visualization_real_engine_hover.png){width=100%}

## What the tests do not cover

The drawing itself (that Ursina renders the scene correctly) is not tested automatically. It
was checked by eye in the runs above and in the screenshots of section 4.5. The runs were made
on macOS. On Windows, the target platform, Ursina uses its own shaders instead of the macOS
shader in `mac_shader.py`.
