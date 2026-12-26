"""Viewport captures for the vanilla Water baseline. Run in a full editor process."""
from pathlib import Path
import os
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
DEFAULT_VIEWS = (
    "Gameplay", "Low", "Overhead",
    "HorizonSouth", "HorizonEast", "HorizonNorth", "HorizonWest",
    "HorizonHigh", "DistantHorizon",
    "BeachGentle", "BeachCurved", "RockShore", "SteepCoast",
    "InletClose", "LakeClose",
    "Underwater", "UnderwaterUp",
    "BuoyancyOcean", "BuoyancyLake",
)
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "editor_capture"
OUTPUT.mkdir(parents=True, exist_ok=True)

requested = os.environ.get("WATERLAB_CAPTURE_VIEWS", "")
VIEWS = tuple(v.strip() for v in requested.split(",") if v.strip()) or DEFAULT_VIEWS

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

ACTORS = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in ACTORS if isinstance(actor, ue.CameraActor)}
SHOTS = list(VIEWS)
TASK = None
WARMUP_UNTIL = time.monotonic() + 14.0
SETTLE = 0
DEADLINE = time.monotonic() + 420
HANDLE = None


def tick(_delta):
    global TASK, SETTLE, SHOTS
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("Vanilla editor capture timed out")
        if time.monotonic() < WARMUP_UNTIL:
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("Vanilla editor captures written to " + str(OUTPUT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        view = SHOTS.pop(0)
        camera = CAMERAS.get(view)
        if camera is None:
            raise RuntimeError("Missing camera " + view)
        path = OUTPUT / f"{view}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1920, 1080, str(path), camera=camera, delay=0.45)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        SETTLE = 10
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
