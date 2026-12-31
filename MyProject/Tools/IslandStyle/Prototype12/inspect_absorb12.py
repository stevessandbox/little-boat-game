"""Inspect how Water_Material turns Absorption into shader coefficients."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12"
MEL = ue.MaterialEditingLibrary
MATS = [
    "/Water/Materials/WaterSurface/Water_Material",
]
out = {}


def expr_row(e):
    row = {"class": e.get_class().get_name(), "name": e.get_name()}
    for prop in ("parameter_name", "desc", "const_a", "const_b", "r", "default_value", "material_function"):
        try:
            val = e.get_editor_property(prop)
            row[prop] = val.get_path_name() if hasattr(val, "get_path_name") else str(val)
        except Exception:
            pass
    return row


def inputs_of(mat, e):
    rows = []
    try:
        names = list(MEL.get_material_expression_input_names(e) or [])
    except Exception:
        names = []
    try:
        ins = list(MEL.get_inputs_for_material_expression(mat, e) or [])
    except Exception as err:
        return [{"error": str(err), "names": names}]
    for i, src in enumerate(ins):
        item = {"index": i, "input": names[i] if i < len(names) else str(i)}
        if src:
            item["from"] = expr_row(src)
        rows.append(item)
    return rows


def dump_mat(path):
    mat = ue.load_asset(path)
    if not mat:
        raise RuntimeError("missing " + path)
    exprs = list(MEL.get_material_expressions(mat) or [])
    interesting = []
    for e in exprs:
        row = expr_row(e)
        cls = row["class"]
        text = json.dumps(row)
        if any(k in text or k in cls for k in ("Absorp", "Scatter", "Albedo", "SingleLayer", "Divide", "Coefficient", "FunctionCall", "ComponentMask")):
            row["inputs"] = inputs_of(mat, e)
            interesting.append(row)
    slw = [e for e in exprs if "SingleLayerWater" in e.get_class().get_name()]
    outputs = []
    for e in slw:
        outputs.append({"node": expr_row(e), "inputs": inputs_of(mat, e)})
    return {"count": len(exprs), "interesting": interesting, "single_layer": outputs}


def dump():
    for path in MATS:
        out[path] = dump_mat(path)
    (SAVED / "absorb_inspect.json").write_text(json.dumps(out, indent=1))
    ue.log("UW12 inspect " + json.dumps({k: v["count"] for k, v in out.items()}))


dump()
