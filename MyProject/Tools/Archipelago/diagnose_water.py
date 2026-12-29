"""Windowed play diagnosis for water depth and one review frame. Does not save."""
import time
import traceback
from pathlib import Path

import unreal as ue

MAP = "/Game/Archipelago/Prototype01/L_Archipelago_01"
ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype01"
OUT = ROOT / "captures"
LOG = ROOT / "diagnose_water.txt"
state = {"handle": None, "start": time.monotonic(), "done": False, "notes": [], "phase": 0, "wait_until": 0.0}


def log(msg):
    ue.log("ARCH " + str(msg))
    state["notes"].append(str(msg))


def world():
    return ue.find_object(None, MAP + ".L_Archipelago_01")


def ocean():
    for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor):
        if actor.get_actor_label() == "Water | Ocean":
            return actor.get_water_body_component()
    raise RuntimeError("missing ocean")


def dump():
    component = ocean()
    samples = (
        ("passage", ue.Vector(4000.0, -2800.0, 0.0)),
        ("shelf", ue.Vector(4800.0, 3800.0, 0.0)),
        ("inner", ue.Vector(-2000.0, -8000.0, 0.0)),
        ("slope", ue.Vector(1000.0, -18800.0, 0.0)),
        ("deep", ue.Vector(-2000.0, -31000.0, 0.0)),
        ("sail", ue.Vector(-4000.0, -21000.0, 0.0)),
    )
    for name, point in samples:
        try:
            info = component.get_water_surface_info_at_location(point, True)
            log("depth_query {0}={1}".format(name, info))
        except Exception as exc:
            log("depth_query_err {0}={1}".format(name, exc))
        try:
            flags = (
                ue.WaterBodyQueryFlags.COMPUTE_LOCATION
                | ue.WaterBodyQueryFlags.COMPUTE_DEPTH
                | ue.WaterBodyQueryFlags.COMPUTE_IMMERSION_DEPTH
            )
            result = component.try_query_water_info_closest_to_world_location(point, flags)
            log("try_query {0}={1}".format(name, result))
        except Exception as exc:
            log("try_query_err {0}={1}".format(name, exc))


def finish():
    if state["done"]:
        return
    state["done"] = True
    if state["handle"] is not None:
        ue.unregister_slate_post_tick_callback(state["handle"])
    LOG.write_text("\n".join(state["notes"]) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    log("ARCH DIAG DONE")
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        now = time.monotonic()
        if now - state["start"] > 60:
            raise TimeoutError("diagnose timed out")
        if state["wait_until"] and now < state["wait_until"]:
            return
        if state["phase"] == 0:
            if now - state["start"] < 8.0:
                return
            cams = [actor for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor)
                    if actor.get_actor_label() == "SailApproach"]
            pc = ue.GameplayStatics.get_player_controller(world(), 0)
            pc.set_view_target_with_blend(cams[0], 0.0)
            pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
            if pawn:
                pawn.set_actor_hidden_in_game(True)
            dump()
            state["phase"] = 1
            state["wait_until"] = now + 1.2
            return
        if state["phase"] == 1:
            path = OUT / "Windowed_SailApproach.png"
            if path.exists():
                path.unlink()
            ue.SystemLibrary.execute_console_command(
                world(), "HighResShot 1600x900 filename=" + path.as_posix())
            log("shot " + path.as_posix())
            state["phase"] = 2
            state["wait_until"] = now + 1.5
            return
        if state["phase"] == 2:
            finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        log("ERROR " + traceback.format_exc())
        finish()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
state["handle"] = ue.register_slate_post_tick_callback(tick)
log("ARCH DIAG START")
