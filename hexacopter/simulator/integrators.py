"""Numerical integration methods required by the task: Euler and Runge-Kutta.

Owner: Simulator.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

Derivative = Callable[[np.ndarray], np.ndarray]


def euler_step(f: Derivative, x: np.ndarray, dt: float) -> np.ndarray:
    """One explicit Euler step: x(t+dt) = x(t) + dt * f(x)."""
    raise NotImplementedError("Simulator owner: implement Euler")


def rk4_step(f: Derivative, x: np.ndarray, dt: float) -> np.ndarray:
    """One classical 4th-order Runge-Kutta step."""
    raise NotImplementedError("Simulator owner: implement RK4")


INTEGRATORS = {"euler": euler_step, "rk4": rk4_step}
