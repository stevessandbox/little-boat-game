"""Dump Prototype 12.1 water instance parameters and WaterTextureWaves motion."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_1"
WATER = "/Game/IslandStyle/Prototype12_1/Water"
MEL = ue.MaterialEditingLibrary
LOOKS = [
    "Original", "Readable", "ClearRead", "Balanced", "RefractOff",
    "NearOnly", "NearSoft", "DistantOnly", "DistantAOnly", "DistantBOnly",
    "DistantSoft", "WavesOff", "ReflectSoft",
]
KEYS = (
    "Refraction", "Refraction Far", "Multiply Refraction",
    "Default Near Normal Strength", "Default Distant Normal Strength",
    "Default Distant Normal StrengthB", "Default Near Water Scale",
    "Default Distant Water Scale", "Water Roughness", "Water Specular",
    "Water Fresnel Roughness", "Water Fresnel Specular",
)


def scalars(mat):
    out = {}
    for n in MEL.get_scalar_parameter_names(mat):
        name = str(n)
        if name in KEYS:
            out[name] = MEL.get_material_instance_scalar_parameter_value(mat, n)
    return out


def switches(mat):
    out = {}
    for n in MEL.get_static_switch_parameter_names(mat):
        name = str(n)
        if "Wave" in name or "Normal" in name:
            out[name] = MEL.get_material_instance_static_switch_parameter_value(mat, n)
    return out


def dump_function(path):
    mf = ue.load_asset(path)
    rows = []
    exprs = []
    for prop in ("function_expressions", "expressions"):
        try:
            exprs = list(mf.get_editor_property(prop) or [])
            if exprs:
                break
        except Exception:
            pass
    if not exprs:
        try:
            exprs = list(ue.MaterialEditingLibrary.get_material_function_expressions(mf) or [])
        except Exception as err:
            return {"path": path, "error": str(err)}
    for expr in exprs:
        row = {"class": expr.get_class().get_name()}
        for key in (
            "parameter_name", "desc", "default_value", "const_a", "const_b",
            "r", "speed", "speed_x", "speed_y", "coordinate_index",
        ):
            try:
                val = expr.get_editor_property(key)
                if hasattr(val, "x"):
                    row[key] = [val.x, val.y, getattr(val, "z", None), getattr(val, "w", None)]
                else:
                    row[key] = val
            except Exception:
                pass
        try:
            const = expr.get_editor_property("constant")
            if hasattr(const, "x"):
                row["constant"] = [const.x, const.y, getattr(const, "z", None)]
            else:
                row["constant"] = const
        except Exception:
            pass
        rows.append(row)
    comments = []
    for expr in exprs:
        if "Comment" in expr.get_class().get_name():
            try:
                comments.append(str(expr.get_editor_property("text")))
            except Exception:
                pass
    return {"path": mf.get_path_name(), "count": len(rows), "comments": comments, "expressions": rows}


def dump():
    out = {"looks": {}, "functions": {}}
    for look in LOOKS:
        mat = ue.load_asset(f"{WATER}/MI_Water_Ocean_{look}.MI_Water_Ocean_{look}")
        out["looks"][look] = {
            "path": mat.get_path_name() if mat else None,
            "scalars": scalars(mat) if mat else None,
            "switches": switches(mat) if mat else None,
        }
        if mat:
            c = MEL.get_material_instance_vector_parameter_value(mat, "Absorption")
            out["looks"][look]["absorption"] = [round(c.r, 3), round(c.g, 3), round(c.b, 3), round(c.a, 3)]
    out["functions"]["WaterTextureWaves"] = dump_function("/Water/Materials/Functions/WaterTextureWaves.WaterTextureWaves")
    out["functions"]["WaterTextureSurface"] = dump_function("/Water/Materials/Functions/WaterTextureSurface.WaterTextureSurface")
    parent = ue.load_asset("/Water/Materials/WaterSurface/Water_Material.Water_Material")
    try:
        out["parent_refraction_method"] = str(parent.get_editor_property("refraction_method"))
    except Exception as err:
        out["parent_refraction_method"] = str(err)
    (SAVED / "instance_dump.json").write_text(json.dumps(out, indent=1, default=str))
    ue.log("UW121 dumped instances")


dump()
