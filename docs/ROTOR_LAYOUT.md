# Rotor layout

Used by `hexacopter/simulator/model.py` and `hexacopter/simulator/mixer.py`.
Body frame: x forward, y left, z up. Top view (seen from above):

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

| Rotor | Position | Arm angle (from x towards y) | Spin (from above) | Roll U2 | Pitch U3 | Yaw U4 |
|---|---|---|---|---|---|---|
| 1 | front right | -30 deg | clockwise (CW) | - | - | + |
| 2 | right | -90 deg | counter-clockwise (CCW) | - | 0 | - |
| 3 | rear right | -150 deg | clockwise (CW) | - | + | + |
| 4 | rear left | +150 deg | counter-clockwise (CCW) | + | + | - |
| 5 | left | +90 deg | clockwise (CW) | + | 0 | + |
| 6 | front left | +30 deg | counter-clockwise (CCW) | + | - | - |

The last three columns show the sign of the torque that each rotor adds.

## Sign conventions

* Roll `phi` > 0: the left side goes up, the vehicle moves right (-y).
* Pitch `theta` > 0: the nose goes down, the vehicle moves forward (+x).
* Yaw `psi` > 0: the vehicle turns left (counter-clockwise from above).
* `Omega = -w1 + w2 - w3 + w4 - w5 + w6` is the net rotor spin, CCW positive.
* The yaw torque `U4 = d (w1^2 - w2^2 + w3^2 - w4^2 + w5^2 - w6^2)` has the
  opposite sign pattern, because the air pushes every rotor against its spin.

## Difference from the references

The numbering and spin directions are our choice. They are the same as in
Lorusso [8], whose frame has z down. Artale et al. [2] number the rotors
differently: rotor 1 is on the x axis and rotors 1, 3, 5 have the positive sign
in Omega. They also give Omega and the yaw torque opposite signs.
Le and Nam [6] give both the same sign, which is not physically consistent.
We have not compared the layout with Fig. 1 of Alaimo et al. [3].
Source numbers: see [REFERENCES.md](REFERENCES.md).
