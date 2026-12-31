"""Verify Prototype 13 runtime ground switching. Nothing is saved to the map."""
import json
import os
import sys
import time
import traceback
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks13 import LOOKS, PANEL  # noqa: E402

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13"
MAP = "/Game/IslandStyle/Prototype13/L_GroundLab"
notes = []
G = {}
PANEL_LOOKS = [spec for spec in LOOKS if spec["name"] in PANEL]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def note(s):
    notes.append(str(s))
    ue.log("GROUND13R " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def widget():
    found = []
    for obj in ue.ObjectIterator(ue.UserWidget):
        if obj and obj.get_class().get_name() == "WBP_GroundReview_C" and obj.get_world() == world():
            found.append(obj)
    if not found:
        raise RuntimeError("review widget missing")
    return found[0]


def shot(name):
    path = SAVED / "captures" / "review" / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    w = widget()
    note("widget " + w.get_name())
    lands = ue.GameplayStatics.get_all_actors_of_class(world(), ue.Landscape)
    land = lands[0]
    cams = [a for a in ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor) if a.get_actor_label() == "Look_02_SoilPath"]
    cam = cams[0] if cams else ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor)[0]
    cam.root_component.set_mobility(ue.ComponentMobility.MOVABLE)
    ue.GameplayStatics.get_player_controller(world(), 0).set_view_target_with_blend(cam, 0.0)
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
    results = {}
    for spec in PANEL_LOOKS:
        w.call_method("ApplyLook", (spec["name"],))
        yield from wait(1.2)
        results[spec["name"]] = dict(spec["scalars"])
        note(spec["name"] + " applied")
        yield from shot("look_" + spec["name"])
    w.call_method("ApplyLook", ("Control",))
    (SAVED / "review_verify.json").write_text(json.dumps(results, indent=1, default=str))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "review.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("GROUND13R verify done")
    cmd("quit")


def tick(dt):
    try:
        if time.monotonic() - G["t0"] > 300:
            raise TimeoutError("review verify timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
