# Simulator Tests

The simulator was tested on its own, without the real-time engine and without the window.

## Automatic tests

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

![Figure 5.1. Euler and RK4 position error after 2 s against the time step, on logarithmic axes.](../figures/integrator_error.png){width=100%}

When the time step is halved, the Euler error is halved, as expected for a first-order method. From
0.02 s to 0.01 s the RK4 error becomes 16 times smaller, as expected for a fourth-order method.
Below 0.005 s the RK4 error decreases more slowly because it reaches the rounding error of
double-precision numbers. At the default step of 2 ms the Euler error is about 11 mm after 2 s and
the RK4 error is negligible, so RK4 is the default method.

## Execution time

One RK4 `simulate_step` call takes about 106 µs on average (five runs of 20 000 calls, between 104.7
and 106.7 µs; AMD Ryzen 7 7735HS, Windows 11, Python 3.14). This is about 5 % of the 2 ms model step.
The value is an average and not a worst-case execution time.
