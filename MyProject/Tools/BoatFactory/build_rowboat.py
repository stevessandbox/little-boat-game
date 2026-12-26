"""UE 5.9 editor-only bake. Run via run_rowboat.ps1 in a dedicated process."""
import os
from pathlib import Path
import re
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
from rowboat import Rowboat


def check(value, message):
    if not value:
        raise RuntimeError(message)
    return value


def asset_root(name):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", name):
        raise ValueError("Use a short alphanumeric preset name")
    return "/Game/BoatFactory/" + name


def dynamic(shape, collision=False):
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    points, colors, uv, triangles = [], [], [], []
    if collision:
        # One connected surface so Geometry Script generates one hull.
        points = [ue.Vector(*p) for p in shape.points]
        triangles = [ue.IntVector(i, k, j) for (i, j, k), _ in shape.triangles()]
    else:
        # Flat facets, clockwise Unreal winding, with UVs for the tangent basis.
        for face, color in shape.faces:
            start = len(points)
            for index, tex in zip(face, ((0, 0), (1, 0), (1, 1), (0, 1))):
                points.append(ue.Vector(*shape.points[index]))
                colors.append(ue.LinearColor(*color, 1))
                uv.append(ue.Vector2D(*tex))
            for i in range(1, len(face)-1):
                triangles.append(ue.IntVector(start, start+i+1, start+i))
        buffers.vertex_colors = colors
        buffers.uv0 = uv
    buffers.vertices = points
    buffers.triangles = triangles
    mesh = ue.DynamicMesh()
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buffers)
    return mesh


def wood(root):
    material = check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_PaintedTimber", root, ue.Material, ue.MaterialFactoryNew()), "material")
    lib = ue.MaterialEditingLibrary
    color = lib.create_material_expression(material, ue.MaterialExpressionVertexColor, -360, -80)
    roughness = lib.create_material_expression(material, ue.MaterialExpressionScalarParameter, -360, 130)
    roughness.set_editor_properties(dict(parameter_name="Roughness", default_value=.59))
    for node, pin in ((color, ue.MaterialProperty.MP_BASE_COLOR),
                      (roughness, ue.MaterialProperty.MP_ROUGHNESS)):
        check(lib.connect_material_property(node, "", pin), str(pin))
    errors = lib.recompile_material(material)
    if errors:
        raise RuntimeError(str(errors))
    return material


def bake(root, name, shape, material, proxy=None, refresh=False):
    path = root + "/" + name
    source = dynamic(shape)
    if refresh:
        asset = check(ue.load_asset(path), path)
        options = ue.GeometryScriptCopyMeshToAssetOptions()
        options.set_editor_properties(dict(enable_recompute_normals=True, enable_recompute_tangents=True))
        _, outcome = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            source, asset, options, ue.GeometryScriptMeshWriteLOD())
    else:
        options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.set_editor_properties(dict(enable_recompute_normals=True, enable_recompute_tangents=True,
                                           enable_collision=False))
        asset, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
            source, path, options)
    check(asset and outcome == ue.GeometryScriptOutcomePins.SUCCESS, f"{name}: {outcome}")
    asset.set_material(0, material)
    if proxy:
        options = ue.GeometryScriptCollisionFromMeshOptions()
        options.set_editor_properties(dict(method=ue.GeometryScriptCollisionGenerationMethod.CONVEX_HULLS,
                                           simplify_hulls=True, convex_hull_target_face_count=64))
        ue.GeometryScript_Collision.set_static_mesh_collision_from_mesh(dynamic(proxy, True), asset, options)
        count = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_convex_collision_count(asset)
        check(count == 1, f"Expected one convex hull, found {count}")
    return asset


def component(bp, kind, name):
    system = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    handles = system.k2_gather_subobject_data_for_blueprint(bp)
    params = ue.AddNewSubobjectParams()
    params.set_editor_properties(dict(parent_handle=handles[0], new_class=kind.static_class(),
                                      blueprint_context=bp))
    handle, error = system.add_new_subobject(params)
    if str(error):
        raise RuntimeError(str(error))
    check(system.rename_subobject(handle, name), "Rename " + name)
    data = system.k2_find_subobject_data_from_handle(handle)
    return check(ue.SubobjectDataBlueprintFunctionLibrary.get_object_for_blueprint(data, bp), name)


def assembly(root, spec, hull, oar):
    factory = ue.BlueprintFactory()
    factory.set_editor_property("parent_class", ue.StaticMeshActor)
    bp = check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "BP_Rowboat", root, ue.Blueprint, factory), "blueprint")
    for side, name in ((-1, "PortOar"), (1, "StarboardOar")):
        blade = component(bp, ue.StaticMeshComponent, name)
        blade.set_mobility(ue.ComponentMobility.MOVABLE)
        blade.set_static_mesh(oar)
        blade.set_collision_profile_name("NoCollision")
        blade.set_editor_property("generate_overlap_events", False)
        x, y, z = spec.lock()
        blade.set_editor_properties(dict(relative_location=ue.Vector(x, side*y, z),
                                         relative_rotation=ue.Rotator(yaw=side*126, pitch=-14, roll=side*18)))
    flotation = component(bp, ue.BuoyancyComponent, "Flotation")
    data = flotation.get_editor_property("buoyancy_data")
    stations = []
    for x, y, z, radius in spec.pontoons():
        p = ue.SphericalPontoon()
        p.set_editor_properties(dict(relative_location=ue.Vector(x, y, z), radius=radius))
        stations.append(p)
    data.set_editor_properties(dict(pontoons=stations, buoyancy_coefficient=1.4,
                                    buoyancy_damp=800, buoyancy_damp2=1, apply_drag_forces_in_water=True))
    flotation.set_editor_property("buoyancy_data", data)
    check(ue.BlueprintEditorLibrary.compile_blueprint(bp), "compile rowboat")
    return bp


def configure_body(bp, hull):
    body = ue.get_default_object(bp.generated_class()).static_mesh_component
    body.set_mobility(ue.ComponentMobility.MOVABLE)
    body.set_static_mesh(hull)
    body.set_collision_profile_name("PhysicsActor")
    body.set_collision_object_type(ue.CollisionChannel.ECC_PHYSICS_BODY)
    body.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
    body.set_editor_property("generate_overlap_events", True)
    body.set_simulate_physics(True)
    body.set_enable_gravity(True)
    body.set_mass_override_in_kg(ue.Name("None"), 110., True)
    # The convex collision volume fills the empty interior. Put the mass
    # nearer the floorboards, with enough damping to recover from entry.
    body.set_center_of_mass(ue.Vector(0, 0, -22))
    body.set_linear_damping(2.4)
    body.set_angular_damping(4.5)


def build(root, spec, refresh=False):
    assets = ue.EditorAssetLibrary
    if refresh:
        # Refresh meshes and body defaults only. Never reuse old oar/pontoon
        # transforms for a differently sized boat.
        bp = check(ue.load_asset(root+"/BP_Rowboat"), "Missing rowboat")
        check(assets.get_metadata_tag(bp, "TernRecipe") == str(spec), "Use a fresh preset for new dimensions")
        material = check(ue.load_asset(root+"/M_PaintedTimber"), "Missing timber")
    else:
        if assets.does_directory_exist(root) and assets.list_assets(root, recursive=True):
            raise RuntimeError(f"Choose a fresh preset: {root} is already populated")
        material = wood(root)
    hull = bake(root, "SM_Rowboat", spec.hull(), material, spec.proxy(), refresh)
    oar = bake(root, "SM_Oar", spec.oar(), material, refresh=refresh)
    if not refresh:
        bp = assembly(root, spec, hull, oar)
        assets.set_metadata_tag(bp, "TernRecipe", str(spec))
    configure_body(bp, hull)
    for item in ([hull, oar, bp] if refresh else [material, hull, oar, bp]):
        check(assets.save_loaded_asset(item, False), "Save " + item.get_path_name())
    ue.log(f"TERN OK: {spec} -> {root}")


if __name__ == "__main__":
    recipe = Rowboat(*(float(os.environ["TERN_"+k]) for k in ("LENGTH", "BEAM", "DEPTH")))
    build(asset_root(os.environ["TERN_NAME"]), recipe, os.environ.get("TERN_MODE") == "Refresh")
