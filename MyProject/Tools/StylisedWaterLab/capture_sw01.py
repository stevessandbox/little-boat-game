"""Fixed-camera SW01 captures. Does not save the map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/StylisedWaterLab/L_SW01_StylisedWater"
TIMES = (0.00, 1.20)
VIEWS = ("BoatLevel", "BeachApproach", "Elevated", "SurfaceClose", "Wake", "Gameplay", "Overview")
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "StylisedWaterLab_SW01" / "captures"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
OCEAN = next(actor for actor in actors if actor.get_class().get_name() == "StylisedOcean")
for label in VIEWS:
    camera = CAMERAS.get(label)
    if camera is None:
        raise RuntimeError("Missing camera " + label)
    loc = camera.get_actor_location()
    ue.log(f"Camera {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")

SHOTS = [(view, seconds) for seconds in TIMES for view in VIEWS]
TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 300


def editor_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return ue.EditorLevelLibrary.get_editor_world()


def set_wave_time(seconds):
    for name in ("freeze", "b_freeze", "bFreeze"):
        try:
            OCEAN.set_editor_property(name, True)
            break
        except Exception:
            continue
    OCEAN.set_editor_property("simulation_seconds", float(seconds))
    ue.log(f"SW01 freeze t={seconds:.2f}")


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("SW01 capture timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("SW01 captures written to " + str(OUTPUT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        view, seconds = SHOTS.pop(0)
        set_wave_time(seconds)
        camera = CAMERAS[view]
        path = OUTPUT / f"{view}_t{seconds:.2f}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.45)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        SETTLE = 12
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log("SW01 capture failed: " + str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()
        raise


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
