"""Direction C crab material. Painterly shell, same walk contract as Prototype 14.2."""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import T1, T3, Graph, _link, _node, _prop  # noqa: E402

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

SHADE = """
float3 p = LP;
float scale = (abs(p.z) > 1.5) ? 1.0 : 100.0;
p *= scale;
float2 uv = p.xy * 0.16;
float n1 = frac(sin(dot(floor(uv), float2(127.1, 311.7))) * 43758.5453);
float n2 = frac(sin(dot(floor(uv * 2.7 + 4.7), float2(269.5, 183.3))) * 43758.5453);
float n3 = frac(sin(dot(floor(float2(p.x, p.z) * 0.22), float2(91.7, 47.2))) * 24634.6345);
float n4 = frac(sin(dot(floor(p.xy * 0.41 + p.z * 0.13), float2(53.1, 97.7))) * 19341.173);
float mottling = saturate(0.28 + 0.46 * n1 + 0.26 * n2);
float speck = step(0.70, n3);
float fleck = step(0.82, n4);
float belly = saturate(1.0 - p.z / 5.4);
float rim = saturate((length(p.xy) - 7.2) / 5.0) * saturate(p.z / 6.0);
float3 shell = lerp(ShellColor.rgb * 0.62, ShellColor.rgb * 1.22, mottling);
shell = lerp(shell, ShellColor.rgb * float3(1.22, 0.86, 0.62), speck * 0.55);
shell = lerp(shell, BellyColor.rgb * 0.92, fleck * 0.38);
shell = lerp(shell, BellyColor.rgb, belly * 0.50);
shell = lerp(shell, ShellColor.rgb * 0.55, rim * 0.40);
float claw = saturate(VC.b);
float tip = claw * saturate((p.x - 15.5) / 4.5);
float3 clawCol = lerp(ClawColor.rgb, float3(0.93, 0.82, 0.62), tip);
float3 col = lerp(shell, clawCol, claw);
float eye = step(14.8, p.z) * step(5.5, p.x) * (1.0 - step(5.8, abs(p.y)));
col = lerp(col, float3(0.05, 0.03, 0.03), eye * 0.92);
float stalk = step(11.5, p.z) * step(4.5, p.x) * (1.0 - step(5.2, abs(p.y))) * (1.0 - eye);
col = lerp(col, ShellColor.rgb * float3(1.05, 0.72, 0.48), stalk * 0.35);
Rough = lerp(0.48, 0.22, eye);
Rough = lerp(Rough, 0.40, speck * 0.25);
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
    g.vec("ShellColor", (0.86, 0.28, 0.12))
    g.vec("BellyColor", (0.90, 0.70, 0.46))
    g.vec("ClawColor", (0.90, 0.36, 0.16))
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
