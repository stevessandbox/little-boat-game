"""Dump NW01 water-info mesh bounds and visualize the info mesh."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "infomesh"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "infomesh.txt"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

LINES = []
TASK = None
WARMUP = 120
STEP = "setup"
DEADLINE = time.monotonic() + 180
SHOTS = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def world():
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def actors():
    return list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())


def cameras():
    return {actor.get_actor_label(): actor for actor in actors() if isinstance(actor, ue.CameraActor)}


def dump_mesh(label, component):
    log(f"{label}={component}")
    if component is None:
        return
    for name in ("visible", "hidden_in_game", "static_mesh"):
        try:
            log(f"  {name}={component.get_editor_property(name)}")
        except Exception as exc:
            log(f"  {name} failed: {exc}")
    mesh = None
    try:
        mesh = component.static_mesh
    except Exception:
        try:
            mesh = component.get_editor_property("static_mesh")
        except Exception as exc:
            log(f"  static_mesh failed: {exc}")
    if mesh:
        try:
            bounds = mesh.get_bounding_box()
            log(f"  mesh.bounding_box min={bounds.min} max={bounds.max}")
        except Exception as exc:
            log(f"  mesh.bounding_box failed: {exc}")
        try:
            log(f"  mesh.bounds={mesh.get_bounds()}")
        except Exception as exc:
            log(f"  mesh.bounds failed: {exc}")
    try:
        origin, extent, radius = component.get_local_bounds()
        log(f"  local_bounds origin={origin} extent={extent} radius={radius}")
    except Exception as exc:
        log(f"  local_bounds failed: {exc}")
    try:
        log(f"  world_location={component.get_world_location()}")
    except Exception as exc:
        log(f"  world_location failed: {exc}")


def setup():
    w = world()
    ue.SystemLibrary.execute_console_command(w, "r.Water.OverrideWavesTime 0.0")
    ue.SystemLibrary.execute_console_command(w, "r.Water.WaterInfo.ShowSceneProxies 1")
    found = actors()
    zone = next(a for a in found if isinstance(a, ue.WaterZone))
    ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    for actor in found:
        if actor.get_actor_label().startswith("Seabed"):
            actor.set_is_temporarily_hidden_in_editor(True)
            actor.set_actor_hidden_in_game(True)
    log(f"zone_index={zone.get_water_zone_index()}")
    try:
        log(f"force_update={zone.force_update_water_info_texture()}")
    except Exception as exc:
        log(f"force_update failed: {exc}")
    try:
        log(f"affects_water_info={body.affects_water_info()}")
    except Exception as exc:
        log(f"affects_water_info failed: {exc}")
    info = None
    dilated = None
    for component in ocean.get_components_by_class(ue.StaticMeshComponent):
        name = component.get_name()
        log(f"static_mesh_component {name} class={component.get_class().get_name()}")
        if "Dilated" in name:
            dilated = component
        elif "WaterInfo" in name or "InfoMesh" in name:
            info = component
    dump_mesh("info", info)
    dump_mesh("dilated", dilated)
    try:
        material = body.get_editor_property("water_info_material")
        log(f"water_info_material={material}")
        if material:
            for prop in ("material_domain", "blend_mode", "shading_model"):
                try:
                    log(f"  {prop}={material.get_editor_property(prop)}")
                except Exception as exc:
                    log(f"  {prop} failed: {exc}")
    except Exception as exc:
        log(f"water_info_material failed: {exc}")
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    SHOTS.extend([
        ("Overhead", OUT_DIR / "info_Overhead.png"),
        ("Gameplay", OUT_DIR / "info_Gameplay.png"),
        ("Crest", OUT_DIR / "info_Crest.png"),
    ])


def tick(_delta):
    global TASK, WARMUP, STEP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("infomesh probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if STEP == "setup":
            setup()
            STEP = "shot"
            WARMUP = 30
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        label, path = SHOTS.pop(0)
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=cameras()[label], delay=0.8)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule " + label)
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
