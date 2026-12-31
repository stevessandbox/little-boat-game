"""Read-only dump of Prototype 13 Combined and Prototype 13.1 landscape materials."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13_2"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary
MAPS = {
    "Prototype13": "/Game/IslandStyle/Prototype13/L_GroundLab",
    "Prototype13_Multi": "/Game/IslandStyle/Prototype13/L_GroundLab_Multi",
    "Prototype13_1": "/Game/IslandStyle/Prototype13_1/L_GroundLab",
    "Prototype13_1_Rocks": "/Game/IslandStyle/Prototype13_1/L_GroundLab_Rocks",
}
MATERIALS = [
    "/Game/IslandStyle/Prototype13/Materials/M_Ground13",
    "/Game/IslandStyle/Prototype13/Materials/MI_Ground13_Control",
    "/Game/IslandStyle/Prototype13/Materials/MI_Ground13_Combined",
    "/Game/IslandStyle/Prototype13_1/Materials/M_Ground13_1",
    "/Game/IslandStyle/Prototype13_1/Materials/MI_Ground13_1_Combined",
    "/Game/IslandStyle/Prototype13_1/Materials/MI_Ground13_1_Refined",
    "/Game/IslandStyle/Prototype07/Materials/M_Ground07",
    "/Game/IslandStyle/Prototype07/Materials/MI_Ground07_Island",
]


def stats(mat):
    try:
        s = MEL.get_statistics(mat)
        return {
            "instructions": int(s.get_editor_property("num_pixel_shader_instructions")),
            "samplers": int(s.get_editor_property("num_samplers")),
            "vertex": int(s.get_editor_property("num_vertex_shader_instructions")),
        }
    except Exception as err:
        return {"error": str(err)}


def parent_of(mat):
    if mat is None:
        return None
    if isinstance(mat, ue.MaterialInstance):
        parent = mat.get_editor_property("parent")
        return parent.get_path_name() if parent else None
    return mat.get_path_name()


def dump_material(path):
    mat = ue.load_asset(path)
    if not mat:
        return {"path": path, "missing": True}
    scalars = {}
    vectors = {}
    textures = {}
    try:
        for name in MEL.get_scalar_parameter_names(mat):
            key = str(name)
            try:
                scalars[key] = float(MEL.get_material_default_scalar_parameter_value(mat, name))
            except Exception:
                try:
                    scalars[key] = float(MEL.get_material_instance_scalar_parameter_value(mat, name))
                except Exception as err:
                    scalars[key] = "error " + str(err)
    except Exception as err:
        scalars["error"] = str(err)
    try:
        for name in MEL.get_vector_parameter_names(mat):
            key = str(name)
            try:
                value = MEL.get_material_default_vector_parameter_value(mat, name)
            except Exception:
                value = MEL.get_material_instance_vector_parameter_value(mat, name)
            vectors[key] = [round(value.r, 4), round(value.g, 4), round(value.b, 4), round(value.a, 4)]
    except Exception as err:
        vectors["error"] = str(err)
    try:
        for name in MEL.get_texture_parameter_names(mat):
            key = str(name)
            try:
                tex = MEL.get_material_default_texture_parameter_value(mat, name)
            except Exception:
                tex = MEL.get_material_instance_texture_parameter_value(mat, name)
            textures[key] = tex.get_path_name() if tex else None
    except Exception as err:
        textures["error"] = str(err)
    if isinstance(mat, ue.MaterialInstance):
        for name in list(scalars):
            try:
                scalars[name] = float(MEL.get_material_instance_scalar_parameter_value(mat, name))
            except Exception:
                pass
        for name in list(textures):
            try:
                tex = MEL.get_material_instance_texture_parameter_value(mat, name)
                textures[name] = tex.get_path_name() if tex else None
            except Exception:
                pass
        for name in list(vectors):
            try:
                value = MEL.get_material_instance_vector_parameter_value(mat, name)
                vectors[name] = [round(value.r, 4), round(value.g, 4), round(value.b, 4), round(value.a, 4)]
            except Exception:
                pass
    base = mat.get_base_material() if hasattr(mat, "get_base_material") else mat
    return dict(
        path=mat.get_path_name(),
        cls=mat.get_class().get_name(),
        parent=parent_of(mat),
        base=base.get_path_name() if base else None,
        stats=stats(base or mat),
        scalars=scalars,
        vectors=vectors,
        textures=textures,
    )


def dump_map(path):
    check = ue.EditorLoadingAndSavingUtils.load_map(path)
    if not check:
        raise RuntimeError("load " + path)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)][0]
    mat = land.get_editor_property("landscape_material")
    dynamic = None
    try:
        dynamic = bool(land.get_editor_property("use_dynamic_material_instance"))
    except Exception as err:
        dynamic = "unreadable " + str(err)
    rocks = {}
    bubbles = {}
    for actor in eas.get_all_level_actors():
        label = actor.get_actor_label()
        if label in ("SubmergedA_002", "BoulderB_006", "ShoreRockA_004", "Bubbles_01_SubmergedA_002"):
            loc = actor.get_actor_location()
            hidden_game = None
            try:
                hidden_game = bool(actor.is_hidden())
            except Exception:
                try:
                    hidden_game = bool(actor.get_editor_property("hidden"))
                except Exception:
                    hidden_game = None
            rocks[label] = dict(
                name=actor.get_name(),
                cls=actor.get_class().get_name(),
                loc_m=[round(loc.x / 100.0, 3), round(loc.y / 100.0, 3), round(loc.z / 100.0, 3)],
                hidden_ed=bool(actor.is_hidden_ed()),
                hidden=hidden_game,
            )
            if label.startswith("Bubbles_"):
                bubbles[label] = rocks[label]
    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    water = body.get_water_body_component().get_water_material()
    return dict(
        world=path,
        actors=len(eas.get_all_level_actors()),
        landscape=mat.get_path_name() if mat else None,
        landscape_parent=parent_of(mat),
        landscape_base=(mat.get_base_material().get_path_name() if mat and hasattr(mat, "get_base_material") else None),
        dynamic=dynamic,
        water=water.get_path_name() if water else None,
        rocks=rocks,
        material=dump_material(mat.get_path_name()) if mat else None,
    )


def inspect():
    SAVED.mkdir(parents=True, exist_ok=True)
    report = {
        "maps": {name: dump_map(path) for name, path in MAPS.items()},
        "materials": {path: dump_material(path) for path in MATERIALS},
    }
    (SAVED / "inspect_before.json").write_text(json.dumps(report, indent=1, default=str))
    summary = {
        name: {
            "landscape": row["landscape"],
            "parent": row["landscape_parent"],
            "base": row["landscape_base"],
            "scalars": (row["material"] or {}).get("scalars"),
        }
        for name, row in report["maps"].items()
    }
    ue.log("GROUND13_2 inspect " + json.dumps(summary, default=str))


inspect()
