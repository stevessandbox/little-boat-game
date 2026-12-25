"""Generate WaterLab v0.6A shallow wash. Never load or edit a reference map."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import wash as wash_mesh
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v06A"
LEVEL = ROOT + "/L_WaterLab_v06A"

# Inverse Gerstner sample using the same mapping as SampleWaterSurface.
# WorldPos is the pre-skinned wash mesh, lifted from the rendered shelf.
# The wash uses the current published phase only. On a residual miss the
# wash keeps the last Newton iterate; the CPU query still rejects.
SOLVE = """
float3 World = WorldPos;
float TerrainZ = World.z - LiftCm;
float2 Delta = World.xy - WaterOrigin.xy;
float Yaw = radians(WaterOrigin.w);
float Cy = cos(-Yaw), Sy = sin(-Yaw);
float2 Target = float2(Delta.x*Cy - Delta.y*Sy, Delta.x*Sy + Delta.y*Cy);
float4 Kx = float4(W0.x, W1.x, W2.x, W3.x);
float4 Ky = float4(W0.y, W1.y, W2.y, W3.y);
float4 Amp = float4(W0.z, W1.z, W2.z, W3.z);
float4 PhaseNow = float4(W0.w, W1.w, W2.w, W3.w);
float2 U = Target;
float Height = 0;
float Speed = 0;
float2 Grad = 0;
bool Solved = false;
for (int Iter = 0; Iter < 6; ++Iter)
{
    float4 Angle = U.x*Kx + U.y*Ky + PhaseNow;
    float4 S = sin(Angle), C = cos(Angle);
    float4 Dz = Amp * C * (1 + 4*WaveShape.y*S);
    Height = dot(Amp, S + WaveShape.y*(2*S*S - 1));
    Grad = float2(dot(Kx, Dz), dot(Ky, Dz));
    Speed = -dot(WaveOmega, Dz);
    float2 Offset = 0;
    float2 Drift = 0;
    float XX = 1, XY = 0, YY = 1;
    if (WaveShape.x > 0)
    {
        float4 B = WaveShape.x * Amp * rsqrt(max(Kx*Kx + Ky*Ky, 1e-20));
        Offset = float2(dot(Kx, B*C), dot(Ky, B*C));
        Drift = float2(dot(Kx, B*WaveOmega*S), dot(Ky, B*WaveOmega*S));
        XX = 1 - dot(B*S, Kx*Kx);
        XY = -dot(B*S, Kx*Ky);
        YY = 1 - dot(B*S, Ky*Ky);
    }
    float2 Residual = U + Offset - Target;
    if (dot(Residual, Residual) <= 1e-8)
    {
        float Det = max(XX*YY - XY*XY, 1e-8);
        float2 G = float2(YY*Grad.x - XY*Grad.y, XX*Grad.y - XY*Grad.x) / Det;
        Grad = G;
        Speed = Speed - dot(G, Drift);
        Solved = true;
        break;
    }
    float Det = max(XX*YY - XY*XY, 1e-8);
    U -= float2(YY*Residual.x - XY*Residual.y, XX*Residual.y - XY*Residual.x) / Det;
}
// A residual miss after the available Newton iterations keeps the last
// Height, Speed and Grad. Zeroing those values punched shoreline holes
// where float residual sat just above 1e-8. Do not relax the tolerance.
float WaterZ = WaterOrigin.z + Height;
float DepthNow = WaterZ - TerrainZ;
"""

WPO = SOLVE + """
// Share the published lagoon surface at and seaward of the waterline.
// Inland of that join, drape onto the lifted beach. LiftCm only keeps the
// inland film from z-fighting the sand; it must not lift the connection.
// DrapeCm stays short so a wider coverage film can follow the beach.
float SurfaceBlend = smoothstep(-DrapeCm, 0.0, DepthNow);
float BeachZ = TerrainZ + LiftCm;
float TargetZ = lerp(BeachZ, WaterZ, SurfaceBlend);
return float3(0, 0, TargetZ - World.z);
"""

NORMAL = SOLVE + """
float SurfaceBlend = smoothstep(-DrapeCm, 0.0, DepthNow);
float3 WaterN = normalize(float3(-Grad.x, -Grad.y, 1));
float3 BeachN = normalize(VertexNormal);
return normalize(lerp(BeachN, WaterN, SurfaceBlend));
"""

WASH = SOLVE + """
// PixelDepth is the raw view depth. SceneTexture CustomDepth is ConvertFromDeviceZ,
// so compare both in the same linear space. Sand and the lagoon are not CustomDepth
// occluders: the wash sits on the beach, and those tests discarded the join.
float LinearPixelDepth = ConvertFromDeviceZ(ConvertToDeviceZ(PixelDepth));
float Occluded = (CustomDepth > 1.0 && LinearPixelDepth > CustomDepth + DepthBiasCm) ? 1.0 : 0.0;
if (DebugForce > 1.5)
{
    float2 DebugUV = (World.xy - ConnectRect.xy) * ConnectRect.zw;
    float DebugConnect = ConnectMask.SampleLevel(ConnectMaskSampler, DebugUV, 0).r;
    return float4(DebugConnect, DepthNow, 0, 1);
}
if (DebugForce > 0.5)
{
    return float4(1.0 - Occluded, 0, 1, 1);
}
// Keep a hard discard on the occluded pixel so the wash cannot show through
// the pier, rocks or boat. Nearby CustomDepth samples measure distance to
// that silhouette and fade only the immediate contact.
float OcclusionKeep = 1.0 - Occluded;
if (OcclusionKeep > 0.0 && OcclusionFadeCm > 0.01)
{
    float2 UV = GetDefaultSceneTextureUV(Parameters, PPI_CustomDepth);
    float2 Texel = GetSceneTextureBufferSize(PPI_CustomDepth).zw;
    float CmPerPx = max(0.5 * (length(ddx(World.xy)) + length(ddy(World.xy))), 0.05);
    float RadiusPx = clamp(OcclusionFadeCm / CmPerPx, 1.5, 6.0);
    float MinPx = RadiusPx;
    float2 Dirs[8] = {
        float2(1.0, 0.0), float2(-1.0, 0.0), float2(0.0, 1.0), float2(0.0, -1.0),
        float2(0.7071, 0.7071), float2(-0.7071, 0.7071),
        float2(0.7071, -0.7071), float2(-0.7071, -0.7071)
    };
    [unroll]
    for (int DirIndex = 0; DirIndex < 8; ++DirIndex)
    {
        float2 Dir = Dirs[DirIndex];
        [unroll]
        for (int Ring = 0; Ring < 3; ++Ring)
        {
            float DistPx = (Ring == 0) ? 1.0 : ((Ring == 1) ? (0.5 * RadiusPx) : RadiusPx);
            float2 SampleUV = ClampSceneTextureUV(UV + Dir * DistPx * Texel, PPI_CustomDepth);
            float SampleDepth = SceneTextureLookup(Parameters, SampleUV, PPI_CustomDepth, false).r;
            if (SampleDepth > 1.0 && LinearPixelDepth > SampleDepth + DepthBiasCm)
            {
                MinPx = min(MinPx, DistPx);
            }
        }
    }
    OcclusionKeep *= smoothstep(0.0, RadiusPx, MinPx);
}
if (TerrainZ > WaterOrigin.z + ShoreBandCm || TerrainZ < WaterOrigin.z - ShoreBandCm)
{
    return float4(0, DepthNow, 0, 1);
}
float Advancing = saturate(Speed / 18.0);
float Runup = RunupCm * Advancing;
float2 P = World.xy * 0.01;
float Noise = 0.58*sin(P.x*2.15 + P.y*1.37) + 0.42*sin(P.x*5.11 - P.y*3.62 + W0.w);
float Level = DepthNow + ShoreFilmCm + Runup + EdgeNoiseCm * Noise;
float Cover = smoothstep(-EdgeSoftCm, EdgeSoftCm, Level);
// Keep the wash through the waterline, then hand the surface back to the
// lagoon over a short overlap. The join uses the current published phase.
// SeawardBlendCm delays the lagoon handoff so the wash meets the shallow
// water instead of leaving a dry-looking sand seam. The fade window is
// wider than JoinEnd-JoinStart so the seaward edge does not print a hard
// contour. JoinStart/JoinEnd stay put.
float BlendCm = max(SeawardBlendCm, 0.0);
float BodySoftCm = max(JoinEndCm - JoinStartCm, 4.4) + 8.0;
float Body = smoothstep(JoinStartCm + BlendCm, JoinStartCm + BlendCm + BodySoftCm, DepthNow);
float Sheet = Cover * (1.0 - Body);
float Inland = saturate((-DepthNow) / max(ShoreFilmCm + Runup + EdgeSoftCm, 0.5));
// Separate inland-only feather. Cover still reaches zero at the same Level,
// so wash width and run-up stay put. The join (DepthNow >= 0) is unchanged.
float InlandFeather = 1.0;
if (InlandFeatherCm > 0.01 && DepthNow < 0.0)
{
    float InlandLimitCm = -(ShoreFilmCm + Runup + EdgeNoiseCm * Noise + max(EdgeSoftCm, 0.0));
    float FeatherCm = min(InlandFeatherCm, max(ShoreFilmCm + Runup, 0.5));
    InlandFeather = smoothstep(InlandLimitCm, InlandLimitCm + max(FeatherCm, 0.5), DepthNow);
}
// Visible wash needs candidate coverage and a lagoon-connected path.
float2 ConnectUV = (World.xy - ConnectRect.xy) * ConnectRect.zw;
float Connect = 1.0;
if (ConnectAmount > 0.001)
{
    float2 Texel = float2(ConnectRect.z, ConnectRect.w) * 10.0;
    float C0 = ConnectMask.SampleLevel(ConnectMaskSampler, ConnectUV, 0).r;
    float C1 = ConnectMask.SampleLevel(ConnectMaskSampler, ConnectUV + float2(Texel.x, 0), 0).r;
    float C2 = ConnectMask.SampleLevel(ConnectMaskSampler, ConnectUV - float2(Texel.x, 0), 0).r;
    float C3 = ConnectMask.SampleLevel(ConnectMaskSampler, ConnectUV + float2(0, Texel.y), 0).r;
    float C4 = ConnectMask.SampleLevel(ConnectMaskSampler, ConnectUV - float2(0, Texel.y), 0).r;
    Connect = 0.36 * C0 + 0.16 * (C1 + C2 + C3 + C4);
    // Keep a drained hole dry even when neighbouring taps are still wet.
    Connect = (C0 < 0.12) ? 0.0 : smoothstep(0.04, 0.70, Connect);
}
// Stay opaque enough at the join to continue the lagoon, then thin inland.
float Opacity = Sheet * lerp(MaxOpacity, MinOpacity, Inland * Inland) * OcclusionKeep * InlandFeather;
// Keep a thin film on sandy shallows so the wash meets the lagoon, then
// fade where the scene already reads as water. SeawardBlendCm is the
// depth window for that handoff. Delay the fade until the shallows are
// wet enough that a dry-sand seam would otherwise open.
float3 BehindJoin = max(SceneColour.rgb, 0);
float SandRB = BehindJoin.r - BehindJoin.b;
float SceneKeep = smoothstep(0.020, 0.062, SandRB);
if (DepthNow > 4.0)
{
    float JoinT = saturate((DepthNow - 4.0) / max(BlendCm, 0.5));
    Opacity *= lerp(1.0, 0.48, JoinT) * lerp(0.0, 1.0, SceneKeep);
}
Opacity *= lerp(1.0, Connect, saturate(ConnectAmount));
return float4(saturate(Opacity), DepthNow, Cover, InlandFeather);
"""

COLOUR = """
// Continue the lagoon over the sand with the same shallow-water composite:
// sand stays visible, red attenuates first, and the film thins inland.
// The join must reach the lagoon's shallow colour; a pale sand tint reads as
// a second ribbon in front of the darker lagoon edge.
// InlandFeather is 1 at the waterline and join, then falls toward the
// existing inland Cover limit so the pale leading edge loses contrast
// without widening the film.
float3 Behind = max(SceneColour.rgb, 0);
float ReachCm = ShoreFilmCm + RunupCm;
float Film = saturate((DepthNow + ReachCm) / max(ReachCm, 0.5));
// Film is 1 at and seaward of the waterline, so FilmPower only changes the
// inland optical path. Dry sand stays at Film 0. A covered pocket with
// lower Film keeps a little extra path so a wrap does not collapse into
// a turquoise outline around pale sand.
float PocketFill = saturate(Cover) * saturate(1.0 - Film);
// Covered interiors keep enough optical path that a wrap reads as shallow
// water instead of a turquoise outline around pale sand. Dry Cover stays 0.
float ColourFilm = saturate(Film + 0.52 * PocketFill);
float PathCm = pow(ColourFilm, max(FilmPower, 0.2)) * ShoreFilmCm * PathScale * saturate(InlandFeather);
// Near-waterline colour only. Coverage, opacity and the join fade stay put.
// ShoreColourAmount=0 restores the previous path. The boost follows the
// filled optical film so a covered pocket does not keep a darker rim.
float ShoreWeight = pow(saturate(ColourFilm), max(ShoreColourPower, 0.2));
if (DepthNow > 0.0)
{
    ShoreWeight *= 1.0 - saturate(DepthNow / max(JoinEndCm, 0.5));
}
PathCm *= 1.0 + max(ShoreColourAmount, 0.0) * ShoreWeight * saturate(InlandFeather);
// Independent colour lift. PathScale and ShoreColour stay at their baseline
// values. WashLighten/WashSat soften the wash sheet, including the
// waterline rim, so interiors and rims lighten together.
float SheetBand = saturate(Cover);
float SeawardT = saturate(max(DepthNow, 0.0) / max(SeawardBlendCm, 0.5));
PathCm *= lerp(1.0, 0.70, saturate(WashLighten) * SheetBand * (1.0 - 0.35 * SeawardT));
float3 T = exp(-WaterExtinction.rgb * PathCm);
float3 Watery = Behind * T + BaseWaterColour.rgb * (1.0 - T);
float Luma = dot(Watery, float3(0.30, 0.59, 0.11));
Watery = lerp(Watery, float3(Luma, Luma, Luma), saturate(WashSat) * 0.40 * SheetBand);
Watery = lerp(Watery, Behind, saturate(WashLighten) * 0.16 * SheetBand);
// Mild seaward blend toward the scene so the join meets the lagoon without
// thinning the optical path into a hard high-film oval.
Watery = lerp(Watery, Behind, SeawardT * 0.28);
float Deep = saturate(max(DepthNow, 0.0) / 6.0);
float3 Multiply = lerp(WashMultiply.rgb, DeepMultiply.rgb, Deep);
return Watery * Multiply;
"""


def custom(mat, name, code, size, x, y, **pins):
    expr = node(mat, ue.MaterialExpressionCustom, x, y, description=name, code=code,
                output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
    for pin, source in pins.items():
        materials.add_custom_input(expr, pin)
        connect(source, expr, pin)
    return expr


def scalar(mat, name, value, x, y):
    return node(mat, ue.MaterialExpressionScalarParameter, x, y,
                parameter_name=name, default_value=value)


def vector(mat, name, color, x, y):
    return node(mat, ue.MaterialExpressionVectorParameter, x, y,
                parameter_name=name, default_value=ue.LinearColor(*color))


def rgba_param(mat, name, x, y):
    param = vector(mat, name, (0, 0, 0, 0), x, y)
    rgba = node(mat, ue.MaterialExpressionAppendVector, x + 400, y)
    connect(param, rgba, "A")
    check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
    return rgba


def wave_inputs(mat):
    inputs = {
        "WorldPos": node(mat, ue.MaterialExpressionWorldPosition, -2100, -80),
        "PixelDepth": node(mat, ue.MaterialExpressionPixelDepth, -2100, 40),
        "CustomDepth": node(mat, ue.MaterialExpressionSceneTexture, -2100, 140,
                            scene_texture_id=ue.SceneTextureId.PPI_CUSTOM_DEPTH),
        "SceneColour": node(mat, ue.MaterialExpressionSceneColor, -2100, 220),
        "DepthBiasCm": scalar(mat, "DepthBiasCm", 0.6, -2500, 280),
        "OcclusionFadeCm": scalar(mat, "OcclusionFadeCm", 14.0, -2500, 340),
        "WaterOrigin": rgba_param(mat, "WaterOrigin", -2900, -80),
        "WaveShape": rgba_param(mat, "WaveShape", -2900, 80),
        "WaveOmega": rgba_param(mat, "WaveOmega", -2900, 240),
        "LiftCm": scalar(mat, "LiftCm", wash_mesh.LIFT_M * 100.0, -2500, 520),
        "DrapeCm": scalar(mat, "DrapeCm", 5.5, -2500, 580),
        "ShoreFilmCm": scalar(mat, "ShoreFilmCm", 16.0, -2500, 640),
        "RunupCm": scalar(mat, "RunupCm", 4.0, -2500, 760),
        "EdgeSoftCm": scalar(mat, "EdgeSoftCm", 7.0, -2500, 1000),
        "InlandFeatherCm": scalar(mat, "InlandFeatherCm", 16.0, -2500, 1060),
        "EdgeNoiseCm": scalar(mat, "EdgeNoiseCm", 1.6, -2500, 1120),
        "JoinStartCm": scalar(mat, "JoinStartCm", 0.0, -2500, 1240),
        "JoinEndCm": scalar(mat, "JoinEndCm", 4.4, -2500, 1360),
        "SeawardBlendCm": scalar(mat, "SeawardBlendCm", 36.0, -2500, 1420),
        "ConnectAmount": scalar(mat, "ConnectAmount", 1.0, -2500, 1540),
        "WashLighten": scalar(mat, "WashLighten", 0.42, -2500, 2320),
        "WashSat": scalar(mat, "WashSat", 0.55, -2500, 2380),
        "MinOpacity": scalar(mat, "MinOpacity", 0.08, -2500, 1480),
        "MaxOpacity": scalar(mat, "MaxOpacity", 0.90, -2500, 1600),
        "ShoreBandCm": scalar(mat, "ShoreBandCm", 100.0, -2500, 1840),
        "DebugForce": scalar(mat, "DebugForce", 0.0, -2500, 1960),
        "PathScale": scalar(mat, "PathScale", 13.5, -2500, 2080),
        "FilmPower": scalar(mat, "FilmPower", 0.75, -2500, 2140),
        "ShoreColourAmount": scalar(mat, "ShoreColourAmount", 0.90, -2500, 2200),
        "ShoreColourPower": scalar(mat, "ShoreColourPower", 1.35, -2500, 2260),
        "ConnectRect": rgba_param(mat, "ConnectRect", -2900, 400),
    }
    connect_tex = node(mat, ue.MaterialExpressionTextureObjectParameter, -2500, 1660,
                       parameter_name="ConnectMask")
    white = ue.EditorAssetLibrary.load_asset("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture")
    if white:
        connect_tex.set_editor_property("texture", white)
    try:
        connect_tex.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    except Exception:
        pass
    inputs["ConnectMask"] = connect_tex
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        inputs[f"W{i}"] = rgba_param(mat, name, -3300, -80 + i * 160)
    return inputs


def wash_material(existing=None):
    # Single Layer Water replaces scene depth, then translucency tests against
    # that water depth. The wash sits on the sand, so a normal translucent
    # sheet is discarded under the lagoon. Disable the hardware depth test and
    # hide the wash where CustomDepth from rocks, grass, pines, the pier or
    # the boat is closer than the sheet. Sand and the lagoon are not occluders.
    # A short CustomDepth neighbourhood fade softens that contact.
    if existing is None:
        mat = lab.new_asset("M_Wash", ue.Material, ue.MaterialFactoryNew())
    else:
        mat = existing
        materials.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("disable_depth_test", True)
    # Unlit: the wash tints the already lit scene instead of painting a second sheet.
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("translucency_lighting_mode",
                            ue.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    mat.set_editor_property("max_world_position_offset_displacement", 80.0)
    inputs = wave_inputs(mat)
    custom_depth = inputs["CustomDepth"]
    depth_r = node(mat, ue.MaterialExpressionComponentMask, -1700, 140, r=True, g=False, b=False, a=False)
    connect(custom_depth, depth_r, "")
    inputs["CustomDepth"] = depth_r
    scene_rgb = node(mat, ue.MaterialExpressionComponentMask, -1700, 220, r=True, g=True, b=True, a=False)
    connect(inputs["SceneColour"], scene_rgb, "")
    inputs["SceneColour"] = scene_rgb
    rest = node(mat, ue.MaterialExpressionPreSkinnedPosition, -2100, -280)
    rest_pixel = node(mat, ue.MaterialExpressionVertexInterpolator, -1700, -280)
    connect(rest, rest_pixel, materials.get_material_expression_input_names(rest_pixel)[0])
    pixel_only = ("WorldPos", "PixelDepth", "CustomDepth", "SceneColour",
                  "DepthBiasCm", "OcclusionFadeCm", "EdgeSoftCm", "InlandFeatherCm",
                  "EdgeNoiseCm",
                  "JoinStartCm", "JoinEndCm", "MinOpacity",
                  "MaxOpacity", "ShoreBandCm", "DebugForce",
                  "RunupCm", "PathScale", "FilmPower",
                  "ShoreColourAmount", "ShoreColourPower",
                  "SeawardBlendCm", "ConnectAmount", "WashLighten", "WashSat",
                  "ConnectMask", "ConnectRect")
    vertex_inputs = {key: inputs[key] for key in inputs if key not in pixel_only}
    vertex_inputs["WorldPos"] = rest
    wpo = custom(mat, "Wash lagoon-to-beach drape", WPO, 3, -1500, -220, **vertex_inputs)
    check(materials.connect_material_property(wpo, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "wash drape")
    pixel_inputs = dict(inputs)
    pixel_inputs["WorldPos"] = rest_pixel
    normal_skip = ("PixelDepth", "CustomDepth", "SceneColour", "DepthBiasCm", "OcclusionFadeCm",
                   "EdgeSoftCm", "InlandFeatherCm", "EdgeNoiseCm",
                   "JoinStartCm", "JoinEndCm", "MinOpacity", "MaxOpacity", "ShoreBandCm",
                   "DebugForce", "RunupCm", "PathScale", "FilmPower",
                   "ShoreColourAmount", "ShoreColourPower",
                   "SeawardBlendCm", "ConnectAmount", "WashLighten", "WashSat",
                   "ConnectMask", "ConnectRect")
    normal = custom(mat, "Wash join normal", NORMAL, 3, -1500, -400,
                    VertexNormal=node(mat, ue.MaterialExpressionVertexNormalWS, -2100, -200),
                    **{key: pixel_inputs[key] for key in pixel_inputs if key not in normal_skip})
    check(materials.connect_material_property(normal, "", ue.MaterialProperty.MP_NORMAL), "wash normal")
    wash_skip = ("PathScale", "FilmPower", "DrapeCm",
                 "ShoreColourAmount", "ShoreColourPower", "WashLighten", "WashSat")
    state = custom(mat, "Shallow wash coverage", WASH, 4, -1500, 80,
                   **{key: pixel_inputs[key] for key in pixel_inputs if key not in wash_skip})
    opacity = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=True, g=False, b=False, a=False)
    depth = node(mat, ue.MaterialExpressionComponentMask, -1100, 140, r=False, g=True, b=False, a=False)
    cover = node(mat, ue.MaterialExpressionComponentMask, -1100, 240, r=False, g=False, b=True, a=False)
    feather = node(mat, ue.MaterialExpressionComponentMask, -1100, 300, r=False, g=False, b=False, a=True)
    connect(state, opacity, "")
    connect(state, depth, "")
    connect(state, cover, "")
    connect(state, feather, "")
    colour = custom(mat, "Lagoon wash composite", COLOUR, 3, -700, -40,
                    DepthNow=depth,
                    Cover=cover,
                    InlandFeather=feather,
                    SceneColour=scene_rgb,
                    ShoreFilmCm=inputs["ShoreFilmCm"],
                    RunupCm=inputs["RunupCm"],
                    PathScale=inputs["PathScale"],
                    FilmPower=inputs["FilmPower"],
                    ShoreColourAmount=inputs["ShoreColourAmount"],
                    ShoreColourPower=inputs["ShoreColourPower"],
                    WashLighten=inputs["WashLighten"],
                    WashSat=inputs["WashSat"],
                    JoinEndCm=inputs["JoinEndCm"],
                    SeawardBlendCm=inputs["SeawardBlendCm"],
                    WaterExtinction=vector(mat, "WaterExtinction", (0.006, 0.0026, 0.00175, 1), -1100, 360),
                    BaseWaterColour=vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 500),
                    WashMultiply=vector(mat, "WashMultiply", (1.0, 1.0, 1.0, 1), -1100, 640),
                    DeepMultiply=vector(mat, "DeepMultiply", (1.0, 1.0, 1.0, 1), -1100, 780))
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "wash opacity")
    check(materials.connect_material_property(colour, "", ue.MaterialProperty.MP_EMISSIVE_COLOR), "wash unlit colour")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def instance(name, parent):
    result = lab.new_asset(name, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(result, parent)
    materials.update_material_instance(result)
    return result


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new shallow wash")
    land = lab.coast_material()
    wash_mi = instance("MI_Wash", wash_material())
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = instance("MI_Lagoon", water_mat)

    shelf = None
    for name, shape, placements in lab.coast.scene(living=True, shoreline_detail=True):
        if name == "Shelf":
            shelf = shape
        mesh = lab.bake(name, shape, land)
        for label, point, yaw, scale in placements:
            actor = spawn(ue.StaticMeshActor, label, point, yaw)
            component = actor.static_mesh_component
            if name == "Boat":
                component.set_mobility(ue.ComponentMobility.MOVABLE)
            component.set_static_mesh(mesh)
            # Sand must not write CustomDepth. The wash sits on the beach, and
            # sand occlusion was cutting the sheet away from the lagoon join.
            component.set_render_custom_depth(name != "Shelf")
            actor.set_actor_scale3d(ue.Vector(*scale))

    check(shelf, "living shelf")
    band = wash_mesh.wash_band(shelf)
    if not wash_mesh.matches_shelf(band, shelf):
        raise RuntimeError("wash vertices drifted from the generated shelf")
    wash_asset = lab.bake("Wash", band, wash_mi)
    pad = ue.Vector(80, 80, 80)
    wash_asset.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
    ue.log(f"Wash mesh: {len(band.points)} verts, {len(band.triangles)} tris, "
           f"lift {wash_mesh.LIFT_M * 100:.1f} cm from the living shelf")

    def grid(cm):
        mesh = lab.bake(f"WaterGrid_{cm}", lab.coast.water_grid(cm), water)
        pad = ue.Vector(60, 60, 60)
        mesh.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
        return mesh

    profile = ue.LabWaveProfile()
    for slot, (a, length, period, direction, phase) in blue.PROFILE.items():
        wave = ue.LabWave()
        wave.set_editor_properties(dict(amplitude_cm=a, wavelength_m=length, period_seconds=period,
                                        direction_degrees=direction, phase_degrees=phase))
        profile.set_editor_property(slot, wave)
    fine, coarse = grid(25), grid(50)
    lagoon = spawn(ue.LagoonSurface, "Water | Blue lagoon", (0, 0, 0))
    lagoon.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse, profile=profile,
                                      horizontal_ratio=blue.RATIO))
    lagoon_mesh = lagoon.get_component_by_class(ue.StaticMeshComponent)
    lagoon_mesh.set_static_mesh(fine)
    # Lagoon CustomDepth would occlude the beach wash along the join.
    lagoon_mesh.set_render_custom_depth(False)
    lab.lighting()
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
        ("Crest", (-11, -9, 1.28), -9, 38, 48),
        ("Shore", (-1.8, -10.6, 2.9), -17, 46, 46),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    placed = lab.actors.get_all_level_actors()
    proxy, = [a for a in placed if a.get_actor_label() == "Boat proxy"]
    mesh = proxy.static_mesh_component.get_editor_property("static_mesh")
    check(mesh.get_path_name().startswith(ROOT + "/SM_Boat."), "independent boat mesh")
    boat = check(lab.actors.spawn_actor_from_class(
        ue.FloatingBoat, proxy.get_actor_location(), proxy.get_actor_rotation()), "floating boat")
    boat.set_actor_label("Boat | Moored sailboat")
    boat.set_actor_scale3d(proxy.get_actor_scale3d())
    boat.get_editor_property("visual").set_static_mesh(mesh)
    boat.get_editor_property("visual").set_render_custom_depth(True)
    boat.get_editor_property("buoyancy").set_editor_property("water", lagoon)
    check(lab.actors.destroy_actor(proxy), "remove static presentation")

    wash = spawn(ue.ShallowWash, "Wash | Shallow shoreline", (0, 0, 0))
    wash.wash_mesh.set_static_mesh(wash_asset)
    wash.wash_mesh.set_material(0, wash_mi)
    wash.set_editor_properties(dict(water=lagoon, wash_material=wash_mi))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "shallow wash content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "shallow wash map")
    ue.log(f"Shallow wash built: {LEVEL}")


def rebuild_material():
    """Replace M_Wash / MI_Wash in a populated official folder. Does not touch the map or v0.5."""
    lab.ROOT = ROOT
    mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_Wash"), "load M_Wash")
    wash_material(mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_Wash", False), "save M_Wash")
    mi = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_Wash"), "load MI_Wash")
    materials.set_material_instance_parent(mi, mat)
    materials.update_material_instance(mi)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "SeawardBlendCm", 36.0)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_Wash", False), "save MI_Wash")
    ue.log("Wash material rebuilt in place: /Game/WaterLab_v06A/M_Wash")


if __name__ == "__main__":
    if "-WashRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("WashRebuildMaterial") >= 0:
        rebuild_material()
    else:
        build()
