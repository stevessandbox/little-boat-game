"""Painted illustrated crab material. Same walk contract as Prototype 15."""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import T1, T3, Graph, _link, _node, _prop  # noqa: E402

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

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


def master(folder, name, albedo, rough):
    g = Graph(folder, name)
    m = g.mat
    m.set_editor_property("used_with_instanced_static_meshes", True)
    g.vec("Tint", (1, 1, 1))
    alb = g.add("Albedo", ue.MaterialExpressionTextureSampleParameter2D, "RGB", parameter_name="Albedo", texture=albedo)
    rgh = g.add(
        "RoughTex",
        ue.MaterialExpressionTextureSampleParameter2D,
        "R",
        parameter_name="RoughnessMap",
        texture=rough,
        sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
    )
    mul = _node(m, ue.MaterialExpressionMultiply, -160, 40)
    _link(alb, "RGB", mul, "A")
    _link(g.inputs["Tint"][0], "", mul, "B")
    _prop(mul, "", MP.MP_BASE_COLOR)
    _prop(rgh, "R", MP.MP_ROUGHNESS)

    w = _node(m, ue.MaterialExpressionCustom, -500, 2400, code=WALK, output_type=T3, description="Walk")
    ins = dict(
        LP=_node(m, ue.MaterialExpressionLocalPosition, -900, 2300),
        VC=_node(m, ue.MaterialExpressionVertexColor, -900, 2380),
    )
    for i, (k, d) in enumerate((("Phase", 0.0), ("Gait", 0.0), ("Forage", 0.0), ("Look", 0.0))):
        ins[k] = _node(
            m,
            ue.MaterialExpressionPerInstanceCustomData,
            -900,
            2480 + 90 * i,
            data_index=i,
            const_default_value=d,
        )
    for k, n in ins.items():
        MEL.add_custom_input(w, k)
        _link(n, "", w, k)
    tr = _node(
        m,
        ue.MaterialExpressionTransform,
        -250,
        2400,
        transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
        transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_WORLD,
    )
    _link(w, "", tr, "")
    _prop(tr, "", MP.MP_WORLD_POSITION_OFFSET)
    errs = MEL.recompile_material(m)
    if errs:
        raise RuntimeError(name + ": " + "\n".join(errs))
    ue.EditorAssetLibrary.save_asset(m.get_path_name())
    return m


def instance(folder, name, parent):
    mi = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
    )
    mi.set_editor_property("parent", parent)
    ue.EditorAssetLibrary.save_asset(mi.get_path_name())
    return mi
