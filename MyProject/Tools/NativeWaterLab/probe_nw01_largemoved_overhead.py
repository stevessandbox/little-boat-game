"""Overhead capture of the large-moved island map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_IslandLargeMoved"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "island_variants"
OUT_DIR.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
camera = actors.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, 0.0, 40000.0), ue.Rotator(roll=0.0, pitch=-90.0, yaw=90.0))
camera.camera_component.set_editor_properties(dict(field_of_view=90, constrain_aspect_ratio=False))

TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("overhead timed out")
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
        path = OUT_DIR / "large_moved_overhead.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=camera, delay=0.6)
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
