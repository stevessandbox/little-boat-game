"""Generate the v5 wave-front wash revision. Never load v0.5, v0.6A or front_v4."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import build_wash as wash_build
import wash as wash_mesh
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v06AFrontV5"
LEVEL = ROOT + "/L_WaterLab_v06AFrontV5"

# Localised fronts from the published Gerstner rest-space phase. The
# waterline band still comes from the inverse solve. No connectivity mask.
FRONT_WASH = wash_build.SOLVE + """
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
// Smooth phase weight: 1 advancing, 0 retreating. Speed stays the
// published Gerstner vertical motion; the lobe itself is not reversed.
float Phase = saturate(0.5 + Speed / 36.0);
float Peak = saturate(1.0 - abs(Speed) / 22.0);
float2 P = World.xy * 0.01;
float Noise = 0.58*sin(P.x*2.15 + P.y*1.37) + 0.42*sin(P.x*5.11 - P.y*3.62 + W0.w);
// Rest-space phases follow the solved Gerstner field, so fronts keep the
// published wave motion on any shoreline heading.
float4 Angle = U.x*Kx + U.y*Ky + PhaseNow;
float Warp = FrontVariation * (
    0.62*sin(P.x*1.37 + P.y*0.91 + W1.w) +
    0.38*sin(P.x*2.83 - P.y*1.74 + W2.w));
Angle += Warp;
float Width = max(FrontWidth, 0.35);
float SwellLobe = pow(saturate(0.5 + 0.5*sin(Angle.x)), Width);
float SecondLobe = pow(saturate(0.5 + 0.5*sin(Angle.y + 0.35)), Width * 0.82);
float CrossLobe = pow(saturate(0.5 + 0.5*sin(Angle.z)), max(Width * 0.70, 0.35));
float ChopLobe = 0.5 + 0.5*sin(Angle.w);
// Swell and secondary set the travelling front. Cross-wave phase breaks
// the shore-parallel crest into local patches. Chop and noise keep the
// outline from repeating as a uniform ribbon.
float Front = SwellLobe * (0.50 + 0.50 * SecondLobe);
Front *= (0.62 + 0.38 * CrossLobe);
Front *= saturate(0.88 + 0.12 * ChopLobe);
Front *= saturate(0.86 + 0.14 * Noise);
float Falloff = clamp(FrontFalloff, 0.08, 0.95);
float Envelope = smoothstep(0.0, Falloff, Front);
Envelope *= lerp(0.70, 1.0, smoothstep(Falloff * 0.30, 1.0, Front));
// FrontCentre lifts only the lobe core. FrontFalloff still owns the
// lateral ramp, so the sheet does not brighten as a uniform ribbon.
float Centre = smoothstep(Falloff * 0.38, 1.0, Front);
float CentreGain = lerp(1.0, max(FrontCentre, 1.0), Centre * lerp(0.78, 1.0, max(Advancing, Peak)));
Envelope *= CentreGain;
// Keep the film on the current beach corridor. DepthNow alone still lights
// shallow inland pockets on this winding shelf.
float ShoreCm = 100.0 * (11.0 + 2.6*sin(World.y * 0.0029) + 1.2*sin(World.y * 0.0062));
float InlandCm = World.x - ShoreCm;
float Corridor = 1.0 - smoothstep(InlandAllowCm, InlandAllowCm + 45.0, InlandCm);
if (DebugForce > 1.5)
{
    return float4(Envelope, DepthNow, Front, 1);
}
// Advance spreads a thicker film inland. Retreat thins that film and
// weights the existing lobe onto the current DepthNow = 0 contour, so
// the wash travels seaward with the waterline. The Gerstner lobe is
// not reversed, and retreat does not fill gaps between fronts.
float Trail = clamp(FrontTrail, 0.35, 1.0);
float FilmCm = lerp(ShoreFilmCm * Trail, ShoreFilmCm, Phase);
float Runup = RunupCm * Advancing;
float SoftCm = EdgeSoftCm * lerp(1.20, 1.0, Phase);
float Level = DepthNow + FilmCm + Runup + EdgeNoiseCm * Noise * max(FrontVariation, 0.15);
float Cover = smoothstep(-SoftCm, SoftCm, Level);
float BlendCm = max(SeawardBlendCm, 0.0);
float BodySoftCm = max(JoinEndCm - JoinStartCm, 4.4) + 8.0;
float Body = smoothstep(JoinStartCm + BlendCm, JoinStartCm + BlendCm + BodySoftCm, DepthNow);
float Sheet = Cover * (1.0 - Body);
float Inland = saturate((-DepthNow) / max(FilmCm + Runup + SoftCm, 0.5));
float InlandFeather = 1.0;
if (InlandFeatherCm > 0.01 && DepthNow < 0.0)
{
    float InlandLimitCm = -(FilmCm + Runup + EdgeNoiseCm * Noise * max(FrontVariation, 0.15) + max(SoftCm, 0.0));
    float FeatherCm = min(InlandFeatherCm * lerp(1.35, 1.0, Phase), max(FilmCm + Runup, 0.5));
    InlandFeather = smoothstep(InlandLimitCm, InlandLimitCm + max(FeatherCm, 0.5), DepthNow);
}
float Waterline = 1.0 - saturate(abs(DepthNow) / max(FilmCm + SoftCm, 1.0));
// Retreat keeps the same travelling lobe. Inland wash dims first; the
// remaining band stays on the receding waterline. Advance is unchanged.
float RetreatWeight = lerp(0.58, 1.12, Waterline);
Envelope *= lerp(1.0, RetreatWeight, Retreating);
float TrailKeep = 1.0;
if (DepthNow < 0.0)
{
    float InlandDist = -DepthNow;
    TrailKeep = 1.0 - smoothstep(FilmCm * 0.34, FilmCm + SoftCm, InlandDist);
    TrailKeep = lerp(1.0, TrailKeep, Retreating);
}
float Opacity = Sheet * Envelope * Corridor * FrontOpacity * TrailKeep;
Opacity *= lerp(MaxOpacity, max(MinOpacity, 0.22), Inland * Inland);
Opacity *= OcclusionKeep * InlandFeather;
// Centre floor stays local to the lobe, and on retreat it stays on the
// waterline so inland remnants cannot linger.
float FloorGate = lerp(1.0, Waterline, Retreating);
Opacity = max(Opacity, Centre * Cover * Corridor * FloorGate * 0.16 * FrontOpacity * OcclusionKeep);
float3 BehindJoin = max(SceneColour.rgb, 0);
float SandRB = BehindJoin.r - BehindJoin.b;
float SceneKeep = smoothstep(0.020, 0.062, SandRB);
if (DepthNow > 4.0)
{
    float JoinT = saturate((DepthNow - 4.0) / max(BlendCm, 0.5));
    Opacity *= lerp(1.0, 0.48, JoinT) * lerp(0.0, 1.0, SceneKeep);
}
return float4(saturate(Opacity), DepthNow, Cover, InlandFeather);
"""

FRONT_COLOUR = wash_build.COLOUR.replace(
    "return Watery * Multiply;",
    "return Watery * Multiply * FrontColour.rgb;")


def front_inputs(mat):
    inputs = wash_build.wave_inputs(mat)
    # The experiment does not sample the connectivity mask.
    inputs.pop("ConnectMask", None)
    inputs.pop("ConnectRect", None)
    inputs.pop("ConnectAmount", None)
    inputs["ShoreFilmCm"].set_editor_property("default_value", 14.0)
    inputs["WashLighten"].set_editor_property("default_value", 0.10)
    inputs["WashSat"].set_editor_property("default_value", 0.22)
    inputs["MaxOpacity"].set_editor_property("default_value", 1.0)
    inputs["PathScale"].set_editor_property("default_value", 20.0)
    inputs["FrontWidth"] = wash_build.scalar(mat, "FrontWidth", 0.90, -2500, 2480)
    inputs["FrontFalloff"] = wash_build.scalar(mat, "FrontFalloff", 0.82, -2500, 2540)
    inputs["FrontOpacity"] = wash_build.scalar(mat, "FrontOpacity", 1.0, -2500, 2600)
    inputs["FrontVariation"] = wash_build.scalar(mat, "FrontVariation", 0.42, -2500, 2660)
    inputs["FrontCentre"] = wash_build.scalar(mat, "FrontCentre", 1.25, -2500, 2840)
    inputs["FrontTrail"] = wash_build.scalar(mat, "FrontTrail", 0.70, -2500, 2900)
    inputs["InlandAllowCm"] = wash_build.scalar(mat, "InlandAllowCm", 110.0, -2500, 2780)
    inputs["FrontColour"] = wash_build.vector(mat, "FrontColour", (1.0, 1.0, 1.0, 1.0), -2500, 2720)
    return inputs


def wash_material(existing=None):
    if existing is None:
        mat = lab.new_asset("M_FrontWash", ue.Material, ue.MaterialFactoryNew())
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
    inputs = front_inputs(mat)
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
                  "SeawardBlendCm", "WashLighten", "WashSat",
                  "FrontWidth", "FrontFalloff", "FrontOpacity", "FrontVariation",
                  "FrontCentre", "FrontTrail", "FrontColour", "InlandAllowCm")
    vertex_inputs = {key: inputs[key] for key in inputs if key not in pixel_only}
    vertex_inputs["WorldPos"] = rest
    wpo = wash_build.custom(mat, "Front wash lagoon-to-beach drape", wash_build.WPO, 3, -1500, -220,
                            **vertex_inputs)
    check(materials.connect_material_property(wpo, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "front wash drape")
    pixel_inputs = dict(inputs)
    pixel_inputs["WorldPos"] = rest_pixel
    normal_skip = ("PixelDepth", "CustomDepth", "SceneColour", "DepthBiasCm", "OcclusionFadeCm",
                   "EdgeSoftCm", "InlandFeatherCm", "EdgeNoiseCm",
                   "JoinStartCm", "JoinEndCm", "MinOpacity", "MaxOpacity", "ShoreBandCm",
                   "DebugForce", "RunupCm", "PathScale", "FilmPower",
                   "ShoreColourAmount", "ShoreColourPower",
                   "SeawardBlendCm", "WashLighten", "WashSat",
                   "FrontWidth", "FrontFalloff", "FrontOpacity", "FrontVariation",
                   "FrontCentre", "FrontTrail", "FrontColour", "InlandAllowCm")
    normal = wash_build.custom(mat, "Front wash join normal", wash_build.NORMAL, 3, -1500, -400,
                               VertexNormal=node(mat, ue.MaterialExpressionVertexNormalWS, -2100, -200),
                               **{key: pixel_inputs[key] for key in pixel_inputs if key not in normal_skip})
    check(materials.connect_material_property(normal, "", ue.MaterialProperty.MP_NORMAL), "front wash normal")
    wash_skip = ("PathScale", "FilmPower", "DrapeCm",
                 "ShoreColourAmount", "ShoreColourPower", "WashLighten", "WashSat",
                 "FrontColour")
    state = wash_build.custom(mat, "Wave-front wash coverage", FRONT_WASH, 4, -1500, 80,
                              **{key: pixel_inputs[key] for key in pixel_inputs if key not in wash_skip})
    opacity = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=True, g=False, b=False, a=False)
    depth = node(mat, ue.MaterialExpressionComponentMask, -1100, 140, r=False, g=True, b=False, a=False)
    cover = node(mat, ue.MaterialExpressionComponentMask, -1100, 240, r=False, g=False, b=True, a=False)
    feather = node(mat, ue.MaterialExpressionComponentMask, -1100, 300, r=False, g=False, b=False, a=True)
    connect(state, opacity, "")
    connect(state, depth, "")
    connect(state, cover, "")
    connect(state, feather, "")
    colour = wash_build.custom(mat, "Lagoon front-wash composite", FRONT_COLOUR, 3, -700, -40,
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
                               FrontColour=inputs["FrontColour"],
                               WaterExtinction=wash_build.vector(mat, "WaterExtinction", (0.006, 0.0026, 0.00175, 1), -1100, 360),
                               BaseWaterColour=wash_build.vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 500),
                               WashMultiply=wash_build.vector(mat, "WashMultiply", (1.0, 1.0, 1.0, 1), -1100, 640),
                               DeepMultiply=wash_build.vector(mat, "DeepMultiply", (1.0, 1.0, 1.0, 1), -1100, 780))
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "front wash opacity")
    check(materials.connect_material_property(colour, "", ue.MaterialProperty.MP_EMISSIVE_COLOR),
          "front wash unlit colour")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new wave-front wash")
    land = lab.coast_material()
    wash_mi = wash_build.instance("MI_FrontWash", wash_material())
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
    ue.log(f"Front wash mesh: {len(band.points)} verts, {len(band.triangles)} tris, "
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

    wash = spawn(ue.ShallowWash, "Wash | Wave-front shoreline", (0, 0, 0))
    wash.wash_mesh.set_static_mesh(wash_asset)
    wash.wash_mesh.set_material(0, wash_mi)
    wash.set_editor_properties(dict(water=lagoon, wash_material=wash_mi, enable_connect=False))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "wave-front wash content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "wave-front wash map")
    ue.log(f"Wave-front wash built: {LEVEL}")


def rebuild_material():
    """Replace M_FrontWash / MI_FrontWash only. Does not touch v0.5, v0.6A or front_v4."""
    lab.ROOT = ROOT
    mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_FrontWash"), "load M_FrontWash")
    wash_material(mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_FrontWash", False), "save M_FrontWash")
    mi = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_FrontWash"), "load MI_FrontWash")
    materials.set_material_instance_parent(mi, mat)
    materials.update_material_instance(mi)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "ShoreFilmCm", 14.0)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "WashLighten", 0.10)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "WashSat", 0.22)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "MaxOpacity", 1.0)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "PathScale", 20.0)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "FrontWidth", 0.90)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "FrontFalloff", 0.82)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "FrontOpacity", 1.0)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "FrontVariation", 0.42)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "FrontCentre", 1.25)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "FrontTrail", 0.70)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "InlandAllowCm", 110.0)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_FrontWash", False), "save MI_FrontWash")
    ue.log("Front wash material rebuilt in place: /Game/WaterLab_v06AFrontV5/M_FrontWash")


if __name__ == "__main__":
    if "-FrontWashRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("FrontWashRebuildMaterial") >= 0:
        rebuild_material()
    else:
        build()
