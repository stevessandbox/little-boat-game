"""Runtime diagnosis of Prototype 14 crab instances. Does not save the map."""
import json
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_1"
MAP = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
PLACES = {
    "WestSand": (-2600.0, 1400.0),
    "MidSand": (-1800.0, 1600.0),
    "EastSand": (-1000.0, 1800.0),
    "RockyShore": (-3000.0, 1900.0),
    "TideLine": (-2000.0, 2200.0),
}
notes = []
G = {}


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("LIFE141 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def vec(v):
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


def prop(obj, name, default=None):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def dump():
    mgr = actors(ue.LandWildlifeManager)[0]
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pawn = pc.get_controlled_pawn() if pc else None
    view = pc.get_view_target() if pc else None
    cams = []
    for a in actors(ue.CameraActor):
        if a.get_actor_label().startswith("Life_"):
            cams.append({"label": a.get_actor_label(), "loc": vec(a.get_actor_location()), "fov": float(a.camera_component.field_of_view)})
    animals = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        animals.append({
            "i": a.index, "place": str(a.placement), "state": str(a.state),
            "loc": vec(a.location), "yaw": round(a.yaw, 2), "speed": round(a.speed, 2),
        })
    batches = []
    for c in mgr.get_components_by_class(ue.InstancedStaticMeshComponent):
        mesh = c.static_mesh
        mats = [c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
        instances = []
        custom = []
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            instances.append({"i": i, "loc": vec(t.translation), "scale": vec(t.scale3d)})
            try:
                if hasattr(c, "get_custom_data_value"):
                    custom.append([
                        round(c.get_custom_data_value(i, 0), 3),
                        round(c.get_custom_data_value(i, 1), 3),
                        round(c.get_custom_data_value(i, 2), 3),
                        round(c.get_custom_data_value(i, 3), 3),
                    ])
            except Exception:
                pass
        try:
            origin, extent = c.get_local_bounds()
        except Exception:
            origin, extent = ue.Vector(), ue.Vector()
        batches.append({
            "name": c.get_name(),
            "registered": bool(c.is_registered()) if hasattr(c, "is_registered") else True,
            "visible": bool(c.is_visible()),
            "hidden_in_game": bool(prop(c, "hidden_in_game", False)),
            "mesh": mesh.get_path_name() if mesh else None,
            "materials": mats,
            "instance_count": c.get_instance_count(),
            "custom_data_floats": prop(c, "num_custom_data_floats", prop(c, "num_custom_data_floats")),
            "cull_start": prop(c, "instance_start_cull_distance"),
            "cull_end": prop(c, "instance_end_cull_distance"),
            "collision": str(c.get_collision_enabled()),
            "world_location": vec(c.get_world_location()),
            "absolute_location": bool(prop(c, "absolute_location", True)),
            "bounds_origin": vec(origin),
            "bounds_extent": vec(extent),
            "instances": instances,
            "custom": custom,
        })
    nearest = {}
    for label, (x, y) in PLACES.items():
        best = None
        for animal in animals:
            d = ((animal["loc"][0] - x) ** 2 + (animal["loc"][1] - y) ** 2) ** 0.5
            if best is None or d < best:
                best = d
        nearest[label] = None if best is None else round(best, 1)
    cam_near = []
    for cam in cams:
        best = None
        who = None
        for animal in animals:
            d = ((animal["loc"][0] - cam["loc"][0]) ** 2 + (animal["loc"][1] - cam["loc"][1]) ** 2 + (animal["loc"][2] - cam["loc"][2]) ** 2) ** 0.5
            if best is None or d < best:
                best, who = d, animal["i"]
        cam_near.append({"camera": cam["label"], "nearest_animal": who, "distance_cm": None if best is None else round(best, 1)})
    st = mgr.get_stats()
    return {
        "stats": {
            "animals": st.animals, "batches": st.batches, "shelters": st.shelters,
            "walkable": st.walkable_cells, "disturbances": st.disturbances,
            "retreating": st.retreating, "sheltering": st.sheltering, "foraging": st.foraging,
        },
        "manager_loc": vec(mgr.get_actor_location()),
        "player_pawn": pawn.get_class().get_name() if pawn else None,
        "player_loc": vec(pawn.get_actor_location()) if pawn else None,
        "view_target": view.get_actor_label() if view else None,
        "view_loc": vec(view.get_actor_location()) if view else None,
        "animals": animals,
        "batches": batches,
        "cameras": cams,
        "nearest_to_placement_cm": nearest,
        "camera_nearest": cam_near,
        "submitted_instances": sum(b["instance_count"] for b in batches),
    }


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "diagnose.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE141 diagnose done")
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("diagnose timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    yield from wait(2.5)
    report = dump()
    (SAVED / "diagnose.json").write_text(json.dumps(report, indent=1))
    note("animals=%s submitted=%s view=%s" % (report["stats"]["animals"], report["submitted_instances"], report["view_target"]))
    note("nearest " + json.dumps(report["nearest_to_placement_cm"]))
    note("cameras " + json.dumps(report["camera_nearest"]))


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
