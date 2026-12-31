"""Dump Prototype 11 water materials, body settings and exposed parameters."""
import json
from pathlib import Path

import unreal as ue

MAP = "/Game/IslandStyle/Prototype11/L_ShelteredIsle_ReefLife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12"
SAVED.mkdir(parents=True, exist_ok=True)
MEL = ue.MaterialEditingLibrary
out = {}


def params(mat):
    if not mat:
        return None
    names = {
        "scalar": [str(n) for n in MEL.get_scalar_parameter_names(mat)],
        "vector": [str(n) for n in MEL.get_vector_parameter_names(mat)],
        "switch": [str(n) for n in MEL.get_static_switch_parameter_names(mat)],
    }
    values = {"path": mat.get_path_name(), "parent": None, "scalars": {}, "vectors": {}, "switches": {}}
    parent = mat.get_editor_property("parent") if isinstance(mat, ue.MaterialInstance) else None
    values["parent"] = parent.get_path_name() if parent else None
    for n in names["scalar"]:
        values["scalars"][n] = MEL.get_material_instance_scalar_parameter_value(mat, n) if isinstance(mat, ue.MaterialInstance) else MEL.get_material_default_scalar_parameter_value(mat, n)
    for n in names["vector"]:
        c = MEL.get_material_instance_vector_parameter_value(mat, n) if isinstance(mat, ue.MaterialInstance) else MEL.get_material_default_vector_parameter_value(mat, n)
        values["vectors"][n] = [round(c.r, 5), round(c.g, 5), round(c.b, 5), round(c.a, 5)]
    for n in names["switch"]:
        values["switches"][n] = MEL.get_material_instance_static_switch_parameter_value(mat, n) if isinstance(mat, ue.MaterialInstance) else MEL.get_material_default_static_switch_parameter_value(mat, n)
    values["names"] = names
    return values


def dump():
    check = ue.EditorLoadingAndSavingUtils.load_map(MAP)
    if not check:
        raise RuntimeError("load " + MAP)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    bodies = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBody)]
    zones = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterZone)]
    out["bodies"] = []
    for a in bodies:
        w = a.get_water_body_component()
        row = {
            "label": a.get_actor_label(),
            "class": a.get_class().get_name(),
            "water_material": w.get_water_material().get_path_name() if w.get_water_material() else None,
            "lod": w.get_editor_property("water_static_mesh_material").get_path_name() if w.get_editor_property("water_static_mesh_material") else None,
            "underwater": w.get_editor_property("underwater_post_process_material").get_path_name() if w.get_editor_property("underwater_post_process_material") else None,
            "hlod": w.get_editor_property("water_hlod_material").get_path_name() if w.get_editor_property("water_hlod_material") else None,
        }
        waves = w.get_water_waves()
        row["waves"] = waves.get_path_name() if waves else None
        out["bodies"].append(row)
        out["ocean"] = params(w.get_water_material())
        out["lod"] = params(w.get_editor_property("water_static_mesh_material"))
        out["underwater"] = params(w.get_editor_property("underwater_post_process_material"))
    out["zones"] = []
    for z in zones:
        wm = z.get_editor_property("water_mesh")
        far = wm.get_editor_property("far_distance_material") if wm else None
        out["zones"].append({
            "label": z.get_actor_label(),
            "far": far.get_path_name() if far else None,
            "extent": [z.get_editor_property("zone_extent").x, z.get_editor_property("zone_extent").y],
        })
        out["far"] = params(far)
    parent = ue.load_asset("/Water/Materials/WaterSurface/Water_Material.Water_Material")
    out["parent"] = params(parent)
    (SAVED / "water_dump.json").write_text(json.dumps(out, indent=1))
    ue.log("UW12 dumped water")


dump()
