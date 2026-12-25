"""Capture LowBeach with island/water visibility toggles. Does not save the map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "visibility"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
camera = next(a for a in actors if a.get_actor_label() == "LowBeach")
island = next(a for a in actors if a.get_actor_label() == "Island")
ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
zone = next(a for a in actors if isinstance(a, ue.WaterZone))

SHOTS = [
    ("asis", None),
    ("no_island", "island"),
    ("no_water", "water"),
]
TASK = None
WARMUP = 60
SETTLE = 0
DEADLINE = time.monotonic() + 180
MODE = None


def set_mode(mode):
    island.set_actor_hidden_in_game(False)
    island.set_is_temporarily_hidden_in_editor(False)
    ocean.set_actor_hidden_in_game(False)
    ocean.set_is_temporarily_hidden_in_editor(False)
    zone.set_actor_hidden_in_game(False)
    zone.set_is_temporarily_hidden_in_editor(False)
    if mode == "island":
        island.set_actor_hidden_in_game(True)
        island.set_is_temporarily_hidden_in_editor(True)
    elif mode == "water":
        ocean.set_actor_hidden_in_game(True)
        ocean.set_is_temporarily_hidden_in_editor(True)
        zone.set_actor_hidden_in_game(True)
        zone.set_is_temporarily_hidden_in_editor(True)
    ue.log(f"visibility mode={mode}")


def tick(_delta):
    global TASK, WARMUP, SETTLE, MODE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("visibility probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("visibility captures written")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        name, MODE = SHOTS.pop(0)
        set_mode(MODE)
        path = OUTPUT / f"{name}.png"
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
