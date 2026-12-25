"""Generate the original-waterline shoreline prototype. Never load protected maps."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import build_wash as wash_build
import wash as wash_mesh
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v06ALine"
LEVEL = ROOT + "/L_WaterLab_v06ALine"

# Contact film around the inverse-mapped lagoon waterline. DepthNow uses the
# same Gerstner solve as SampleWaterSurface. Rest-space height is not the
# rendered water surface. The lagoon remains the authority seaward of the join.
LINE_WASH = wash_build.SOLVE + """
float LinearPixelDepth = ConvertFromDeviceZ(ConvertToDeviceZ(PixelDepth));
float Occluded = (CustomDepth > 1.0 && LinearPixelDepth > CustomDepth + DepthBiasCm) ? 1.0 : 0.0;
if (DebugForce > 0.5 && DebugForce < 1.5)
{
    return float4(1.0 - Occluded, 0, 1, 1);
}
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
float Peak = saturate(1.0 - abs(Speed) / 22.0);
float2 P = World.xy * 0.01;
float Noise = 0.58*sin(P.x*2.15 + P.y*1.37) + 0.42*sin(P.x*5.11 - P.y*3.62 + W0.w);
float NoiseB = 0.55*sin(P.x*1.21 - P.y*1.83 + W1.w) + 0.45*sin(P.x*3.07 + P.y*2.44 + W2.w);
float Irreg = clamp(LineIrregularity, 0.0, 1.0);
float Jagged = Irreg * (0.62 * Noise + 0.38 * NoiseB);
float WaveVar = clamp(LineWaveVar, 0.0, 1.0) * (0.55 * Advancing + 0.25 * Peak);
float Width = max(LineWidthCm, 3.0) * (1.0 + 0.18 * WaveVar) + EdgeNoiseCm * Jagged * 2.2;
float InnerSoft = max(LineInnerFalloffCm, 0.5);
float OuterSoft = max(LineOuterFalloffCm, 0.5);
// Inland film follows DepthNow = 0. The seaward fade returns the surface
// to the lagoon so this sheet does not become a second body of water.
float InlandCover = smoothstep(-(Width + InnerSoft), -(0.20 * Width), DepthNow);
float SeawardCover = 1.0 - smoothstep(JoinStartCm, JoinStartCm + OuterSoft + 4.0, DepthNow);
float Cover = InlandCover * SeawardCover;
float BlendCm = max(SeawardBlendCm, 0.0);
float BodySoftCm = max(JoinEndCm - JoinStartCm, 4.4) + OuterSoft;
float Body = smoothstep(JoinStartCm + BlendCm, JoinStartCm + BlendCm + BodySoftCm, DepthNow);
float Band = Cover * (1.0 - Body);
if (DebugForce > 1.5)
{
    return float4(Band, DepthNow, Cover, 1);
}
float Inland = saturate((-DepthNow) / max(Width + InnerSoft, 0.5));
float InlandFeather = 1.0;
if (InlandFeatherCm > 0.01 && DepthNow < 0.0)
{
    float InlandLimitCm = -(Width + max(InnerSoft, 0.0));
    float FeatherCm = min(InlandFeatherCm, max(Width, 0.5));
    InlandFeather = smoothstep(InlandLimitCm, InlandLimitCm + max(FeatherCm, 0.5), DepthNow);
}
float Film = lerp(max(MinOpacity, 0.10), 1.0, 1.0 - Inland * Inland);
float Opacity = Band * max(LineOpacity, 0.0) * Film * lerp(1.0, 1.05, WaveVar);
Opacity *= OcclusionKeep * InlandFeather;
float3 BehindJoin = max(SceneColour.rgb, 0);
float SandRB = BehindJoin.r - BehindJoin.b;
float SceneKeep = smoothstep(0.018, 0.058, SandRB);
Opacity *= lerp(0.35, 1.0, SceneKeep);
if (DepthNow > 2.0)
{
    float JoinT = saturate((DepthNow - 2.0) / max(BlendCm, 0.5));
    Opacity *= lerp(1.0, 0.18, JoinT);
}
return float4(saturate(Opacity), DepthNow, Cover, InlandFeather);
"""

LINE_COLOUR = """
// Match the lagoon shallows. A pale grey composite reads as a second ribbon.
float3 Behind = max(SceneColour.rgb, 0);
float ReachCm = max(ShoreFilmCm, 4.0);
float Film = saturate((DepthNow + ReachCm) / ReachCm);
float PathCm = pow(Film, 0.80) * ShoreFilmCm * PathScale * saturate(InlandFeather);
PathCm *= 1.0 + max(ShoreColourAmount, 0.0) * saturate(Cover);
float3 T = exp(-WaterExtinction.rgb * PathCm);
float3 Watery = Behind * T + BaseWaterColour.rgb * (1.0 - T);
float Luma = dot(Watery, float3(0.30, 0.59, 0.11));
Watery = lerp(Watery, float3(Luma, Luma, Luma), saturate(WashSat) * 0.18 * saturate(Cover));
Watery = lerp(Watery, Behind, saturate(WashLighten) * 0.10 * saturate(Cover));
float SeawardT = saturate(max(DepthNow, 0.0) / max(SeawardBlendCm, 0.5));
Watery = lerp(Watery, Behind, SeawardT * 0.35);
return Watery * LineColour.rgb;
"""


def line_inputs(mat):
    inputs = wash_build.wave_inputs(mat)
    inputs.pop("ConnectMask", None)
    inputs.pop("ConnectRect", None)
    inputs.pop("ConnectAmount", None)
    inputs["ShoreFilmCm"].set_editor_property("default_value", 14.0)
    inputs["WashLighten"].set_editor_property("default_value", 0.28)
    inputs["WashSat"].set_editor_property("default_value", 0.18)
    inputs["MaxOpacity"].set_editor_property("default_value", 0.55)
    inputs["MinOpacity"].set_editor_property("default_value", 0.10)
    inputs["PathScale"].set_editor_property("default_value", 16.0)
    inputs["ShoreColourAmount"].set_editor_property("default_value", 0.42)
    inputs["LineWidthCm"] = wash_build.scalar(mat, "LineWidthCm", 18.0, -2500, 2480)
    inputs["LineOpacity"] = wash_build.scalar(mat, "LineOpacity", 0.46, -2500, 2540)
    inputs["LineInnerFalloffCm"] = wash_build.scalar(mat, "LineInnerFalloffCm", 14.0, -2500, 2600)
    inputs["LineOuterFalloffCm"] = wash_build.scalar(mat, "LineOuterFalloffCm", 12.0, -2500, 2660)
    inputs["LineIrregularity"] = wash_build.scalar(mat, "LineIrregularity", 0.44, -2500, 2720)
    inputs["LineWaveVar"] = wash_build.scalar(mat, "LineWaveVar", 0.28, -2500, 2780)
    inputs["LineColour"] = wash_build.vector(mat, "LineColour", (1.0, 1.0, 1.0, 1.0), -2500, 2840)
    return inputs


def wash_material(existing=None):
    if existing is None:
        mat = lab.new_asset("M_LineWash", ue.Material, ue.MaterialFactoryNew())
    else:
        mat = existing
        materials.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("disable_depth_test", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("translucency_lighting_mode",
                            ue.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    mat.set_editor_property("max_world_position_offset_displacement", 80.0)
    inputs = line_inputs(mat)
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
    extra = ("LineWidthCm", "LineOpacity", "LineInnerFalloffCm", "LineOuterFalloffCm",
             "LineIrregularity", "LineWaveVar", "LineColour")
    pixel_only = ("WorldPos", "PixelDepth", "CustomDepth", "SceneColour",
                  "DepthBiasCm", "OcclusionFadeCm", "EdgeSoftCm", "InlandFeatherCm",
                  "EdgeNoiseCm",
                  "JoinStartCm", "JoinEndCm", "MinOpacity",
                  "MaxOpacity", "ShoreBandCm", "DebugForce",
                  "RunupCm", "PathScale", "FilmPower",
                  "ShoreColourAmount", "ShoreColourPower",
                  "SeawardBlendCm", "WashLighten", "WashSat") + extra
    vertex_inputs = {key: inputs[key] for key in inputs if key not in pixel_only}
    vertex_inputs["WorldPos"] = rest
    wpo = wash_build.custom(mat, "Line wash lagoon-to-beach drape", wash_build.WPO, 3, -1500, -220,
                            **vertex_inputs)
    check(materials.connect_material_property(wpo, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "line wash drape")
    pixel_inputs = dict(inputs)
    pixel_inputs["WorldPos"] = rest_pixel
    normal_skip = ("PixelDepth", "CustomDepth", "SceneColour", "DepthBiasCm", "OcclusionFadeCm",
                   "EdgeSoftCm", "InlandFeatherCm", "EdgeNoiseCm",
                   "JoinStartCm", "JoinEndCm", "MinOpacity", "MaxOpacity", "ShoreBandCm",
                   "DebugForce", "RunupCm", "PathScale", "FilmPower",
                   "ShoreColourAmount", "ShoreColourPower",
                   "SeawardBlendCm", "WashLighten", "WashSat") + extra
    normal = wash_build.custom(mat, "Line wash join normal", wash_build.NORMAL, 3, -1500, -400,
                               VertexNormal=node(mat, ue.MaterialExpressionVertexNormalWS, -2100, -200),
                               **{key: pixel_inputs[key] for key in pixel_inputs if key not in normal_skip})
    check(materials.connect_material_property(normal, "", ue.MaterialProperty.MP_NORMAL), "line wash normal")
    wash_skip = ("PathScale", "FilmPower", "DrapeCm",
                 "ShoreColourAmount", "ShoreColourPower", "WashLighten", "WashSat",
                 "LineColour")
    state = wash_build.custom(mat, "Original waterline contact coverage", LINE_WASH, 4, -1500, 80,
                              **{key: pixel_inputs[key] for key in pixel_inputs if key not in wash_skip})
    opacity = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=True, g=False, b=False, a=False)
    depth = node(mat, ue.MaterialExpressionComponentMask, -1100, 140, r=False, g=True, b=False, a=False)
    cover = node(mat, ue.MaterialExpressionComponentMask, -1100, 240, r=False, g=False, b=True, a=False)
    feather = node(mat, ue.MaterialExpressionComponentMask, -1100, 300, r=False, g=False, b=False, a=True)
    connect(state, opacity, "")
    connect(state, depth, "")
    connect(state, cover, "")
    connect(state, feather, "")
    colour = wash_build.custom(mat, "Lagoon waterline-contact composite", LINE_COLOUR, 3, -700, -40,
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
                               LineColour=inputs["LineColour"],
                               WaterExtinction=wash_build.vector(mat, "WaterExtinction", (0.006, 0.0026, 0.00175, 1), -1100, 360),
                               BaseWaterColour=wash_build.vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 500),
                               WashMultiply=wash_build.vector(mat, "WashMultiply", (1.0, 1.0, 1.0, 1), -1100, 640),
                               DeepMultiply=wash_build.vector(mat, "DeepMultiply", (1.0, 1.0, 1.0, 1), -1100, 780))
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "line wash opacity")
    check(materials.connect_material_property(colour, "", ue.MaterialProperty.MP_EMISSIVE_COLOR),
          "line wash unlit colour")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def apply_defaults(mi):
    values = {
        "ShoreFilmCm": 14.0,
        "WashLighten": 0.28,
        "WashSat": 0.18,
        "MaxOpacity": 0.55,
        "MinOpacity": 0.10,
        "PathScale": 16.0,
        "ShoreColourAmount": 0.42,
        "LineWidthCm": 18.0,
        "LineOpacity": 0.46,
        "LineInnerFalloffCm": 14.0,
        "LineOuterFalloffCm": 12.0,
        "LineIrregularity": 0.44,
        "LineWaveVar": 0.28,
    }
    for name, value in values.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, value)


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new original-waterline wash")
    land = lab.coast_material()
    wash_mi = wash_build.instance("MI_LineWash", wash_material())
    apply_defaults(wash_mi)
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = wash_build.instance("MI_Lagoon", water_mat)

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
            component.set_render_custom_depth(name != "Shelf")
            actor.set_actor_scale3d(ue.Vector(*scale))

    check(shelf, "living shelf")
    band = wash_mesh.wash_band(shelf)
    if not wash_mesh.matches_shelf(band, shelf):
        raise RuntimeError("wash vertices drifted from the generated shelf")
    wash_asset = lab.bake("Wash", band, wash_mi)
    pad = ue.Vector(80, 80, 80)
    wash_asset.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
    ue.log(f"Line wash mesh: {len(band.points)} verts, {len(band.triangles)} tris, "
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

    wash = spawn(ue.ShallowWash, "Wash | Original waterline", (0, 0, 0))
    wash.wash_mesh.set_static_mesh(wash_asset)
    wash.wash_mesh.set_material(0, wash_mi)
    wash.set_editor_properties(dict(water=lagoon, wash_material=wash_mi, enable_connect=False))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "line wash content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "line wash map")
    ue.log(f"Line wash built: {LEVEL}")


def rebuild_material():
    """Replace M_LineWash / MI_LineWash only. Does not touch protected maps."""
    lab.ROOT = ROOT
    mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_LineWash"), "load M_LineWash")
    wash_material(mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_LineWash", False), "save M_LineWash")
    mi = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_LineWash"), "load MI_LineWash")
    materials.set_material_instance_parent(mi, mat)
    materials.update_material_instance(mi)
    apply_defaults(mi)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_LineWash", False), "save MI_LineWash")
    ue.log("Line wash material rebuilt in place: /Game/WaterLab_v06ALine/M_LineWash")


if __name__ == "__main__":
    if "-LineWashRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("LineWashRebuildMaterial") >= 0:
        rebuild_material()
    else:
        build()
