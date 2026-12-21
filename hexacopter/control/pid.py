"""Automatic position hold for the course simulator, tuned near hover."""
from math import atan2, cos, hypot, isfinite, sin

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import ControlInput, HexacopterState


class PID:
    """Symmetric output limit with conditional integration at saturation."""

    def __init__(self, kp: float, ki: float, kd: float, limit: float | None = None):
        if not all(isfinite(k) and k >= 0 for k in (kp, ki, kd)):
            raise ValueError("Gains must be finite and nonnegative")
        if limit is not None and (not isfinite(limit) or limit <= 0):
            raise ValueError("Limit must be positive and finite")
        self.kp, self.ki, self.kd, self.limit = kp, ki, kd, limit
        self.reset()

    def reset(self):
        self._previous = None
        self._integral = 0.0

    def update(self, error: float, dt: float, *, rate=None) -> float:
        if not isfinite(dt) or dt <= 0 or not isfinite(error):
            raise ValueError("Expected a finite error and positive finite dt")
        if rate is None:
            rate = 0.0 if self._previous is None else (error - self._previous) / dt
        if not isfinite(rate):
            raise ValueError("Invalid error rate")
        self._previous = error
        proposed = self._integral + self.ki * error * dt
        output = self.kp * error + proposed + self.kd * rate
        if self.limit is not None and abs(output) > self.limit:
            if output * error <= 0:
                self._integral = proposed
            return max(-self.limit, min(self.limit, output))
        self._integral = proposed
        return output


class PositionController:
    """Horizontal PD sets tilt. Four PID loops control height and attitude.

    The heading is held at yaw_target (rad), normally the yaw at start.
    """

    def __init__(self, params: HexacopterParams, yaw_target: float = 0.0):
        self.params = params
        if params.mass <= 0 or not isfinite(params.mass):
            raise ValueError("Invalid mass")
        max_acc = 6 * params.thrust_factor * params.max_rotor_speed**2 / params.mass
        if not isfinite(max_acc) or max_acc <= GRAVITY:
            raise ValueError("Insufficient thrust for takeoff")
        self.max_acc = max_acc
        # Reserve thrust for tilt and torque. Gains are simulation defaults.
        self.height = PID(6.25, 0.06, 4.8, min(5., .8 * (max_acc - GRAVITY)))
        self.roll = PID(144., 1., 22., 9.)
        self.pitch = PID(144., 1., 22., 9.)
        self.yaw = PID(36., .3, 11., 3.)
        self.reset(yaw_target)

    def reset(self, yaw_target: float = 0.0):
        """Clear the four integrators and set the heading to hold."""
        if not isfinite(yaw_target):
            raise ValueError("Invalid yaw target")
        for loop in (self.height, self.roll, self.pitch, self.yaw):
            loop.reset()
        self.yaw_target = yaw_target

    def compute(self, state: HexacopterState, target: tuple, dt: float) -> ControlInput:
        tx, ty, tz = target
        if not all(isfinite(v) for v in target) or tz < 0:
            raise ValueError("Invalid target position")
        x, y, z = state.position
        vx, vy, vz = state.velocity
        phi, theta, psi = state.attitude
        p, q, r = state.angular_rates
        # Earth-frame acceleration demand. Limit horizontal acceleration
        # before rotating into the vehicle's forward/left axes.
        ax, ay = 1.4 * (tx - x) - 2.1 * vx, 1.4 * (ty - y) - 2.1 * vy
        scale = max(1., hypot(ax, ay) / 2.)
        forward = (ax * cos(psi) + ay * sin(psi)) / scale
        left = (-ax * sin(psi) + ay * cos(psi)) / scale
        up = GRAVITY + self.height.update(tz - z, dt, rate=-vz)
        roll_ref = atan2(-left, hypot(up, forward))
        pitch_ref = atan2(forward, up)
        # Wrapped into [-pi, pi], so the vehicle turns the short way.
        yaw_error = atan2(sin(self.yaw_target - psi), cos(self.yaw_target - psi))
        # Use measured rates for damping, avoiding spikes on target changes.
        vertical = max(.5, cos(phi) * cos(theta))
        m = self.params
        return ControlInput(
            thrust=m.mass * min(self.max_acc, up / vertical),
            tau_roll=m.ixx * self.roll.update(roll_ref - phi, dt, rate=-p),
            tau_pitch=m.iyy * self.pitch.update(pitch_ref - theta, dt, rate=-q),
            tau_yaw=m.izz * self.yaw.update(yaw_error, dt, rate=-r),
        )
