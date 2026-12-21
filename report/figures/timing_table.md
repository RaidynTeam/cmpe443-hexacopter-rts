| Run | Version | Misses | Mean / worst period (ms) | Jitter std (ms) | Mean exec. / WCET (ms) | Frames/s |
|-------------|---------------|-----------------|--------------|------|---------------|-----|
| manual, headless | Before: engine thread | 0 of 6004 (0.00 %) | 10.00 / 11.49 | 0.28 | 1.00 / 6.92 | - |
| manual, headless | Fix a: switch interval 1 ms | 0 of 6003 (0.00 %) | 10.00 / 11.36 | 0.26 | 0.99 / 2.05 | - |
| manual, headless | After: engine process | 1 of 6002 (0.02 %) | 10.00 / 18.88 | 0.40 | 1.82 / 4.77 | - |
| auto, headless | Before: engine thread | 0 of 6004 (0.00 %) | 10.00 / 11.47 | 0.27 | 0.93 / 1.73 | - |
| auto, headless | Fix a: switch interval 1 ms | 0 of 6003 (0.00 %) | 10.00 / 11.12 | 0.26 | 0.92 / 1.81 | - |
| auto, headless | After: engine process | 2 of 6003 (0.03 %) | 10.00 / 27.01 | 0.47 | 1.74 / 4.65 | - |
| manual, window | Before: engine thread | 1290 of 6001 (21.50 %) | 10.00 / 24.15 | 6.59 | 1.59 / 16.46 | 44 |
| manual, window | Fix a: switch interval 1 ms | 1180 of 6002 (19.66 %) | 10.00 / 22.65 | 5.31 | 2.10 / 17.69 | 45 |
| manual, window | After: engine process | 0 of 6005 (0.00 %) | 10.00 / 11.85 | 0.32 | 1.36 / 4.56 | 38 |
| auto, window | Before: engine thread | 1916 of 6000 (31.93 %) | 10.05 / 28.82 | 7.97 | 1.85 / 20.70 | 33 |
| auto, window | Fix a: switch interval 1 ms | 1117 of 6007 (18.59 %) | 10.07 / 40.51 | 5.14 | 2.00 / 40.49 | 19 |
| auto, window | After: engine process | 1 of 6007 (0.02 %) | 10.00 / 19.14 | 0.33 | 1.32 / 4.92 | 26 |
