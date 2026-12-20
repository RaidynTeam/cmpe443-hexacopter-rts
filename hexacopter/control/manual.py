"""Manual control: keyboard keys -> PilotCommand -> ControlInput.

Owner: User interface.

Key map (also goes into the user guide):
    W / S          pitch forward / back
    A / D          roll left / right
    Q / E          yaw left / right
    Space / Shift  climb / descend (hold); neither: hold altitude

Throttle meaning (PilotCommand.throttle, altitude-hold):
    1.0  climb at MAX_CLIMB_RATE        (Space held)
    0.5  hold the current altitude      (neither or both held)
    0.0  descend at MAX_CLIMB_RATE      (Shift held)
    command_to_control turns it into a wanted vertical speed
    target_vz = (throttle - 0.5) * 2 * MAX_CLIMB_RATE and controls the thrust towards it.

Sign convention (docs/ROTOR_LAYOUT.md, E-frame x forward, y left, z up):
    pitch > 0  nose down, the vehicle moves forward (+x)  -> W gives +1
    roll  > 0  left side up, the vehicle moves right (-y) -> D gives +1
    yaw   > 0  turn left (counter-clockwise from above)   -> Q gives +1
"""
from __future__ import annotations

from math import cos, radians

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import (P, PHI, Q, R, THETA, VZ, Z, ControlInput,
                                     HexacopterState, PilotCommand)

DEFAULT_DT = 0.05    # [s] one screen period (config.dt_visualization); unused, see keys_to_command

# --- Vertical speed loop (altitude-hold) ---
MAX_CLIMB_RATE = 2.0            # [m/s] climb / descent speed for throttle 1.0 / 0.0
# m*vz' = thrust - m*g gives the 1st-order loop vz' = K_VZ*(target_vz - vz)
# with time constant 1/K_VZ.
K_VZ = 4.0                      # [1/s] time constant 0.25 s
GROUND_LEVEL = 0.01             # [m] at or below this height the vehicle counts as on the ground

# --- Angle mode (command_to_control) ---
MAX_TILT = radians(25.0)        # [rad] roll/pitch angle for a full command (+-1)
MAX_YAW_RATE = radians(90.0)    # [rad/s] yaw rate for a full command (+-1)
# Roll/pitch gains are computed from the inertia I so that the closed loop
# I*angle'' = Kp*(target - angle) - Kd*rate behaves like a 2nd-order system
# with natural frequency NATURAL_FREQ and damping DAMPING:
#     Kp = I * NATURAL_FREQ^2,  Kd = 2 * DAMPING * NATURAL_FREQ * I.
NATURAL_FREQ = 8.0              # [rad/s] settles (within 2 %) in about 0.75 s = 5.8 / NATURAL_FREQ
DAMPING = 1.0                   # [-] critically damped: no overshoot
# Yaw: Izz*r' = Kyaw*(target - r) is 1st order with time constant Izz/Kyaw.
YAW_TIME_CONSTANT = 0.2         # [s] so Kyaw = Izz / YAW_TIME_CONSTANT
MAX_TILT_TORQUE = 1.5           # [N*m] limit for roll/pitch torque (the mixer gives about 2 at 25 deg tilt)
MAX_YAW_TORQUE = 0.5            # [N*m] limit for yaw torque
MIN_TILT_COS = 0.7              # [-] tilt compensation stops growing beyond about 45 deg

# Key names as Ursina's held_keys uses them (checked in ursina 8.3 input_handler.py and
# main.py): Panda3D sends "shift" for either Shift key and also "lshift"/"rshift",
# which Ursina renames to "left shift"/"right shift". Any of them means "descend".
THROTTLE_UP_KEYS = ("space",)
THROTTLE_DOWN_KEYS = ("shift", "left shift", "right shift")


def _held(held_keys: dict, names) -> bool:
    """True if any of the named keys is held. Missing keys count as not held."""
    return any(held_keys.get(name, 0) for name in names)


def _axis_names(held_keys: dict, positive, negative) -> float:
    """+1 if only a positive key is held, -1 if only a negative one, else 0."""
    return float(_held(held_keys, positive)) - float(_held(held_keys, negative))


def _axis(held_keys: dict, positive: str, negative: str) -> float:
    """The same for one key on each side."""
    return _axis_names(held_keys, (positive,), (negative,))


def keys_to_command(held_keys: dict, previous: PilotCommand, *,
                    dt: float = DEFAULT_DT) -> PilotCommand:
    """Build a PilotCommand from the keys held at this moment.

    held_keys: key name -> 0/1, like Ursina's held_keys.
    previous:  the command of the last call. Not used any more; kept so that
               hexacopter/visualization/app.py can call keys_to_command(held_keys, previous).
    dt:        not used any more; kept (keyword only, default one screen period
               0.05 s) for compatibility with earlier callers.
    Every value depends only on the keys held now, and goes back when they are released:
    throttle 1.0 (Space), 0.0 (Shift), 0.5 (neither or both); roll, pitch, yaw -1, 0, +1.
    """
    throttle = 0.5 + 0.5 * _axis_names(held_keys, THROTTLE_UP_KEYS, THROTTLE_DOWN_KEYS)
    return PilotCommand(
        throttle=throttle,
        roll=_axis(held_keys, "d", "a"),
        pitch=_axis(held_keys, "w", "s"),
        yaw=_axis(held_keys, "q", "e"),
    )


def command_to_control(cmd: PilotCommand, state: HexacopterState,
                       params: HexacopterParams) -> ControlInput:
    """Turn the pilot's normalised command into thrust and torques ("angle mode").

    Called by the engine every dt_control (10 ms by default).
    Throttle = wanted vertical speed, roll/pitch = wanted tilt angle, yaw = wanted turn rate.
    """
    phi, theta = state.vector[PHI], state.vector[THETA]
    p, q, r = state.vector[P], state.vector[Q], state.vector[R]

    # On the ground and not asked to climb: motors idle, so it does not "hover" on the ground.
    if state.vector[Z] <= GROUND_LEVEL and cmd.throttle <= 0.5:
        return ControlInput()

    # Thrust: vertical speed loop, then tilt compensation so the vertical part is as wanted.
    target_vz = (cmd.throttle - 0.5) * 2.0 * MAX_CLIMB_RATE
    vertical = params.mass * (GRAVITY + K_VZ * (target_vz - state.vector[VZ]))
    maximum = 6.0 * params.thrust_factor * params.max_rotor_speed ** 2
    tilt = max(cos(phi) * cos(theta), MIN_TILT_COS)
    thrust = min(max(vertical / tilt, 0.0), maximum)

    # Roll and pitch: PD controller on the angle. Gains from the inertias (see top of file).
    kp_roll, kd_roll = params.ixx * NATURAL_FREQ ** 2, 2 * DAMPING * NATURAL_FREQ * params.ixx
    kp_pitch, kd_pitch = params.iyy * NATURAL_FREQ ** 2, 2 * DAMPING * NATURAL_FREQ * params.iyy
    tau_roll = kp_roll * (cmd.roll * MAX_TILT - phi) - kd_roll * p
    tau_pitch = kp_pitch * (cmd.pitch * MAX_TILT - theta) - kd_pitch * q

    # Yaw: P controller on the yaw rate.
    k_yaw = params.izz / YAW_TIME_CONSTANT
    tau_yaw = k_yaw * (cmd.yaw * MAX_YAW_RATE - r)

    return ControlInput(
        thrust=thrust,
        tau_roll=_clip(tau_roll, MAX_TILT_TORQUE),
        tau_pitch=_clip(tau_pitch, MAX_TILT_TORQUE),
        tau_yaw=_clip(tau_yaw, MAX_YAW_TORQUE),
    )


def _clip(value: float, limit: float) -> float:
    return min(max(value, -limit), limit)
