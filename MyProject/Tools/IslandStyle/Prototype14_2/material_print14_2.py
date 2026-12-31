"""Subtle fading crab-print material. Per-instance spawn time and lifetime."""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import T1, Graph, _link, _node, _prop  # noqa: E402

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

CODE = """
float2 p = LP.xy / float2(5.2, 3.2);
float r = length(p);
float edge = 1.0 - smoothstep(0.52, 0.98, r);
float fade = saturate(1.0 - (PrintTime - Spawn) / max(Life, 0.15));
fade *= fade;
Mask = edge * fade;
float3 col = lerp(SandColor.rgb, PrintColor.rgb, 0.78 + 0.16 * saturate(Var));
Rough = 0.78;
return col;
"""


def master(folder, name):
    g = Graph(folder, name)
    m = g.mat
    m.set_editor_property("used_with_instanced_static_meshes", True)
    m.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    m.set_editor_property("opacity_mask_clip_value", 0.18)
    m.set_editor_property("two_sided", True)
    g.add("LP", ue.MaterialExpressionLocalPosition)
    g.scalar("PrintTime", 0.0)
    g.vec("SandColor", (0.62, 0.48, 0.30))
    g.vec("PrintColor", (0.22, 0.15, 0.09))
    c = g.custom(CODE, {"Mask": T1, "Rough": T1})
    ins_spawn = _node(m, ue.MaterialExpressionPerInstanceCustomData, -900, 1680, data_index=0, const_default_value=0.0)
    ins_life = _node(m, ue.MaterialExpressionPerInstanceCustomData, -900, 1760, data_index=1, const_default_value=8.0)
    ins_var = _node(m, ue.MaterialExpressionPerInstanceCustomData, -900, 1840, data_index=2, const_default_value=1.0)
    for k, n in (("Spawn", ins_spawn), ("Life", ins_life), ("Var", ins_var)):
        MEL.add_custom_input(c, k)
        _link(n, "", c, k)
    _prop(c, "Mask", MP.MP_OPACITY_MASK)
    _prop(c, "Rough", MP.MP_ROUGHNESS)
    errs = MEL.recompile_material(m)
    if errs:
        raise RuntimeError(name + ": " + "\n".join(errs))
    ue.EditorAssetLibrary.save_asset(m.get_path_name())
    return m
