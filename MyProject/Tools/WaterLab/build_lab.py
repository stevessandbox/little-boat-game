"""Build an isolated UE 5.9 editor map. Run via the PythonScript commandlet."""

from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import coast


# Neither previous lab is a generation destination or a runtime dependency.
ROOT = "/Game/WaterLab_v03"
LEVEL = ROOT + "/L_WaterLab_v03"
assets = ue.EditorAssetLibrary
materials = ue.MaterialEditingLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def check(result, operation):
    if not result:
        raise RuntimeError(f"WaterLab: {operation} failed")
    return result


def new_asset(name, asset_type, factory):
    return check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, asset_type, factory), name)


def node(material, expression, x, y, **properties):
    result = check(materials.create_material_expression(material, expression, x, y),
                   expression.__name__)
    result.set_editor_properties(properties)
    return result


def connect(source, destination, pin):
    check(materials.connect_material_expressions(source, "", destination, pin), pin)


def finish(material, source, output):
    check(materials.connect_material_property(source, "", output), str(output))
    errors = materials.recompile_material(material)
    if errors:
        raise RuntimeError(f"{material.get_name()}: " + "\n".join(errors))
    return material


def coast_material():
    mat = new_asset("M_Coast", ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    color = node(mat, ue.MaterialExpressionVertexColor, -360, -100)
    rough = node(mat, ue.MaterialExpressionConstant, -360, 120, r=0.83)
    check(materials.connect_material_property(
        rough, "", ue.MaterialProperty.MP_ROUGHNESS), "coast roughness")
    return finish(mat, color, ue.MaterialProperty.MP_BASE_COLOR)


def wave_graph(mat):
    """Return interpolated dh/dx, dh/dy. Z displacement is evaluated at vertices."""
    mat.set_editor_property("max_world_position_offset_displacement", 60.0)
    wave = node(mat, ue.MaterialExpressionCustom, -2250, -680,
                description="Shared slopes + height (cm)",
                output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 xy = GridPosition.xy;
float4 kx = float4(W0.x, W1.x, W2.x, W3.x);
float4 ky = float4(W0.y, W1.y, W2.y, W3.y);
float4 amplitude = float4(W0.z, W1.z, W2.z, W3.z);
float4 theta = xy.x*kx + xy.y*ky + float4(W0.w, W1.w, W2.w, W3.w);
float4 slopes = amplitude * cos(theta);
return float3(dot(kx, slopes), dot(ky, slopes), dot(amplitude, sin(theta)));
""")
    # Undeformed mesh position in cm: unlike UV0 it isn't quantized to half floats.
    position = node(mat, ue.MaterialExpressionPreSkinnedPosition, -2600, -1300)
    materials.add_custom_input(wave, "GridPosition")
    connect(position, wave, "GridPosition")
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        vector_node = node(mat, ue.MaterialExpressionVectorParameter, -3000, -1080 + 220*i,
                           parameter_name=name, default_value=ue.LinearColor(0, 0, 0, 0))
        pin = f"W{i}"
        materials.add_custom_input(wave, pin)
        # Default vector output only has RGB; phase occupies the fourth channel.
        rgba = node(mat, ue.MaterialExpressionAppendVector, -2600, -1080 + 220*i)
        connect(vector_node, rgba, "A")
        check(materials.connect_material_expressions(vector_node, "A", rgba, "B"), name)
        connect(rgba, wave, pin)
    offset = node(mat, ue.MaterialExpressionMultiply, -1550, -830)
    vertical = node(mat, ue.MaterialExpressionConstant3Vector, -1900, -1020,
                    constant=ue.LinearColor(0, 0, 1, 1))
    connect(wave, offset, "A")
    connect(vertical, offset, "B")
    check(materials.connect_material_property(
        offset, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET), "wave displacement")
    slopes = node(mat, ue.MaterialExpressionVertexInterpolator, -1560, -510)
    connect(wave, slopes, materials.get_material_expression_input_names(slopes)[0])
    return slopes


def water_graph(mat):
    water = node(mat, ue.MaterialExpressionSubstrateSingleLayerWaterBSDF, -420, 0)

    def scalar(name, value, x, y):
        return node(mat, ue.MaterialExpressionScalarParameter, x, y,
                    parameter_name=name, default_value=value)

    connect(scalar("Specular", 0.26, -850, -360), water, "Specular")
    connect(scalar("Roughness", 0.09, -850, -180), water, "Roughness")

    def optical(pin, rgb, y):
        param = node(mat, ue.MaterialExpressionVectorParameter, -850, y,
                     parameter_name=pin, default_value=ue.LinearColor(*rgb, 1))
        connect(param, water, pin)
        return param

    albedo = optical("WaterAlbedo", (0.045, 0.405, 0.78), 370)
    extinction = optical("WaterExtinction", (0.0058, 0.00235, 0.0018), 620)
    # UE 5.9 RayTracingMaterialHitShaders.usf reads the legacy outputs even
    # with Front Material connected. Keep both paths on the same coefficients.
    legacy = node(mat, ue.MaterialExpressionSingleLayerWaterMaterialOutput, -320, 900)
    scattering = node(mat, ue.MaterialExpressionMultiply, -860, 910)
    absorption = node(mat, ue.MaterialExpressionSubtract, -620, 1080)
    connect(albedo, scattering, "A")
    connect(extinction, scattering, "B")
    connect(extinction, absorption, "A")
    connect(scattering, absorption, "B")
    inputs = materials.get_material_expression_input_names(legacy)
    connect(scattering, legacy, inputs[0])
    connect(absorption, legacy, inputs[1])
    phase = scalar("PhaseG", 0.0, -1150, 710)
    connect(phase, legacy, inputs[2])
    connect(phase, water, "WaterPhaseG")

    uv = node(mat, ue.MaterialExpressionTextureCoordinate, -3000, -180)
    slopes = wave_graph(mat)
    seconds = scalar("SurfaceSeconds", 0, -1740, 0)
    speed = scalar("RippleSpeed", 0.7, -1740, 180)

    def drive(pattern, control, value):
        for name, source in [("SurfaceUV", uv), ("Seconds", seconds), ("Speed", speed),
                             (control, value)]:
            materials.add_custom_input(pattern, name)
            connect(source, pattern, name)

    # One UV tile spans 100 m. Add slopes along each travelling wave's own
    # direction. Longer crests bend the shorter waves and modulate their energy.
    ripple = node(mat, ue.MaterialExpressionCustom, -850, 40,
                  description="Wind ripples (tangent space)",
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 p = SurfaceUV * 100.0;
float t = Seconds * Speed;
float2 drift = sin(p.x * float2(0.56, -0.39) + p.y * float2(0.33, 0.81)
                   - t * float2(0.46, 0.61));
float2 crossWind = sin(p.x * float2(-1.39, 2.02) + p.y * float2(2.18, 1.13)
                       + drift.yx + t * float2(0.92, -0.85));
float2 q = p + 0.42 * drift + 0.15 * crossWind;
float4 broad = sin(q.x * float4(2.64, -2.15, 1.62, 6.31)
                 + q.y * float4(1.08, 3.83, 5.56, -2.56)
                 - t * float4(1.19, 1.54, 1.87, 2.13));
float2 slope = float2(dot(broad, float4(0.87, -0.40, 0.20, 0.57)),
                      dot(broad, float4(0.36,  0.72, 0.69,-0.23)));
float2 r = q + 0.054 * slope;
float4 fine = sin(r.x * float4(-9.46, 12.37, 5.69, 21.14)
                + r.y * float4( 6.03,  7.84, 18.22,-13.38)
                - t * float4(2.95, 3.37, 4.13, 4.79));
float2 chop = float2(dot(fine, float4(-0.62, 0.54, 0.17, 0.39)),
                     dot(fine, float4( 0.40, 0.34, 0.54,-0.25)));
float gust = 1.0 + 0.23 * drift.x + 0.16 * broad.z;
float fade = 1 - smoothstep(0.035, 0.17, length(fwidth(p)));
return normalize(float3(Strength * (slope + gust * fade * chop) - WaveSlopes.xy, 1));
""")
    drive(ripple, "Strength", scalar("RippleStrength", 0.068, -1350, 180))
    materials.add_custom_input(ripple, "WaveSlopes")
    connect(slopes, ripple, "WaveSlopes")
    connect(ripple, water, "Normal")
    # A light modulation of the transmitted scene, not projected caustics.
    # In-scattered deep water and reflected highlights are deliberately untouched.
    light = node(mat, ue.MaterialExpressionCustom, -1320, 520,
                 description="Transmitted light breakup",
                 output_type=ue.CustomMaterialOutputType.CMOT_FLOAT1, code="""
float2 p = SurfaceUV * 100.0;
float t = Seconds * Speed;
float2 bend = sin(p.yx * float2(2.31, 1.97) + p * float2(1.45, -0.88)
                  - t * float2(0.76, 0.53));
float2 q = p + 0.28 * bend;
float focus = sin(dot(q, float2(4.6, 2.4)) - t * 1.19)
            + 0.83 * sin(dot(q, float2(-3.3, 5.7)) - t * 1.54)
            + 0.56 * cos(dot(q, float2(1.4, 8.1)) - t * 1.87);
float fleck = 1.0 - smoothstep(0.0, 0.53, abs(focus));
return 1.0 + Amount * ((0.70 + 0.30 * bend.x) * fleck - 0.08);
""")
    drive(light, "Amount", scalar("ShallowLight", 0.16, -1740, 480))
    connect(light, water, "ColorScaleBehindWater")
    connect(light, legacy, inputs[3])
    finish(mat, water, ue.MaterialProperty.MP_FRONT_MATERIAL)


def water_material():
    mat = new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    water_graph(mat)
    instance = new_asset("MI_Lagoon", ue.MaterialInstanceConstant,
                         ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(instance, mat)
    materials.update_material_instance(instance)
    return instance


def vector(point):
    return ue.Vector(*(v * 100 for v in point))


def bake(name, shape, material):
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [vector(p) for p in shape.points]
    buffers.vertex_colors = [ue.LinearColor(*c, 1) for c in shape.colors]
    buffers.uv0 = [ue.Vector2D(*uv) for uv in shape.uvs]
    # Geometry Script uses clockwise winding, opposite the generator.
    buffers.triangles = [ue.IntVector(a, c, b) for a, b, c in shape.triangles]
    dynamic = ue.DynamicMesh()
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffers)
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = True
    options.enable_recompute_tangents = True
    options.enable_collision = False
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, f"{ROOT}/SM_{name}", options)
    check(mesh, f"mesh {name}: {outcome}")
    mesh.set_material(0, material)
    return mesh


def bake_grid(cm, material):
    mesh = bake(f"WaterGrid_{cm}", coast.water_grid(cm), material)
    mesh.set_editor_properties(dict(positive_bounds_extension=ue.Vector(0, 0, 60),
                                    negative_bounds_extension=ue.Vector(0, 0, 60)))
    return mesh


def spawn(kind, label, point, yaw=0, pitch=0):
    rotation = ue.Rotator(roll=0, pitch=pitch, yaw=yaw)
    actor = check(actors.spawn_actor_from_class(kind, vector(point), rotation), label)
    actor.set_actor_label(label)
    return actor


def lighting():
    sun = spawn(ue.DirectionalLight, "Afternoon sun", (0, 0, 18), -109, -50)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=8.0, atmosphere_sun_light=True,
                                     light_source_angle=2.2))
    light.set_light_color(ue.LinearColor(1, 0.93, 0.85, 1))
    spawn(ue.SkyAtmosphere, "Maritime sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 15))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=3.2))
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in [("auto_exposure_min_brightness", 0.55),
                        ("auto_exposure_max_brightness", 0.55),
                        ("auto_exposure_bias", 0.0), ("motion_blur_amount", 0.0)]:
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))


def build():
    if assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use a clean output folder.")
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")
    land = coast_material()
    water = water_material()
    for name, shape, placements in coast.scene():
        mesh = bake(name, shape, land)
        for label, point, yaw, scale in placements:
            actor = spawn(ue.StaticMeshActor, label, point, yaw)
            component = actor.static_mesh_component
            if name == "Boat":
                component.set_mobility(ue.ComponentMobility.MOVABLE)
            component.set_static_mesh(mesh)
            actor.set_actor_scale3d(ue.Vector(*scale))

    fine = bake_grid(25, water)
    coarse = bake_grid(50, water)
    actor = spawn(ue.LabWaveSurface, "Water | Shared waves", (0, 0, 0))
    actor.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse))
    actor.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lighting()
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(
            dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "content save")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "map save")
    ue.log(f"WaterLab built: {LEVEL}")


if __name__ == "__main__":
    build()
