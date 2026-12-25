"""Wireframe/occlusion probe for NW01. Does not modify WaterLab assets."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "wireframe"
OUT_DIR.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

TASK = None
WARMUP = 120
STEP = "setup"
DEADLINE = time.monotonic() + 180
SHOTS = []


def world():
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def actors():
    return list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())


def cameras():
    return {actor.get_actor_label(): actor for actor in actors() if isinstance(actor, ue.CameraActor)}


def hide_sand(hidden):
    for actor in actors():
        if actor.get_actor_label().startswith("Seabed"):
            actor.set_is_temporarily_hidden_in_editor(hidden)
            actor.set_actor_hidden_in_game(hidden)


def tick(_delta):
    global TASK, WARMUP, STEP, SHOTS
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("wireframe probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if STEP == "setup":
            w = world()
            for cmd in (
                "r.Water.OverrideWavesTime 0.0",
                "r.Water.WaterMesh.ShowWireframe 1",
                "r.Water.WaterMesh.OcclusionCulling 0",
                "r.Water.WaterMesh.ShowTileBounds 0",
            ):
                ue.SystemLibrary.execute_console_command(w, cmd)
                ue.log("cmd " + cmd)
            hide_sand(True)
            SHOTS.extend([("Gameplay", "Gameplay"), ("Crest", "Crest"), ("Overhead", "Overhead")])
            STEP = "shot"
            WARMUP = 40
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        name, view = SHOTS.pop(0)
        path = OUT_DIR / f"{name}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=cameras()[view], delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule " + str(path))
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
