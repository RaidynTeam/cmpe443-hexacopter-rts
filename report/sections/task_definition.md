# Task Definition

## What must be done

The task document asks for a real-time system for the motion control of a hexacopter, with
four parts:

1. **Hexacopter simulator.** A mathematical model of the hexacopter (position, velocity,
   attitude, angular rates) solved numerically with the Euler method and the fourth-order
   Runge-Kutta method (RK4). The user chooses the method.
2. **Real-time engine.** The model and the control run periodically with a time step for
   modelling and a time step for controlling, both set by the user. The system starts, stops
   and resets on the user's command.
3. **Hexacopter visualization system.**
   * a first-person-view (FPV) scene with earth, sky and clouds that move with the vehicle, so
     the motion is not limited by the screen window;
   * an image of the vehicle that matches its current state;
   * a table of the last 10 positions and velocities;
   * the current parameters of the system;
   * a refresh about 20 times per second (every 0.05 s).
4. **User interface.**
   * inputs: mass, arm length, inertias, thrust and drag factors, initial position, initial
     velocity, time step for modelling, time step for controlling;
   * choices: integrator (Euler / RK4), control mode (manual / automatic PID), PID target
     position;
   * Start, Stop and Reset buttons; invalid input (for example a negative mass or a time step
     that is not positive) shows an error and does not start the system;
   * manual control of the vehicle with the keyboard.

An automatic PID controller that flies the vehicle to a target position is a bonus.

## Mathematical model (summary)

The hexacopter is a rigid body with six degrees of freedom. Its state has 12 elements:

$$
\mathbf{x} = [\,x,\ y,\ z,\ v_x,\ v_y,\ v_z,\ \phi,\ \theta,\ \psi,\ p,\ q,\ r\,]^T
$$

position and velocity in the earth frame ($z$ up), the Euler angles roll $\phi$, pitch
$\theta$, yaw $\psi$, and the angular rates $p, q, r$ in the body frame.

* Each rotor $i$ with speed $\omega_i$ gives a thrust $T_i = b\,\omega_i^2$ and a drag torque
  $D_i = d\,\omega_i^2$.
* The six rotors together give the total thrust $U_1$ and the roll, pitch and yaw torques
  $U_2, U_3, U_4$: $\;[U_1, U_2, U_3, U_4]^T = A\,[\omega_1^2, \dots, \omega_6^2]^T$ with a
  $4 \times 6$ allocation matrix $A$ that depends on $b$, $d$ and the arm length $l$.
* The translation follows Newton's law: the thrust, rotated from the body frame to the earth
  frame, minus gravity and a linear air drag, divided by the mass $m$.
* The rotation follows Euler's equations with the inertias $I_{xx}, I_{yy}, I_{zz}$, including
  the gyroscopic effect of the rotors (rotor inertia $J_r$).
* The Euler angle rates follow from the body rates.

The model has the form $\dot{\mathbf{x}} = f(\mathbf{x}, \boldsymbol{\omega})$. The
integrators advance it by one model time step with the rotor speeds held constant. All
equations, the rotor layout and the sources of the parameter values are given in section 4.1.

## Requirements to the implementation

| Requirement | How it is met |
|---|---|
| Our own numerical methods | Euler and RK4 are written in `hexacopter/simulator/integrators.py`; no ODE library is used |
| User-set time steps | `dt_model` (default 2 ms) and `dt_control` (default 10 ms) are inputs of the settings panel; `dt_control` must be a whole multiple of `dt_model` |
| Periodic real-time execution | The engine thread is released every `dt_control` on an absolute schedule (`time.perf_counter()`), so the releases do not drift |
| Timing measured | Period, jitter, execution time, worst execution time and deadline misses of every release (`SimulationEngine.timing_stats()`) |
| Visualization every 0.05 s | Screen task on a fixed 0.05 s grid in the main thread |
| Safe data sharing between threads | State, pilot command and history are read and written only under locks |
| Input checking | Every input has a range; invalid values give an error message and do not start the system |
| Platform | Windows; Python 3.12-3.14 (Ursina needs 3.12 or newer). A PyInstaller build runs on a PC without Python (`HexacopterRTS.exe` in the submission, Chapter 6) |
| Delivery | Report, user's guide, source code and the built program with its libraries in `CMSE443-GroupXX-Submission.zip`, submitted before Mon 28 Dec 2026, 14:30, followed by a live demo |
