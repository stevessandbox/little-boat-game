"""Fixed-camera NW04 wash captures at native Water wave-time overrides."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW04_NearshoreWash"
TIMES = (0.00, 0.80, 1.60, 2.40, 3.20, 4.00, 5.60, 7.20)
VIEWS = ("LowBeach", "ShoreClose", "WashSide")
DEBUG_VIEWS = ("ShoreClose", "TopDown")
DEBUG_MODES = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW04" / "captures"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
WASH = next((actor for actor in actors if actor.get_class().get_name() == "NearshoreWash"), None)
if WASH is None:
    raise RuntimeError("Missing NearshoreWash actor")
for label in VIEWS + DEBUG_VIEWS + ("Overview",):
    camera = CAMERAS.get(label)
    if camera is None:
        raise RuntimeError("Missing camera " + label)
    loc = camera.get_actor_location()
    ue.log(f"Camera {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")

SHOTS = [("beauty", view, seconds, 0.0) for seconds in TIMES for view in VIEWS]
SHOTS += [("debug", view, 2.40, mode) for view in DEBUG_VIEWS for mode in DEBUG_MODES]
SHOTS += [("overview", "Overview", 2.40, 0.0)]
SHOTS += [("top", "TopDown", seconds, 0.0) for seconds in (0.80, 2.40, 3.20, 4.00, 7.20)]
TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 720


def editor_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return ue.EditorLevelLibrary.get_editor_world()


def set_wave_time(seconds):
    world = editor_world()
    ue.SystemLibrary.execute_console_command(world, f"r.Water.OverrideWavesTime {seconds:.3f}")
    WASH.call_method("ResimulateToTime", (seconds,))
    WASH.call_method("SetDebugMode", (0.0,))
    override = ue.SystemLibrary.get_console_variable_float_value("r.Water.OverrideWavesTime")
    ue.log(f"Requested OverrideWavesTime {seconds:.3f}; cvar={override:.3f}")


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW04 capture timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            WASH.call_method("SetDebugMode", (0.0,))
            ue.log("NW04 captures written to " + str(OUTPUT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        kind, view, seconds, mode = SHOTS.pop(0)
        set_wave_time(seconds)
        WASH.call_method("SetDebugMode", (mode,))
        suffix = f"t{seconds:.2f}" if kind != "debug" else f"debug{int(mode)}_t{seconds:.2f}"
        path = OUTPUT / f"{view}_{suffix}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=CAMERAS[view], delay=0.45)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        SETTLE = 12
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


HANDLE = ue.register_slate_post_tick_callback(tick)
ue.EditorPythonScripting.set_keep_python_script_alive(True)
