"""3D first-person-view (FPV) visualization and on-screen display.

Owner: Visualization (Kerem).

Must show (task document, "Hexacopter visualization system"):
  * FPV scene with earth, sky, clouds that move with the vehicle,
    motion not limited by the screen window;
  * vehicle image most appropriate to its current state;
  * table of the last 10 positions and velocities (engine.history);
  * current parameters of the system;
  * refresh about 20 times per second (every 0.05 s).

How it works
  Ursina calls update() every rendered frame. A ScreenTimer (hud.py) releases the
  screen task every config.dt_visualization seconds (0.05 s). The screen task reads
  engine.snapshot(), engine.history and engine.timing_stats() (all lock-protected
  in the engine) and moves the vehicle, the cameras, the ground, the clouds and the
  texts. Nothing in this file writes to the simulation state.

  Main view: the camera sits on the nose of the vehicle (FPV) and turns with it.
  Bottom right: a chase camera behind the vehicle shows the vehicle itself,
  tilted with roll and pitch, rotors spinning faster with more thrust.
  Ground and trees repeat around the vehicle, clouds wrap around it, so the
  vehicle can fly any distance.

Geometry (axes, angles) is in frames.py, all texts in hud.py.
"""
from __future__ import annotations

import math
import random
from time import perf_counter

from ursina import (Cone, Cylinder, Entity, Quad, Sky, Text, Ursina, application, camera,
                    color, held_keys, window)

from . import frames, hud

GROUND_SIZE = 2000.0     # side of the ground plane [m]
GROUND_TILE = 5.0        # grid line spacing [m]
CLOUD_COUNT = 45
CLOUD_EXTENT = 800.0     # clouds repeat every 800 m around the vehicle
TREE_COUNT = 120
TREE_EXTENT = 300.0      # trees repeat every 300 m around the vehicle
WIND = (1.5, 0.4)        # cloud drift in Ursina x, z [m/s]
BLADE_RADIUS = 0.127     # 10 inch propeller, see hexacopter/common/params.py

MAIN_VIEW_MASK = 1 << 1  # bit for the FPV camera
CHASE_VIEW_MASK = 1 << 2  # bit for the chase camera
FONT = "VeraMono.ttf"
START_AFTER_FRAMES = 5   # start the engine 5 screen periods (0.25 s) after the window is up


# ---------------------------------------------------------------- scene parts
def _build_ground():
    ground = Entity(model="plane", scale=(GROUND_SIZE, 1, GROUND_SIZE),
                    texture="white_cube", color=color.rgb32(92, 150, 80),
                    texture_scale=(GROUND_SIZE / GROUND_TILE, GROUND_SIZE / GROUND_TILE))
    # Take-off pad at the origin: a fixed landmark, so the user sees where it started.
    Entity(model=Cylinder(resolution=32), scale=(3, 0.02, 3), color=color.rgb32(230, 140, 40))
    Entity(model="cube", scale=(0.25, 0.03, 1.4), x=-0.45, color=color.white)    # "H"
    Entity(model="cube", scale=(0.25, 0.03, 1.4), x=0.45, color=color.white)
    Entity(model="cube", scale=(0.9, 0.03, 0.25), color=color.white)
    return ground


def _build_trees(rng):
    trees = []
    for _ in range(TREE_COUNT):
        x, z = rng.uniform(-TREE_EXTENT / 2, TREE_EXTENT / 2), rng.uniform(-TREE_EXTENT / 2, TREE_EXTENT / 2)
        if x * x + z * z < 15 ** 2:
            continue  # keep the take-off area clear
        height = rng.uniform(4, 9)
        tree = Entity(position=(x, 0, z))
        Entity(parent=tree, model=Cylinder(resolution=6), scale=(0.3, height * 0.4, 0.3),
               color=color.rgb32(110, 75, 45))
        Entity(parent=tree, model=Cone(resolution=8), y=height * 0.3,
               scale=(height * 0.35, height * 0.7, height * 0.35),
               color=color.rgb32(40, 110 + rng.randint(-20, 20), 50))
        tree.base = (x, z)
        trees.append(tree)
    return trees


def _build_clouds(rng):
    clouds = []
    for _ in range(CLOUD_COUNT):
        x = rng.uniform(-CLOUD_EXTENT / 2, CLOUD_EXTENT / 2)
        z = rng.uniform(-CLOUD_EXTENT / 2, CLOUD_EXTENT / 2)
        cloud = Entity(position=(x, rng.uniform(45, 90), z))
        for _ in range(rng.randint(4, 7)):
            size = rng.uniform(8, 18)
            Entity(parent=cloud, model="sphere", color=color.rgba32(255, 255, 255, 215),
                   scale=(size * 1.6, size * 0.6, size),
                   position=(rng.uniform(-14, 14), rng.uniform(-2, 2), rng.uniform(-10, 10)))
        cloud.base = (x, z)
        clouds.append(cloud)
    return clouds


class VehicleModel:
    """Hexacopter from simple shapes. Nesting keeps the Z-Y-X angle order:
    yaw pivot (position + yaw) -> pitch pivot -> roll pivot (the drawn parts)."""

    def __init__(self, arm_length: float):
        self.yaw = Entity()
        self.pitch = Entity(parent=self.yaw)
        self.roll = Entity(parent=self.pitch)
        self.body = Entity(parent=self.roll)   # everything drawn; hidden from the FPV camera
        Entity(parent=self.body, model="sphere", scale=(0.16, 0.08, 0.2),
               color=color.rgb32(40, 40, 48))
        Entity(parent=self.body, model="cube", scale=(0.05, 0.04, 0.06), z=0.11, y=0.01,
               color=color.rgb32(20, 20, 20))                       # FPV camera box
        self.rotors = []
        for i, (x, y, z) in enumerate(frames.rotor_positions_ursina(arm_length)):
            front = i in (0, 5)                                     # rotors 1 and 6
            arm = Entity(parent=self.body, position=(x / 2, 0, z / 2), model="cube",
                         scale=(0.025, 0.02, arm_length),
                         color=color.rgb32(210, 40, 40) if front else color.rgb32(90, 90, 100))
            arm.rotation_y = math.degrees(math.atan2(x, z))   # point local z at the rotor
            Entity(parent=self.body, model=Cylinder(resolution=12), position=(x, -0.01, z),
                   scale=(0.035, 0.04, 0.035), color=color.rgb32(30, 30, 30))   # motor
            hub = Entity(parent=self.body, position=(x, 0.035, z))
            Entity(parent=hub, model=Cylinder(resolution=24), scale=(2 * BLADE_RADIUS, 0.002, 2 * BLADE_RADIUS),
                   color=color.rgba32(200, 200, 210, 60))           # rotor disc
            blades = Entity(parent=hub)
            Entity(parent=blades, model="cube", scale=(2 * BLADE_RADIUS, 0.004, 0.018),
                   color=color.rgb32(235, 235, 235) if front else color.rgb32(60, 60, 70))
            self.rotors.append(blades)
        self._angle = [0.0] * 6

    def update(self, state, params, elapsed: float):
        self.yaw.position = frames.position_to_ursina(state.position)
        yaw, pitch, roll = frames.attitude_to_ursina(state.attitude)
        self.yaw.rotation_y, self.pitch.rotation_x, self.roll.rotation_z = yaw, pitch, roll
        for i, blades in enumerate(self.rotors):
            rate = frames.rotor_visual_rate(float(state.rotor_speeds[i]), params.max_rotor_speed)
            # Seen from above CCW is negative rotation_y in Ursina (left-handed, y up).
            self._angle[i] = (self._angle[i] - frames.ROTOR_SPIN[i] * rate * elapsed) % 360
            blades.rotation_y = self._angle[i]


def _hud_text(position, origin=(-0.5, 0.5), scale=0.62):
    text = Text("", font=FONT, position=position, origin=origin, scale=scale,
                color=color.white)
    text.hud_scale = scale
    return text


def _chase_camera(target_parent):
    """Second camera in the bottom-right corner that looks at the vehicle."""
    from panda3d.core import BitMask32, PerspectiveLens
    base = application.base
    lens = PerspectiveLens()
    lens.setFov(55)
    lens.setNearFar(0.05, 3000)
    lens.setAspectRatio(window.aspect_ratio * (0.30 / 0.32))
    region = (0.69, 0.99, 0.03, 0.35)                 # left, right, bottom, top (0..1)
    cam = base.makeCamera(base.win, displayRegion=region, lens=lens)
    cam.node().setCameraMask(BitMask32(CHASE_VIEW_MASK))
    dr = cam.node().getDisplayRegion(0)
    dr.setSort(10)
    dr.setClearDepthActive(True)
    dr.setClearColorActive(True)
    dr.setClearColor((0.55, 0.75, 0.95, 1))
    cam.reparentTo(target_parent)
    cam.setPos(0, 0.55, -1.6)                         # behind and above, in the yaw frame
    cam.lookAt(target_parent, 0, 0, 0)
    return cam, region


# ------------------------------------------------------------------- the app
def run(engine, params, config, *, start: bool = False, panel: bool = True) -> None:
    """Open the window and run the render loop until the user closes it.

    start: call engine.start() shortly after the window opens. Normally False: the
    user starts the run with the Start button of the settings panel (hexacopter/ui).
    panel: show the settings panel. The demo scripts pass panel=False, start=True: they
    give the engine their own initial state, which the panel's Start would replace
    with the panel's default values.
    """
    import sys

    from panda3d.core import BitMask32

    sky_shader = {}
    if sys.platform == "darwin":
        # macOS cannot compile Ursina's default shaders (see mac_shader.py).
        # Windows (the target platform) keeps Ursina's own shaders.
        from .mac_shader import mac_unlit_shader
        Entity.default_shader = mac_unlit_shader
        sky_shader = {"shader": mac_unlit_shader}
    app = Ursina(title="CMPE443 Hexacopter RTS - FPV", borderless=False,
                 development_mode=False, size=(1440, 900))
    window.color = color.rgb32(140, 190, 240)
    window.fps_counter.enabled = False
    window.entity_counter.enabled = False
    window.collider_counter.enabled = False

    rng = random.Random(443)
    Sky(texture="sky_default", **sky_shader)
    ground = _build_ground()
    trees = _build_trees(rng)
    clouds = _build_clouds(rng)
    vehicle = VehicleModel(params.arm_length)

    # FPV: the main camera rides on the nose, inside the roll pivot, so it turns
    # with roll, pitch and yaw. The vehicle's own parts are hidden from it.
    application.base.cam.node().setCameraMask(BitMask32(MAIN_VIEW_MASK))
    vehicle.body.hide(BitMask32(MAIN_VIEW_MASK))
    camera.parent = vehicle.roll
    camera.position = (0, 0.03, 0.12)
    camera.rotation = (0, 0, 0)
    camera.fov = 100
    camera.clip_plane_near = 0.05
    camera.clip_plane_far = 3000

    # Chase camera follows position and yaw only, so the drawn vehicle shows its tilt.
    chase_pivot = Entity()
    _, region = _chase_camera(chase_pivot)
    left, right, bottom, top = region
    ui_x = lambda f: (f - 0.5) * window.aspect_ratio   # noqa: E731  screen fraction -> UI x
    ui_y = lambda f: f - 0.5                            # noqa: E731
    Entity(parent=camera.ui, model=Quad(mode="line", thickness=2), color=color.white,
           origin=(-0.5, -0.5), position=(ui_x(left), ui_y(bottom)),
           scale=(ui_x(right) - ui_x(left), top - bottom))
    Text("CHASE VIEW", font=FONT, scale=0.6, position=(ui_x(left), ui_y(top) + 0.025),
         origin=(-0.5, 0.5))

    # On-screen texts. Each sits on a dark translucent panel sized to the text.
    params_text = _hud_text((window.top_left.x + 0.02, window.top_left.y - 0.02))
    osd_text = _hud_text((0, window.top.y - 0.02), origin=(0, 0.5), scale=0.8)
    timing_text = _hud_text((window.top_right.x - 0.25, window.top_right.y - 0.02))
    table_text = _hud_text((window.bottom_left.x + 0.02, window.bottom_left.y + 0.25), scale=0.6)
    # z = 2: behind the settings panel's background (z = 1), so the cross does not
    # cover the panel's Stop button while the panel is open.
    Text("+", font=FONT, origin=(0, 0), scale=1.5, z=2, color=color.rgba32(255, 255, 255, 180))
    status_text = _hud_text((0, -0.46), origin=(0, 0), scale=0.7)

    # Settings panel with Start/Stop/Reset (Tab opens/closes it). Owner: UI (Ekrem).
    from hexacopter.ui.config_panel import ConfigPanel, EngineControls
    controls = EngineControls(engine)
    settings = ConfigPanel(controls.start, controls.stop, controls.reset) if panel else None

    def add_panel(text, pad=0.012):
        """Dark quad behind a text block (call after the text is set).

        The font is monospace, so the size follows from the number of lines and
        characters: one line is 0.025 * scale high, one character 0.6 of that wide.
        """
        lines = text.text.split("\n")
        line_height = 0.025 * text.hud_scale
        width = max(len(line) for line in lines) * 0.6 * line_height
        height = len(lines) * line_height
        left_edge = text.x - width * (text.origin[0] + 0.5)
        top_edge = text.y - height * (text.origin[1] - 0.5)
        Entity(parent=camera.ui, model="quad", color=color.rgba32(0, 0, 0, 110),
               origin=(-0.5, 0.5), position=(left_edge - pad, top_edge + pad, 1),
               scale=(width + 2 * pad, height + 2 * pad))

    timer = hud.ScreenTimer(config.dt_visualization)
    last = {"time": None, "command": None, "keys": True, "start_error": None}

    def read_keyboard():
        """Pilot keys -> engine. The mapping is the UI part (control/manual.py)."""
        if not last["keys"]:
            return
        try:
            from hexacopter.common.types import PilotCommand
            from hexacopter.control.manual import keys_to_command
            typing = settings is not None and settings.is_typing
            keys = {} if typing else held_keys           # typing in a field: no flight keys
            command = keys_to_command(keys, last["command"] or PilotCommand())
        except NotImplementedError:
            last["keys"] = False   # keyboard mapping not written yet: stop asking
            return
        last["command"] = command
        engine.set_pilot_command(command)

    def screen_task(now):
        current_params = getattr(engine, "params", params)
        current_config = getattr(engine, "config", config)
        state = engine.snapshot()
        elapsed = 0.0 if last["time"] is None else now - last["time"]
        last["time"] = now

        vehicle.update(state, current_params, elapsed)
        chase_pivot.position = vehicle.yaw.position
        chase_pivot.rotation_y = vehicle.yaw.rotation_y

        # Endless ground: move the plane in whole tiles under the vehicle.
        cx, cz = vehicle.yaw.x, vehicle.yaw.z
        ground.x = frames.snap(cx, GROUND_TILE)
        ground.z = frames.snap(cz, GROUND_TILE)
        for tree in trees:
            tree.x = frames.wrap_around(tree.base[0], cx, TREE_EXTENT)
            tree.z = frames.wrap_around(tree.base[1], cz, TREE_EXTENT)
        t = state.time
        for cloud in clouds:
            cloud.x = frames.wrap_around(cloud.base[0] + WIND[0] * t, cx, CLOUD_EXTENT)
            cloud.z = frames.wrap_around(cloud.base[1] + WIND[1] * t, cz, CLOUD_EXTENT)

        stats = engine.timing_stats()
        osd_text.text = hud.format_osd(state, current_params, current_config)
        params_text.text = hud.format_parameters(current_params, current_config)
        timing_text.text = hud.format_timing(stats, timer.stats())
        timing_text.color = color.rgb32(255, 90, 90) if hud.timing_alarm(stats) else color.white
        table_text.text = hud.format_history_table(engine.history.snapshot())
        if last["start_error"]:
            status_text.text = "Could not start: " + last["start_error"]
            status_text.color = color.rgb32(255, 120, 120)
        elif stats.get("error"):
            status_text.text = "Engine stopped: " + stats["error"]
            status_text.color = color.rgb32(255, 120, 120)
        elif not last["keys"]:
            status_text.text = "Keyboard control not available yet (control/manual.py)"
            status_text.color = color.rgb32(255, 220, 120)
        else:
            status_text.text = ""

    def start_engine():
        try:
            engine.start()
        except Exception as exc:  # e.g. auto mode before the PID exists
            last["start_error"] = f"{type(exc).__name__}: {exc}"

    class Loop(Entity):
        def update(self):
            now = perf_counter()
            if timer.tick(now):
                # Opening the window (shaders, textures) holds the interpreter for a
                # while; an engine started before that would miss its first deadlines.
                if start and timer.frames == START_AFTER_FRAMES:
                    start_engine()
                read_keyboard()
                screen_task(now)

    Loop()
    screen_task(perf_counter())
    for text in (params_text, osd_text, timing_text, table_text):
        add_panel(text)
    app.run()
