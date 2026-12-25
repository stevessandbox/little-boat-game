"""Inspect WaterExtras WaterTestMap actors and capture a shoreline view."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/WaterExtras/Maps/WaterTestMap"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "watertestmap"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "watertestmap.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water", "/WaterExtras"], True)
if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
log(f"actor_count={len(actors)}")
for actor in actors:
    loc = actor.get_actor_location()
    log(f"{actor.get_class().get_name()} '{actor.get_actor_label()}' loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
    if isinstance(actor, ue.WaterZone):
        log(f"  zone_extent={actor.get_editor_property('zone_extent')}")
    if isinstance(actor, ue.WaterBodyOcean):
        body = actor.get_water_body_component()
        spline = body.get_water_spline()
        log(f"  ocean_extents={body.get_editor_property('ocean_extents')}")
        log(f"  spline_points={spline.get_number_of_spline_points()}")
        for index in range(spline.get_number_of_spline_points()):
            log(f"  spline[{index}]={spline.get_location_at_spline_point(index, ue.SplineCoordinateSpace.WORLD)}")

# Place a shoreline camera from the first ocean spline point if present.
oceans = [actor for actor in actors if isinstance(actor, ue.WaterBodyOcean)]
if oceans:
    spline = oceans[0].get_water_body_component().get_water_spline()
    shore = spline.get_location_at_spline_point(0, ue.SplineCoordinateSpace.WORLD)
    camera_loc = ue.Vector(shore.x, shore.y - 1800.0, shore.z + 450.0)
else:
    camera_loc = ue.Vector(0.0, -4000.0, 800.0)
camera = ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
    ue.CameraActor, camera_loc, ue.Rotator(roll=0.0, pitch=-12.0, yaw=90.0))
camera.set_actor_label("ShoreProbe")
camera.camera_component.set_editor_properties(dict(field_of_view=60.0, constrain_aspect_ratio=False))
overview = ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
    ue.CameraActor, ue.Vector(camera_loc.x, camera_loc.y, camera_loc.z + 6000.0),
    ue.Rotator(roll=0.0, pitch=-55.0, yaw=90.0))
overview.set_actor_label("OverviewProbe")
overview.camera_component.set_editor_properties(dict(field_of_view=70.0, constrain_aspect_ratio=False))

SHOTS = [("ShoreProbe", camera), ("OverviewProbe", overview)]
TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("WaterTestMap probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        label, cam = SHOTS.pop(0)
        path = OUT_DIR / f"{label}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=cam, delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule " + label)
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
