"""Build an isolated UE 5.9 editor map. Run via the PythonScript commandlet."""

from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import coast


ROOT = "/Game/WaterLab"
LEVEL = ROOT + "/L_WaterLab"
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

    albedo = optical("WaterAlbedo", (0.035, 0.37, 0.78), 370)
    extinction = optical("WaterExtinction", (0.0062, 0.0026, 0.0018), 620)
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

    # The plane has one UV tile across 100 m. Distort two directional ripple
    # bands with longer swells, then attenuate unresolved slopes in the distance.
    ripple = node(mat, ue.MaterialExpressionCustom, -850, 40,
                  description="Wind ripples (tangent space)",
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 p = SurfaceUV * 100.0;
float t = Seconds * Speed;
float2 bend = sin(p.yx * float2(1.2, 0.72) + t * float2(0.45, -0.37));
float2 q = p + 0.38 * bend + 0.16 * cos(p * 2.63 + bend + t * 0.47);
float2 swell = sin(q * float2(3.7, 5.1) + q.yx * float2(1.8, -1.6) - t * 1.2);
swell += 0.65 * cos(q.yx * 3.9 - q * 2.4 + t * 1.4);
float2 r = q + 0.052 * swell;
float2 fine = cos(r * float2(14.4, 19.1) + r.yx * float2(-6.7, 7.2) - t * 2.2);
fine += 0.5 * sin(p.yx * 26.5 + 2.4 * bend + t * 2.7);
float fade = 1 - smoothstep(0.025, 0.14, length(fwidth(p)));
return normalize(float3(Strength * (swell + fine * fade * 0.75), 1));
""")
    for name, source in [
        ("SurfaceUV", node(mat, ue.MaterialExpressionTextureCoordinate, -1350, -180)),
        ("Seconds", node(mat, ue.MaterialExpressionTime, -1350, 0)),
        ("Speed", scalar("RippleSpeed", 0.7, -1350, 180)),
        ("Strength", scalar("RippleStrength", 0.063, -1350, 360)),
    ]:
        materials.add_custom_input(ripple, name)
        connect(source, ripple, name)
    connect(ripple, water, "Normal")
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


def spawn(kind, label, point, yaw=0, pitch=0):
    rotation = ue.Rotator(roll=0, pitch=pitch, yaw=yaw)
    actor = check(actors.spawn_actor_from_class(kind, vector(point), rotation), label)
    actor.set_actor_label(label)
    return actor


def lighting():
    sun = spawn(ue.DirectionalLight, "Afternoon sun", (0, 0, 18), -112, -48)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=8.0, atmosphere_sun_light=True,
                                     light_source_angle=1.0))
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

    plane = spawn(ue.StaticMeshActor, "Water | 100 m", (0, 0, 0))
    surface = plane.static_mesh_component
    surface.set_static_mesh(check(ue.load_asset("/Engine/BasicShapes/Plane"), "plane"))
    surface.set_material(0, water)
    surface.set_cast_shadow(False)
    surface.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    plane.set_actor_scale3d(ue.Vector(100, 100, 1))
    lighting()
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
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
