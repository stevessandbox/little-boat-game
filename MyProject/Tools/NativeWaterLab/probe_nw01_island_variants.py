"""Diagnostic: isolate ocean island size vs island relocation."""
from pathlib import Path
import time

import unreal as ue


ROOT = "/Game/NativeWaterLab"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "island_variants"
OUT_DIR.mkdir(parents=True, exist_ok=True)
assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)

VARIANTS = [
    {
        "name": "small_origin",
        "level": ROOT + "/L_NW01_IslandSmallOrigin",
        "island": ((-200.0, -200.0, 0.0), (200.0, -200.0, 0.0), (200.0, 200.0, 0.0), (-200.0, 200.0, 0.0)),
        "camera": (0.0, -18000.0, 2500.0),
        "pitch": -25.0,
    },
    {
        "name": "large_moved",
        "level": ROOT + "/L_NW01_IslandLargeMoved",
        "island": ((5000.0, 5000.0, 0.0), (25000.0, 5000.0, 0.0), (25000.0, 25000.0, 0.0), (5000.0, 25000.0, 0.0)),
        "camera": (0.0, -2100.0, 2500.0),
        "pitch": -46.0,
    },
]


def spawn(kind, label, location, rotation=None):
    actor = actors.spawn_actor_from_class(kind, location, rotation or ue.Rotator())
    actor.set_actor_label(label)
    return actor


def set_island(body, points):
    spline = body.get_water_spline()
    for index, point in enumerate(points):
        spline.set_location_at_spline_point(index, ue.Vector(*point), ue.SplineCoordinateSpace.LOCAL, True)
    if hasattr(body, "update_water_body_render_data"):
        body.update_water_body_render_data()
    try:
        body.call_method("UpdateWaterBodyRenderData")
    except Exception as exc:
        ue.log("UpdateWaterBodyRenderData call_method: " + str(exc))


def build(variant):
    if assets.does_asset_exist(variant["level"]):
        assets.delete_asset(variant["level"])
    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    landscapes = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    sand = assets.load_asset(ROOT + "/M_NW01_Seabed")
    landscape = landscapes.create_landscape(
        ue.Vector(0.0, 0.0, -800.0), ue.Rotator(), ue.Vector(100.0, 100.0, 100.0),
        ue.IntPoint(8, 8), 1, 63, sand)
    landscape.set_actor_label("Landscape seabed")
    spawn(ue.WaterZone, "WaterZone", ue.Vector())
    ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", ue.Vector())
    set_island(ocean.get_water_body_component(), variant["island"])
    spawn(ue.DirectionalLight, "Sun", ue.Vector(0.0, 0.0, 1800.0), ue.Rotator(roll=0.0, pitch=-50.0, yaw=-109.0))
    spawn(ue.SkyAtmosphere, "Sky", ue.Vector())
    spawn(ue.SkyLight, "Fill", ue.Vector(0.0, 0.0, 1500.0))
    camera = spawn(
        ue.CameraActor, "Cam", ue.Vector(*variant["camera"]),
        ue.Rotator(roll=0.0, pitch=variant["pitch"], yaw=90.0))
    camera.camera_component.set_editor_properties(dict(field_of_view=60, constrain_aspect_ratio=False))
    ue.EditorLoadingAndSavingUtils.save_map(world, variant["level"])
    ue.log("Built " + variant["name"])


# Build both maps first, then capture them one after another.
for variant in VARIANTS:
    build(variant)

STATE = {"index": 0, "warmup": 0, "task": None}
DEADLINE = time.monotonic() + 300


def load_variant(index):
    variant = VARIANTS[index]
    if not ue.EditorLoadingAndSavingUtils.load_map(variant["level"]):
        raise RuntimeError("Could not load " + variant["level"])
    ue.AutomationLibrary.finish_loading_before_screenshot()
    STATE["warmup"] = 120
    STATE["task"] = None
    ue.log("Loaded " + variant["name"])


def camera():
    for actor in actors.get_all_level_actors():
        if isinstance(actor, ue.CameraActor):
            return actor
    raise RuntimeError("Missing camera")


def tick(_delta):
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("island variants timed out")
        if STATE["index"] >= len(VARIANTS):
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        if STATE["warmup"] == 0 and STATE["task"] is None and STATE.get("loaded") != STATE["index"]:
            load_variant(STATE["index"])
            STATE["loaded"] = STATE["index"]
            return
        if STATE["warmup"]:
            STATE["warmup"] -= 1
            return
        if STATE["task"] and not STATE["task"].is_task_done():
            return
        if STATE["task"] and STATE["task"].is_task_done():
            STATE["index"] += 1
            STATE["task"] = None
            STATE["loaded"] = None
            return
        variant = VARIANTS[STATE["index"]]
        path = OUT_DIR / f"{variant['name']}.png"
        STATE["task"] = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera(), delay=0.6)
        if not STATE["task"] or not STATE["task"].is_valid_task():
            raise RuntimeError("Could not schedule " + variant["name"])
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
