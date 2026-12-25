"""Diagnostic: native ocean over a Landscape seabed. Does not replace L_NW01_Ocean."""
from pathlib import Path
import time

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW01_LandscapeProbe"
NATIVE_OCEAN_MATERIAL = "/Water/Materials/WaterSurface/Water_Material_Ocean"
NATIVE_OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD"
NATIVE_UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume"
NATIVE_WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo"
NATIVE_OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "landscape_probe"
OUT_DIR.mkdir(parents=True, exist_ok=True)

assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def check(result, operation):
    if not result:
        raise RuntimeError(operation + " failed")
    return result


def load(path):
    asset = ue.load_object(None, path if "." in path.rsplit("/", 1)[-1] else f"{path}.{path.rsplit('/', 1)[-1]}")
    if asset is None:
        asset = assets.load_asset(path)
    return check(asset, "load " + path)


def spawn(kind, label, point, yaw=0.0, pitch=0.0):
    rotation = ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
    actor = check(actors.spawn_actor_from_class(kind, ue.Vector(*(v * 100.0 for v in point)), rotation), label)
    actor.set_actor_label(label)
    return actor


def assign_waves(ocean, waves_asset):
    cls = ue.load_class(None, "/Script/Water.WaterWavesAssetReference")
    reference = ue.new_object(cls, ocean)
    reference.set_editor_property("WaterWavesAsset", waves_asset)
    ocean.set_water_waves(reference)


def relocate_ocean_island(body):
    spline = body.get_water_spline()
    island = (
        (22800.0, 22800.0, 0.0),
        (23200.0, 22800.0, 0.0),
        (23200.0, 23200.0, 0.0),
        (22800.0, 23200.0, 0.0),
    )
    if hasattr(spline, "reset_spline"):
        spline.reset_spline([ue.Vector(*point) for point in island])
    else:
        for index, point in enumerate(island):
            spline.set_location_at_spline_point(index, ue.Vector(*point), ue.SplineCoordinateSpace.LOCAL, True)
    if hasattr(body, "update_water_body_render_data"):
        body.update_water_body_render_data()


def build():
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Water"], True)
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")
    landscapes = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    sand = load(ROOT + "/M_NW01_Seabed")
    landscape = landscapes.create_landscape(
        ue.Vector(0.0, 0.0, -800.0),
        ue.Rotator(roll=0.0, pitch=0.0, yaw=0.0),
        ue.Vector(100.0, 100.0, 100.0),
        ue.IntPoint(8, 8),
        1,
        63,
        sand,
    )
    check(landscape, "create landscape")
    landscape.set_actor_label("Landscape seabed")
    zone = spawn(ue.WaterZone, "WaterZone", (0, 0, 0))
    ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", (0, 0, 0))
    body = ocean.get_water_body_component()
    body.set_water_material(load(NATIVE_OCEAN_MATERIAL))
    body.set_water_static_mesh_material(load(NATIVE_OCEAN_LOD))
    body.set_underwater_post_process_material(load(NATIVE_UNDERWATER))
    body.set_water_info_material(load(NATIVE_WATER_INFO))
    try:
        body.set_editor_property("affects_landscape", False)
    except Exception:
        body.set_editor_property("bAffectsLandscape", False)
    assign_waves(ocean, load(NATIVE_OCEAN_WAVES))
    relocate_ocean_island(body)
    mesh = zone.get_editor_property("WaterMesh")
    mesh.set_editor_property("far_distance_material", load("/Water/Materials/WaterSurface/Water_FarMesh"))
    mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    sun = spawn(ue.DirectionalLight, "Afternoon sun", (0, 0, 18), -109, -50)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=8.0, atmosphere_sun_light=True, light_source_angle=2.2))
    spawn(ue.SkyAtmosphere, "Maritime sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 15))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=3.2))
    camera = spawn(ue.CameraActor, "Gameplay", (0, -21, 25), 90, -46)
    camera.camera_component.set_editor_properties(dict(field_of_view=60, constrain_aspect_ratio=False))
    spawn(ue.CameraActor, "Crest", (-11, -9, 1.28), 38, -9)
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "map save")
    ue.log("Landscape probe built " + LEVEL)


if assets.does_asset_exist(LEVEL):
    assets.delete_asset(LEVEL)
build()

ue.AutomationLibrary.finish_loading_before_screenshot()
CAMERAS = {
    actor.get_actor_label(): actor
    for actor in actors.get_all_level_actors()
    if isinstance(actor, ue.CameraActor)
}
SHOTS = ["Gameplay", "Crest"]
TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("landscape probe timed out")
        if WARMUP:
            if WARMUP == 150:
                world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
                ue.SystemLibrary.execute_console_command(world, "r.Water.OverrideWavesTime 0.0")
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
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=CAMERAS[label], delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule " + label)
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
