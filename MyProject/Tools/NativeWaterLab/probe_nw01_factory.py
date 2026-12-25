"""Diagnostic: factory-default WaterZone + WaterBodyOcean over Landscape."""
from pathlib import Path
import time

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW01_FactoryProbe"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "factory_probe"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "factory_probe.txt"
LINES = []

assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def spawn(kind, label, location, rotation=None):
    actor = actors.spawn_actor_from_class(kind, location, rotation or ue.Rotator())
    if actor is None:
        raise RuntimeError("spawn failed " + label)
    actor.set_actor_label(label)
    return actor


def dump_ocean(tag, ocean, zone):
    body = ocean.get_water_body_component()
    spline = body.get_water_spline()
    log(f"{tag} ocean_loc={ocean.get_actor_location()}")
    log(f"{tag} zone_loc={zone.get_actor_location()} extent={zone.get_editor_property('zone_extent')}")
    log(f"{tag} material={body.get_water_material()}")
    log(f"{tag} waves={ocean.get_editor_property('WaterWaves')}")
    log(f"{tag} ocean_extents={body.get_editor_property('ocean_extents')}")
    log(f"{tag} spline_points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
    for i in range(spline.get_number_of_spline_points()):
        log(f"{tag} spline[{i}]={spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)}")
    try:
        log(f"{tag} affects_landscape={body.get_editor_property('affects_landscape')}")
    except Exception as exc:
        log(f"{tag} affects_landscape failed: {exc}")
    mesh = zone.get_editor_property("WaterMesh")
    log(f"{tag} tile={mesh.get_editor_property('tile_size')} far={mesh.get_editor_property('far_distance_mesh_extent')}")
    log(f"{tag} far_mat={mesh.get_editor_property('far_distance_material')}")


def build():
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
    zone = spawn(ue.WaterZone, "WaterZone", ue.Vector(0.0, 0.0, 0.0))
    ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", ue.Vector(0.0, 0.0, 0.0))
    dump_ocean("factory", ocean, zone)
    spawn(ue.DirectionalLight, "Sun", ue.Vector(0.0, 0.0, 1800.0), ue.Rotator(roll=0.0, pitch=-50.0, yaw=-109.0))
    spawn(ue.SkyAtmosphere, "Sky", ue.Vector())
    spawn(ue.SkyLight, "Fill", ue.Vector(0.0, 0.0, 1500.0))
    # Default ocean island is a 200 m square on the origin. Stand 180 m south of it.
    camera = spawn(
        ue.CameraActor,
        "OutsideIsland",
        ue.Vector(0.0, -18000.0, 2500.0),
        ue.Rotator(roll=0.0, pitch=-25.0, yaw=90.0),
    )
    camera.camera_component.set_editor_properties(dict(field_of_view=60, constrain_aspect_ratio=False))
    ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
    log("Factory probe built " + LEVEL)
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return camera


if assets.does_asset_exist(LEVEL):
    assets.delete_asset(LEVEL)
camera = None
build()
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
            raise TimeoutError("factory probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if TASK and TASK.is_task_done():
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        path = OUT_DIR / "OutsideIsland.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=CAMERAS["OutsideIsland"], delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule factory screenshot")
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
