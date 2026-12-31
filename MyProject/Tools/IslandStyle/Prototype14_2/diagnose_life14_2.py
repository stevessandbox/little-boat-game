"""Runtime footprint diagnosis. Does not save the map."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_2"
MAP = "/Game/IslandStyle/Prototype14_2/L_WildlifeLab"
G = {}
notes = []


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("LIFE142 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "diagnose.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.execute_console_command(world(), "quit")


def inspect():
    yield from wait(3.5)
    mgr = ue.GameplayStatics.get_all_actors_of_class(world(), ue.LandWildlifeManager)[0]
    mesh = ue.load_asset("/Game/IslandStyle/Prototype14_2/LandWildlife/Meshes/SM_CrabPrint")
    mat = ue.load_asset("/Game/IslandStyle/Prototype14_2/LandWildlife/Materials/M_CrabPrint")
    bounds = mesh.get_bounding_box() if mesh else None
    info = dict(
        prints=mgr.get_footprint_count(),
        enable=bool(mgr.get_editor_property("enable_footprints")),
        mesh=str(mgr.get_editor_property("footprint_mesh")),
        material=str(mgr.get_editor_property("footprint_material")),
        mesh_bounds=[bounds.min.x, bounds.min.y, bounds.min.z, bounds.max.x, bounds.max.y, bounds.max.z] if bounds else None,
        mat_blend=str(mat.get_editor_property("blend_mode")) if mat else None,
        stats=str(mgr.get_stats()),
    )
    comps = []
    for c in mgr.get_components_by_class(ue.InstancedStaticMeshComponent):
        row = dict(name=c.get_name(), count=c.get_instance_count(), mesh=str(c.static_mesh), visible=bool(c.is_visible()))
        inst = []
        for i in range(min(c.get_instance_count(), 8)):
            t = c.get_instance_transform(i, True)
            inst.append(dict(
                loc=[round(t.translation.x, 1), round(t.translation.y, 1), round(t.translation.z, 1)],
                scale=[round(t.scale3d.x, 3), round(t.scale3d.y, 3), round(t.scale3d.z, 3)],
            ))
        row["instances"] = inst
        try:
            row["custom0"] = [round(c.get_custom_data_value(i, 0), 2) for i in range(min(c.get_instance_count(), 4))]
        except Exception as exc:
            row["custom_err"] = str(exc)
        comps.append(row)
    info["components"] = comps
    animals = []
    for i in range(min(mgr.get_animal_count(), 4)):
        a = mgr.get_animal(i)
        animals.append(dict(i=i, loc=[round(a.location.x, 1), round(a.location.y, 1), round(a.location.z, 1)], speed=round(a.speed, 1), state=str(a.state)))
    info["animals"] = animals
    (SAVED / "diagnose.json").write_text(json.dumps(info, indent=1, default=str))
    note(json.dumps(info, default=str))


def tick(_dt):
    try:
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        note(traceback.format_exc())
        finish()


G["run"] = inspect()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
