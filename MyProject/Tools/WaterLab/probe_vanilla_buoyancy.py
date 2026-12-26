"""Record native buoyancy crate motion during editor Simulate. Does not change water."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "buoyancy_probe.csv"
HANDLE = None
STARTED = None
ROWS = ["time,label,x,y,z,pitch,roll"]
DEADLINE = None


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def floats(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        label = actor.get_actor_label()
        if "Float" in label or "VanillaFloat" in actor.get_class().get_name():
            found.append(actor)
    return found


def tick(_delta):
    global STARTED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("Buoyancy probe timed out")
        world = game_world()
        if world is None:
            return
        if STARTED is None:
            STARTED = now
        elapsed = now - STARTED
        for actor in floats(world):
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            ROWS.append(
                f"{elapsed:.2f},{actor.get_actor_label()},{loc.x:.1f},{loc.y:.1f},{loc.z:.1f},{rot.pitch:.1f},{rot.roll:.1f}"
            )
        if elapsed >= 18.0:
            OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
            ue.log("Vanilla buoyancy probe written")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
    except Exception as exc:
        ue.log_error(str(exc))
        OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

subsystem = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
if hasattr(subsystem, "editor_play_simulate"):
    subsystem.editor_play_simulate()
elif hasattr(subsystem, "editor_request_begin_play"):
    subsystem.editor_request_begin_play()
else:
    raise RuntimeError("No editor simulate entry point")

DEADLINE = time.monotonic() + 90.0
ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
