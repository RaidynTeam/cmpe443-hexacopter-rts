# Visualization Design, Implementation and Testing

## Purpose

The visualization shows the flight as the pilot of an FPV drone would see it, and next to it the
numbers the task asks for: the last 10 positions and velocities, the current parameters of the
system and the timing of the real-time tasks. It is refreshed every 0.05 s (20 Hz).

It is written in Python with the Ursina engine (built on Panda3D). It only reads the engine:
it never changes the simulation state.

## Modules

| Module | Purpose |
|---|---|
| `hexacopter/visualization/app.py` | Ursina window: scene, vehicle model, cameras, texts, 20 Hz screen task |
| `hexacopter/visualization/frames.py` | Axes and angles from the E-frame to Ursina, endless ground and clouds, rotor drawing |
| `hexacopter/visualization/hud.py` | All texts (OSD, last-10 table, parameters, timing) and the screen timer |
| `hexacopter/visualization/fake_engine.py` | Engine stand-in that flies a circle, used before the real engine was ready |
| `hexacopter/visualization/mac_shader.py` | GLSL 1.20 shader used only on macOS (development machines) |
| `scripts/visualization_demo.py` | Opens the window with the fake engine or with the real engine at hover thrust |

`frames.py`, `hud.py` and `fake_engine.py` do not import Ursina, so they are tested without a
window.

## Screen layout

![Visualization with the fake engine in a left turn](../figures/visualization_fake_circle.png)

* **Main view (FPV).** The camera sits on the nose of the vehicle and turns with roll, pitch and
  yaw, so the horizon tilts when the vehicle banks. A cross marks the centre of the view.
* **Top centre: OSD.** Altitude, vertical speed, ground speed, roll, pitch, yaw, compass
  heading, position, simulated time, share of the maximum thrust and mean rotor speed.
* **Top left: parameters.** Mass, arm length, inertias, thrust and drag factors, maximum rotor
  speed, integrator, the three time steps and the control mode.
* **Top right: timing.** Period, jitter, execution time, worst execution time, deadline misses
  and cycles of the engine thread (`engine.timing_stats()`), and period and jitter of the
  screen task.
* **Bottom left: last 10 states.** Time, position and velocity from `engine.history`, newest
  first, one row every 0.05 s.
* **Bottom right: chase view.** A second camera behind the vehicle shows the vehicle itself.

## Coordinate frames

The simulator uses the E-frame: x forward, y left, z up (right-handed). Ursina uses x right,
y up, z forward (left-handed). A point is converted as

$$
(x, y, z)_E \;\rightarrow\; (-y,\; z,\; x)_{\text{Ursina}}
$$

The signs of the angles were checked in an Ursina window by rotating an object 30 degrees
about each axis and reading its axes back:

| Angle | Meaning in the simulator | Ursina rotation |
|---|---|---|
| roll $\phi$ | $\phi > 0$: left side up, right side down | `rotation_z = +phi` |
| pitch $\theta$ | $\theta > 0$: nose down | `rotation_x = +theta` |
| yaw $\psi$ | $\psi > 0$: turn left | `rotation_y = -psi` |

The simulator applies the angles in Z-Y-X order (yaw, then pitch, then roll). The vehicle is
built from three nested entities, yaw pivot, pitch pivot and roll pivot, so the drawing uses
the same order.

## Scene

* **Ground.** A 2 km plane with a 5 m grid texture, take-off pad at the origin. Every refresh
  the plane is moved under the vehicle in whole 5 m tiles (`frames.snap`), so the grid looks
  still while the plane never ends.
* **Trees.** 120 trees in a 300 m square. Each tree is drawn at the copy of its position that
  is nearest the vehicle (`frames.wrap_around`), so trees that fall behind come back in front.
  This makes speed and height visible.
* **Clouds and sky.** 45 clouds between 45 m and 90 m in an 800 m square, wrapped around the
  vehicle the same way and drifting with a light wind. Behind them is a sky dome.

Together, the vehicle can fly any distance and the motion is not limited by the window.

## Vehicle image

The hexacopter is drawn from simple shapes: body, six arms, six motors and six two-blade
propellers with a translucent rotor disc. The arms follow `docs/ROTOR_LAYOUT.md`: rotor 1 at
-30 degrees (front right), then every 60 degrees. The two front arms (rotors 1 and 6) are red,
so the heading is visible. The propellers turn in the direction of their rotor (CW or CCW).

Real rotors turn at about 440 rad/s (70 turns per second). Drawn at that rate on a 20 Hz screen
they would look still or turn backwards (aliasing), so the drawing turns at a rate proportional
to the rotor speed, 4 turns per second at the maximum speed (`frames.rotor_visual_rate`).

The vehicle is hidden from the FPV camera with a camera mask, so it does not block the view.
The chase camera follows the position and the yaw only, so the vehicle in it shows the roll and
the pitch.

## The 20 Hz screen task

Ursina calls `update()` once per rendered frame (about 60 Hz). A `ScreenTimer` releases the
screen task on a fixed grid, origin + k x 0.05 s. A frame that is late skips the slots that
are already over instead of running several times. The screen task

1. reads the keyboard through `control.manual.keys_to_command` and sends the command with
   `engine.set_pilot_command` (part of the user interface);
2. takes `engine.snapshot()`, `engine.history.snapshot()` and `engine.timing_stats()`,
   all protected by the engine's lock;
3. moves the vehicle, the cameras, the ground, the trees and the clouds;
4. rewrites the texts.

The engine is started five screen periods after the window opens. Opening the window
(compiling shaders, loading textures) holds the Python interpreter. An engine started
before that missed 28 deadlines in the first second; started afterwards it missed about 5.

## Fake engine

Until the real engine and the keyboard mapping were ready, a `FakeEngine` with the same
methods drove the window. It flies a circle of radius 20 m at 6 m/s and 10 m altitude, with
the nose along the velocity and the roll of a coordinated turn,
$\phi = -\arctan\!\left(v^2 / (R g)\right)$ (a left turn, so the left side is down). The real
engine can replace it without changing the window.

## Testing

`tests/test_visualization.py` (19 tests) checks:

* the axis conversion and the sign of each angle;
* the rotor positions against the rotor layout;
* that the ground moves only in whole tiles, and that wrapped trees and clouds stay within
  half an extent of the vehicle and keep their pattern;
* the last-10 table: newest first, only 10 rows, fixed width, dashes for empty rows, values;
* the parameters, OSD and timing texts;
* the screen timer: releases exactly every 0.05 s and skips missed slots after a long frame;
* the fake engine: velocity equals the derivative of position, coordinated left turn,
  history every 0.05 s, start, stop and reset.

The window itself was checked by running it with the fake engine (figure above) and with the
real engine at hover thrust and an initial velocity of (4, 1, 0) m/s (figure below): altitude
stays at 3.00 m and the horizontal speed falls through air drag.

![Visualization with the real engine at hover thrust](../figures/visualization_real_engine_hover.png)

## Running it

```
python scripts/visualization_demo.py            # fake engine, circle
python scripts/visualization_demo.py --hover    # real engine, hover thrust
python main.py                                  # real engine, keyboard (needs control/manual.py)
```

On macOS, Panda3D opens an OpenGL 2.1 context that cannot compile Ursina's shaders, so the
window uses its own GLSL 1.20 shader there (`mac_shader.py`). Windows uses Ursina's shaders.
