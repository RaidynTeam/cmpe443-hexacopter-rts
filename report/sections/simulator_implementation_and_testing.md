# Simulator Implementation and Testing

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
k_2 &= f(\mathbf{x}_n + \tfrac{\Delta t}{2} k_1) \\
k_3 &= f(\mathbf{x}_n + \tfrac{\Delta t}{2} k_2) \\
k_4 &= f(\mathbf{x}_n + \Delta t\, k_3) \\
\mathbf{x}_{n+1} &= \mathbf{x}_n + \tfrac{\Delta t}{6}(k_1 + 2k_2 + 2k_3 + k_4)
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

## Tests

The automatic tests are in `tests/test_simulator.py` and run with `pytest`. All of them pass.

| Test | Expected result | Result |
|---|---|---|
| Hover speed, level attitude | Linear and angular accelerations are zero (tolerance $10^{-9}$) | Pass |
| Rotors off | $\dot v_z = -g$, all other accelerations zero | Pass |
| Left rotors faster than right rotors | $\dot p > 0$, $\dot q = 0$ | Pass |
| Maximum total thrust | 2.0 ± 0.05 times the weight | Pass |
| Mixer round trip $U \to \omega \to U$, 5 cases | Same $U$ as requested | Pass |
| Mixer with too strong or negative commands | All speeds between 0 and $\omega_{max}$ | Pass |
| Hover for 5 s, Euler and RK4 | Position change below 1 mm | Pass |
| Free fall for 1 s without drag, RK4 | $z = z_0 - g t^2/2$ (tolerance $10^{-9}$ m) | Pass |
| Free fall for 1 s without drag, Euler | Error equals the theoretical $g\,t\,\Delta t/2$ = 9.81 mm at $\Delta t$ = 2 ms | Pass |
| Rotors off on the ground, Euler and RK4 | State stays exactly zero | Pass |
| Landing with horizontal speed and roll rate | Vehicle stops at $z = 0$ | Pass |
| Landing with a tilted attitude | Roll and pitch become zero, yaw is kept | Pass |
| Thrust of 1.2 times the weight on the ground | Vehicle takes off | Pass |
| Euler against RK4 | RK4 error is more than 1000 times smaller; Euler error is proportional to $\Delta t$ | Pass |

The mixer round trip uses the matrix $A$ in one direction and the equations of `rotor_forces` in
the other direction, so it also checks that the mixer and the model agree.

## Euler and RK4 comparison

Scenario: start at $z = 10$ m, hover thrust, constant roll and pitch torques of 0.01 N·m, 2 s of
flight. The reference is RK4 with $\Delta t = 10^{-5}$ s. The error is the distance between the
final position and the reference position. The script is `scripts/compare_integrators.py`.

| $\Delta t$ [s] | Euler error [m] | RK4 error [m] |
|---|---|---|
| 0.001 | 5.608·10⁻³ | 2.896·10⁻¹³ |
| 0.002 | 1.121·10⁻² | 3.971·10⁻¹³ |
| 0.005 | 2.795·10⁻² | 6.857·10⁻¹² |
| 0.010 | 5.566·10⁻² | 1.074·10⁻¹⁰ |
| 0.020 | 1.104·10⁻¹ | 1.716·10⁻⁹ |

![Euler and RK4 position error for different time steps](../figures/integrator_error.png)

*Figure 2. Position error after 2 s against the time step, on logarithmic axes.*

When the time step is halved, the Euler error is halved, as expected for a first-order method. From
0.02 s to 0.01 s the RK4 error becomes 16 times smaller, as expected for a fourth-order method.
Below 0.005 s the RK4 error decreases more slowly because it reaches the rounding error of
double-precision numbers. At the default step of 2 ms the Euler error is about 11 mm after 2 s and
the RK4 error is negligible, so RK4 is the default method.

## Execution time

One RK4 `simulate_step` call takes about 106 µs on average (five runs of 20 000 calls, between 104.7
and 106.7 µs; AMD Ryzen 7 7735HS, Windows 11, Python 3.14). This is about 5 % of the 2 ms model step.
The value is an average and not a worst-case execution time.
