"""Measure the real-time behaviour of the 10 ms engine task (Task 2, timing analysis).

One run = the real engine for SECONDS of wall time, in one control mode, either
headless (no window) or with the 3D window of main.py open. --engine thread runs
SimulationEngine in the window's process (as before the fix), --engine process
runs it in its own process (ProcessEngine, what main.py uses). Every release
of the 10 ms control task is written to a CSV file, and a summary is printed:

    python scripts/measure_timing.py --mode manual            # headless, hover at 5 m
    python scripts/measure_timing.py --mode auto --window     # window, fly to (5, -3, 4)
    python scripts/measure_timing.py --all --label after      # the four runs, 60 s each
    python scripts/measure_timing.py --all --label before --engine thread
    python scripts/measure_timing.py --all --label fix_a --engine thread --switch-interval 0.001

CSV columns (one row per release that ran, times in ms from the first release):
    index, release, start, end, period, execution, late, skipped
  period    = start - previous start (the first row uses the nominal period)
  late      = 1 if the cycle ended after its deadline (= the next release)
  skipped   = release slots that were already over when the cycle ended

A deadline miss is a late cycle or a skipped slot, the same rule as engine.timing_stats().
"""
import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hexacopter.common.params import HexacopterParams          # noqa: E402
from hexacopter.common.types import SimulationConfig           # noqa: E402
from hexacopter.simulator.engine import SimulationEngine       # noqa: E402
from hexacopter.simulator.process_engine import ProcessEngine   # noqa: E402

OUT = ROOT / "measurements"
TARGET = (5.0, -3.0, 4.0)


def make_config(mode):
    if mode == "manual":   # no keys pressed: altitude hold keeps the vehicle at 5 m
        return SimulationConfig(control_mode="manual", initial_position=(0., 0., 5.))
    return SimulationConfig(control_mode="auto", target_position=TARGET)   # from the ground


def run_headless(engine, seconds):
    engine.start()
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:      # a light reader, like a 20 Hz display
        engine.snapshot()
        engine.timing_stats()
        time.sleep(0.05)
    engine.stop()
    return None


def run_window(engine, params, config, seconds):
    """Open the real window (as main.py does), start the engine, quit after `seconds`."""
    from ursina import application
    from hexacopter.visualization import app

    frames = {"count": 0, "first": None, "last": None, "render": []}
    original = app.Ursina

    def ursina_with_timer(*args, **kwargs):
        instance = original(*args, **kwargs)
        base = application.base
        engine3d = base.graphicsEngine

        class TimedRender:
            """Measures Panda3D's renderFrame(): the C++ call that draws one frame."""
            def __getattr__(self, name):
                return getattr(engine3d, name)

            def renderFrame(self):
                start = time.perf_counter()
                engine3d.renderFrame()
                if frames["first"] is not None:
                    frames["render"].append(time.perf_counter() - start)
        base.graphicsEngine = TimedRender()

        def watch(task):
            now = time.perf_counter()
            if engine.timing_stats()["cycles"]:      # the engine has started
                frames["count"] += 1
                frames["first"] = frames["first"] or now
                frames["last"] = now
                if now - frames["first"] >= seconds:
                    engine.stop()
                    application.quit()
            return task.cont
        application.base.taskMgr.add(watch, "measure_timing")
        return instance

    app.Ursina = ursina_with_timer
    try:
        app.run(engine, params, config, start=True)
    except SystemExit:
        pass
    finally:
        app.Ursina = original
        engine.stop()
    span = (frames["last"] or 0) - (frames["first"] or 0)
    return (frames["count"] / span if span > 0 else None), frames["render"]


def summarize(rows, period, fps):
    executions = [r["execution"] for r in rows]
    periods = [r["period"] for r in rows[1:]]
    late = sum(r["late"] for r in rows)
    skipped = sum(r["skipped"] for r in rows)
    releases = len(rows) + skipped
    return {
        "cycles": len(rows),
        "releases": releases,
        "deadline_misses": late + skipped,
        "late": late,
        "skipped": skipped,
        "miss_percent": 100 * (late + skipped) / releases,
        "mean_period_ms": statistics.fmean(periods),
        "worst_period_ms": max(periods),
        "jitter_std_ms": statistics.pstdev(periods),
        "jitter_max_ms": max(abs(p - period) for p in periods),
        "mean_execution_ms": statistics.fmean(executions),
        "p99_execution_ms": sorted(executions)[int(.99 * (len(executions) - 1))],
        "wcet_ms": max(executions),
        "render_fps": fps,
    }


def measure(mode, window, seconds, label, switch_interval, kind="process"):
    sys.setswitchinterval(switch_interval)
    params, config = HexacopterParams(), make_config(mode)
    engine = (ProcessEngine if kind == "process" else SimulationEngine)(params, config)
    engine.release_log = []
    try:
        fps, render = (run_window(engine, params, config, seconds) if window
                       else (run_headless(engine, seconds), []))
        stats = engine.timing_stats()
    finally:
        if kind == "process":
            engine.close()
    log = engine.release_log
    if not log:
        raise RuntimeError(stats["error"] or "the engine did not run")
    period = config.dt_control * 1000
    t0 = log[0][1]
    rows, previous = [], None
    for index, release, start, end, late, skipped in log:
        rows.append(dict(index=index, release=(release - t0) * 1000, start=(start - t0) * 1000,
                         end=(end - t0) * 1000,
                         period=period if previous is None else (start - previous) * 1000,
                         execution=(end - start) * 1000, late=late, skipped=skipped))
        previous = start
    name = f"{label}_{mode}_{'window' if window else 'headless'}"
    OUT.mkdir(exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(run=name, label=label, mode=mode, window=window, engine=kind, seconds=seconds,
                   switch_interval_ms=sys.getswitchinterval() * 1000,
                   **summarize(rows, period, fps))
    if render:   # how long one frame keeps the main thread (and the GIL) busy
        render_ms = sorted(r * 1000 for r in render)
        summary.update(render_frames=len(render_ms),
                       render_median_ms=statistics.median(render_ms),
                       render_p99_ms=render_ms[int(.99 * (len(render_ms) - 1))],
                       render_max_ms=render_ms[-1])
    if stats["error"]:
        summary["error"] = stats["error"]
    with open(OUT / f"{name}.json", "w") as f:
        json.dump(summary, f, indent=1)
    return summary


def print_summary(s):
    fps = f", render {s['render_fps']:.0f} fps" if s["render_fps"] else ""
    if s.get("render_frames"):
        fps += (f", renderFrame median {s['render_median_ms']:.1f} ms, 99 % "
                f"{s['render_p99_ms']:.1f} ms, max {s['render_max_ms']:.1f} ms")
    print(f"{s['run']}: {s['deadline_misses']} misses of {s['releases']} releases "
          f"({s['miss_percent']:.2f} %; {s['late']} late, {s['skipped']} skipped){fps}\n"
          f"  period mean {s['mean_period_ms']:.3f} ms, worst {s['worst_period_ms']:.2f} ms, "
          f"jitter std {s['jitter_std_ms']:.3f} ms, max |jitter| {s['jitter_max_ms']:.2f} ms\n"
          f"  execution mean {s['mean_execution_ms']:.3f} ms, 99 % {s['p99_execution_ms']:.2f} ms, "
          f"WCET {s['wcet_ms']:.2f} ms   ({s['engine']} engine, switch interval "
          f"{s['switch_interval_ms']:g} ms)")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--mode", choices=["manual", "auto"], default="manual")
    parser.add_argument("--window", action="store_true", help="open the 3D window")
    parser.add_argument("--engine", choices=["process", "thread"], default="process",
                        help="process: ProcessEngine (main.py); thread: SimulationEngine in this process")
    parser.add_argument("--all", action="store_true", help="the four runs, one process each")
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--label", default="run", help="file name prefix, e.g. before")
    parser.add_argument("--switch-interval", type=float, default=0.005,
                        help="sys.setswitchinterval in s of the window process "
                             "(Python's default, used by main.py: %(default)s)")
    args = parser.parse_args()
    if args.all:
        # A fresh process per run: one Ursina window per process, no state carried over.
        import subprocess
        for window in (False, True):
            for mode in ("manual", "auto"):
                cmd = [sys.executable, __file__, "--mode", mode, "--seconds", str(args.seconds),
                       "--label", args.label, "--switch-interval", str(args.switch_interval),
                       "--engine", args.engine]
                cmd += ["--window"] if window else []
                subprocess.run(cmd, check=True)
        return
    print_summary(measure(args.mode, args.window, args.seconds, args.label,
                          args.switch_interval, args.engine))


if __name__ == "__main__":
    main()
