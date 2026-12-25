"""Inspect NW01 Water Info texture and info-mesh visibility."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "waterinfo"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "waterinfo.txt"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

LINES = []
TASK = None
WARMUP = 150
STEP = "setup"
DEADLINE = time.monotonic() + 180


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def world():
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def actors():
    return list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())


def cameras():
    return {actor.get_actor_label(): actor for actor in actors() if isinstance(actor, ue.CameraActor)}


def sample_rt(rt):
    try:
        log(f"rt={rt} class={rt.get_class().get_name()}")
    except Exception as exc:
        log(f"rt describe failed: {exc}")
        return
    for name in ("size_x", "size_y", "size_z", "slices"):
        try:
            log(f"rt.{name}={rt.get_editor_property(name)}")
        except Exception:
            pass
    try:
        log(f"rt.size={rt.size_x}x{rt.size_y}")
    except Exception:
        pass
    # Read a few pixels from the array if the API exists.
    for method_name in ("read_render_target_raw_pixel", "read_render_target_pixel"):
        method = getattr(ue.RenderingLibrary, method_name, None)
        if method is None:
            continue
        for xy in ((512, 512), (256, 256), (768, 768), (10, 10)):
            try:
                pixel = method(world(), rt, xy[0], xy[1])
                log(f"{method_name}{xy}={pixel}")
            except Exception as exc:
                log(f"{method_name}{xy} failed: {exc}")
                break
    try:
        export_path = str(OUT_DIR / "waterinfo_export")
        ue.RenderingLibrary.export_render_target(world(), rt, str(OUT_DIR), "waterinfo_export")
        log("exported waterinfo_export")
    except Exception as exc:
        log(f"export_render_target failed: {exc}")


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
    try:
        log(f"water_info_material={body.get_editor_property('water_info_material')}")
    except Exception as exc:
        log(f"water_info_material failed: {exc}")
    try:
        log(f"water_info_mid={body.get_water_info_material_instance()}")
    except Exception as exc:
        log(f"water_info_mid failed: {exc}")
    rt = None
    try:
        rt = zone.get_editor_property("water_info_texture_array")
    except Exception as exc:
        log(f"water_info_texture_array failed: {exc}")
    if rt:
        sample_rt(rt)
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")


def tick(_delta):
    global TASK, WARMUP, STEP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("waterinfo probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if STEP == "setup":
            setup()
            STEP = "shot"
            return
        if TASK and not TASK.is_task_done():
            return
        if TASK and TASK.is_task_done():
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        path = OUT_DIR / "info_mesh_Overhead.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=cameras()["Overhead"], delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule info mesh screenshot")
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
