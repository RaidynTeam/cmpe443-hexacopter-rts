# Conclusion

<!-- Skeleton. Fill the TODO items with the final numbers before submission. -->

## What was planned and what was achieved

| Planned (task document) | Achieved | Where |
|---|---|---|
| Mathematical model of the hexacopter, Euler and RK4 | Done: 6-DOF model, mixer, both integrators; after 2 s of flight the RK4 position error is below 2·10⁻⁹ m at all tested time steps, the Euler error about 0.1 m at a 20 ms step | sections 4.1, 4.2, 5.1 |
| Periodic real-time engine with user-set time steps | Done: 2 ms model step, 10 ms control period by default; timing measured. TODO: final timing numbers with the window open | sections 3.3, 4.3, 5.2 |
| Start / Stop / Reset, input checking | Done: settings panel with range and time step checks | section 4.6 |
| FPV visualization, vehicle image, last-10 table, parameters, 20 Hz | Done | section 4.5 |
| Manual keyboard control | Done: angle mode with altitude hold | section 4.6 |
| PID automatic control (bonus) | TODO (Selver): state at submission | section 4.4 |
| Windows build | TODO (Selver): PyInstaller build tested on a PC without Python | chapter 6 |

## Results

* TODO: deadline misses, worst execution time and jitter with the window open (final run).
* TODO: PID result: time to reach the target, final error.
* TODO: number of tests and the final `pytest` result.

## Problems and lessons

* TODO: the GIL problem (19 % deadline misses with the window open in the first measurement)
  and how it was solved.
* TODO: what each member would do differently.

## Possible improvements

* TODO
