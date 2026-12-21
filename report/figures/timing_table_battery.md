| Run | Version | Misses | Worst period (ms) | Jitter std (ms) | WCET (ms) | renderFrame median / 99 % (ms) | Frames/s |
|-------------|---------------|-----------------|------|------|------|----------|-----|
| manual, window | Engine thread | 2203 of 6009 (36.66 %) | 31.31 | 6.91 | 31.30 | 26.7 / 34.0 | 19 |
| manual, window | Engine process | 2 of 6008 (0.03 %) | 14.34 | 0.34 | 12.83 | 26.5 / 34.0 | 19 |
| auto, window | Engine thread | 2448 of 6011 (40.73 %) | 45.14 | 7.43 | 45.13 | 33.5 / 43.6 | 15 |
| auto, window | Engine process | 4 of 6008 (0.07 %) | 27.59 | 0.44 | 7.50 | 32.3 / 40.2 | 16 |
