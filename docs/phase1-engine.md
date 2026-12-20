# Phase 1 — simulation engine

Use a working tree containing the simulator from PR #1 (reviewed at 4729110) for the full check. No common files are changed.

From the repository root with dependencies installed:

    python -m pytest -q
    python main.py --hover --method euler
    python main.py --hover --method rk4

The console path bypasses the placeholder keyboard and window modules. It starts at 5 m with zero velocity and attitude, commands mass times gravity and zero torques, and checks the final state after five simulated seconds. Unlike the roll pulse demo, this checks undisturbed hover. With the PR defaults, thrust is 15.05835 N. Without PR #1, both simulator-dependent tests skip. Run python main.py --hover --stub to check vertical motion only.

## Scheduling and integration

The worker reads one pilot command per 10 ms control period and holds the control constant for five 2 ms model steps. It publishes the state under a lock and samples history at the first control boundary at or after each 50 ms frame. The renderer can read ten frames without integrating on its own thread. The UI should call reset with new settings rather than mutating live settings. Model steps must divide the control period evenly.

Release times use a monotonic origin. Late cycles count against their scheduled deadlines. Fully expired slots are counted and skipped, so simulated time may lag wall time under overload. The first cycle uses nominal period and zero jitter. Later jitter is the signed difference between the latest start interval and the nominal period. Execution time covers command processing through state publication. The maximum is an observed sample, not a guaranteed bound. Check timing_stats()["error"] after a worker stops.

## Verification on PR #1 (4729110)

Windows, Python 3.11, NumPy 2.4.6, pytest 9.1.1. All 31 tests passed in 22.08 seconds (22 existing and 9 engine tests). No tests were skipped. A pyreadline3 console cleanup warning appeared after the successful pytest summary on this host.

| Method | Cycles | Model steps | Final altitude | Peak execution | Deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Euler | 500 | 2500 | 5.000000 m | 1.669 ms | 0 |
| RK4 | 500 | 2500 | 5.000000 m | 1.766 ms | 0 |

One real-time run per method, without rendering. These figures do not guarantee deadlines under other loads. The optional --stub switch is for testing without the simulator and was not used for these results.

A second test applied a 0.02 N m roll torque from 1.0 to 1.1 s. The engine's sampled 12-component state matched direct RK4 stepping at all 100 frame boundaries. This checks command timing, substep order and history against the simulator, not the physical accuracy of the model.

## Review and handoff

The PR's simulate_step signature, units and method names work without an adapter. No blocking integration issue was found. Hover thrust uses params.mass * GRAVITY, not the former 2 kg default. Window, manual command scaling and automatic PID are outside the phase 1 check.
