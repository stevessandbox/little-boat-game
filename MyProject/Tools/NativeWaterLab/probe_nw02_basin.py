"""Capture the NW02 ridge and basin without saving the map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "basin"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
camera = actors.spawn_actor_from_class(ue.CameraActor, ue.Vector(0.0, 3200.0, 3600.0))
camera.set_actor_label("BasinProbe")
SHOTS = [
    ("basin_overhead", (0.0, 32.0, 36.0), -89.0, 90.0),
    ("basin_threequarter", (22.0, 54.0, 18.0), -28.0, -128.0),
    ("ridge_from_ocean", (0.0, 62.0, 8.0), -12.0, -90.0),
    ("basin_from_inland", (0.0, 18.0, 6.0), -8.0, 90.0),
]
TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 180


def vector_m(point):
    return ue.Vector(*(v * 100.0 for v in point))


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("basin probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("basin probe captures written")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        name, point, pitch, yaw = SHOTS.pop(0)
        camera.set_actor_location(vector_m(point), False, False)
        camera.set_actor_rotation(ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
        path = OUTPUT / f"{name}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.45)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        SETTLE = 10
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.SystemLibrary.execute_console_command(
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(),
    "r.Water.OverrideWavesTime 0.000")
ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
