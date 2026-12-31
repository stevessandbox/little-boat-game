"""Capture Prototype 13.2 rock arrangements from the gameplay boat camera."""
import json
import os
import sys
import time
import traceback
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks13_2 import GAMEPLAY, LOOKS  # noqa: E402

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13_2"
MAP = os.environ.get("GROUND13_2_MAP", "/Game/IslandStyle/Prototype13_2/L_GroundLab")
PREFIX = os.environ.get("GROUND13_2_GAMEPLAY", "OriginalRocks")
LOOK = {spec["name"]: spec for spec in LOOKS}["Hybrid"]
notes = []
G = {}


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def note(s):
    notes.append(str(s))
    ue.log("GROUND13_2 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def shot(name):
    path = SAVED / "captures" / "gameplay" / (name + ".png")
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


def boat():
    boats = [a for a in ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor) if "Rowboat" in a.get_class().get_name()]
    if not boats:
        raise RuntimeError("rowboat missing")
    return boats[0]


def main():
    yield from wait(10)
    cmd("showhud 0")
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    lands = ue.GameplayStatics.get_all_actors_of_class(world(), ue.Landscape) or ue.GameplayStatics.get_all_actors_of_class(world(), ue.LandscapeProxy)
    land = lands[0]
    mat = land.get_editor_property("landscape_material")
    note("landscape=" + (mat.get_path_name() if mat else "none"))
    for key, value in LOOK["scalars"].items():
        land.set_landscape_material_scalar_parameter_value(key, float(value))
    note("look Hybrid " + json.dumps(LOOK["scalars"]))
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    hull = boat()
    note("boat class " + hull.get_class().get_name())
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(pawn or hull, 0.0)
    hidden = []
    visible = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor):
        label = actor.get_actor_label()
        if label in ("SubmergedA_002", "BoulderB_006", "ShoreRockA_004", "Bubbles_01_SubmergedA_002"):
            hidden_flag = False
            try:
                hidden_flag = bool(actor.get_editor_property("hidden"))
            except Exception:
                hidden_flag = bool(getattr(actor, "hidden", False))
            row = dict(label=label, hidden=hidden_flag)
            (hidden if row["hidden"] else visible).append(row)
    note("actors " + json.dumps(dict(hidden=hidden, visible=visible)))
    for view in GAMEPLAY:
        loc = ue.Vector(*[c * 100 for c in view["loc"]])
        rot = ue.Rotator(roll=0.0, pitch=0.0, yaw=view["yaw"])
        hull.set_actor_location_and_rotation(loc, rot, False, True)
        if pawn and pawn != hull:
            pawn.set_actor_location_and_rotation(loc, rot, False, True)
        yield from wait(2.4)
        note("gameplay " + view["name"] + " z=%.2f" % hull.get_actor_location().z)
        yield from shot(PREFIX + "_" + view["name"])
    life = ue.GameplayStatics.get_all_actors_of_class(world(), ue.AquaticLifeManager)
    if life:
        note(str(life[0].get_stats()))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / ("gameplay_" + PREFIX + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("GROUND13_2 gameplay done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 600:
            raise TimeoutError("gameplay capture timed out")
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
