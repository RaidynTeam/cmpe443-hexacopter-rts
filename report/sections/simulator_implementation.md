# Simulator Implementation

## Modules

The simulator is written in Python with NumPy. It contains only physics: it has no threads, no
screen output and no keyboard input.

| Module | Function | Purpose |
|---|---|---|
| `hexacopter/common/params.py` | `HexacopterParams` | Parameter values with sources |
| `hexacopter/simulator/model.py` | `rotor_forces` | Rotor speeds to $U_1..U_4$ |
| `hexacopter/simulator/model.py` | `state_derivative` | Equations of motion, returns $\dot{\mathbf{x}}$ |
| `hexacopter/simulator/mixer.py` | `allocation_matrix` | The 4x6 matrix $A$ |
| `hexacopter/simulator/mixer.py` | `control_to_rotor_speeds` | $U_1..U_4$ to six limited rotor speeds |
| `hexacopter/simulator/mixer.py` | `rotor_speeds_to_control` | Rotor speeds back to $U_1..U_4$ |
| `hexacopter/simulator/integrators.py` | `euler_step`, `rk4_step` | One integration step |
| `hexacopter/simulator/step.py` | `simulate_step` | One complete simulation step |

`state_derivative` is a pure function: the result depends only on its arguments and nothing is
modified. This is necessary because RK4 evaluates it four times in each step.

## Integration methods

Both methods advance $\dot{\mathbf{x}} = f(\mathbf{x})$ by one time step $\Delta t$.

Euler uses the slope at the start of the step:

$$
\mathbf{x}_{n+1} = \mathbf{x}_n + \Delta t\, f(\mathbf{x}_n)
$$

Runge-Kutta 4 combines four slopes:

$$
\begin{aligned}
k_1 &= f(\mathbf{x}_n) \\
k_2 &= f(\mathbf{x}_n + \frac{\Delta t}{2} k_1) \\
k_3 &= f(\mathbf{x}_n + \frac{\Delta t}{2} k_2) \\
k_4 &= f(\mathbf{x}_n + \Delta t\, k_3) \\
\mathbf{x}_{n+1} &= \mathbf{x}_n + \frac{\Delta t}{6}(k_1 + 2k_2 + 2k_3 + k_4)
\end{aligned}
$$

## Simulation step and interface to the engine

```python
simulate_step(state, control, params, dt, method="rk4") -> HexacopterState
```

One call does the following:

1. The mixer converts the requested thrust and torques into six rotor speeds.
2. Euler or RK4 advances the state by `dt`. The rotor speeds stay constant during the step.
3. The ground constraint is applied. If $z \le 0$, then $z = 0$ and $v_z = \max(v_z, 0)$. If the
   thrust is also smaller than the weight, the horizontal velocity, the angular rates, roll and
   pitch are set to zero, so the vehicle rests level. The yaw angle is kept.
4. A new state is returned with the time increased by `dt`. The input state is not changed.

In the system design, the real-time engine calculates a new control input every `dt_control`
(default 10 ms) and then calls `simulate_step` `dt_control / dt_model` times (default
10 ms / 2 ms = 5 calls).

The tests of the simulator, the comparison of Euler and RK4 and the execution time are
described in section 5.1.
