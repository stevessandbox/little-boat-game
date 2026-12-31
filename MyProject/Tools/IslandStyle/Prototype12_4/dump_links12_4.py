"""Dump WaterTextureWaves / WaterTextureSurface connections and parent chains."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_4"
SAVED.mkdir(parents=True, exist_ok=True)
MEL = ue.MaterialEditingLibrary


def pin_info(fn_or_mat, expr, is_fn):
    names = []
    try:
        names = [str(n) for n in (MEL.get_material_expression_input_names(expr) or [])]
    except Exception as err:
        names = ["ERR names " + str(err)]
    inputs = []
    try:
        raw = (
            MEL.get_inputs_for_material_function_expression(fn_or_mat, expr)
            if is_fn
            else MEL.get_inputs_for_material_expression(fn_or_mat, expr)
        )
        for item in raw or []:
            if item is None:
                inputs.append(None)
            elif hasattr(item, "get_name"):
                inputs.append(item.get_name() + ":" + item.get_class().get_name())
            else:
                inputs.append(str(item))
    except Exception as err:
        inputs = ["ERR inputs " + str(err)]
    outs = []
    try:
        outs = [str(n) for n in (MEL.get_material_expression_output_names(expr) or [])]
    except Exception as err:
        outs = ["ERR outs " + str(err)]
    return {"in_names": names, "inputs": inputs, "out_names": outs}


def dump_fn(path):
    asset = ue.load_asset(path)
    rows = []
    for expr in MEL.get_material_function_expressions(asset) or []:
        row = {"name": expr.get_name(), "class": expr.get_class().get_name()}
        row.update(pin_info(asset, expr, True))
        try:
            row["in_outputs"] = [str(n) for n in (MEL.get_input_node_output_names_for_material_expression(expr) or [])]
        except Exception as err:
            row["in_outputs"] = [str(err)]
        for key in ("material_function", "input_name", "output_name", "speed_x", "speed_y", "const_b", "r", "g", "texture", "parameter_name", "default_value"):
            try:
                val = expr.get_editor_property(key)
            except Exception:
                continue
            if hasattr(val, "get_path_name"):
                val = val.get_path_name()
            row[key] = val if isinstance(val, (int, float, str, bool)) or val is None else str(val)
        rows.append(row)
    fn_inputs = []
    for info in MEL.get_material_function_inputs(asset) or []:
        fn_inputs.append({
            "name": str(info.get_editor_property("name")),
            "desc": str(info.get_editor_property("description")),
            "optional": str(info),
        })
    fn_outputs = []
    for info in MEL.get_material_function_outputs(asset) or []:
        fn_outputs.append({
            "name": str(info.get_editor_property("name")),
            "desc": str(info.get_editor_property("description")),
        })
    return {"path": asset.get_path_name(), "fn_inputs": fn_inputs, "fn_outputs": fn_outputs, "expressions": rows}


def parent_of(path):
    mat = ue.load_asset(path)
    parent = mat.get_editor_property("parent") if isinstance(mat, ue.MaterialInstance) else None
    return {
        "path": mat.get_path_name(),
        "class": mat.get_class().get_name(),
        "parent": parent.get_path_name() if parent else None,
    }


def dump():
    lod_parent = parent_of("/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_LOD_NearBalanced.MI_Water_Ocean_LOD_NearBalanced")
    far_parent = parent_of("/Game/IslandStyle/Prototype12_2/Water/MI_Water_FarMesh_NearBalanced.MI_Water_FarMesh_NearBalanced")
    inst = parent_of("/Water/Materials/WaterSurface/Water_Material_Inst.Water_Material_Inst")
    ocean = parent_of("/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean")
    lod_stock = parent_of("/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD")
    out = {
        "waves": dump_fn("/Water/Materials/Functions/WaterTextureWaves.WaterTextureWaves"),
        "surface": dump_fn("/Water/Materials/Functions/WaterTextureSurface.WaterTextureSurface"),
        "parents": {
            "inst": inst,
            "ocean": ocean,
            "lod_stock": lod_stock,
            "near_lod": lod_parent,
            "near_far": far_parent,
        },
    }
    # Far mesh parent material graph calls
    far_mat_path = far_parent["parent"]
    if far_mat_path:
        far_asset = ue.load_asset(far_mat_path.split(".")[0] if far_mat_path.count(".") else far_mat_path)
        # parent may itself be an instance
        chain = [far_parent]
        cur = ue.load_asset(far_parent["path"])
        while isinstance(cur, ue.MaterialInstance):
            p = cur.get_editor_property("parent")
            if not p:
                break
            chain.append({"path": p.get_path_name(), "class": p.get_class().get_name()})
            cur = p
        out["far_chain"] = chain
        if cur and isinstance(cur, ue.Material):
            calls = []
            for expr in MEL.get_material_expressions(cur) or []:
                if expr.get_class().get_name() == "MaterialExpressionMaterialFunctionCall":
                    fn = expr.get_editor_property("material_function")
                    calls.append(fn.get_path_name() if fn else None)
            out["far_material_calls"] = calls
            out["far_material"] = cur.get_path_name()
    lod_asset = ue.load_asset("/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD")
    lod_chain_mat = lod_asset
    while isinstance(lod_chain_mat, ue.MaterialInstance):
        lod_chain_mat = lod_chain_mat.get_editor_property("parent")
    if isinstance(lod_chain_mat, ue.Material):
        calls = []
        for expr in MEL.get_material_expressions(lod_chain_mat) or []:
            if expr.get_class().get_name() == "MaterialExpressionMaterialFunctionCall":
                fn = expr.get_editor_property("material_function")
                calls.append(fn.get_path_name() if fn else None)
        out["lod_material"] = lod_chain_mat.get_path_name()
        out["lod_material_calls"] = calls
    (SAVED / "graph_links.json").write_text(json.dumps(out, indent=1, default=str))
    ue.log("UW124 links waves=" + str(len(out["waves"]["expressions"])) + " surface=" + str(len(out["surface"]["expressions"])))


dump()
