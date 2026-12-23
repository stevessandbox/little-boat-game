"""Build the independent v0.3.2 blue lagoon, using the unchanged v0.3.1 solver."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_lab as lab
import build_lagoon as lagoon
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v032"
LEVEL = ROOT + "/L_WaterLab_v032"

# Actor profile and the material both consume these through ALagoonSurface.Publish().
# Amplitude cm, wavelength m, period s, direction degrees, phase degrees.
PROFILE = {
    "swell": (19, 10.8, 2.75, 14, 0),
    "secondary": (10.5, 7.4, 2.23, -18, 73),
    "cross_wave": (5.5, 5.4, 1.86, 64, 157),
    "chop": (2.5, 3.6, 1.51, -54, 241),
}
RATIO = 1.30

# Vertex-only. Signed height and convergence are independent of camera, sunlight
# and shading normals. Flat water produces neither a crest nor foam.
ACTIVITY = lagoon.PHASE + """
float height = dot(a, s + Shape.y*(2*s*s - 1));
float4 ka = a*sqrt(kx*kx + ky*ky);
float convergence = dot(ka, s);
float xx = 1-dot(b*s,kx*kx), xy = -dot(b*s,kx*ky), yy = 1-dot(b*s,ky*ky);
float compression = 1 - (xx*yy - xy*xy);
return float3(height, convergence, compression);
"""

# Retain the exact travelling packets, but give the two scales separate weights.
def ripple_code():
    body, separator, _ = lagoon.RIPPLES.partition("return normalize(float3(Strength*")
    if not separator:
        raise ValueError("Review v0.3.1 ripple packet outputs before regenerating")
    return body + """
float faceOn = smoothstep(.08,.80,abs(ToEye.z));
float broadWeight = lerp(.28,1.,faceOn);
float fineWeight = lerp(.11,1.,faceOn);
float2 detail = broadWeight*slope + fineWeight*FineStrength*gust*chop;
return normalize(float3(Strength*detail - Field.xy, 1));
"""


# A blue crest rolls across the face even when the optional foam layer is off.
# Threshold selects only strong constructive interference, not bright reflections.
MASKS = """
float lift = smoothstep(3.,25.,Activity.x);
float energy = saturate(.65*Activity.y/.29 + .35*Activity.z/.36);
float crest = lift * smoothstep(.08,.82,energy);
float cutoff = saturate(Threshold);
float active = lift * smoothstep(cutoff,cutoff+.13,energy);
float2 p = Field.zw;
float flecks = sin(dot(p,float2(9.1,5.3)) - 2.2*Seconds)
             + sin(dot(p,float2(-4.2,14.3)) - 2.8*Seconds)
             + .6*sin(dot(p,float2(17.3,-11.2)) + 1.3*Seconds);
float foam = active*smoothstep(-.7,1.1,flecks);
return float3(crest,active,foam);
"""

BLUE = """
float facing = clamp(dot(Field.xy,float2(.88,.47))*5.,-1.,1.);
float signedHeight = clamp(Activity.x/30.,-1.,1.);
float3 blue = Colour * (1. + Tone*(.60*signedHeight + .40*facing));
return saturate(blue + Highlight*Masks.x*float3(.035,.31,.21));
"""


def water_graph(mat):
    mat.set_editor_property("max_world_position_offset_displacement", 60.0)

    def custom(name, code, size, x, y, **pins):
        expr = node(mat, ue.MaterialExpressionCustom, x, y, description=name, code=code,
                    output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
        for pin, source in pins.items():
            materials.add_custom_input(expr, pin)
            connect(source, expr, pin)
        return expr

    def scalar(name, value, x, y):
        return node(mat, ue.MaterialExpressionScalarParameter, x, y,
                    parameter_name=name, default_value=value)

    def vector(name, color, x, y):
        return node(mat, ue.MaterialExpressionVectorParameter, x, y,
                    parameter_name=name, default_value=ue.LinearColor(*color))

    def interpolate(source, y):
        output = node(mat, ue.MaterialExpressionVertexInterpolator, -2850, y)
        connect(source, output, materials.get_material_expression_input_names(output)[0])
        return output

    inputs = dict(GridPosition=node(mat, ue.MaterialExpressionPreSkinnedPosition, -3970, -1430))
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        param = vector(name, (0, 0, 0, 0), -4380, -1140 + i*225)
        rgba = node(mat, ue.MaterialExpressionAppendVector, -3970, -1140 + i*225)
        connect(param, rgba, "A")
        check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
        inputs[f"W{i}"] = rgba
    inputs["Shape"] = vector("WaveShape", (0, 0, 0, 0), -3980, -140)
    offset = custom("Lagoon XYZ offset (cm)", lagoon.DISPLACEMENT, 3, -3500, -1430, **inputs)
    check(materials.connect_material_property(offset, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "blue lagoon displacement")
    field = interpolate(custom("Physical slope and XY", lagoon.GRADIENT, 4, -3500, -940, **inputs), -870)
    activity = interpolate(custom("Elevation and convergence", ACTIVITY, 3, -3500, -450, **inputs), -360)
    seconds = scalar("SurfaceSeconds", 0, -2860, -1150)
    eye = node(mat, ue.MaterialExpressionCameraVectorWS, -2880, -1690)
    common = dict(Field=field, Seconds=seconds, Speed=scalar("RippleSpeed", .7, -2890, -1330))
    ripple = custom("Filtered broad and fine ripples", ripple_code(), 3, -2150, -1470,
                    Strength=scalar("RippleStrength", .055, -2890, -1900),
                    FineStrength=scalar("FineRippleStrength", .62, -2890, -2110),
                    ToEye=eye, **common)
    transmission = custom("Shallow transmitted light", lagoon.TRANSMISSION, 1, -1920, 720,
                          Amount=scalar("ShallowLight", .14, -2420, 770), **common)
    masks = custom("Crest | energetic crest | broken foam coverage", MASKS, 3, -2220, -520,
                   Activity=activity, Field=field, Seconds=seconds,
                   Threshold=scalar("CrestFoamThreshold", .78, -2810, -70))
    albedo = custom("Blue face and crest scattering", BLUE, 3, -1430, 60,
                    Colour=vector("BaseWaterColour", (.031, .30, .75, 1), -2070, 70),
                    Tone=scalar("FaceTone", .19, -2050, 300),
                    Highlight=scalar("CrestHighlight", .27, -2050, 490),
                    Masks=masks, Field=field, Activity=activity)
    foam = custom("Optional foam coverage", "return saturate(Intensity)*Masks.z;", 1, -1430, -460,
                  Intensity=scalar("CrestFoamIntensity", 0, -1960, -750), Masks=masks)
    specular = custom("Ordinary surface reflectance", """
float angle = smoothstep(.1,.70,abs(ToEye.z));
return saturate(Intensity)*lerp(.64,1.,angle)*(1.-.75*Foam);
""", 1, -950, -960, Intensity=scalar("Specular", .19, -1480, -1000), ToEye=eye, Foam=foam)
    roughness = custom("Foam roughness only", "return lerp(saturate(Surface),.52,Foam);",
                       1, -950, -710, Surface=scalar("Roughness", .09, -1480, -750), Foam=foam)
    tint = node(mat, ue.MaterialExpressionConstant3Vector, -960, -440,
                constant=ue.LinearColor(.78, .9, .94, 1))
    water = node(mat, ue.MaterialExpressionSubstrateSingleLayerWaterBSDF, -410, -950)
    extinction = vector("WaterExtinction", (.006, .0026, .00175, 1), -1440, 470)
    phase = scalar("PhaseG", 0, -1430, 740)
    for source, pin in ((ripple, "Normal"), (transmission, "ColorScaleBehindWater"),
                        (specular, "Specular"), (roughness, "Roughness"), (tint, "BaseColor"),
                        (foam, "TopMaterialOpacity"), (albedo, "WaterAlbedo"),
                        (extinction, "WaterExtinction"), (phase, "WaterPhaseG")):
        connect(source, water, pin)
    # UE 5.9 ray-traced hits still need the legacy water coefficients.
    legacy = node(mat, ue.MaterialExpressionSingleLayerWaterMaterialOutput, -270, 760)
    scatter = node(mat, ue.MaterialExpressionMultiply, -960, 310)
    absorb = node(mat, ue.MaterialExpressionSubtract, -720, 530)
    connect(albedo, scatter, "A")
    connect(extinction, scatter, "B")
    connect(extinction, absorb, "A")
    connect(scatter, absorb, "B")
    for source, pin in zip((scatter, absorb, phase, transmission),
                           materials.get_material_expression_input_names(legacy)):
        connect(source, legacy, pin)
    lab.finish(mat, water, ue.MaterialProperty.MP_FRONT_MATERIAL)


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new lagoon")
    land = lab.coast_material()
    mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    water_graph(mat)
    water = lab.new_asset("MI_Lagoon", ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(water, mat)
    materials.update_material_instance(water)
    for name, shape, placements in lab.coast.scene():
        mesh = lab.bake(name, shape, land)
        for label, point, yaw, scale in placements:
            actor = spawn(ue.StaticMeshActor, label, point, yaw)
            component = actor.static_mesh_component
            if name == "Boat":
                component.set_mobility(ue.ComponentMobility.MOVABLE)
            component.set_static_mesh(mesh)
            actor.set_actor_scale3d(ue.Vector(*scale))

    def grid(cm):
        mesh = lab.bake(f"WaterGrid_{cm}", lab.coast.water_grid(cm), water)
        pad = ue.Vector(60, 60, 60)
        mesh.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
        return mesh

    profile = ue.LabWaveProfile()
    for slot, (a, length, period, direction, phase) in PROFILE.items():
        wave = ue.LabWave()
        wave.set_editor_properties(dict(amplitude_cm=a, wavelength_m=length, period_seconds=period,
                                        direction_degrees=direction, phase_degrees=phase))
        profile.set_editor_property(slot, wave)
    fine, coarse = grid(25), grid(50)
    actor = spawn(ue.LagoonSurface, "Water | Blue lagoon", (0, 0, 0))
    actor.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse, profile=profile,
                                     horizontal_ratio=RATIO))
    actor.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lab.lighting()
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
        ("Crest", (-11, -9, 1.28), -9, 38, 48),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "blue lagoon content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "blue lagoon map")
    ue.log(f"Blue lagoon built: {LEVEL}")


if __name__ == "__main__":
    build()
