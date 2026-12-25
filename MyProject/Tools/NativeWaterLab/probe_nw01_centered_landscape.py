"""Diagnostic: Landscape + factory ocean with a centred 4 m island."""
from pathlib import Path
import time

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW01_CenteredLandscape"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "centered_landscape"
OUT_DIR.mkdir(parents=True, exist_ok=True)
assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def spawn(kind, label, location, rotation=None):
    actor = actors.spawn_actor_from_class(kind, location, rotation or ue.Rotator())
    actor.set_actor_label(label)
    return actor


if assets.does_asset_exist(LEVEL):
    assets.delete_asset(LEVEL)
world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
landscapes = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
sand = assets.load_asset(ROOT + "/M_NW01_Seabed")
landscape = landscapes.create_landscape(
    ue.Vector(0.0, 0.0, -800.0), ue.Rotator(), ue.Vector(100.0, 100.0, 100.0),
    ue.IntPoint(8, 8), 1, 63, sand)
landscape.set_actor_label("Landscape seabed")
spawn(ue.WaterZone, "WaterZone", ue.Vector())
ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", ue.Vector())
spline = ocean.get_water_body_component().get_water_spline()
island = ((-200.0, -200.0, 0.0), (200.0, -200.0, 0.0), (200.0, 200.0, 0.0), (-200.0, 200.0, 0.0))
for index, point in enumerate(island):
    spline.set_location_at_spline_point(index, ue.Vector(*point), ue.SplineCoordinateSpace.LOCAL, False)
    spline.set_spline_point_type(index, ue.SplinePointType.LINEAR, False)
spline.update_spline()
spawn(ue.DirectionalLight, "Sun", ue.Vector(0.0, 0.0, 1800.0), ue.Rotator(roll=0.0, pitch=-50.0, yaw=-109.0))
spawn(ue.SkyAtmosphere, "Sky", ue.Vector())
spawn(ue.SkyLight, "Fill", ue.Vector(0.0, 0.0, 1500.0))
for label, point, pitch, yaw, fov in [
    ("Gameplay", (0.0, -2100.0, 2500.0), -46.0, 90.0, 60.0),
    ("Crest", (-1100.0, -900.0, 128.0), -9.0, 38.0, 48.0),
    ("Overhead", (0.0, 400.0, 4300.0), -90.0, 90.0, 68.0),
]:
    camera = spawn(ue.CameraActor, label, ue.Vector(*point), ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
ue.log("Centered landscape probe built")
ue.AutomationLibrary.finish_loading_before_screenshot()
CAMERAS = {actor.get_actor_label(): actor for actor in actors.get_all_level_actors() if isinstance(actor, ue.CameraActor)}
SHOTS = ["Gameplay", "Crest", "Overhead"]
TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("centered landscape probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        label = SHOTS.pop(0)
        path = OUT_DIR / f"{label}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=CAMERAS[label], delay=0.6)
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
