# Engine Tests and Timing Analysis

This section first lists the automatic tests of the engine, then measures its timing: without
the window, with the window, the cause of the deadline misses that appeared with the window,
and the fix. All measurements were made on the development laptop (Windows 11, Python 3.14) with
the scripts named in each part; the numbers are copied from their output.

## Automatic tests

| File | Test | What is checked | Result |
|--------------------|--------------------------|----------------------------------------------|--------|
| `test_engine.py` | Free fall and hover with a vertical test model | Control input held for five model steps; Euler and RK4 results | Pass |
| | Substeps and history | 5 model steps of 2 ms per release; history every 50 ms, 10 frames | Pass |
| | Copies | Changing a returned state or command does not change the engine | Pass |
| | Invalid periods | 0, −1, 3 ms (not a divisor of 10 ms), NaN raise `ValueError` | Pass |
| | Restart and reset | Start twice runs one thread; Stop freezes the time; Reset clears state, history and statistics | Pass |
| | Deadline | A 25 ms controller is counted as a deadline miss | Pass |
| | Worker error | An exception in the controller stops the task and is shown in `timing_stats()` | Pass |
| | Roll pulse | The engine's history equals direct RK4 stepping at every 50 ms frame ($10^{-10}$) | Pass |
| | Hover with the simulator | 5 s at hover thrust, Euler and RK4, no drift | Pass |
| `test_pid.py` | Engine in auto mode, real thread | From the ground within 0.1 m of (0, 0, 5) at 4.5 s, no worker error | Pass |
| | Reset, yaw hold, unknown mode | New PID at Reset; yaw held at Start; mode `pid` refused | Pass |
| `test_process_engine.py` | Shared memory layout | State, history and command survive the round trip | Pass |
| | Same interface | Same methods and the same initial statistics as `SimulationEngine` | Pass |
| | Errors | A `ValueError` of `reset()` in the child is raised in the caller; settings unchanged | Pass |
| | Pilot command, history | Full throttle in the window makes the child climb; 10 history frames in order | Pass |
| | Stop / Start / Reset, release log, auto flight, close | As for `SimulationEngine`; the process ends at `close()` | Pass |

The PID unit and closed-loop tests of `test_pid.py` are described in Section 4.4. With all test
files of the project, `python -m pytest -q` gives 147 passed.

## How the timing was measured

`scripts/measure_timing.py` runs the real engine for 60 s of wall-clock time, either without
a window (headless, with a light reader that takes a snapshot every 50 ms like the screen does)
or with the real window of `main.py`. Two flights are used: manual mode hovering at 5 m with no
key pressed, and auto mode flying from the ground to (5, −3, 4). Every release is written to a
CSV file (release, start, end, late, skipped) and summarised: deadline misses as a share of all
release slots, mean and worst period, the standard deviation of the period (jitter), mean,
99th percentile and worst execution time (WCET), and the frame rate of the window.
`scripts/plot_timing.py` turns the runs into the tables and Figure 5.3. A run is 6000 releases.

## Without the window

The engine alone meets its deadlines. In phase 1 (`docs/phase1-engine.md`), 500 releases at
hover gave 0 misses with Euler and with RK4, worst execution time 1.67 ms and 1.77 ms. The
60 s runs before the fix:

| Run | Misses | Mean / worst period | Jitter (std) | Mean execution / WCET |
|------------------|----------------------|--------------------|--------------|--------------------------|
| manual, headless | 0 of 6004 | 10.00 / 11.49 ms | 0.28 ms | 1.00 / 6.92 ms |
| auto, headless | 0 of 6004 | 10.00 / 11.47 ms | 0.27 ms | 0.93 / 1.73 ms |

One release needs about 1 ms, a tenth of the period. The PID controller adds no visible cost.

## With the window: the problem

With the 3D window open in the same process, the same engine missed a fifth to a third of its
deadlines:

| Run | Misses | Mean / worst period | Jitter (std) | Mean execution / WCET | Frames/s |
|---------------|------------------------|-------------------|------------|--------------------|----------|
| manual, window | 1290 of 6001 (21.50 %) | 10.00 / 24.15 ms | 6.59 ms | 1.59 / 16.46 ms | 44 |
| auto, window | 1916 of 6000 (31.93 %) | 10.05 / 28.82 ms | 7.97 ms | 1.85 / 20.70 ms | 33 |

The work of one release did not grow, but the measured execution time did, to 16-21 ms. The
engine thread was waiting in the middle of its release.

## Cause: the global interpreter lock

CPython, the Python interpreter we use, lets only one thread execute Python code at a time;
the global interpreter lock (GIL) passes between threads. A thread that waits for the GIL asks
for it, and the running thread gives it up at the next switch point, by default after 5 ms
(`sys.getswitchinterval()`). This works when the other thread runs Python code. It does not
work while the other thread is inside a long call to compiled code that keeps the GIL.

Two measurements show that this is what happens:

* A diagnostic probe thread that only reads the clock in a loop (a short 15 s run with the
  window, manual mode, 29 frames/s) could not run for more than 10 ms in one piece 487 times,
  about once per rendered frame.
* `measure_timing.py` times each call of Panda3D's `renderFrame()`, the compiled call that draws
  one frame on the main thread. In a 15 s run on mains power it took 14.8 ms (median) and
  18.7 ms (99th percentile); in the 60 s runs on battery power (below) 26.7 ms in manual and
  33.5 ms in auto mode.

So every frame the main thread holds the GIL for longer than the 10 ms period, and the engine
thread cannot even start or finish its 1 ms of work in that time. Auto mode is worse than manual
because the vehicle moves over the scene and more has to be drawn.

## Fixes tried

The fixes were tried in order from the simplest. Fixes a and b were measured with the engine
still as a thread in the window's process.

**a) Shorter switch interval.** `sys.setswitchinterval(0.001)` makes the running thread give up
the GIL after 1 ms instead of 5 ms. 60 s runs: 1180 of 6002 (19.66 %) misses in manual and 1117
of 6007 (18.59 %) in auto mode, WCET 17.7 and 40.5 ms. It helps only in the Python parts of a
frame, not during `renderFrame()`, so it is not enough.

**b) Cheaper rendering.** Each change was applied from outside the visualization code and
measured for 20 s in auto mode with the window (diagnostic runs, not kept in the repository):

| Change | Misses |
|---------------------------------------------------------------------------|-------------------------|
| None (with fix a) | 30.20 % |
| Vertical sync off | 28.10 % |
| Panda3D state garbage collection off | 27.12 % |
| Frame rate capped at 30 / 20 frames/s (`application.target_fps`) | 29.35 % / 30.83 % |
| Panda3D drawing in its own threads (`threading-model /Draw`, `Cull/Draw`) | 34.35 % / 36.81 % |

None of them shortens the time one frame holds the GIL below 10 ms, so none helps. No
visualization file was changed.

**c) The engine in its own process.** `ProcessEngine` (Section 4.3) runs the same
`SimulationEngine` in a child process. The child has its own interpreter and its own GIL, so
rendering cannot delay it; only the copy to and from shared memory is added to each release.
This is the fix that was kept, and fix a was removed again because it no longer matters.

## Results after the fix

| Run | Before: misses | After: misses | Before: jitter / WCET | After: jitter / WCET | Frames/s before / after |
|-------------|-------------------|-------------------|-----------------|-----------------|---------------|
| manual, headless | 0 of 6004 | 1 of 6002 (0.02 %) | 0.28 / 6.92 ms | 0.40 / 4.77 ms | |
| auto, headless | 0 of 6004 | 2 of 6003 (0.03 %) | 0.27 / 1.73 ms | 0.47 / 4.65 ms | |
| manual, window | 1290 of 6001 (21.50 %) | **0 of 6005 (0.00 %)** | 6.59 / 16.46 ms | 0.32 / 4.56 ms | 44 / 38 |
| auto, window | 1916 of 6000 (31.93 %) | **1 of 6007 (0.02 %)** | 7.97 / 20.70 ms | 0.33 / 4.92 ms | 33 / 26 |

![Figure 5.3. Period between releases (top) and execution time per release (bottom) with the window open, 60 s each, before (engine thread) and after the fix (engine process). Logarithmic vertical axis.](../figures/timing_histograms.png){width=100%}

Figure 5.3 shows the difference. Before the fix, the periods spread from 0 to 28 ms: after a
release that was held up, the next ones followed at once to catch up, and many executions took
longer than the 10 ms deadline. After the fix, the periods are packed around 10 ms and no
execution comes near the deadline.

The fix has a small cost. The mean execution time grew from about 1.0 ms to 1.3-1.8 ms, because
of the copy into shared memory. The few remaining misses (1-2 in 6000 releases, also without the
window) are releases that started late, not long executions: the worst period was 18.9 and 27.0
ms while the WCET stayed below 5 ms. Windows is not a real-time operating system and can delay
a thread's wake-up; we cannot remove this from Python. The frame rate in auto mode was 26
instead of 33 frames/s in this pair of runs, but the battery runs below show the same frame rate
with both engines, so this difference is not caused by the second process. Both are above the
20 Hz of the screen task.

## Same comparison on battery power

The laptop was later measured on battery power with the Windows "Silent" power plan, where the
processor and graphics are slower. Both versions were measured under these same conditions:

| Run | Version | Misses | Worst period | Jitter (std) | WCET | `renderFrame` median / 99 % | Frames/s |
|------------|------------|--------------------|----------|----------|----------|----------------|----------|
| manual, window | Engine thread | 2203 of 6009 (36.66 %) | 31.31 ms | 6.91 ms | 31.30 ms | 26.7 / 34.0 ms | 19 |
| manual, window | Engine process | 2 of 6008 (0.03 %) | 14.34 ms | 0.34 ms | 12.83 ms | 26.5 / 34.0 ms | 19 |
| auto, window | Engine thread | 2448 of 6011 (40.73 %) | 45.14 ms | 7.43 ms | 45.13 ms | 33.5 / 43.6 ms | 15 |
| auto, window | Engine process | 4 of 6008 (0.07 %) | 27.59 ms | 0.44 ms | 7.50 ms | 32.3 / 40.2 ms | 16 |

On the slower machine the frames take longer and the thread version gets worse (37-41 %
misses), while the process version stays below 0.1 %. The fix does not depend on a fast
graphics card. The full tables are in `report/figures/timing_table.md` and
`timing_table_battery.md`, and the summaries of every run in `measurements/`.
