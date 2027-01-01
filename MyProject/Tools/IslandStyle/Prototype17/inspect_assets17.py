"""Dump Prototype 17 texture, material and ISM settings. Does not save assets."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
ROOT = "/Game/IslandStyle/Prototype17/LandWildlife"
out = {}


def tex_info(path):
    tex = ue.load_asset(path)
    if not tex:
        return {"missing": path}
    keys = (
        "srgb",
        "compression_settings",
        "mip_gen_settings",
        "filter",
        "lod_bias",
        "lod_group",
        "never_stream",
        "address_x",
        "address_y",
        "max_texture_size",
        "compression_quality",
        "defer_compression",
        "virtual_texture_streaming",
    )
    info = {"path": path, "class": tex.get_class().get_name()}
    for key in keys:
        try:
            info[key] = str(tex.get_editor_property(key))
        except Exception as exc:
            info[key] = str(exc)
    try:
        info["imported_size"] = [int(tex.blueprint_get_size_x()), int(tex.blueprint_get_size_y())]
    except Exception:
        try:
            info["imported_size"] = [int(tex.get_editor_property("imported_size").x), int(tex.get_editor_property("imported_size").y)]
        except Exception as exc:
            info["imported_size"] = str(exc)
    try:
        info["source_size"] = [int(tex.source.get_size_x()), int(tex.source.get_size_y())]
    except Exception as exc:
        info["source_size"] = str(exc)
    return info


def mat_info(path):
    mat = ue.load_asset(path)
    if not mat:
        return {"missing": path}
    info = {"path": path, "class": mat.get_class().get_name()}
    for key in (
        "blend_mode",
        "shading_model",
        "two_sided",
        "used_with_instanced_static_meshes",
        "used_with_skeletal_mesh",
        "used_with_morph_targets",
        "dithered_lod_transition",
        "use_translucency_vertex_fog",
    ):
        try:
            info[key] = str(mat.get_editor_property(key))
        except Exception as exc:
            info[key] = str(exc)
    try:
        info["has_wpo"] = bool(mat.get_editor_property("world_position_offset").expression)
    except Exception:
        try:
            info["has_wpo"] = "WorldPositionOffset" in str(mat)
        except Exception as exc:
            info["has_wpo"] = str(exc)
    return info


out["albedo"] = tex_info(ROOT + "/Textures/T_Crab_Albedo.T_Crab_Albedo")
out["rough"] = tex_info(ROOT + "/Textures/T_Crab_Rough.T_Crab_Rough")
out["master"] = mat_info(ROOT + "/Materials/M_Crab.M_Crab")
out["instance"] = mat_info(ROOT + "/Materials/MI_Crab_Illustrated.MI_Crab_Illustrated")
mesh = ue.load_asset(ROOT + "/Meshes/SM_Crab_Beach.SM_Crab_Beach")
if mesh:
    bounds = mesh.get_bounds()
    out["mesh"] = {
        "extent": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
        "nanite": str(mesh.get_editor_property("nanite_settings")),
        "lods": int(mesh.get_num_lods()) if hasattr(mesh, "get_num_lods") else None,
    }

SAVED.mkdir(parents=True, exist_ok=True)
(SAVED / "inspect_assets.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
ue.log("LIFE17 inspect " + json.dumps(out))
