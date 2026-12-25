"""Capture LowBeach from several heights. Does not save the map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "heights"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
camera = next(a for a in actors if a.get_actor_label() == "LowBeach")
base = camera.get_actor_location()
SHOTS = [330.0, 800.0, 1500.0, 2500.0]
TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("height probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("height captures written")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        z = SHOTS.pop(0)
        camera.set_actor_location(ue.Vector(base.x, base.y, z), False, False)
        path = OUTPUT / f"LowBeach_z{int(z)}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.45)
        SETTLE = 12
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
