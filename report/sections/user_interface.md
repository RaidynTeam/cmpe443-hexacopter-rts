# User Interface and Keyboard Control

The user interface has two parts:

* **manual control** (`hexacopter/control/manual.py`): the keyboard becomes a pilot command,
  and the pilot command becomes thrust and torques;
* **the settings panel** (`hexacopter/ui/config_panel.py`): the user enters the parameters,
  the initial state, the time steps and the choices, and starts, stops and resets the system.

Both live inside the visualization window (chapter 4.5). Everything that does not need a window
is written without Ursina, so it is tested without one (chapter 5.4).

## Manual mode and automatic mode

In **manual mode** the pilot decides where the vehicle goes. The program only *stabilises* what
the pilot asks for: holding W asks for a 25° nose-down tilt, and a controller produces the
torques that reach and hold that tilt; releasing all keys asks for a level vehicle at the current
altitude. Without this help a human could hardly fly the model, because the hexacopter does not
return to level on its own: in `scripts/hover_demo.py` a roll torque of 0.02 N·m for only 0.1 s,
with constant hover rotor speeds and no controller, leaves the vehicle rolled by 11° after 5 s,
drifting sideways at 3 m/s and sinking.

In **automatic mode** (the bonus, chapter 4.4) the PID controller chooses the commands itself to
fly to the target position set in the panel; the keyboard is not used.

## Keyboard mapping

The window calls `keys_to_command(held_keys, previous)` once per screen period (0.05 s) with
Ursina's `held_keys` (key name → 0 or 1). It returns a `PilotCommand`:

| Key | Field of `PilotCommand` | Value while held | Meaning |
|---|---|---|---|
| W / S | `pitch` | +1 / −1 | nose down and fly forward / nose up and fly back |
| D / A | `roll` | +1 / −1 | tilt and fly right / left |
| Q / E | `yaw` | +1 / −1 | turn left / right |
| Space | `throttle` | 1.0 | climb |
| Shift | `throttle` | 0.0 | descend |
| neither Space nor Shift (or both) | `throttle` | 0.5 | hold the current altitude |

Every value depends only on the keys held *now*. When a key is released its value goes back
to 0 (or 0.5 for the throttle). Opposite keys held together cancel each other.

The signs follow the sign convention of the simulator (`docs/ROTOR_LAYOUT.md`): positive pitch
is nose down and moves the vehicle forward (+x), positive roll lifts the left side and moves it
right (−y), positive yaw turns it left. They were checked against the equations of motion: in
the model $\dot v_x = \cos\phi \sin\theta\, U_1/m$ at zero yaw, so $\theta > 0$ accelerates
forward, and $\dot v_y = -\sin\phi\, U_1/m$, so $\phi > 0$ accelerates towards −y (right).

Ursina reports the Shift key under three names (`shift`, `left shift`, `right shift`); all
three mean "descend". This was checked in the Ursina 8.3 source code.

`keys_to_command` also accepts a keyword `dt` (default 0.05 s, one screen period). It is no
longer used, but kept so that older callers still work.

## From pilot command to thrust and torques

The engine calls `command_to_control(cmd, state, params)` every control period (10 ms). It
returns a `ControlInput`: total thrust $U_1$ and torques $U_2, U_3, U_4$. All constants are at
the top of `manual.py`, with their units.

## Altitude hold: a vertical speed loop

The throttle sets a wanted vertical speed:

$$
v_{z,target} = (\text{throttle} - 0.5) \cdot 2 \cdot v_{climb}, \qquad v_{climb} = 2\ \text{m/s}
$$

so Space asks for +2 m/s, Shift for −2 m/s and no key for 0 m/s. The thrust is

$$
U_1 = \frac{m\,\big(g + K_{vz}\,(v_{z,target} - v_z)\big)}{\max(\cos\phi \cos\theta,\ 0.7)},
\qquad 0 \le U_1 \le 6\, b\, \omega_{max}^2
$$

Without the division (level vehicle and no drag), $m \dot v_z = U_1 - m g$ gives
$\dot v_z = K_{vz}(v_{z,target} - v_z)$: a first-order loop with time constant $1/K_{vz}$.
With $K_{vz} = 4$ 1/s the time constant is 0.25 s. This value was chosen by comparing 2, 3, 4
and 6 1/s in the simulator: 4 is the fastest value whose thrust stays below the maximum
(27.3 N of 30.1 N when Space is pressed in a hover); at 6 1/s the thrust hits the limit.

The division by $\cos\phi\cos\theta$ is the **tilt compensation**: when the vehicle tilts, only
this share of the thrust points up, so the thrust is raised to keep the vertical part. Above
about 45° of tilt ($\cos\phi\cos\theta < 0.7$) it is not raised further.

**On the ground** ($z \le 0.01$ m) with throttle 0.5 or less, the result is zero thrust and zero
torques: the motors idle, so the vehicle does not "hover" on the ground and rests there.

## Angle mode: roll and pitch

Roll and pitch commands are wanted tilt angles, $\phi_{target} = \text{roll} \cdot 25°$ and
$\theta_{target} = \text{pitch} \cdot 25°$. A PD controller gives the torque:

$$
U_2 = K_{p,\phi}(\phi_{target} - \phi) - K_{d,\phi}\, p, \qquad
U_3 = K_{p,\theta}(\theta_{target} - \theta) - K_{d,\theta}\, q
$$

For one axis with inertia $I$, $I\ddot\phi = U_2$ gives the closed loop
$\ddot\phi + \frac{K_d}{I}\dot\phi + \frac{K_p}{I}\phi = \frac{K_p}{I}\phi_{target}$, a
second-order system. The gains are computed from the inertias in the parameters, so they follow
the values typed in the panel:

$$
K_p = I\,\omega_n^2, \qquad K_d = 2\,\zeta\,\omega_n\, I, \qquad \omega_n = 8\ \text{rad/s},\ \zeta = 1
$$

$\zeta = 1$ (critical damping) means no overshoot; $\omega_n = 8$ rad/s settles within 2 % in
about $5.8/\omega_n \approx 0.75$ s. With the default inertias:

| Axis | Inertia [kg·m²] | $K_p$ [N·m/rad] | $K_d$ [N·m·s/rad] |
|---|---|---|---|
| Roll | $I_{xx} = 0.0411$ | 2.630 | 0.658 |
| Pitch | $I_{yy} = 0.0478$ | 3.059 | 0.765 |

The roll and pitch torques are limited to 1.5 N·m. The largest torque a full command asks for
is $2.63 \times 0.436 \approx 1.15$ N·m; the mixer can give about 2 N·m at 25° of tilt, so the
limit is never the reason a command is not met.

## Yaw: rate control

The yaw command is a wanted turn rate, $r_{target} = \text{yaw} \cdot 90°/\text{s}$:

$$
U_4 = K_{yaw}\,(r_{target} - r), \qquad K_{yaw} = \frac{I_{zz}}{\tau_{yaw}} = \frac{0.0599}{0.2} \approx 0.30\ \text{N·m·s/rad}
$$

$I_{zz}\dot r = U_4$ then is a first-order loop with time constant $\tau_{yaw} = 0.2$ s. The
yaw torque is limited to 0.5 N·m.

## Settings panel

![Figure 4.3. Settings panel open in the window (manual mode: the target fields are grey).](../figures/config_panel.png){width=100%}

## Panel fields and checks

The table `FIELDS` describes every input: name, label, unit, default value (taken from
`HexacopterParams()` and `SimulationConfig()`) and allowed range.

| Group | Fields | Range |
|---|---|---|
| Hexacopter | mass; arm length; $I_{xx}, I_{yy}, I_{zz}$; thrust factor $b$; drag factor $d$ | 0.1–10 kg; 0.05–2 m; $10^{-4}$–1 kg·m²; $10^{-7}$–$10^{-3}$; $10^{-8}$–$10^{-4}$ |
| Initial state | position x, y, z; velocity vx, vy, vz | ±1000 m (z 0–1000 m); ±50 m/s |
| Target (auto mode) | x, y, z | ±1000 m (z 0–1000 m) |
| Time steps | modelling, controlling | 0.1–50 ms; 0.1 ms–1 s |
| Choices | integrator; control mode | euler / rk4; manual / auto |

`parse_values(texts)` turns the typed texts into `HexacopterParams` and `SimulationConfig` or
raises `ValueError` with one message for the status line. It checks, in this order:

1. the text is a finite number (a comma is accepted as decimal point);
2. a height (initial z, target z) is not below the ground;
3. the value is in its range (this also rejects a mass or a time step of 0 or less);
4. a choice is one of the allowed words;
5. the controlling time step is a whole multiple of the modelling time step, and not longer
   than the screen period (0.05 s): the same rules as `SimulationEngine.reset()`;
6. the rotors can lift the vehicle: the hover rotor speed $\sqrt{m g / (6 b)}$ must be below the
   maximum rotor speed. Otherwise the run could start but the vehicle would never take off.

## Start, Stop and Reset

The logic of the buttons is in the class `PanelLogic`, which has no Ursina code; `ConfigPanel`
only draws and forwards clicks and keys to it. The window gives it three callbacks from
`EngineControls(engine)`:

| Button | What happens |
|---|---|
| Start | Check the fields. If they are invalid: message, nothing starts. If they differ from the engine's values: `engine.reset(params, config)` (a new run from the initial state). Then `engine.start()`. A refusal of the engine is shown, for example "Auto mode is not available yet: …" before the PID is connected to the engine |
| Stop | `engine.stop()`. Start afterwards with the same values continues the same flight |
| Reset (or the R key) | Check the fields, then `engine.reset(params, config)`: back to the initial state, stopped |

While the engine runs, all fields and choices are locked (grey); Stop unlocks them. The target
fields are only editable in auto mode.

## The panel inside the window

The panel is opened and closed with **Tab**. It sits in the free band between the HUD boxes of
the visualization. While it is closed, one line at the top of the screen shows the keys, the
state (RUNNING / STOPPED) and the last message, for example
`[Tab] settings   [R] reset   RUNNING   |   Running - Stop to change values`.

Two details keep typing and flying apart:

* `ConfigPanel.is_typing` is True while a text field has the keyboard. The window then gives
  `keys_to_command` an empty key set, so typing "w" into a field does not fly the vehicle
  forward, and the vehicle holds its altitude and attitude meanwhile.
* Tab and R are ignored while typing (Tab moves to the next field, R is a character). The
  panel's key handler is created before the fields so that it sees the typing state first.

## Connection to the window (`app.py`)

The visualization module (Kerem's) needed a small change, reviewed by Kerem: it creates the
panel with `EngineControls(engine)`, no longer starts the engine by itself (`start=False` by
default, the user presses Start), and passes `{}` instead of `held_keys` while
`panel.is_typing` is True.

## A manual flight

![Figure 4.4. Hovering at 11 m in manual mode after a keyboard flight: rotors at the hover speed of 439 rad/s, vertical speed 0.](../figures/manual_flight.png){width=100%}
