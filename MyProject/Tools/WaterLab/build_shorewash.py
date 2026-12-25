"""Generate the moving shoreline-transition experiment. Never load v0.5, v0.6A, front_v4 or v5."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import build_wash as wash_build
import wash as wash_mesh
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v06AShore"
LEVEL = ROOT + "/L_WaterLab_v06AShore"

# Soft wash around the analytical water-terrain intersection. DepthNow is
# the signed field; the zero contour is the moving waterline. Travelling
# Gerstner lobes are not the coverage driver.
SHORE_WASH = wash_build.SOLVE + """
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
float Retreating = saturate(-Speed / 18.0);
float Peak = saturate(1.0 - abs(Speed) / 22.0);
float2 P = World.xy * 0.01;
float Noise = 0.58*sin(P.x*2.15 + P.y*1.37) + 0.42*sin(P.x*5.11 - P.y*3.62 + W0.w);
float NoiseB = 0.55*sin(P.x*1.21 - P.y*1.83 + W1.w) + 0.45*sin(P.x*3.07 + P.y*2.44 + W2.w);
float Irreg = clamp(ShoreIrregularity, 0.0, 1.0);
float Jagged = Irreg * (0.62 * Noise + 0.38 * NoiseB);
float Width = max(ShoreWidthCm, 4.0);
float AdvanceLead = max(ShoreAdvanceCm, 0.0) * Advancing;
float RetreatScale = lerp(1.0, clamp(ShoreRetreat, 0.35, 1.0), Retreating);
// Advance lets the film lead the rising waterline. Retreat narrows the
// inland reach so the trailing edge follows DepthNow = 0 seaward.
float InlandWidth = Width * RetreatScale + AdvanceLead + EdgeNoiseCm * Jagged * 2.8;
float InnerSoft = max(ShoreInnerFalloffCm, 0.5);
float OuterSoft = max(ShoreOuterFalloffCm, 0.5);
// Sheet coverage: the moving DepthNow = 0 contour is the waterline.
// InlandWidth is a depth reach, so the film follows the beach on any heading.
float Cover = smoothstep(-(InlandWidth + InnerSoft), -(InlandWidth - InnerSoft * 0.55), DepthNow);
float BlendCm = max(SeawardBlendCm, 0.0);
float BodySoftCm = max(JoinEndCm - JoinStartCm, 4.4) + OuterSoft;
float Body = smoothstep(JoinStartCm + BlendCm, JoinStartCm + BlendCm + BodySoftCm, DepthNow);
float Band = Cover * (1.0 - Body);
// Local DepthNow slope cannot tell a pocket rim from the lagoon shore.
// March seaward along the depth gradient: a lagoon stays wet, a pocket
// returns to dry sand. Terrain at the offset is estimated from rest slope.
float2 Dx = ddx(World.xy);
float2 Dy = ddy(World.xy);
float Det = Dx.x * Dy.y - Dx.y * Dy.x;
float InvDet = 1.0 / ((abs(Det) < 1e-5) ? 1e-5 : Det);
float2 DepthGrad = float2((ddx(DepthNow) * Dy.y - ddy(DepthNow) * Dx.y) * InvDet,
                          (Dx.x * ddy(DepthNow) - Dy.x * ddx(DepthNow)) * InvDet);
float2 TerrGrad = float2((ddx(TerrainZ) * Dy.y - ddy(TerrainZ) * Dx.y) * InvDet,
                         (Dx.x * ddy(TerrainZ) - Dy.x * ddx(TerrainZ)) * InvDet);
float GradLen = length(DepthGrad);
float2 Seaward = (GradLen > 1e-4) ? (DepthGrad / GradLen) : float2(1.0, 0.0);
float WetRun = (DepthNow > 2.0) ? 40.0 : 0.0;
float DryAfterWet = 0.0;
bool SeenWet = DepthNow > 2.0;
[unroll]
for (int Step = 1; Step <= 8; ++Step)
{
    float DistCm = 40.0 * Step;
    float2 Off = Seaward * DistCm;
    float2 SampleXY = World.xy + Off;
    float2 DeltaOff = SampleXY - WaterOrigin.xy;
    float YawOff = radians(WaterOrigin.w);
    float CyOff = cos(-YawOff), SyOff = sin(-YawOff);
    float2 UOff = float2(DeltaOff.x * CyOff - DeltaOff.y * SyOff,
                         DeltaOff.x * SyOff + DeltaOff.y * CyOff);
    float4 AngleOff = UOff.x * Kx + UOff.y * Ky + PhaseNow;
    float4 SOff = sin(AngleOff);
    float HeightOff = dot(Amp, SOff + WaveShape.y * (2.0 * SOff * SOff - 1.0));
    float DepthOff = (WaterOrigin.z + HeightOff) - (TerrainZ + dot(TerrGrad, Off));
    if (DryAfterWet < 0.5)
    {
        if (DepthOff > 2.0)
        {
            SeenWet = true;
            WetRun += 40.0;
        }
        else if (SeenWet)
        {
            DryAfterWet = 1.0;
        }
    }
}
float Persist = 1.0;
if (DepthNow < 16.0)
{
    Persist = (DryAfterWet > 0.5) ? 0.10 : smoothstep(60.0, 150.0, WetRun);
    if (GradLen <= 1e-4 && DepthNow < 4.0)
    {
        Persist *= 0.20;
    }
}
// Wave run-up on rest-dry beach must not be punched by the seaward
// march. Rest-wet shallows can be either lagoon or an inland pocket.
float RestDepth = WaterOrigin.z - TerrainZ;
float NeedPersist = smoothstep(1.0, 5.0, RestDepth) * (1.0 - smoothstep(28.0, 48.0, RestDepth));
Band *= lerp(1.0, Persist, NeedPersist);
float Centre = 1.0 - saturate(abs(DepthNow) / max(InlandWidth * 0.95, 1.0));
float PeakGain = lerp(1.0, 1.10, Peak * Centre);
if (DebugForce > 1.5)
{
    return float4(Band, DepthNow, Persist, 1);
}
float Inland = saturate((-DepthNow) / max(InlandWidth + InnerSoft, 0.5));
float InlandFeather = 1.0;
if (InlandFeatherCm > 0.01 && DepthNow < 0.0)
{
    float InlandLimitCm = -(InlandWidth + max(InnerSoft, 0.0));
    float FeatherCm = min(InlandFeatherCm * lerp(1.20, 1.0, 1.0 - Retreating), max(InlandWidth, 0.5));
    InlandFeather = smoothstep(InlandLimitCm, InlandLimitCm + max(FeatherCm, 0.5), DepthNow);
}
// Keep a translucent sheet through the shallows. The waterline stays a
// little stronger, but opacity must not collapse into a contour stroke.
float Film = lerp(max(MinOpacity, 0.38), 1.0, 1.0 - Inland * Inland);
Film = lerp(Film, 1.0, Centre * 0.28);
float Opacity = Band * max(ShoreOpacity, 0.0) * Film * PeakGain;
Opacity *= OcclusionKeep * InlandFeather;
float3 BehindJoin = max(SceneColour.rgb, 0);
float SandRB = BehindJoin.r - BehindJoin.b;
float SceneKeep = smoothstep(0.020, 0.062, SandRB);
if (DepthNow > 4.0)
{
    float JoinT = saturate((DepthNow - 4.0) / max(BlendCm, 0.5));
    Opacity *= lerp(1.0, 0.52, JoinT) * lerp(0.0, 1.0, SceneKeep);
}
return float4(saturate(Opacity), DepthNow, Cover, InlandFeather);
"""

SHORE_COLOUR = wash_build.COLOUR.replace(
    "return Watery * Multiply;",
    "return Watery * Multiply * ShoreColour.rgb;")


def shore_inputs(mat):
    inputs = wash_build.wave_inputs(mat)
    inputs.pop("ConnectMask", None)
    inputs.pop("ConnectRect", None)
    inputs.pop("ConnectAmount", None)
    inputs["ShoreFilmCm"].set_editor_property("default_value", 16.0)
    inputs["WashLighten"].set_editor_property("default_value", 0.34)
    inputs["WashSat"].set_editor_property("default_value", 0.36)
    inputs["MaxOpacity"].set_editor_property("default_value", 0.86)
    inputs["MinOpacity"].set_editor_property("default_value", 0.38)
    inputs["PathScale"].set_editor_property("default_value", 15.0)
    inputs["ShoreColourAmount"].set_editor_property("default_value", 0.38)
    inputs["ShoreWidthCm"] = wash_build.scalar(mat, "ShoreWidthCm", 24.0, -2500, 2480)
    inputs["ShoreOpacity"] = wash_build.scalar(mat, "ShoreOpacity", 0.82, -2500, 2540)
    inputs["ShoreInnerFalloffCm"] = wash_build.scalar(mat, "ShoreInnerFalloffCm", 14.0, -2500, 2600)
    inputs["ShoreOuterFalloffCm"] = wash_build.scalar(mat, "ShoreOuterFalloffCm", 18.0, -2500, 2660)
    inputs["ShoreIrregularity"] = wash_build.scalar(mat, "ShoreIrregularity", 0.42, -2500, 2720)
    inputs["ShoreAdvanceCm"] = wash_build.scalar(mat, "ShoreAdvanceCm", 8.0, -2500, 2780)
    inputs["ShoreRetreat"] = wash_build.scalar(mat, "ShoreRetreat", 0.58, -2500, 2840)
    inputs["ShoreColour"] = wash_build.vector(mat, "ShoreColour", (1.0, 1.0, 1.0, 1.0), -2500, 2900)
    return inputs


def wash_material(existing=None):
    if existing is None:
        mat = lab.new_asset("M_ShoreWash", ue.Material, ue.MaterialFactoryNew())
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
    inputs = shore_inputs(mat)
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
    extra = ("ShoreWidthCm", "ShoreOpacity", "ShoreInnerFalloffCm", "ShoreOuterFalloffCm",
             "ShoreIrregularity", "ShoreAdvanceCm", "ShoreRetreat", "ShoreColour")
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
    wpo = wash_build.custom(mat, "Shore wash lagoon-to-beach drape", wash_build.WPO, 3, -1500, -220,
                            **vertex_inputs)
    check(materials.connect_material_property(wpo, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "shore wash drape")
    pixel_inputs = dict(inputs)
    pixel_inputs["WorldPos"] = rest_pixel
    normal_skip = ("PixelDepth", "CustomDepth", "SceneColour", "DepthBiasCm", "OcclusionFadeCm",
                   "EdgeSoftCm", "InlandFeatherCm", "EdgeNoiseCm",
                   "JoinStartCm", "JoinEndCm", "MinOpacity", "MaxOpacity", "ShoreBandCm",
                   "DebugForce", "RunupCm", "PathScale", "FilmPower",
                   "ShoreColourAmount", "ShoreColourPower",
                   "SeawardBlendCm", "WashLighten", "WashSat") + extra
    normal = wash_build.custom(mat, "Shore wash join normal", wash_build.NORMAL, 3, -1500, -400,
                               VertexNormal=node(mat, ue.MaterialExpressionVertexNormalWS, -2100, -200),
                               **{key: pixel_inputs[key] for key in pixel_inputs if key not in normal_skip})
    check(materials.connect_material_property(normal, "", ue.MaterialProperty.MP_NORMAL), "shore wash normal")
    wash_skip = ("PathScale", "FilmPower", "DrapeCm",
                 "ShoreColourAmount", "ShoreColourPower", "WashLighten", "WashSat",
                 "ShoreColour")
    state = wash_build.custom(mat, "Moving shoreline wash coverage", SHORE_WASH, 4, -1500, 80,
                              **{key: pixel_inputs[key] for key in pixel_inputs if key not in wash_skip})
    opacity = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=True, g=False, b=False, a=False)
    depth = node(mat, ue.MaterialExpressionComponentMask, -1100, 140, r=False, g=True, b=False, a=False)
    cover = node(mat, ue.MaterialExpressionComponentMask, -1100, 240, r=False, g=False, b=True, a=False)
    feather = node(mat, ue.MaterialExpressionComponentMask, -1100, 300, r=False, g=False, b=False, a=True)
    connect(state, opacity, "")
    connect(state, depth, "")
    connect(state, cover, "")
    connect(state, feather, "")
    colour = wash_build.custom(mat, "Lagoon shoreline-wash composite", SHORE_COLOUR, 3, -700, -40,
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
                               ShoreColour=inputs["ShoreColour"],
                               WaterExtinction=wash_build.vector(mat, "WaterExtinction", (0.006, 0.0026, 0.00175, 1), -1100, 360),
                               BaseWaterColour=wash_build.vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 500),
                               WashMultiply=wash_build.vector(mat, "WashMultiply", (1.0, 1.0, 1.0, 1), -1100, 640),
                               DeepMultiply=wash_build.vector(mat, "DeepMultiply", (1.0, 1.0, 1.0, 1), -1100, 780))
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "shore wash opacity")
    check(materials.connect_material_property(colour, "", ue.MaterialProperty.MP_EMISSIVE_COLOR),
          "shore wash unlit colour")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def apply_defaults(mi):
    values = {
        "ShoreFilmCm": 16.0,
        "WashLighten": 0.34,
        "WashSat": 0.36,
        "MaxOpacity": 0.86,
        "MinOpacity": 0.38,
        "PathScale": 15.0,
        "ShoreColourAmount": 0.38,
        "ShoreWidthCm": 24.0,
        "ShoreOpacity": 0.82,
        "ShoreInnerFalloffCm": 14.0,
        "ShoreOuterFalloffCm": 18.0,
        "ShoreIrregularity": 0.42,
        "ShoreAdvanceCm": 8.0,
        "ShoreRetreat": 0.58,
    }
    for name, value in values.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, value)


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new shoreline wash")
    land = lab.coast_material()
    wash_mi = wash_build.instance("MI_ShoreWash", wash_material())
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
    ue.log(f"Shore wash mesh: {len(band.points)} verts, {len(band.triangles)} tris, "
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

    wash = spawn(ue.ShallowWash, "Wash | Moving shoreline", (0, 0, 0))
    wash.wash_mesh.set_static_mesh(wash_asset)
    wash.wash_mesh.set_material(0, wash_mi)
    wash.set_editor_properties(dict(water=lagoon, wash_material=wash_mi, enable_connect=False))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "shore wash content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "shore wash map")
    ue.log(f"Shore wash built: {LEVEL}")


def rebuild_material():
    """Replace M_ShoreWash / MI_ShoreWash only. Does not touch v0.5, v0.6A, front_v4 or v5."""
    lab.ROOT = ROOT
    mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_ShoreWash"), "load M_ShoreWash")
    wash_material(mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_ShoreWash", False), "save M_ShoreWash")
    mi = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_ShoreWash"), "load MI_ShoreWash")
    materials.set_material_instance_parent(mi, mat)
    materials.update_material_instance(mi)
    apply_defaults(mi)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_ShoreWash", False), "save MI_ShoreWash")
    ue.log("Shore wash material rebuilt in place: /Game/WaterLab_v06AShore/M_ShoreWash")


if __name__ == "__main__":
    if "-ShoreWashRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("ShoreWashRebuildMaterial") >= 0:
        rebuild_material()
    else:
        build()
