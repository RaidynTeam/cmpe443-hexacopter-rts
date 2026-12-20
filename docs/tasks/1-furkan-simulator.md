# Task 1 - Hexacopter simulator (Furkan Nişancı)

Branch: `feature/simulator`

## Goal

Given the current state and the six rotor speeds, compute the state after `dt`.
The simulator knows nothing about the screen, the keyboard or threads. It only does physics.

## Files you own

* `hexacopter/common/params.py` - default parameter values
* `hexacopter/simulator/model.py` - `state_derivative(x, rotor_speeds, params)`
* `hexacopter/simulator/mixer.py` - `control_to_rotor_speeds(u, params)`
* `hexacopter/simulator/integrators.py` - `euler_step`, `rk4_step`
* `tests/test_simulator.py`

Do not change `hexacopter/common/types.py` without telling the team.

## Status

* [x] Step 1 - Parameters
* [x] Step 2 - Equations of motion
* [x] Step 3 - Mixer
* [x] Step 4 - Integrators and `simulate_step`
* [x] Step 5 - Tests
* [ ] Report sections (drafts in `report/sections/`)

The default parameters come from Du et al., Table I ([7] in `docs/REFERENCES.md`) until
Singh 2018, Table 2 is found. Values that Du et al. do not give are derived or assumed; the
comments in `params.py` explain how. The rotor layout is in `docs/ROTOR_LAYOUT.md`.

## Steps

1. **Parameters.** Put the default values from Ref. [1] (Singh 2018), Table 2
   "Parameter values considered for simulation", p. 34 into `HexacopterParams`.
   Write the source of every value in a comment. Remove the PLACEHOLDER marks.
2. **Equations of motion** (`state_derivative`). State `[x, y, z, vx, vy, vz, phi, theta, psi, p, q, r]`,
   E-frame with z up. Use the Newton-Euler model of Ref. [3] sec. 2 / Ref. [1] ch. 3:
   * Thrust of rotor i: `T_i = b * w_i^2`, total `U1 = sum(T_i)`.
   * Translation:
     `ax = (cos(phi) sin(theta) cos(psi) + sin(phi) sin(psi)) * U1/m - kd*vx/m`,
     `ay = (cos(phi) sin(theta) sin(psi) - sin(phi) cos(psi)) * U1/m - kd*vy/m`,
     `az = cos(phi) cos(theta) * U1/m - g - kd*vz/m`.
   * Rotation (body rates):
     `p_dot = ((Iyy - Izz) q r - Jr q Omega + U2) / Ixx`,
     `q_dot = ((Izz - Ixx) p r + Jr p Omega + U3) / Iyy`,
     `r_dot = ((Ixx - Iyy) p q + U4) / Izz`,
     with `Omega = -w1 + w2 - w3 + w4 - w5 + w6` (check the sign order against the paper).
   * Euler angle kinematics: `phi_dot = p + (q sin(phi) + r cos(phi)) tan(theta)`,
     `theta_dot = q cos(phi) - r sin(phi)`, `psi_dot = (q sin(phi) + r cos(phi)) / cos(theta)`.
   * Ground: the vehicle must not fall below z = 0 (handle it in the step function, not in the derivative).
   Check every formula against the paper and note the equation numbers in comments.
3. **Mixer.** Six arms 60 degrees apart, alternating spin directions (Ref. [3] Fig. 1).
   Build the 4x6 matrix that maps `[w1^2 .. w6^2]` to `[U1, U2, U3, U4]`
   (U2, U3 use `b * l * sin/cos(arm angle)`, U4 uses `+-d`). Invert it with the
   pseudo-inverse, clip negative values to 0, take square roots, clip to `max_rotor_speed`.
4. **Integrators.** `euler_step(f, x, dt)` and `rk4_step(f, x, dt)`, plus a helper
   `simulate_step(state, control, params, dt, method)` that the engine will call
   (control -> mixer -> integrator -> ground constraint -> new `HexacopterState`).
5. **Tests** (`tests/test_simulator.py`):
   * hover: all rotors at `params.hover_rotor_speed()` -> position stays still for 5 s;
   * free fall: rotors off -> `z(t) = z0 - g t^2 / 2` (with drag = 0);
   * mixer round trip: `U -> rotor speeds -> U` gives back the same U;
   * Euler vs RK4: same scenario, compare error against a very small-step RK4 reference.
     Save the comparison as a plot in `report/figures/` for the report.

## What Selver needs

* **Signature** (in `hexacopter/simulator/step.py`):
  `simulate_step(state: HexacopterState, control: ControlInput, params: HexacopterParams, dt: float, method: str = "rk4") -> HexacopterState`
* **Units:** rotor speeds in rad/s, angles in rad, time in s, thrust in N, torques in N*m.
* **Time of one RK4 step:** about 106 us on average on Furkan's PC, about 5 % of the 2 ms model
  step. This is an average, not a worst case. Measure again with `scripts/compare_integrators.py`.
* **Rotor limits:** the mixer limits every rotor to `max_rotor_speed` (total thrust about 2 x the
  weight). For strong commands the real thrust and torques are therefore different from the
  requested ones. `rotor_speeds_to_control()` gives the real values. Keep PID outputs moderate.
* **Reference behaviour:** `python scripts/hover_demo.py`.

## Report sections

Mathematical model (with equations and references), simulator implementation, simulator tests.
