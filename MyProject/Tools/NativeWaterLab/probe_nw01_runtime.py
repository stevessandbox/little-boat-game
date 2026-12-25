"""Runtime NW01 water-mesh probe. Does not modify WaterLab assets."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "runtime_probe"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "runtime_probe.txt"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

LINES = []
TASK = None
WARMUP = 150
STEP = "dump"
DEADLINE = time.monotonic() + 240
SHOTS = [
    ("Gameplay", None),
    ("Low", None),
    ("Crest", None),
    ("Overhead", None),
]


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def editor_world():
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def actors():
    return list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())


def cameras():
    return {actor.get_actor_label(): actor for actor in actors() if isinstance(actor, ue.CameraActor)}


def prop(obj, name):
    try:
        return obj.get_editor_property(name)
    except Exception as exc:
        return f"<{exc}>"


def mesh_vertices(mesh):
    verts = []
    if mesh is None:
        return verts
    for getter in (
        lambda: ue.EditorStaticMeshLibrary.get_number_verts(mesh, 0),
        lambda: mesh.get_num_vertices(0),
    ):
        try:
            count = getter()
            log(f"info_mesh.vertex_count={count}")
            break
        except Exception as exc:
            log(f"vertex count failed: {exc}")
    try:
        desc = mesh.get_static_mesh_description(0)
        if desc:
            for i in range(desc.get_vertex_count()):
                pos = desc.get_vertex_position(i)
                verts.append((pos.x, pos.y, pos.z))
    except Exception as exc:
        log(f"mesh description failed: {exc}")
    return verts


def dump():
    world = editor_world()
    ue.SystemLibrary.execute_console_command(world, "r.Water.OverrideWavesTime 0.0")
    ue.SystemLibrary.execute_console_command(world, "r.Water.WaterMesh.ShowTileBounds 1")
    found = actors()
    zone = next(a for a in found if isinstance(a, ue.WaterZone))
    ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    mesh = zone.get_editor_property("WaterMesh")
    log(f"engine={ue.SystemLibrary.get_engine_version()}")
    log(f"mesh.enabled={mesh.is_enabled() if hasattr(mesh, 'is_enabled') else prop(mesh, 'b_is_enabled')}")
    log(f"mesh.visible={mesh.is_visible() if hasattr(mesh, 'is_visible') else 'n/a'}")
    log(f"zone.water_info_texture_array={prop(zone, 'water_info_texture_array')}")
    log(f"zone.ground_z_min={zone.get_ground_z_min() if hasattr(zone, 'get_ground_z_min') else prop(zone, 'ground_z_min')}")
    log(f"body.owning_water_zone={prop(body, 'owning_water_zone')}")
    log(f"body.water_material={body.get_water_material()}")
    try:
        log(f"body.water_material_instance={body.get_water_material_instance()}")
    except Exception as exc:
        log(f"water_material_instance failed: {exc}")
    spline = body.get_water_spline()
    log(f"spline.points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
    for i in range(spline.get_number_of_spline_points()):
        loc = spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)
        log(f"  spline[{i}]=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
    info = None
    for component in ocean.get_components_by_class(ue.StaticMeshComponent):
        log(f"component {component.get_name()} mesh={component.static_mesh} visible={component.is_visible()}")
        if "WaterInfoMesh" in component.get_name() and "Dilated" not in component.get_name():
            info = component
    verts = mesh_vertices(info.static_mesh if info else None)
    if verts:
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        near_origin = [v for v in verts if abs(v[0]) < 5000 and abs(v[1]) < 5000]
        near_island = [v for v in verts if v[0] > 20000 and v[1] > 20000]
        log(f"info_mesh.xy_minmax=({min(xs):.1f},{min(ys):.1f})-({max(xs):.1f},{max(ys):.1f})")
        log(f"info_mesh.verts_near_origin={len(near_origin)} verts_near_island={len(near_island)} total={len(verts)}")
        log(f"info_mesh.sample={verts[:8]}")
    terrain = [a.get_actor_label() for a in found if a.get_component_by_class(ue.WaterTerrainComponent)]
    log(f"terrain_actors={terrain}")
    for label, camera in cameras().items():
        loc = camera.get_actor_location()
        rot = camera.get_actor_rotation()
        log(f"camera {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) rot=({rot.pitch:.1f},{rot.yaw:.1f},{rot.roll:.1f})")
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(REPORT))


def tick(_delta):
    global TASK, WARMUP, STEP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW01 runtime probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if STEP == "dump":
            dump()
            STEP = "shot"
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        view, _ = SHOTS.pop(0)
        camera = cameras()[view]
        path = OUT_DIR / f"{view}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=camera, delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule " + str(path))
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
