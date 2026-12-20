"""Text shown on the screen: OSD, last-10 table, parameters, timing.

Pure string formatting, no Ursina import, so it can be unit-tested.
All texts use a monospace font in the window, so columns line up with spaces.
"""
from __future__ import annotations

import math

from hexacopter.common.params import HexacopterParams
from hexacopter.common.types import HexacopterState, SimulationConfig

TABLE_HEADER = ("     t[s]     x[m]     y[m]     z[m]   vx[m/s]   vy[m/s]   vz[m/s]")
TABLE_ROWS = 10


def format_history_table(history: list[HexacopterState], rows: int = TABLE_ROWS) -> str:
    """Last `rows` positions and velocities, newest first.

    `history` is StateHistory.snapshot(): oldest first, newest last.
    Missing rows (right after Start) are filled with dashes, so the table keeps its size.
    """
    lines = [f"LAST {rows} STATES (every 0.05 s)", TABLE_HEADER]
    newest_first = list(reversed(history[-rows:]))
    for state in newest_first:
        x, y, z = state.position
        vx, vy, vz = state.velocity
        lines.append(f"{state.time:9.2f}{x:9.2f}{y:9.2f}{z:9.2f}"
                     f"{vx:10.2f}{vy:10.2f}{vz:10.2f}")
    for _ in range(rows - len(newest_first)):
        lines.append(f"{'-':>9}" * 4 + f"{'-':>10}" * 3)
    return "\n".join(lines)


def format_parameters(params: HexacopterParams, config: SimulationConfig) -> str:
    """Current parameters of the system."""
    return "\n".join([
        "PARAMETERS",
        f"mass        {params.mass:8.3f} kg",
        f"arm length  {params.arm_length:8.3f} m",
        f"Ixx Iyy Izz {params.ixx:.4f} {params.iyy:.4f} {params.izz:.4f} kg m^2",
        f"thrust b    {params.thrust_factor:8.2e} N s^2",
        f"drag d      {params.drag_factor:8.2e} N m s^2",
        f"max rotor   {params.max_rotor_speed:8.1f} rad/s",
        f"integrator  {config.integrator.upper():>8}",
        f"dt model    {config.dt_model * 1000:8.1f} ms",
        f"dt control  {config.dt_control * 1000:8.1f} ms",
        f"dt screen   {config.dt_visualization * 1000:8.1f} ms",
        f"mode        {config.control_mode.upper():>8}",
    ])


def format_osd(state: HexacopterState, params: HexacopterParams) -> str:
    """FPV-style on-screen display: altitude, speeds, attitude, thrust."""
    x, y, z = state.position
    vx, vy, vz = state.velocity
    phi, theta, psi = (math.degrees(a) for a in state.attitude)
    ground_speed = math.hypot(vx, vy)
    heading = (-math.degrees(state.attitude[2])) % 360.0   # compass: clockwise from north
    hover = params.hover_rotor_speed()
    mean_speed = float(sum(state.rotor_speeds)) / 6.0
    # Thrust grows with speed squared, so this is the share of the maximum thrust.
    thrust = 100.0 * (mean_speed / params.max_rotor_speed) ** 2 if params.max_rotor_speed else 0.0
    return "\n".join([
        f"ALT {z:7.2f} m   VS {vz:+6.2f} m/s   GS {ground_speed:6.2f} m/s",
        f"ROLL {phi:+6.1f}   PITCH {theta:+6.1f}   YAW {psi:+7.1f}   HDG {heading:05.1f}",
        f"POS x {x:+8.2f}  y {y:+8.2f}   T {state.time:7.2f} s",
        f"THRUST {thrust:5.1f} %   ROTOR {mean_speed:5.0f} rad/s (hover {hover:.0f})",
    ])


def format_timing(stats: dict, screen: dict | None = None) -> str:
    """Timing of the engine thread (from engine.timing_stats()) and of the screen task.

    A worker error is not shown here; the app prints it on the status line.
    """
    lines = [
        "TIMING (engine)",
        f"period     {stats.get('period', 0.0) * 1000:7.2f} ms",
        f"jitter     {stats.get('jitter', 0.0) * 1000:+7.2f} ms",
        f"exec       {stats.get('execution_time', 0.0) * 1000:7.3f} ms",
        f"WCET       {stats.get('worst_execution_time', 0.0) * 1000:7.3f} ms",
        f"misses     {stats.get('deadline_misses', 0):7d}",
        f"cycles     {stats.get('cycles', 0):7d}",
    ]
    if screen:
        lines += [
            "TIMING (screen)",
            f"period     {screen.get('period', 0.0) * 1000:7.2f} ms",
            f"jitter     {screen.get('jitter', 0.0) * 1000:+7.2f} ms",
            f"frames     {screen.get('frames', 0):7d}",
        ]
    return "\n".join(lines)


class ScreenTimer:
    """Decides when the 20 Hz screen task runs and measures its period and jitter.

    Ursina calls update() once per rendered frame (often 60 Hz). tick(now) returns
    True when at least `period` seconds have passed since the last release.
    Releases are on a fixed grid (origin + k * period), so they do not drift.
    """

    def __init__(self, period: float):
        if period <= 0:
            raise ValueError("period must be positive")
        self.period = period
        self._origin = None
        self._index = 0          # next release is at origin + index * period
        self._previous = None
        self.frames = 0
        self.last_period = 0.0
        self.jitter = 0.0

    def tick(self, now: float) -> bool:
        if self._origin is None:
            self._origin = now
        # Small tolerance: a frame that lands on the grid up to rounding error counts.
        if now < self._origin + self._index * self.period - 1e-9:
            return False
        if self._previous is not None:
            self.last_period = now - self._previous
            self.jitter = self.last_period - self.period
        self._previous = now
        self.frames += 1
        # Next release on the grid; skip slots that are already over.
        self._index = int((now - self._origin) / self.period + 1e-9) + 1
        return True

    def stats(self) -> dict:
        return dict(period=self.last_period, jitter=self.jitter, frames=self.frames)
