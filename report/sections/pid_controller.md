# PID Controller

In automatic mode the hexacopter flies by itself from its initial position to the target
position typed into the settings panel, and stays there. The controller is in
`hexacopter/control/pid.py`; the engine calls it once per control period (10 ms) instead of the
keyboard mapping. As in [3, sec. 4] and [4, sec. 4], the altitude is controlled by a PID that
gives the total thrust $U_1$, and roll, pitch and yaw by one PID each that give the torques
$U_2$, $U_3$, $U_4$. On top of that, an outer position loop turns the horizontal position error
into roll and pitch set-points, because a multirotor can move sideways only by tilting.

## Structure

The controller is a cascade of an outer and an inner loop:

| Loop | Input | Output | Type |
|----------------------|----------------------------|--------------------------------|------------------|
| Horizontal position (outer) | $x_t - x$, $y_t - y$, velocity | horizontal acceleration demand $a_x, a_y$ | PD |
| Height (outer) | $z_t - z$, $v_z$ | vertical acceleration demand | PID |
| Set-points | acceleration demands, yaw $\psi$ | roll and pitch set-points $\phi_{ref}$, $\theta_{ref}$ | geometry |
| Roll, pitch (inner) | $\phi_{ref} - \phi$, $p$ / $\theta_{ref} - \theta$, $q$ | $U_2$, $U_3$ | PID |
| Yaw (inner) | $\psi_{ref} - \psi$, $r$ | $U_4$ | PID |
| Thrust | vertical demand, $\phi$, $\theta$ | $U_1$ | tilt compensation |

The inner loops are about ten times faster than the outer loops (natural frequency 12 rad/s
against 1.2 rad/s, see the gain table), so for the outer loop the attitude follows its
set-point almost at once. This separation of time scales is what makes the cascade stable
without tuning the loops together.

## Outer loops

The horizontal loop is a PD controller in the Earth frame:

$$a_x = 1.4\,(x_t - x) - 2.1\,v_x, \qquad a_y = 1.4\,(y_t - y) - 2.1\,v_y$$

If $\sqrt{a_x^2 + a_y^2}$ is larger than 2 m/s², both are scaled down to that length. This
limits the tilt and keeps a far-away target from producing a steep dive. The demand is then
turned into the vehicle's forward and left directions with the yaw angle:

$$a_f = a_x \cos\psi + a_y \sin\psi, \qquad a_l = -a_x \sin\psi + a_y \cos\psi$$

The height loop gives the upward acceleration, with gravity as a feed-forward term:

$$a_u = g + \mathrm{PID}_z(z_t - z)$$

Its output is limited to 5 m/s² (the smaller of 5 m/s² and 80 % of the thrust reserve
$a_{max} - g$, where $a_{max} = 6\,b\,\omega_{max}^2/m$ = 19.6 m/s² with the default parameters),
so some thrust is always left for the attitude control.

## Set-points and thrust

The tilt that points the thrust vector along the demanded acceleration is:

$$\theta_{ref} = \operatorname{atan2}(a_f,\ a_u), \qquad \phi_{ref} = \operatorname{atan2}\!\left(-a_l,\ \sqrt{a_u^2 + a_f^2}\right)$$

The minus sign comes from the convention of Section 4.1: a positive roll moves the vehicle to
the right, that is towards $-y$. The thrust compensates the tilt, so that its vertical part stays
$m\,a_u$:

$$U_1 = m \cdot \min\!\left(a_{max},\ \frac{a_u}{\max(0.5,\ \cos\phi\cos\theta)}\right)$$

The yaw set-point $\psi_{ref}$ is the heading the vehicle has when Start is pressed. The yaw
error is wrapped into $[-\pi, \pi]$, so the vehicle always turns the short way:

$$e_\psi = \operatorname{atan2}\!\big(\sin(\psi_{ref} - \psi),\ \cos(\psi_{ref} - \psi)\big)$$

Holding the start heading, rather than always turning to $\psi = 0$, means that a flight paused
with Stop and continued with Start does not first turn back to north. After Reset both give
the same result, because the initial yaw is 0.

## The PID loop

All four loops use the class `PID`. One update with error $e_k$ and time step $\Delta t$ = 10 ms:

$$I_k = I_{k-1} + K_i\, e_k\, \Delta t, \qquad u_k = K_p\, e_k + I_k + K_d\, \dot e_k$$

* **Derivative on the measurement.** For $\dot e_k$ the controller passes the measured rate with
  a minus sign ($-v_z$, $-p$, $-q$, $-r$) instead of differencing the error. A jump of the target
  therefore causes no spike in the output.
* **Output limit.** $u_k$ is clipped to $\pm$ the loop's limit.
* **Anti-windup.** When the output is at its limit, the new integral is kept only if it moves the
  output back from the limit ($u_k \cdot e_k \le 0$); otherwise the integral is frozen. Without
  this, the integral would keep growing during a long climb at the limit and the vehicle would
  overshoot far when it reaches the target. The test `test_anti_windup` holds an error of 10 for
  100 steps at a limit of 1: the integral stays at 1 instead of growing to 100, and the output
  follows a change of sign at once.
* **Torque.** The roll, pitch and yaw loops give an angular acceleration; multiplied by the
  inertia ($I_{xx}$, $I_{yy}$, $I_{zz}$) it becomes the torque $U_2$, $U_3$, $U_4$.

## Gains

The gains are written as accelerations, so they do not change when the mass or inertia
changes. For the PD part, $K_p = \omega_n^2$ and $K_d = 2\zeta\omega_n$ give the natural frequency
and damping of each loop:

| Loop | $K_p$ | $K_i$ | $K_d$ | $\omega_n$ (rad/s) | $\zeta$ | Output limit | Largest torque |
|--------------------|--------|--------|--------|----------|--------|----------------------|----------------|
| Horizontal $x$, $y$ | 1.4 | 0 | 2.1 | 1.18 | 0.89 | 2 m/s² (both together) | |
| Height | 6.25 | 0.06 | 4.8 | 2.5 | 0.96 | 5 m/s² | |
| Roll | 144 | 1 | 22 | 12 | 0.92 | 9 rad/s² | 0.37 N·m |
| Pitch | 144 | 1 | 22 | 12 | 0.92 | 9 rad/s² | 0.43 N·m |
| Yaw | 36 | 0.3 | 11 | 6 | 0.92 | 3 rad/s² | 0.18 N·m |

All loops are slightly below critical damping ($\zeta \approx 0.9$), which gives a fast response
with very little overshoot. The integral gains are small: their job is only to remove a slow,
constant error, for example a small mismatch between the hover thrust and the weight.

## Results

`scripts/pid_step_response.py` flies the controller with the real simulator, in the same way
as the engine (control every 10 ms, five 2 ms RK4 steps), from the ground at the origin:

| Target | Within 0.2 m for good | Within 0.1 m for good | Error at 12 s | Largest tilt | Overshoot ($x$ / $y$ / $z$) |
|--------------|----------------|----------------|-------------|-------------|----------------------------|
| (0, 0, 5) m | after 2.37 s | after 2.65 s | 2.0 cm | 0.0° | 0 / 0 / 2.1 cm |
| (5, −3, 4) m | after 4.82 s | after 5.51 s | 1.7 cm | 13.3° | 0 / 0 / 1.8 cm |

![Figure 4.5. Automatic flight from the ground to (5, −3, 4) m with the real simulator: position (top, dotted lines are the targets) and roll and pitch angles (bottom).](../figures/pid_flight.png){width=100%}

Figure 4.5 shows the second flight. The vehicle climbs and leans towards the target at the same
time (pitch up to 13.3° to go forward, roll up to 7.9° to go right), levels out after 1.9 s
and slows down with a short opposite tilt (at most 5.5° pitch, 3.3° roll). The horizontal position reaches the target without
overshoot. The height stays 1.7-2.1 cm above the target after the flight: the height integral
grew while the vehicle climbed, and with $K_i$ = 0.06 it takes a long time to decay (4.0181 m at
6 s, 4.0171 m at 12 s). This is well inside the 0.1 m requirement. Euler and RK4 give the same
flight: the final positions differ by 0.002 mm.

The tests in `tests/test_pid.py` check the same behaviour automatically (Section 5.2), and
Section 5.5 shows the controller flying in the complete program.
