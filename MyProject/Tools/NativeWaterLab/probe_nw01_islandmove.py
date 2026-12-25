"""Diagnostic: factory ocean with only the island spline relocated."""
from pathlib import Path
import time

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW01_IslandMoveProbe"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "island_move_probe"
OUT_DIR.mkdir(parents=True, exist_ok=True)

assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def spawn(kind, label, location, rotation=None):
    actor = actors.spawn_actor_from_class(kind, location, rotation or ue.Rotator())
    if actor is None:
        raise RuntimeError("spawn failed " + label)
    actor.set_actor_label(label)
    return actor


def relocate_ocean_island(body):
    spline = body.get_water_spline()
    island = (
        (22800.0, 22800.0, 0.0),
        (23200.0, 22800.0, 0.0),
        (23200.0, 23200.0, 0.0),
        (22800.0, 23200.0, 0.0),
    )
    for index, point in enumerate(island):
        spline.set_location_at_spline_point(index, ue.Vector(*point), ue.SplineCoordinateSpace.LOCAL, True)
    if hasattr(body, "update_water_body_render_data"):
        body.update_water_body_render_data()
    for i in range(spline.get_number_of_spline_points()):
        ue.log(f"moved spline[{i}]={spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)}")


if assets.does_asset_exist(LEVEL):
    assets.delete_asset(LEVEL)
world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
landscapes = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
sand = assets.load_asset(ROOT + "/M_NW01_Seabed")
landscape = landscapes.create_landscape(
    ue.Vector(0.0, 0.0, -800.0),
    ue.Rotator(),
    ue.Vector(100.0, 100.0, 100.0),
    ue.IntPoint(8, 8),
    1,
    63,
    sand,
)
landscape.set_actor_label("Landscape seabed")
spawn(ue.WaterZone, "WaterZone", ue.Vector(0.0, 0.0, 0.0))
ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", ue.Vector(0.0, 0.0, 0.0))
relocate_ocean_island(ocean.get_water_body_component())
spawn(ue.DirectionalLight, "Sun", ue.Vector(0.0, 0.0, 1800.0), ue.Rotator(roll=0.0, pitch=-50.0, yaw=-109.0))
spawn(ue.SkyAtmosphere, "Sky", ue.Vector())
spawn(ue.SkyLight, "Fill", ue.Vector(0.0, 0.0, 1500.0))
camera = spawn(
    ue.CameraActor,
    "Gameplay",
    ue.Vector(0.0, -2100.0, 2500.0),
    ue.Rotator(roll=0.0, pitch=-46.0, yaw=90.0),
)
camera.camera_component.set_editor_properties(dict(field_of_view=60, constrain_aspect_ratio=False))
ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
ue.log("Island-move probe built " + LEVEL)
ue.AutomationLibrary.finish_loading_before_screenshot()
CAMERAS = {
    actor.get_actor_label(): actor
    for actor in actors.get_all_level_actors()
    if isinstance(actor, ue.CameraActor)
}

TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("island-move probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if TASK and TASK.is_task_done():
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        path = OUT_DIR / "Gameplay.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=CAMERAS["Gameplay"], delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule island-move screenshot")
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
