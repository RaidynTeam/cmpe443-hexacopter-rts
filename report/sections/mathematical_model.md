# Mathematical Model

The hexacopter is modelled as a rigid body with six degrees of freedom, using the
Newton-Euler equations. The equations follow Le and Nam [6]; the same structure is used by
Artale et al. [2]. Motor dynamics and blade flexibility are neglected: the rotor speeds are the
inputs of the model. Reference numbers are those of `docs/REFERENCES.md`.

## Frames and state vector

Two right-handed frames are used:

* **Earth frame (E-frame):** fixed to the ground, $x$ forward/north, $y$ left/west, $z$ up.
* **Body frame:** fixed to the centre of mass, $x$ forward, $y$ left, $z$ up along the rotor axes.

The attitude is described by the Euler angles roll $\phi$, pitch $\theta$ and yaw $\psi$, applied
in the order yaw, pitch, roll. The state vector has 12 elements:

$$
\mathbf{x} = [\,x,\ y,\ z,\ v_x,\ v_y,\ v_z,\ \phi,\ \theta,\ \psi,\ p,\ q,\ r\,]^T
$$

Position and velocity are expressed in the E-frame. The angular rates $p, q, r$ are expressed in
the body frame.

## Rotor layout

The six arms are 60° apart and neighbouring rotors spin in opposite directions.

```
                 x (forward)
                     ^
                     |
            6 CCW    |    1 CW
                 \   |   /
                  \  |  /
                   \ | /
  y <--- 5 CW ------ + ------ 2 CCW
 (left)            /   \
                  /     \
                 /       \
            4 CCW         3 CW
```

*Figure 1. Rotor layout seen from above. CW = clockwise, CCW = counter-clockwise.*

| Rotor $i$ | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Arm angle $\alpha_i$ (from $x$ towards $y$) | -30° | -90° | -150° | 150° | 90° | 30° |
| Spin $s_i$ (+1 = CCW from above) | -1 | +1 | -1 | +1 | -1 | +1 |

We use the rotor numbering of Lorusso [8]. Artale et al. [2] number the rotors differently: their
rotor 1 lies on the $x$ axis, and rotors 1, 3 and 5 have the positive sign in the net rotor speed
$\Omega$. Both descriptions are valid, as long as the torques and $\Omega$ use the same numbering.

## Rotor thrust and drag

A rotor with angular speed $\omega_i$ produces a thrust $T_i$ along the body $z$ axis and an
aerodynamic drag torque $D_i$ against its spin:

$$
T_i = b\,\omega_i^2, \qquad D_i = d\,\omega_i^2
$$

where $b$ is the thrust factor and $d$ is the drag factor.

## Control inputs and allocation matrix

The rotor thrusts and drag torques combine into the total thrust $U_1$ and the roll, pitch and
yaw torques $U_2$, $U_3$, $U_4$. With arm length $l$:

$$
U_1 = b \sum_{i=1}^{6} \omega_i^2
$$

$$
U_2 = b\,l \left( -\omega_2^2 + \omega_5^2 + \tfrac{1}{2}\left(-\omega_1^2 - \omega_3^2 + \omega_4^2 + \omega_6^2\right) \right)
$$

$$
U_3 = \tfrac{\sqrt{3}}{2}\, b\,l \left( -\omega_1^2 + \omega_3^2 + \omega_4^2 - \omega_6^2 \right)
$$

$$
U_4 = d \left( \omega_1^2 - \omega_2^2 + \omega_3^2 - \omega_4^2 + \omega_5^2 - \omega_6^2 \right)
$$

$U_1$, $U_2$ and $U_3$ agree with eq. 17-19 of [6]. The sign of $U_4$ is opposite to eq. 21 of [6].
The air pushes each rotor against its spin, so a clockwise rotor turns the body counter-clockwise.
The yaw torque must therefore have the opposite sign pattern to $\Omega$ (defined below). This is
also the case in [2], and in [8] after converting its $z$-down frame.

In matrix form:

$$
\begin{bmatrix} U_1 \\ U_2 \\ U_3 \\ U_4 \end{bmatrix} =
\underbrace{\begin{bmatrix}
b & b & b & b & b & b \\
-\frac{bl}{2} & -bl & -\frac{bl}{2} & \frac{bl}{2} & bl & \frac{bl}{2} \\
-\frac{\sqrt{3}bl}{2} & 0 & \frac{\sqrt{3}bl}{2} & \frac{\sqrt{3}bl}{2} & 0 & -\frac{\sqrt{3}bl}{2} \\
d & -d & d & -d & d & -d
\end{bmatrix}}_{A}
\begin{bmatrix} \omega_1^2 \\ \omega_2^2 \\ \omega_3^2 \\ \omega_4^2 \\ \omega_5^2 \\ \omega_6^2 \end{bmatrix}
$$

Column $i$ of $A$ equals $[\,b,\ bl\sin\alpha_i,\ -bl\cos\alpha_i,\ -d\,s_i\,]^T$.

The mixer solves the inverse problem. Four equations with six unknowns have infinitely many
solutions, so the Moore-Penrose pseudo-inverse $A^{+}$ is used. It gives the solution with the
smallest norm of the squared-speed vector:

$$
[\,\omega_1^2, \dots, \omega_6^2\,]^T = A^{+}\,[\,U_1, U_2, U_3, U_4\,]^T
$$

Negative values are set to zero and every speed is limited to $\omega_{max}$. When one of these
limits is active, the produced thrust and torques differ from the requested ones.

## Translational equations

The thrust acts along the body $z$ axis and is rotated into the E-frame. Gravity acts along $-z$
(eq. 25 of [6]). A linear air drag with coefficient $k_d$ is added to the model of [6]:

$$
\dot v_x = (\cos\phi \sin\theta \cos\psi + \sin\phi \sin\psi)\,\frac{U_1}{m} - \frac{k_d}{m} v_x
$$

$$
\dot v_y = (\cos\phi \sin\theta \sin\psi - \sin\phi \cos\psi)\,\frac{U_1}{m} - \frac{k_d}{m} v_y
$$

$$
\dot v_z = \cos\phi \cos\theta\,\frac{U_1}{m} - g - \frac{k_d}{m} v_z
$$

The position follows from $\dot x = v_x$, $\dot y = v_y$, $\dot z = v_z$.

## Rotational equations

In the body frame, with a diagonal inertia matrix (eq. 29 of [6]):

$$
\dot p = \frac{(I_{yy} - I_{zz})\,q r - J_r\,q\,\Omega + U_2}{I_{xx}}
$$

$$
\dot q = \frac{(I_{zz} - I_{xx})\,p r + J_r\,p\,\Omega + U_3}{I_{yy}}
$$

$$
\dot r = \frac{(I_{xx} - I_{yy})\,p q + U_4}{I_{zz}}
$$

$$
\Omega = -\omega_1 + \omega_2 - \omega_3 + \omega_4 - \omega_5 + \omega_6
$$

The first term of each equation is the inertia coupling between the axes. The terms with $J_r$
are the gyroscopic effect of the rotors, where $\Omega$ is the net rotor speed, positive
counter-clockwise. In hover all rotors have the same speed, so $\Omega = 0$.

## Euler angle kinematics

The body rates are converted to Euler angle rates:

$$
\dot\phi = p + (q\sin\phi + r\cos\phi)\tan\theta
$$

$$
\dot\theta = q\cos\phi - r\sin\phi
$$

$$
\dot\psi = \frac{q\sin\phi + r\cos\phi}{\cos\theta}
$$

These equations are singular at $\theta = \pm 90°$, so the model is not valid at that attitude.
Eq. 5 of [6] prints a minus sign before $\sin\phi/\cos\theta$. The correct sign is plus, as in [8].

## Parameters

The main source is the prototype hexacopter of Du et al. [7], Table I. Values that are not in the
table are derived or assumed.

| Symbol | Parameter | Value | Source |
|---|---|---|---|
| $m$ | Mass | 1.535 kg | [7], Table I |
| $l$ | Arm length | 0.275 m | [7], Table I |
| $I_{xx}$ | Roll inertia | 0.0411 kg·m² | [7], Table I |
| $I_{yy}$ | Pitch inertia | 0.0478 kg·m² | [7], Table I |
| $I_{zz}$ | Yaw inertia | 0.0599 kg·m² | [7], Table I |
| $b$ | Thrust factor | 1.3·10⁻⁵ N·s² | Derived: $b = C_T \rho D^4 / (4\pi^2)$, assumed $C_T = 0.10$, $\rho = 1.225$ kg/m³, $D = 0.254$ m |
| $d$ | Drag factor | 1.3·10⁻⁶ N·m·s² | $d = k_\mu b$, $k_\mu = 0.1$ from [7], Table I |
| $J_r$ | Rotor inertia | 5.4·10⁻⁵ kg·m² | Derived: thin rod $M D^2/12$, assumed propeller mass $M = 0.010$ kg |
| $\omega_{max}$ | Maximum rotor speed | 621 rad/s | Chosen: maximum total thrust is about 2 times the weight |
| $k_d$ | Linear drag coefficient | 0.25 N·s/m | Assumed: $k_d = \tfrac{1}{2}\rho C_d A v$ with $C_d = 1$, $A = 0.04$ m², $v = 10$ m/s |
| $g$ | Gravity | 9.81 m/s² | Standard value |

In hover each rotor carries one sixth of the weight:

$$
\omega_{hover} = \sqrt{\frac{m g}{6 b}} \approx 439\ \text{rad/s}
$$

The maximum rotor lift in [7] is 6.125 N, which corresponds to 2.44 times the weight. Our limit is lower.
