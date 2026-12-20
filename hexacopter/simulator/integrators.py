"""Numerical integration methods required by the task: Euler and Runge-Kutta.

Owner: Simulator.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

Derivative = Callable[[np.ndarray], np.ndarray]


def euler_step(f: Derivative, x: np.ndarray, dt: float) -> np.ndarray:
    """One explicit Euler step: x(t+dt) = x(t) + dt * f(x)."""
    return x + dt * f(x)


def rk4_step(f: Derivative, x: np.ndarray, dt: float) -> np.ndarray:
    """One classical 4th-order Runge-Kutta step."""
    k1 = f(x)                  # slope at the start
    k2 = f(x + dt / 2 * k1)    # slope at the middle, reached with k1
    k3 = f(x + dt / 2 * k2)    # slope at the middle again, reached with k2
    k4 = f(x + dt * k3)        # slope at the end, reached with k3
    return x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


INTEGRATORS = {"euler": euler_step, "rk4": rk4_step}
