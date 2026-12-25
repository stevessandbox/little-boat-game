"""Visual debug probe for NW01 water info mesh and tile bounds."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "debugvis"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "debugvis.txt"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

LINES = []
TASK = None
WARMUP = 120
STEP = "setup"
DEADLINE = time.monotonic() + 240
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


def setup():
    w = world()
    for cmd in (
        "r.Water.OverrideWavesTime 0.0",
        "r.Water.WaterMesh.ShowTileBounds 1",
        "r.Water.WaterMesh.ShowTileBounds.DrawForeground 1",
        "r.Water.WaterInfo.ShowSceneProxies 1",
        "r.Water.WaterMesh.ForceRebuildMeshPerFrame 1",
    ):
        ue.SystemLibrary.execute_console_command(w, cmd)
        log("cmd " + cmd)
    found = actors()
    ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    for loc in (ue.Vector(0, 0, 0), ue.Vector(0, -2100, 0), ue.Vector(22800, 22800, 0)):
        try:
            info = body.get_water_surface_info_at_location(loc, False)
            log(f"surface {loc} -> {info}")
        except Exception as exc:
            log(f"surface query failed at {loc}: {exc}")
            try:
                log(f"methods={[n for n in dir(body) if 'water' in n.lower() or 'surface' in n.lower()]}")
            except Exception:
                pass
            break
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")


def tick(_delta):
    global TASK, WARMUP, STEP, SHOTS
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("debugvis timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if STEP == "setup":
            setup()
            SHOTS.extend([
                ("info_Gameplay", "Gameplay", False),
                ("info_Overhead", "Overhead", False),
                ("info_Crest", "Crest", False),
                ("nosand_Gameplay", "Gameplay", True),
                ("nosand_Overhead", "Overhead", True),
            ])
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
        name, view, hide_sand = SHOTS.pop(0)
        for actor in actors():
            if actor.get_actor_label().startswith("Seabed"):
                actor.set_is_temporarily_hidden_in_editor(hide_sand)
                actor.set_actor_hidden_in_game(hide_sand)
        camera = cameras()[view]
        path = OUT_DIR / f"{name}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=camera, delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule " + str(path))
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
