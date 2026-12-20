# Task 4 - User interface and keyboard control (Ekrem Cantürk)

Branch: `feature/ui`

## Goal

Let the user arrange the RTS before and during a run, and fly the hexacopter with the keyboard.

## Files you own

* `hexacopter/ui/config_panel.py`
* `hexacopter/control/manual.py`
* `tests/test_ui.py`, `tests/test_manual.py`

## Must support (task document)

* Inputs: mass, arm length, inertias, thrust and drag factors, initial position,
  initial velocity, time step for modelling, time step for controlling.
* Choices: integrator (Euler / RK4), control mode (manual / auto PID), PID target position.
* Buttons: Start, Stop, Reset. Invalid input (negative mass, dt <= 0 ...) shows an error
  and does not start.

## Steps

1. **Keyboard mapping** (`keys_to_command`): W/S pitch, A/D roll, Q/E yaw,
   Space/Shift throttle up/down, R reset. Throttle changes smoothly and keeps its value;
   roll/pitch/yaw go back to 0 when keys are released. Unit-test it with fake key dicts.
2. **Command to control** (`command_to_control`): throttle 0.5 is about hover thrust
   (`m*g`), roll/pitch/yaw scaled to torque limits you choose and document.
3. **Config panel** (`ConfigPanel`): fields pre-filled from `HexacopterParams()` and
   `SimulationConfig()`; `read_values()` validates and returns the objects;
   buttons call `on_start`, `on_stop`, `on_reset`.
4. **Agree with Kerem** on where the panel lives (Ursina UI inside the same window is the default
   plan) and build it there. Until the engine exists, the callbacks just print.
5. Write the key map table for the user guide.

## Report sections

User interface design, keyboard control, user guide (instruction to a user).
