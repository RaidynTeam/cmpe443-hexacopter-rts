"""Integrated test of the whole program: window, panel, keyboard, engine process, PID.

    python scripts/integrated_test.py

Opens the real window exactly as main.py does (ProcessEngine, settings panel), then a
script plays the user: it presses the panel buttons, changes panel fields and holds
flight keys through Ursina's held_keys, the same dictionary the keyboard fills.
Each phase checks the result and keeps the engine's timing statistics. Results go
to measurements/integrated_test.json, two screenshots to report/figures/.

Phases
  1 manual: Start on the ground, hold Space 2 s (climb), release (hold altitude)
  2 manual: hold W 1.5 s (fly forward), release, 2 s to settle level
  3 Stop for 1 s (time must not advance), Start continues from the same state
  4 auto, Euler: Stop, set auto, target (5, -3, 4), Euler, Start (new run), fly 8 s
  5 Reset: back to the initial state
  6 auto, RK4: same flight with RK4, compare with Euler
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hexacopter.common.params import HexacopterParams          # noqa: E402
from hexacopter.common.types import SimulationConfig           # noqa: E402
from hexacopter.simulator.process_engine import ProcessEngine   # noqa: E402

FIGURES = ROOT / "report" / "figures"
TARGET = (5.0, -3.0, 4.0)


def scenario(engine, panel, held_keys, shot, results):
    """A generator: each `yield s` waits s seconds of wall time, the window keeps running."""
    def state():
        s = engine.snapshot()
        return dict(time=round(s.time, 3), position=s.position.round(3).tolist(),
                    velocity=s.velocity.round(3).tolist(),
                    attitude_deg=np.degrees(s.attitude).round(2).tolist())

    def phase(name, ok, **values):
        stats = engine.timing_stats()
        results.append(dict(phase=name, ok=bool(ok), **values, cycles=stats["cycles"],
                            deadline_misses=stats["deadline_misses"],
                            worst_execution_ms=round(stats["worst_execution_time"] * 1000, 2),
                            error=stats["error"]))
        print(("PASS " if ok else "FAIL ") + name, values)

    yield 1.0
    # 1 manual climb (panel defaults: manual mode, RK4, on the ground at the origin)
    panel.start()
    panel.toggle()                       # close the panel, as a pilot would
    yield 0.5
    held_keys["space"] = 1
    yield 2.0
    held_keys["space"] = 0
    climb = state()
    yield 2.0
    hold = state()
    phase("1 manual: Space 2 s climbs, release holds the altitude",
          climb["position"][2] > 2 and abs(hold["position"][2] - climb["position"][2]) < .6
          and abs(hold["velocity"][2]) < .1,
          after_space=climb, two_s_later=hold)
    # 2 manual forward flight
    held_keys["w"] = 1
    yield 0.75
    shot("integrated_manual.png")
    yield 0.75
    held_keys["w"] = 0
    forward = state()
    yield 2.0
    level = state()
    phase("2 manual: W 1.5 s flies forward, release levels out at the same height",
          forward["position"][0] > .5 and forward["attitude_deg"][1] > 5
          and abs(level["attitude_deg"][1]) < 1 and abs(level["position"][2] - hold["position"][2]) < .2,
          end_of_w=forward, two_s_later=level)
    # 3 Stop / Start
    panel.stop()
    stopped = state()
    yield 1.0
    still = state()
    panel.start()
    yield 1.0
    resumed = state()
    phase("3 Stop freezes the state, Start continues from it",
          still == stopped and resumed["time"] > stopped["time"] + .5
          # continues from the stopped state: moved about velocity x time, not jumped
          and np.linalg.norm(np.subtract(resumed["position"], stopped["position"]))
          < np.linalg.norm(stopped["velocity"]) * (resumed["time"] - stopped["time"]) + .5,
          at_stop=stopped, one_s_later=still, one_s_after_start=resumed)
    # 4 auto with Euler: changed values -> the panel's Start resets the engine first
    flights = {}
    for method in ("euler", "rk4"):
        panel.stop()
        if method == "rk4":              # 5 Reset between the two flights
            panel.reset()
            back = state()
            phase("5 Reset puts the vehicle back to the initial state",
                  back["time"] == 0 and back["position"] == [0, 0, 0], after_reset=back)
        panel.groups["control_mode"].value = "auto"
        panel.groups["integrator"].value = method
        for name, value in zip(("tx", "ty", "tz"), TARGET):
            panel.inputs[name].text = f"{value:g}"
        panel._show()
        panel.start()
        yield 2.5
        if method == "rk4":
            shot("integrated_auto.png")
        yield 5.5
        end = state()
        error = float(np.linalg.norm(np.subtract(end["position"], TARGET)))
        flights[method] = end
        tilt = max(abs(a) for a in end["attitude_deg"][:2])
        phase(f"{4 if method == 'euler' else 6} auto, {method}: flies to {TARGET}",
              engine.config.integrator == method and error < .1, end=end,
              distance_to_target_m=round(error, 4), tilt_deg=tilt)
    gap = float(np.linalg.norm(np.subtract(flights["euler"]["position"], flights["rk4"]["position"])))
    phase("Euler and RK4 end at the same place", gap < .05, euler_rk4_distance_m=round(gap, 4))
    panel.stop()
    yield 0.5


def main():
    from panda3d.core import Filename
    from ursina import application, held_keys

    import hexacopter.ui.config_panel as config_panel
    from hexacopter.visualization import app

    panels = []

    class RecordedPanel(config_panel.ConfigPanel):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            panels.append(self)

    config_panel.ConfigPanel = RecordedPanel
    params, config = HexacopterParams(), SimulationConfig()
    engine = ProcessEngine(params, config)
    engine.release_log = []              # to see when deadline misses happen
    results = []
    shots = []

    def shot(name):
        start = time.perf_counter()
        application.base.win.saveScreenshot(Filename.fromOsSpecific(str(FIGURES / name)))
        shots.append((name, start, time.perf_counter()))

    original = app.Ursina

    def ursina_with_scenario(*args, **kwargs):
        instance = original(*args, **kwargs)
        steps = {"generator": None, "next": time.perf_counter() + 2.0}   # let the window settle

        def task(t):
            if time.perf_counter() >= steps["next"]:
                if steps["generator"] is None:
                    steps["generator"] = scenario(engine, panels[0], held_keys, shot, results)
                try:
                    steps["next"] = time.perf_counter() + next(steps["generator"])
                except StopIteration:
                    application.quit()
            return t.cont
        application.base.taskMgr.add(task, "integrated_test")
        return instance

    app.Ursina = ursina_with_scenario
    try:
        app.run(engine, params, config)
    except SystemExit:
        pass
    finally:
        engine.close()
    # Where are the misses? Late cycles and skipped slots, against the screenshot times.
    misses = [start for _, _, start, _, late, skipped in engine.release_log if late or skipped]
    near = [m for m in misses if any(a - .1 <= m <= b + .1 for _, a, b in shots)]
    timing = dict(releases=len(engine.release_log), misses=len(misses),
                  misses_within_0_1_s_of_a_screenshot=len(near),
                  screenshot_ms=[round((b - a) * 1000, 1) for _, a, b in shots])
    print("timing:", timing)
    out = ROOT / "measurements" / "integrated_test.json"
    out.write_text(json.dumps(dict(checks=results, timing=timing), indent=1), encoding="utf-8")
    passed = sum(r["ok"] for r in results)
    print(f"{passed} of {len(results)} checks passed; wrote {out.relative_to(ROOT)}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
