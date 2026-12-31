"""Prototype 14.2 crab material. Slightly clearer sideways gait. Same mesh contract."""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import T1, T3, Graph, _link, _node, _prop  # noqa: E402

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

SHADE = """
float3 col = lerp(BellyColor.rgb, ShellColor.rgb, saturate(VC.r * 0.15 + 0.55 + LP.z * 4));
col = lerp(col, ClawColor.rgb, saturate(VC.b));
float eye = step(0.12, LP.z) * step(0.07, LP.x) * (1 - step(0.12, abs(LP.y)));
col = lerp(col, float3(0.04, 0.03, 0.03), eye * 0.85);
Rough = lerp(0.42, 0.28, eye);
return col * Tint.rgb;
"""

WALK = """
float3 p = LP;
float leg = saturate(VC.r);
float claw = saturate(VC.b);
float side = sign(p.y + 0.0001);
float swing = sin(Phase + VC.g * 6.2832) * Gait;
p.y += swing * 4.1 * leg * side;
p.z += abs(swing) * 2.5 * leg;
p.z += sin(Phase * 2.0) * Gait * 0.9 * (1 - leg);
p.z -= Forage * claw * 2.6;
p.x += Forage * claw * 1.3;
p.y += Look * (1 - leg) * 0.7;
return p - LP;
"""


def master(folder, name):
    g = Graph(folder, name)
    m = g.mat
    m.set_editor_property("used_with_instanced_static_meshes", True)
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("LP", ue.MaterialExpressionLocalPosition)
    g.vec("Tint", (1, 1, 1))
    g.vec("ShellColor", (0.72, 0.27, 0.14))
    g.vec("BellyColor", (0.86, 0.62, 0.38))
    g.vec("ClawColor", (0.78, 0.34, 0.16))
    c = g.custom(SHADE, {"Rough": T1})
    _prop(c, "Rough", MP.MP_ROUGHNESS)

    w = _node(m, ue.MaterialExpressionCustom, -500, 2400, code=WALK, output_type=T3, description="Walk")
    ins = dict(LP=_node(m, ue.MaterialExpressionLocalPosition, -900, 2300),
               VC=_node(m, ue.MaterialExpressionVertexColor, -900, 2380))
    for i, (k, d) in enumerate((("Phase", 0.0), ("Gait", 0.0), ("Forage", 0.0), ("Look", 0.0))):
        ins[k] = _node(m, ue.MaterialExpressionPerInstanceCustomData, -900, 2480 + 90 * i, data_index=i, const_default_value=d)
    for k, n in ins.items():
        MEL.add_custom_input(w, k)
        _link(n, "", w, k)
    tr = _node(m, ue.MaterialExpressionTransform, -250, 2400,
               transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
               transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    _link(w, "", tr, "")
    _prop(tr, "", MP.MP_WORLD_POSITION_OFFSET)
    errs = MEL.recompile_material(m)
    if errs:
        raise RuntimeError(name + ": " + "\n".join(errs))
    ue.EditorAssetLibrary.save_asset(m.get_path_name())
    return m


def instance(folder, name, parent, vectors):
    mi = ue.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", parent)
    for k, v in vectors.items():
        ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, k, ue.LinearColor(*v, 1))
    ue.EditorAssetLibrary.save_asset(mi.get_path_name())
    return mi
