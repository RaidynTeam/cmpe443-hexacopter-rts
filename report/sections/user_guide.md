# Instruction to a User

## Installation (Selver)

**The ready program (no Python needed).** The submission ZIP contains the folder
`program/HexacopterRTS`. Unzip the ZIP anywhere, for example on the desktop, and double-click
`program/HexacopterRTS/HexacopterRTS.exe`. Keep the folder together: the `.exe` needs the
`_internal` folder next to it (about 190 MB with Python, Ursina and Panda3D inside). It runs on
64-bit Windows 10 or 11 with an OpenGL graphics driver. Nothing is installed and nothing is
written outside the folder. Because the program is not signed, Windows SmartScreen may ask
first: choose *More info*, then *Run anyway*.

Task Manager shows two `HexacopterRTS` processes while the program runs: the window, and the
real-time engine, which runs in its own process (Section 5.2 explains why). Closing the window
ends both.

**From the source code.** This needs Python 3.12 or newer (Ursina needs 3.12+). In a command
window, in the project folder (`source/` in the ZIP):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**Building the program and the ZIP.** With the environment above:

```
python scripts/build_windows.py
python scripts/make_submission.py
```

The first command makes `dist/HexacopterRTS` with PyInstaller (a few minutes). The second
packs the report, this guide, `requirements.txt`, the program and the source code into
`CMSE443-GroupXX-Submission.zip`; with `--build` it builds the report and the program first.

## Starting the program

```
python main.py
```

A window of 1440 × 900 pixels opens. The engine does not start by itself: the settings panel is
open, and the hint line at the top of the screen shows `STOPPED`.

## The screen

| Place | What it shows |
|---|---|
| Main view | First-person view from the nose of the hexacopter: ground with a grid, trees, clouds, sky. The horizon tilts when the vehicle rolls or pitches |
| Top centre | Altitude, vertical speed, ground speed, roll, pitch, yaw, compass heading, position, simulated time, thrust in % of the maximum, mean rotor speed and hover speed |
| Below it | The hint line: keys, RUNNING or STOPPED, and the last message of the panel |
| Top left | The current parameters: mass, arm length, inertias, $b$, $d$, maximum rotor speed, integrator, the three time steps, control mode |
| Top right | Timing of the engine thread (period, jitter, execution time, worst execution time, deadline misses, cycles) and of the screen refresh |
| Bottom left | The last 10 states (time, position, velocity), one row every 0.05 s, newest first |
| Bottom right | Chase view: the hexacopter seen from behind. The two red arms are the front |

## The settings panel

**Tab** opens and closes the panel. Click into a field to type; **Enter** leaves the field,
**Tab** inside a field jumps to the next one. A comma can be used as the decimal point.

| Field | Default | Allowed |
|---|---|---|
| Mass | 1.535 kg | 0.1-10 kg, and light enough for the rotors to lift |
| Arm length | 0.275 m | 0.05-2 m |
| Inertia Ixx, Iyy, Izz | 0.0411, 0.0478, 0.0599 kg·m² | $10^{-4}$-1 kg·m² |
| Thrust factor b | 1.3e-05 N·s² | $10^{-7}$-$10^{-3}$ |
| Drag factor d | 1.3e-06 N·m·s² | $10^{-8}$-$10^{-4}$ |
| Initial position x, y, z | 0, 0, 0 m | ±1000 m, z not below 0 |
| Initial velocity vx, vy, vz | 0, 0, 0 m/s | ±50 m/s |
| Target (auto) x, y, z | 0, 0, 5 m | ±1000 m, z not below 0; used only in auto mode |
| Modelling time step | 0.002 s | 0.0001-0.05 s |
| Controlling time step | 0.01 s | a whole multiple of the modelling time step, at most 0.05 s |
| Integrator | rk4 | euler or rk4 |
| Control mode | manual | manual or auto |

| Button | Effect |
|---|---|
| **Start** | Checks the values and starts. If values were changed, the flight starts again from the initial state with the new values; if not, it continues where Stop paused it |
| **Stop** | Pauses the flight. The fields can be changed again |
| **Reset** (or the **R** key) | Checks the values and puts the vehicle back to the initial state, stopped |

While the flight runs the fields are grey and locked; press Stop to change them. The target
fields are grey in manual mode. An invalid value is not accepted: a red message in the panel
(or in the hint line when the panel is closed) says which field is wrong and why, and nothing
starts.

## Flying in manual mode

| Key | Effect |
|---|---|
| **Space** (hold) | climb at 2 m/s |
| **Shift** (hold) | descend at 2 m/s; on the ground the motors stop |
| neither | hold the current altitude |
| **W / S** | tilt 25° nose down / nose up: fly forward / back |
| **A / D** | tilt 25° left / right: fly left / right |
| **Q / E** | turn left / right at 90°/s |
| **Tab** | open / close the settings panel |
| **R** | reset |

When W/A/S/D are released the vehicle levels out but keeps drifting; it is slowed only by the
air. To stop, briefly tilt the other way.

A typical flight:

1. Press **Start** in the panel (default values), then **Tab** to close the panel.
2. Hold **Space**: the vehicle lifts off and climbs. Release it at the height you want, for
   example 5 m on the altitude display; the vehicle stops climbing within about half a metre and
   holds that height.
3. Hold **W** to fly forward, **A / D** to fly sideways, **Q / E** to turn. Release the keys to
   level out.
4. Hold **Shift** to come down. On the ground the motors stop.
5. Press **Tab** and **Stop** to pause, or **R** / **Reset** to go back to the start.

While the cursor is in a text field of the panel, the flight keys do nothing, and the vehicle
holds its altitude and attitude.

## Automatic mode

Select **auto** as control mode, set the target position, and press **Start**. The PID
controller then flies the vehicle to the target; the flight keys are not used. The three target
fields can be changed only in auto mode and only while the engine is stopped.

What you see after Start, for example from the ground to the target (5, −3, 4):

1. The rotors speed up and the vehicle lifts off and climbs.
2. At the same time it leans towards the target: nose down to go forward ($+x$), rolled right to
   go right ($-y$). The horizon in the main view tilts the other way. The lean stays small,
   about 13° at most for this target, because the controller limits the horizontal
   acceleration to 2 m/s².
3. Close to the target it levels out and slows down. It does not fly past the target: in our
   test the largest overshoot was 2 cm, in height. After about 5.5 s it is within 0.1 m of
   the target and then hovers there; the position in the top centre
   shows the target values.
4. The nose keeps pointing where it pointed at Start: the controller holds that heading.

**Stop** freezes the vehicle in the air; **Start** continues from there. **Reset** puts it back
at the initial position. To fly to a new target, press **Stop**, type the new target and press
**Start**: because the values changed, the engine is reset first, so the flight starts again
from the initial position, not from where the vehicle was.
