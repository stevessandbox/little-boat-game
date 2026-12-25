"""Capture NW05 horizon views. Optional in-memory experiment; does not save maps."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW05_Horizon"
VIEWS = (
    "HorizonClose",
    "HorizonDown",
    "HorizonFlat",
    "HorizonElevated",
    "NearField",
    "HorizonReview",
    "Low",
    "Crest",
)
TIMES = (0.00,)
command = ue.SystemLibrary.get_command_line()


def arg_value(flag, default):
    token = flag + "="
    index = command.find(token)
    if index < 0:
        if command.find(flag) >= 0 and default is False:
            return True
        return default
    rest = command[index + len(token):]
    return rest.split()[0].strip('"')


EXPERIMENT = arg_value("-NW05Experiment", "baseline")
DEBUG = arg_value("-NW05Debug", "")
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW05" / str(EXPERIMENT) / (DEBUG if DEBUG else "lit")
OUTPUT.mkdir(parents=True, exist_ok=True)
LOG = OUTPUT / "capture.txt"
LINES = []

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
ZONE = next(actor for actor in actors if isinstance(actor, ue.WaterZone))
OCEAN = next(actor for actor in actors if isinstance(actor, ue.WaterBodyOcean))
MESH = ZONE.get_editor_property("WaterMesh")
BODY = OCEAN.get_water_body_component()

SHOTS = [(view, seconds) for seconds in TIMES for view in VIEWS]
TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 420


def log(text):
    LINES.append(str(text))
    ue.log(str(text))
    LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")


def editor_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return ue.EditorLevelLibrary.get_editor_world()


def load(path):
    asset = ue.load_object(None, path if "." in path.rsplit("/", 1)[-1] else f"{path}.{path.rsplit('/', 1)[-1]}")
    if asset is None:
        asset = ue.EditorAssetLibrary.load_asset(path)
    if asset is None:
        raise RuntimeError("Could not load " + path)
    return asset


def set_mesh(name, value):
    # edit_property fires PostEditChangeProperty, which dirties the water mesh.
    try:
        with MESH.edit_property(name):
            MESH.set_editor_property(name, value)
        log(f"set mesh.{name}={value} via edit_property")
    except Exception as exc:
        log(f"edit_property mesh.{name} failed: {exc}")
        MESH.set_editor_property(name, value)
        log(f"set mesh.{name}={value}")


def set_zone(extent):
    value = ue.Vector2D(extent, extent)
    try:
        with ZONE.edit_property("zone_extent"):
            ZONE.set_editor_property("zone_extent", value)
        log(f"set zone_extent {extent} via edit_property")
    except Exception as exc:
        log(f"edit_property zone_extent failed: {exc}")
        ZONE.set_editor_property("zone_extent", value)
        log(f"set zone_extent {extent}")
    try:
        BODY.set_editor_property("ocean_extents", value)
        log(f"set ocean_extents {extent}")
    except Exception as exc:
        log(f"ocean_extents failed: {exc}")
    try:
        BODY.call_method("FillWaterZoneWithOcean")
        log("FillWaterZoneWithOcean")
    except Exception as exc:
        log(f"FillWaterZoneWithOcean failed: {exc}")
    log(f"live zone_extent={ZONE.get_editor_property('zone_extent')}")


def set_rt(resolution):
    value = ue.IntPoint(int(resolution), int(resolution))
    try:
        ZONE.call_method("SetRenderTargetResolution", (value,))
        log(f"SetRenderTargetResolution {resolution}")
    except Exception as exc:
        log(f"SetRenderTargetResolution failed: {exc}")
        try:
            ZONE.set_editor_property("render_target_resolution", value)
            log(f"set render_target_resolution {resolution}")
        except Exception as inner:
            log(f"render_target_resolution failed: {inner}")
    try:
        log(f"live render_target_resolution={ZONE.get_editor_property('render_target_resolution')}")
    except Exception as exc:
        log(f"live render_target_resolution failed: {exc}")


def set_local_tessellation(enabled, extent=51200.0):
    try:
        ZONE.set_editor_property("enable_local_only_tessellation", bool(enabled))
        log(f"set enable_local_only_tessellation {enabled}")
    except Exception as exc:
        log(f"enable_local_only_tessellation failed: {exc}")
    if enabled:
        try:
            ZONE.set_editor_property("local_tessellation_extent", ue.Vector(extent, extent, 10000.0))
            log(f"set local_tessellation_extent {extent}")
        except Exception as exc:
            log(f"local_tessellation_extent failed: {exc}")


def rebuild():
    world = editor_world()
    ue.SystemLibrary.execute_console_command(world, "r.Water.WaterMesh.ForceRebuildMeshPerFrame 1")
    log("cvar r.Water.WaterMesh.ForceRebuildMeshPerFrame 1")
    try:
        ZONE.call_method("ForceUpdateWaterInfoTexture")
        log("ForceUpdateWaterInfoTexture")
    except Exception as exc:
        log(f"ForceUpdateWaterInfoTexture failed: {exc}")


def apply_experiment():
    log(f"experiment={EXPERIMENT} debug={DEBUG}")
    if EXPERIMENT in ("baseline", "saved"):
        return
    if EXPERIMENT == "lod_scale_2":
        set_mesh("lod_scale", 2.0)
    elif EXPERIMENT == "lod_scale_4":
        set_mesh("lod_scale", 4.0)
    elif EXPERIMENT == "lod_scale_0_5":
        set_mesh("lod_scale", 0.5)
    elif EXPERIMENT == "tess_8":
        set_mesh("tessellation_factor", 8)
    elif EXPERIMENT == "tess_4":
        set_mesh("tessellation_factor", 4)
    elif EXPERIMENT == "tile_1200":
        set_mesh("tile_size", 1200.0)
    elif EXPERIMENT == "tile_4800":
        set_mesh("tile_size", 4800.0)
    elif EXPERIMENT == "far_extent_0":
        set_mesh("far_distance_mesh_extent", 0.0)
    elif EXPERIMENT == "far_extent_100000":
        set_mesh("far_distance_mesh_extent", 100000.0)
    elif EXPERIMENT == "far_mat_ocean_lod":
        set_mesh("far_distance_material", load("/Game/NativeWaterLab/MI_NW01_Ocean_LOD"))
    elif EXPERIMENT == "far_mat_ocean":
        set_mesh("far_distance_material", load("/Game/NativeWaterLab/MI_NW01_Ocean"))
    elif EXPERIMENT == "far_mat_native_lod":
        set_mesh("far_distance_material", load("/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD"))
    elif EXPERIMENT == "collapse_0":
        set_mesh("force_collapse_density_level", 0)
    elif EXPERIMENT == "zone_204800":
        set_zone(204800.0)
    elif EXPERIMENT == "zone_102400":
        set_zone(102400.0)
    elif EXPERIMENT == "zone_409600":
        set_zone(409600.0)
    elif EXPERIMENT == "zone_409600_lod2":
        set_zone(409600.0)
        set_mesh("lod_scale", 2.0)
    elif EXPERIMENT == "zone_409600_tess8":
        set_zone(409600.0)
        set_mesh("tessellation_factor", 8)
    elif EXPERIMENT == "zone_409600_lod2_tess8":
        set_zone(409600.0)
        set_mesh("lod_scale", 2.0)
        set_mesh("tessellation_factor", 8)
    elif EXPERIMENT == "zone_409600_far0":
        set_zone(409600.0)
        set_mesh("far_distance_mesh_extent", 0.0)
    elif EXPERIMENT == "zone_409600_lod4":
        set_zone(409600.0)
        set_mesh("lod_scale", 4.0)
    elif EXPERIMENT == "zone_102400_rt2048":
        set_zone(102400.0)
        set_rt(2048)
    elif EXPERIMENT == "zone_204800_rt4096":
        set_zone(204800.0)
        set_rt(4096)
    elif EXPERIMENT == "zone_409600_rt8192":
        set_zone(409600.0)
        set_rt(8192)
    elif EXPERIMENT == "zone_409600_rt4096":
        set_zone(409600.0)
        set_rt(4096)
    elif EXPERIMENT == "local_tess":
        set_local_tessellation(True, 51200.0)
    elif EXPERIMENT == "local_tess_zone_409600":
        set_zone(409600.0)
        set_local_tessellation(True, 51200.0)
        set_rt(1024)
    elif EXPERIMENT == "zone_819200_rt8192":
        set_zone(819200.0)
        set_rt(8192)
    elif EXPERIMENT == "zone_819200_rt16384":
        set_zone(819200.0)
        set_rt(16384)
    else:
        raise RuntimeError("Unknown experiment " + EXPERIMENT)
    rebuild()


def apply_debug():
    world = editor_world()
    commands = ["r.Water.OverrideWavesTime 0.000"]
    if DEBUG == "lod":
        commands += [
            "r.Water.WaterMesh.ShowLODLevels 1",
            "r.Water.WaterMesh.ShowTileBounds 2",
            "r.Water.WaterMesh.ShowTileBounds.DrawForeground 1",
        ]
    elif DEBUG == "wire":
        commands += [
            "r.Water.WaterMesh.ShowWireframe 1",
        ]
    elif DEBUG == "tiles":
        commands += [
            "r.Water.WaterMesh.ShowTileBounds 1",
            "r.Water.WaterMesh.ShowTileBounds.DrawForeground 1",
        ]
    for cmd in commands:
        ue.SystemLibrary.execute_console_command(world, cmd)
        log("cvar " + cmd)


def set_wave_time(seconds):
    world = editor_world()
    ue.SystemLibrary.execute_console_command(world, f"r.Water.OverrideWavesTime {seconds:.3f}")


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW05 capture timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            log("NW05 captures written to " + str(OUTPUT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        view, seconds = SHOTS.pop(0)
        camera = CAMERAS.get(view)
        if camera is None:
            raise RuntimeError("Missing camera " + view)
        set_wave_time(seconds)
        path = OUTPUT / f"{view}_t{seconds:.2f}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.45)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        SETTLE = 10
        log(f"Scheduled {path}")
    except Exception as exc:
        log("ERROR " + str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


for label in VIEWS:
    camera = CAMERAS.get(label)
    if camera is None:
        raise RuntimeError("Missing camera " + label)
    loc = camera.get_actor_location()
    rot = camera.get_actor_rotation()
    log(f"Camera {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) rot=({rot.pitch:.2f},{rot.yaw:.2f},{rot.roll:.2f})")

apply_experiment()
apply_debug()
HANDLE = ue.register_slate_post_tick_callback(tick)
ue.EditorPythonScripting.set_keep_python_script_alive(True)
