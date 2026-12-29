"""Hide landscape or water and recapture SailApproach. Does not save."""
import time
import traceback
from pathlib import Path

import unreal as ue

MAP = "/Game/Archipelago/Prototype01/L_Archipelago_01"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype01" / "captures"
LOG = OUT.parent / "diagnose_visibility.txt"
state = {"handle": None, "start": time.monotonic(), "done": False, "notes": [], "phase": 0, "wait_until": 0.0}


def log(msg):
    ue.log("ARCH " + str(msg))
    state["notes"].append(str(msg))


def world():
    return ue.find_object(None, MAP + ".L_Archipelago_01")


def actors():
    return list(ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor))


def find(label):
    for actor in actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def set_hidden(actor, hidden):
    if actor:
        actor.set_actor_hidden_in_game(hidden)


def shot(name):
    path = OUT / name
    if path.exists():
        path.unlink()
    ue.SystemLibrary.execute_console_command(world(), "HighResShot 1600x900 filename=" + path.as_posix())
    log("shot " + path.as_posix())


def finish():
    if state["done"]:
        return
    state["done"] = True
    if state["handle"] is not None:
        ue.unregister_slate_post_tick_callback(state["handle"])
    LOG.write_text("\n".join(state["notes"]) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    log("ARCH VIS DONE")
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        now = time.monotonic()
        if now - state["start"] > 70:
            raise TimeoutError("visibility diagnose timed out")
        if state["wait_until"] and now < state["wait_until"]:
            return
        if state["phase"] == 0:
            if now - state["start"] < 8.0:
                return
            camera = find("SailApproach")
            pc = ue.GameplayStatics.get_player_controller(world(), 0)
            pc.set_view_target_with_blend(camera, 0.0)
            pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
            if pawn:
                pawn.set_actor_hidden_in_game(True)
            ocean = find("Water | Ocean")
            zone = find("Water | Zone")
            land = find("Landscape | Archipelago")
            log("ocean_hidden=" + str(ocean.get_editor_property("hidden") if ocean else None))
            log("zone=" + str(zone))
            log("land=" + str(land))
            if ocean:
                log("ocean_components=" + str([c.get_name() for c in ocean.get_components_by_class(ue.ActorComponent)]))
            state["phase"] = 1
            state["wait_until"] = now + 1.0
            return
        if state["phase"] == 1:
            shot("Vis_Normal.png")
            state["phase"] = 2
            state["wait_until"] = now + 1.2
            return
        if state["phase"] == 2:
            set_hidden(find("Landscape | Archipelago"), True)
            log("hid landscape")
            state["phase"] = 3
            state["wait_until"] = now + 0.8
            return
        if state["phase"] == 3:
            shot("Vis_NoLandscape.png")
            state["phase"] = 4
            state["wait_until"] = now + 1.2
            return
        if state["phase"] == 4:
            set_hidden(find("Landscape | Archipelago"), False)
            set_hidden(find("Water | Ocean"), True)
            set_hidden(find("Water | Zone"), True)
            log("hid water")
            state["phase"] = 5
            state["wait_until"] = now + 0.8
            return
        if state["phase"] == 5:
            shot("Vis_NoWater.png")
            state["phase"] = 6
            state["wait_until"] = now + 1.2
            return
        if state["phase"] == 6:
            finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        log("ERROR " + traceback.format_exc())
        finish()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
state["handle"] = ue.register_slate_post_tick_callback(tick)
log("ARCH VIS START")
