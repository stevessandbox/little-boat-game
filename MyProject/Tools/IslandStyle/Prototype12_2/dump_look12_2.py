"""Dump coral palettes, water surface parameters and reef foliage materials."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_2"
SAVED.mkdir(parents=True, exist_ok=True)
MEL = ue.MaterialEditingLibrary
MAP = "/Game/IslandStyle/Prototype12_1/L_ShelteredIsle_ReefClear"
CORAL = [
    "Coral", "Rose", "Amber", "Ochre", "Violet", "Teal", "Muted",
]
WATER = "/Game/IslandStyle/Prototype12_1/Water/MI_Water_Ocean_ClearRead.MI_Water_Ocean_ClearRead"


def vec(c):
    return [round(c.r, 4), round(c.g, 4), round(c.b, 4), round(c.a, 4)]


def dump_mi(path):
    mat = ue.load_asset(path)
    out = {"path": mat.get_path_name(), "parent": None, "scalars": {}, "vectors": {}}
    parent = mat.get_editor_property("parent")
    out["parent"] = parent.get_path_name() if parent else None
    for n in MEL.get_scalar_parameter_names(mat):
        out["scalars"][str(n)] = MEL.get_material_instance_scalar_parameter_value(mat, n)
    for n in MEL.get_vector_parameter_names(mat):
        out["vectors"][str(n)] = vec(MEL.get_material_instance_vector_parameter_value(mat, n))
    return out


def dump():
    check = ue.EditorLoadingAndSavingUtils.load_map(MAP)
    if not check:
        raise RuntimeError("load " + MAP)
    out = {
        "coral": {name: dump_mi(f"/Game/IslandStyle/Prototype09/Materials/Coral/MI_UW_Coral_{name}.MI_UW_Coral_{name}") for name in CORAL},
        "water": dump_mi(WATER),
        "foliage": [],
    }
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    for actor in eas.get_all_level_actors():
        if "Foliage" not in actor.get_class().get_name() and "InstancedFoliage" not in actor.get_class().get_name():
            continue
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mats = []
            for i in range(comp.get_num_materials()):
                m = comp.get_material(i)
                mats.append(m.get_path_name() if m else None)
            mesh = comp.get_editor_property("static_mesh")
            out["foliage"].append({
                "actor": actor.get_actor_label(),
                "comp": comp.get_name(),
                "mesh": mesh.get_path_name() if mesh else None,
                "count": comp.get_instance_count(),
                "materials": mats,
            })
    (SAVED / "dump.json").write_text(json.dumps(out, indent=1, default=str))
    ue.log("UW122 dumped " + json.dumps({"coral": list(out["coral"]), "foliage": len(out["foliage"]), "water_scalars": len(out["water"]["scalars"])}))


dump()
