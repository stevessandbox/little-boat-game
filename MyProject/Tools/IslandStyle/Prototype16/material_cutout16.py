"""Masked illustrated cards and a translucent blob shadow for Prototype 16."""
import unreal as ue

MEL = ue.MaterialEditingLibrary
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()


def _new_material(folder, name):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    mat = TOOLS.create_asset(name, folder, ue.Material, ue.MaterialFactoryNew())
    if not mat:
        raise RuntimeError("material " + name)
    return mat


def master_card(folder, name="M_CutoutCard"):
    mat = _new_material(folder, name)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("opacity_mask_clip_value", 0.22)
    tex = MEL.create_material_expression(mat, ue.MaterialExpressionTextureSampleParameter2D, -420, 0)
    tex.set_editor_property("parameter_name", "Card")
    try:
        tex.set_editor_property("sampler_source", ue.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
    except Exception:
        pass
    tint = MEL.create_material_expression(mat, ue.MaterialExpressionVectorParameter, -420, 220)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", ue.LinearColor(1, 1, 1, 1))
    mul = MEL.create_material_expression(mat, ue.MaterialExpressionMultiply, -160, 40)
    rough = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -160, 260)
    rough.set_editor_property("r", 0.82)
    spec = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -160, 340)
    spec.set_editor_property("r", 0.18)
    MEL.connect_material_expressions(tex, "RGB", mul, "A")
    MEL.connect_material_expressions(tint, "", mul, "B")
    MEL.connect_material_property(mul, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(tex, "A", ue.MaterialProperty.MP_OPACITY_MASK)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def master_shadow(folder, name="M_CutoutShadow"):
    mat = _new_material(folder, name)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    tex = MEL.create_material_expression(mat, ue.MaterialExpressionTextureSampleParameter2D, -420, 0)
    tex.set_editor_property("parameter_name", "Card")
    try:
        tex.set_editor_property("sampler_source", ue.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
    except Exception:
        pass
    color = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -160, -40)
    color.set_editor_property("constant", ue.LinearColor(0.07, 0.04, 0.03, 1))
    MEL.connect_material_property(color, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(tex, "A", ue.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def instance(folder, name, parent, texture, tint=(1.0, 1.0, 1.0)):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    mi = TOOLS.create_asset(name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    MEL.set_material_instance_texture_parameter_value(mi, "Card", texture)
    try:
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", ue.LinearColor(tint[0], tint[1], tint[2], 1))
    except Exception:
        pass
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi
