"""Fixed-camera NW01 captures at native Water wave-time overrides."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
TIMES = (0.00, 0.50, 1.00, 1.50, 2.00)
VIEWS = ("Gameplay", "Low", "Crest", "Overhead")
BASELINE = ue.SystemLibrary.get_command_line().find("NW01Baseline") >= 0
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / (
    "NativeWaterLab_NW01/baseline" if BASELINE else "NativeWaterLab_NW01/review")
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
for label in VIEWS:
    camera = CAMERAS.get(label)
    if camera is None:
        raise RuntimeError("Missing camera " + label)
    loc = camera.get_actor_location()
    if abs(loc.y) < 100.0 and label != "Overhead":
        raise RuntimeError(f"{label} is not in centimetres: ({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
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
    world = editor_world()
    ue.SystemLibrary.execute_console_command(world, f"r.Water.OverrideWavesTime {seconds:.3f}")
    override = ue.SystemLibrary.get_console_variable_float_value("r.Water.OverrideWavesTime")
    ue.log(f"Requested OverrideWavesTime {seconds:.3f}; cvar={override:.3f}")


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW01 capture timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("NW01 captures written to " + str(OUTPUT))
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
        SETTLE = 10
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


set_wave_time(0.0)
ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
