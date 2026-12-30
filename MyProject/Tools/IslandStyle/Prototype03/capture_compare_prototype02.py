"""Read-only Island Style Prototype 02 comparison captures. Does not save the map."""
import time
import traceback
from pathlib import Path

import unreal as ue

MAP = "/Game/IslandStyle/Prototype02/L_ShelteredIsle"
VIEWS = ("Aerial", "SailApproach", "VolcanicCloseC", "ArchWest", "InteriorCanopy")
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype03" / "captures"
LOG = OUT.parent / "compare_views.txt"
state = {
    "handle": None,
    "start": time.monotonic(),
    "done": False,
    "notes": [],
    "phase": "warmup",
    "wait_until": 0.0,
    "index": 0,
    "shot_name": "",
}


def log(msg):
    ue.log("ISLAND03 " + str(msg))
    state["notes"].append(str(msg))


def world():
    return ue.find_object(None, MAP + ".L_ShelteredIsle")


def cameras():
    found = {}
    for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor):
        found[actor.get_actor_label()] = actor
    return found


def hide_pawn():
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
        pawn.set_actor_enable_collision(False)


def finish():
    if state["done"]:
        return
    state["done"] = True
    if state["handle"] is not None:
        ue.unregister_slate_post_tick_callback(state["handle"])
    LOG.write_text("\n".join(state["notes"]) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    log("ISLAND03 COMPARE DONE")
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        now = time.monotonic()
        if now - state["start"] > 180:
            raise TimeoutError("compare capture timed out")
        if state["wait_until"] and now < state["wait_until"]:
            return
        if state["phase"] == "warmup":
            if now - state["start"] < 10.0:
                return
            OUT.mkdir(parents=True, exist_ok=True)
            hide_pawn()
            ue.SystemLibrary.execute_console_command(world(), "showhud 0")
            found = cameras()
            missing = [view for view in VIEWS if view not in found]
            if missing:
                raise RuntimeError("Missing cameras: " + ", ".join(missing))
            state["phase"] = "aim"
            return
        if state["phase"] == "aim":
            if state["index"] >= len(VIEWS):
                finish()
                return
            view = VIEWS[state["index"]]
            camera = cameras()[view]
            pc = ue.GameplayStatics.get_player_controller(world(), 0)
            pc.set_view_target_with_blend(camera, 0.0)
            hide_pawn()
            state["shot_name"] = "P02_" + view + ".png"
            state["phase"] = "settle"
            state["wait_until"] = now + 1.4
            return
        if state["phase"] == "settle":
            path = OUT / state["shot_name"]
            if path.exists():
                path.unlink()
            ue.SystemLibrary.execute_console_command(world(), "HighResShot 1600x900 filename=" + path.as_posix())
            log("shot " + path.as_posix())
            state["phase"] = "wait_file"
            state["wait_until"] = now + 0.8
            state["file_deadline"] = now + 8.0
            return
        if state["phase"] == "wait_file":
            path = OUT / state["shot_name"]
            if path.exists() and path.stat().st_size > 1000:
                log("wrote " + str(path) + " bytes=" + str(path.stat().st_size))
                state["index"] += 1
                state["phase"] = "aim"
                return
            if now > state.get("file_deadline", now):
                raise RuntimeError("HighResShot did not write " + str(path))
            return
    except Exception:
        ue.log_error(traceback.format_exc())
        log("ERROR " + traceback.format_exc())
        finish()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
state["handle"] = ue.register_slate_post_tick_callback(tick)
log("ISLAND03 COMPARE START")
