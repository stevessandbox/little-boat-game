"""Confirm Play starts the land manager, Hybrid ground and aquatic life."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14"
MAP = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
notes = []
G = {}


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("LIFE14 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "reviewverify.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE14 verify done")
    cmd("quit")


def tick(_dt):
    try:
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    yield from wait(3.0)
    actors = ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor)
    land = [a for a in actors if isinstance(a, ue.LandscapeProxy)][0]
    mgr = ue.GameplayStatics.get_all_actors_of_class(world(), ue.LandWildlifeManager)[0]
    life = ue.GameplayStatics.get_all_actors_of_class(world(), ue.AquaticLifeManager)
    dist = ue.GameplayStatics.get_all_actors_of_class(world(), ue.LandDisturbanceActor)
    boat = [a for a in actors if "Rowboat" in a.get_class().get_name() or "Boat" in a.get_actor_label()]
    st = mgr.get_stats()
    mat = land.get_editor_property("landscape_material")
    report = dict(
        landscape=mat.get_path_name() if mat else None,
        animals=st.animals, walkable=st.walkable_cells, shelters=st.shelters,
        aquatic=len(life), aquatic_stats=str(life[0].get_stats()) if life else None,
        disturbance=len(dist), boat=len(boat),
        states=[str(mgr.get_animal(i).state) for i in range(mgr.get_animal_count())],
    )
    (SAVED / "review_verify.json").write_text(json.dumps(report, indent=1))
    note(json.dumps(report))


G["run"] = main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
