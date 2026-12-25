"""Frozen-front NW04.1 optics captures, plus matching NW04 baseline stills."""
from pathlib import Path
import time

import unreal as ue


OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW041" / "captures"
OUTPUT.mkdir(parents=True, exist_ok=True)
VIEWS = ("LowBeach", "ShoreClose", "TopDown")
TIMES = (0.00, 0.80, 2.40, 3.20, 5.60, 12.00, 24.00)
MAPS = (
    ("NW04", "/Game/NativeWaterLab/L_NW04_NearshoreWash"),
    ("NW041", "/Game/NativeWaterLab/L_NW041_WaterOptics"),
)
SHOTS = []
for prefix, _path in MAPS:
    for seconds in TIMES:
        for view in VIEWS:
            SHOTS.append((prefix, view, seconds, False))
    SHOTS.append((prefix, "ShoreClose", 0.80, True))
    SHOTS.append((prefix, "TopDown", 0.80, True))

TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 1200
CAMERAS = {}
WASH = None
MAP_INDEX = -1
CURRENT_PREFIX = None


def editor_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return ue.EditorLevelLibrary.get_editor_world()


def load_map(index):
    global CAMERAS, WASH, MAP_INDEX, CURRENT_PREFIX, WARMUP
    prefix, path = MAPS[index]
    if not ue.EditorLoadingAndSavingUtils.load_map(path):
        raise RuntimeError("Could not load " + path)
    ue.AutomationLibrary.finish_loading_before_screenshot()
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    CAMERAS = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    WASH = next((actor for actor in actors if actor.get_class().get_name() == "NearshoreWash"), None)
    if WASH is None:
        raise RuntimeError("Missing NearshoreWash actor on " + path)
    for label in VIEWS:
        if label not in CAMERAS:
            raise RuntimeError("Missing camera " + label)
    MAP_INDEX = index
    CURRENT_PREFIX = prefix
    WARMUP = 45
    ue.log("Loaded " + path)


def set_wave_time(seconds, freeze):
    world = editor_world()
    ue.SystemLibrary.execute_console_command(world, f"r.Water.OverrideWavesTime {seconds:.3f}")
    WASH.call_method("SetFreezeWash", (False,))
    WASH.call_method("ResimulateToTime", (seconds,))
    WASH.call_method("SetFreezeWash", (freeze or CURRENT_PREFIX == "NW041",))
    WASH.call_method("SetDebugMode", (0.0,))
    ue.log(f"{CURRENT_PREFIX} t={seconds:.2f} freeze={freeze or CURRENT_PREFIX == 'NW041'}")


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW041 capture timed out")
        if MAP_INDEX < 0:
            load_map(0)
            return
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("NW041 captures written to " + str(OUTPUT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        prefix, view, seconds, motion = SHOTS[0]
        wanted = 0 if prefix == "NW04" else 1
        if wanted != MAP_INDEX:
            load_map(wanted)
            return
        SHOTS.pop(0)
        if motion:
            set_wave_time(seconds, True)
            world = editor_world()
            ue.SystemLibrary.execute_console_command(world, "r.Water.OverrideWavesTime 1.100")
            WASH.call_method("SetFreezeWash", (True,))
            suffix = f"t{seconds:.2f}_motion"
        else:
            set_wave_time(seconds, prefix == "NW041")
            suffix = f"t{seconds:.2f}"
        path = OUTPUT / f"{prefix}_{view}_{suffix}.png"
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
