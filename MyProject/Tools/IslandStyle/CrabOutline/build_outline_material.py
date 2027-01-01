"""Create the isolated crab-outline post-process material. Does not save maps."""
import json
from pathlib import Path

import unreal as ue

MEL = ue.MaterialEditingLibrary
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "CrabOutline"
FOLDER = "/Game/IslandStyle/CrabOutline"
NAME = "M_CrabOutline"
T1 = ue.CustomMaterialOutputType.CMOT_FLOAT1
T3 = ue.CustomMaterialOutputType.CMOT_FLOAT3

CODE = r"""
float2 UV = GetDefaultSceneTextureUV(Parameters, PPI_PostProcessInput0);
float3 Scene = SceneTextureLookup(Parameters, UV, PPI_PostProcessInput0, false).rgb;
if (Mode < 0.5)
{
	return Scene;
}

float2 StencilUV = GetDefaultSceneTextureUV(Parameters, PPI_CustomStencil);
float2 DepthUV = GetDefaultSceneTextureUV(Parameters, PPI_CustomDepth);
float2 SceneDepthUV = GetDefaultSceneTextureUV(Parameters, PPI_SceneDepth);
float2 StencilTexel = GetSceneTextureBufferSize(PPI_CustomStencil).zw;
float2 DepthTexel = GetSceneTextureBufferSize(PPI_CustomDepth).zw;
float2 SceneTexel = GetSceneTextureBufferSize(PPI_SceneDepth).zw;

float StencilC = SceneTextureLookup(Parameters, StencilUV, PPI_CustomStencil, false).r;
float CustomC = SceneTextureLookup(Parameters, DepthUV, PPI_CustomDepth, false).r;
float SceneC = SceneTextureLookup(Parameters, SceneDepthUV, PPI_SceneDepth, false).r;
bool CenterCrab = abs(StencilC - StencilId) < 0.5;
bool CenterVisible = CenterCrab && (CustomC <= SceneC + DepthBiasCm);
bool CenterOccluded = CenterCrab && !CenterVisible;

if (Debug > 0.5)
{
	if (Debug < 1.5 && CenterCrab) return lerp(Scene, float3(0.85, 0.15, 0.75), 0.55);
	if (Debug >= 1.5 && CenterVisible) return lerp(Scene, float3(0.15, 0.85, 0.25), 0.55);
	if (Debug >= 1.5 && CenterOccluded) return lerp(Scene, float3(0.90, 0.20, 0.85), 0.55);
}

if (CenterVisible || CenterOccluded)
{
	return Scene;
}

float VisEdge = 0.0;
float OccEdge = 0.0;
float Thickness = max(ThicknessPx, 0.75);
for (int Y = -2; Y <= 2; ++Y)
{
	for (int X = -2; X <= 2; ++X)
	{
		if (X == 0 && Y == 0) continue;
		float Dist = length(float2(X, Y));
		if (Dist > Thickness + 0.01) continue;
		float2 Offset = float2(X, Y);
		float St = SceneTextureLookup(Parameters, StencilUV + StencilTexel * Offset, PPI_CustomStencil, false).r;
		if (abs(St - StencilId) >= 0.5) continue;
		float Cd = SceneTextureLookup(Parameters, DepthUV + DepthTexel * Offset, PPI_CustomDepth, false).r;
		float Sd = SceneTextureLookup(Parameters, SceneDepthUV + SceneTexel * Offset, PPI_SceneDepth, false).r;
		if (Cd <= Sd + DepthBiasCm) VisEdge = 1.0;
		else OccEdge = 1.0;
	}
}

float3 Dark = float3(0.09, 0.07, 0.06);
float3 White = float3(0.93, 0.91, 0.86);
if (VisEdge > 0.5) return lerp(Scene, Dark, 0.70);
if (Mode > 1.5 && OccEdge > 0.5) return lerp(Scene, White, 0.66);
return Scene;
"""


def node(mat, cls, x, y, **props):
    expr = MEL.create_material_expression(mat, cls, x, y)
    for key, value in props.items():
        expr.set_editor_property(key, value)
    return expr


def scalar(mat, name, value, y):
    return node(mat, ue.MaterialExpressionScalarParameter, -700, y, parameter_name=name, default_value=value)


def main():
    SAVED.mkdir(parents=True, exist_ok=True)
    if not ue.EditorAssetLibrary.does_directory_exist(FOLDER):
        ue.EditorAssetLibrary.make_directory(FOLDER)
    path = FOLDER + "/" + NAME
    mat = None
    if ue.EditorAssetLibrary.does_asset_exist(path):
        mat = ue.EditorAssetLibrary.load_asset(path)
        if mat:
            MEL.delete_all_material_expressions(mat)
    if not mat:
        mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(NAME, FOLDER, ue.Material, ue.MaterialFactoryNew())
    if not mat:
        raise RuntimeError("could not create or load " + path)
    mat.set_editor_property("material_domain", ue.MaterialDomain.MD_POST_PROCESS)
    # After tonemap the scene colour is already TSR-resolved. Custom Depth is
    # rendered without temporal jitter while the outline is active.
    try:
        mat.set_editor_property("blendable_location", ue.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    except Exception:
        mat.set_editor_property("blendable_location", ue.BlendableLocation.BL_AFTER_TONEMAPPING)

    custom = node(mat, ue.MaterialExpressionCustom, -200, 0, code=CODE, output_type=T3, description=NAME)
    inputs = [
        ("Mode", 0.0, 0),
        ("ThicknessPx", 1.5, 120),
        ("DepthBiasCm", 8.0, 240),
        ("StencilId", 47.0, 360),
        ("Debug", 0.0, 480),
    ]
    for name, value, y in inputs:
        expr = scalar(mat, name, value, y)
        MEL.add_custom_input(custom, name)
        if not MEL.connect_material_expressions(expr, "", custom, name):
            raise RuntimeError("link " + name)

    if not MEL.connect_material_property(custom, "", ue.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("emissive")

    errors = MEL.recompile_material(mat)
    if errors:
        raise RuntimeError(NAME + ": " + "\n".join(errors))
    ue.EditorAssetLibrary.save_asset(mat.get_path_name())
    report = dict(
        asset=mat.get_path_name(),
        domain=str(mat.get_editor_property("material_domain")),
        blendable=str(mat.get_editor_property("blendable_location")),
        errors=list(errors) if errors else [],
    )
    (SAVED / "material_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ue.log("CRABOUTLINE material " + json.dumps(report))


main()
