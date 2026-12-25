"""Capture the four NW01 cameras at wave time 0 after a setup change."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "centered_island"
OUT_DIR.mkdir(parents=True, exist_ok=True)
VIEWS = ("Gameplay", "Low", "Crest", "Overhead")

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
terrain = []
for actor in actors:
    if actor.get_component_by_class(ue.WaterTerrainComponent):
        terrain.append(actor.get_actor_label())
ue.log("terrain_actors=" + ",".join(terrain))

SHOTS = list(VIEWS)
TASK = None
WARMUP = 120
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("recapture timed out")
        if WARMUP:
            if WARMUP == 120:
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
