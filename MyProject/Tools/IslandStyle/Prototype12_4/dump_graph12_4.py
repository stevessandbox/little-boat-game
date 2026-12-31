"""Dump native water normal graphs with only readable properties."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_4"
SAVED.mkdir(parents=True, exist_ok=True)
MEL = ue.MaterialEditingLibrary

KEYS = (
    "parameter_name", "default_value", "speed_x", "speed_y", "const_coordinate",
    "texture", "sampler_type", "material_function", "r", "g", "b", "a",
    "const_a", "const_b", "period", "u_tiling", "v_tiling", "scale",
    "input_name", "output_name", "coordinate_index", "preview_value",
    "input_type", "use_preview_value_as_default", "sort_priority",
    "const_input", "desc", "code", "output_type", "function_input",
)


def clean(val):
    if val is None:
        return None
    if hasattr(val, "get_path_name"):
        return val.get_path_name()
    if hasattr(val, "x") and hasattr(val, "y"):
        out = {"x": float(val.x), "y": float(val.y)}
        if hasattr(val, "z"):
            out["z"] = float(val.z)
        return out
    if hasattr(val, "r") and hasattr(val, "g"):
        return [float(val.r), float(val.g), float(val.b), float(getattr(val, "a", 1.0))]
    if isinstance(val, (int, float, bool, str)):
        return val
    text = str(val)
    if text.startswith("ERR:") or "Failed to find property" in text:
        return None
    return text


def expr_row(expr):
    row = {"name": expr.get_name(), "class": expr.get_class().get_name()}
    for key in KEYS:
        try:
            val = clean(expr.get_editor_property(key))
        except Exception:
            continue
        if val is not None:
            row[key] = val
    links = {}
    for key in (
        "a", "b", "input", "coordinates", "alpha", "vector_input", "texture_object",
        "time", "speed", "min", "max", "base", "exponent", "value",
    ):
        try:
            src = expr.get_editor_property(key)
        except Exception:
            continue
        expr_src = getattr(src, "expression", None) if src is not None else None
        if expr_src:
            links[key] = {
                "from": expr_src.get_name(),
                "class": expr_src.get_class().get_name(),
                "output": getattr(src, "output_index", None),
            }
    if links:
        row["links"] = links
    return row


def dump_function(path):
    asset = ue.load_asset(path)
    exprs = list(MEL.get_material_function_expressions(asset) or [])
    rows = [expr_row(e) for e in exprs]
    comments = []
    try:
        for c in MEL.get_material_expression_comments(asset) or []:
            comments.append(str(c))
    except Exception as err:
        comments.append(str(err))
    inputs = []
    outputs = []
    try:
        inputs = [str(x) for x in (MEL.get_material_function_inputs(asset) or [])]
    except Exception as err:
        inputs = [str(err)]
    try:
        outputs = [str(x) for x in (MEL.get_material_function_outputs(asset) or [])]
    except Exception as err:
        outputs = [str(err)]
    return {
        "path": asset.get_path_name(),
        "count": len(rows),
        "inputs": inputs,
        "outputs": outputs,
        "comments": comments,
        "expressions": rows,
        "panners": [r for r in rows if r["class"] == "MaterialExpressionPanner"],
        "samples": [r for r in rows if "TextureSample" in r["class"]],
        "calls": [r for r in rows if r["class"] == "MaterialExpressionMaterialFunctionCall"],
        "scalars": [r for r in rows if "ScalarParameter" in r["class"] or "VectorParameter" in r["class"]],
        "inputs_named": [r for r in rows if r["class"] == "MaterialExpressionFunctionInput"],
    }


def dump_material(path):
    asset = ue.load_asset(path)
    exprs = list(MEL.get_material_expressions(asset) or [])
    rows = [expr_row(e) for e in exprs]
    return {
        "path": asset.get_path_name(),
        "count": len(rows),
        "expressions": rows,
        "calls": [r for r in rows if r["class"] == "MaterialExpressionMaterialFunctionCall"],
        "scalars": [r for r in rows if "ScalarParameter" in r["class"]],
        "textures": [r for r in rows if "Texture" in r["class"]],
    }


def dump_mi(path):
    mat = ue.load_asset(path)
    parent = mat.get_editor_property("parent")
    scalars = {}
    for n in MEL.get_scalar_parameter_names(mat):
        name = str(n)
        if any(k in name for k in ("Normal", "Scale", "Speed", "Refract", "Rough", "Specular", "Distant")):
            scalars[name] = MEL.get_material_instance_scalar_parameter_value(mat, n)
    textures = {}
    for n in MEL.get_texture_parameter_names(mat):
        tex = MEL.get_material_instance_texture_parameter_value(mat, n)
        textures[str(n)] = tex.get_path_name() if tex else None
    return {
        "path": mat.get_path_name(),
        "parent": parent.get_path_name() if parent else None,
        "scalars": scalars,
        "textures": textures,
    }


def dump():
    out = {
        "waves": dump_function("/Water/Materials/Functions/WaterTextureWaves.WaterTextureWaves"),
        "surface": dump_function("/Water/Materials/Functions/WaterTextureSurface.WaterTextureSurface"),
        "material": dump_material("/Water/Materials/WaterSurface/Water_Material.Water_Material"),
        "ocean_stock": dump_mi("/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean"),
        "near": dump_mi("/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_NearBalanced.MI_Water_Ocean_NearBalanced"),
        "lod": dump_mi("/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_LOD_NearBalanced.MI_Water_Ocean_LOD_NearBalanced"),
        "far": dump_mi("/Game/IslandStyle/Prototype12_2/Water/MI_Water_FarMesh_NearBalanced.MI_Water_FarMesh_NearBalanced"),
        "clear": dump_mi("/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_ClearRead.MI_Water_Ocean_ClearRead"),
    }
    (SAVED / "graph_dump.json").write_text(json.dumps(out, indent=1, default=str))
    summary = {
        "wave_panners": [{"name": p["name"], "speed_x": p.get("speed_x"), "speed_y": p.get("speed_y"), "links": p.get("links")} for p in out["waves"]["panners"]],
        "wave_inputs": [{"name": i.get("input_name"), "preview": i.get("preview_value"), "type": i.get("input_type")} for i in out["waves"]["inputs_named"]],
        "wave_samples": [{"name": s["name"], "texture": s.get("texture"), "sampler": s.get("sampler_type"), "links": s.get("links")} for s in out["waves"]["samples"]],
        "surface_calls": [{"name": c["name"], "fn": c.get("material_function")} for c in out["surface"]["calls"]],
        "surface_scalars": [{"name": s.get("parameter_name"), "default": s.get("default_value")} for s in out["surface"]["scalars"]],
        "material_calls": [{"name": c["name"], "fn": c.get("material_function")} for c in out["material"]["calls"]],
        "near": out["near"],
        "clear_near": out["clear"]["scalars"].get("Default Near Normal Strength"),
    }
    (SAVED / "graph_summary.json").write_text(json.dumps(summary, indent=1, default=str))
    ue.log("UW124 dump " + json.dumps(summary, default=str)[:4000])


dump()
