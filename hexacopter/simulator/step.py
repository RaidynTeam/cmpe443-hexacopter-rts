"""One simulation step: the only function the real-time engine has to call.

Owner: Simulator. The signature is the contract with the engine
(docs/tasks/2-selver-engine.md, step 1).
"""
from __future__ import annotations

from hexacopter.common.params import GRAVITY, HexacopterParams
from hexacopter.common.types import (P, PHI, R, THETA, VX, VY, VZ, Z,
                                     ControlInput, HexacopterState)
from hexacopter.simulator.integrators import INTEGRATORS
from hexacopter.simulator.mixer import control_to_rotor_speeds, rotor_speeds_to_control
from hexacopter.simulator.model import state_derivative


def simulate_step(state: HexacopterState, control: ControlInput,
                  params: HexacopterParams, dt: float,
                  method: str = "rk4") -> HexacopterState:
    """Return the new state after dt seconds. The input state is not changed.

    method is "euler" or "rk4". The rotor speeds stay constant during dt.
    """
    rotor_speeds = control_to_rotor_speeds(control, params)

    def f(x):
        return state_derivative(x, rotor_speeds, params)

    x = INTEGRATORS[method](f, state.vector, dt)

    # Ground constraint: the vehicle cannot go below z = 0.
    if x[Z] <= 0.0:
        x[Z] = 0.0
        x[VZ] = max(x[VZ], 0.0)
        thrust = rotor_speeds_to_control(rotor_speeds, params).thrust
        if thrust < params.mass * GRAVITY:  # too weak to lift off: it rests level
            x[[VX, VY]] = 0.0
            x[[PHI, THETA]] = 0.0
            x[P:R + 1] = 0.0

    return HexacopterState(state.time + dt, x, rotor_speeds)
