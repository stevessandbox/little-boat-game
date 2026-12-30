"""Create the isolated Prototype 06 map: a copy of Prototype 05 with a new
forest floor and instanced ground cover. Only writes under Prototype06.
"""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials_ground06 as mats  # noqa: E402

OLD_LEVEL = "/Game/IslandStyle/Prototype05/L_ShelteredIsle_Fractures"
ROOT = "/Game/IslandStyle/Prototype06"
LEVEL = ROOT + "/L_ShelteredIsle_GroundPolish"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype06"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary

# family: (end cull cm, cast shadow, wind disable cm, density scaling, paint density per 1000x1000, paint radius)
FAMILIES = {
    "Grass": (14000, True, 3500, True, 300.0, 30.0),
    "Plants": (11000, True, 3500, True, 40.0, 80.0),
    "Debris": (7000, False, 0, True, 30.0, 80.0),
}
OVERRIDE = {
    "SM_Grass_Sparse": dict(cast_shadow=False),
    "SM_Grass_Tall": dict(density=40.0, radius=80.0),
    "SM_Grass_Sedge": dict(density=60.0, radius=70.0),
    "SM_Grass_Dune": dict(density=60.0, radius=70.0),
    "SM_Root_A": dict(cast_shadow=True, enable_density_scaling=False),
    "SM_Root_B": dict(cast_shadow=True, enable_density_scaling=False),
    "SM_Stones_Mossy": dict(cast_shadow=True, enable_density_scaling=False),
}
GRASS_MI = {"SM_Grass_Broad": "Shade", "SM_Grass_Dune": "Dune", "SM_Grass_Sedge": "Wetland", "SM_Grass_Tall": "Tall"}


def check(r, op):
    if not r:
        raise RuntimeError("Ground06: " + op)
    return r


def load(path):
    return check(ue.load_asset(path), "missing " + path)


def import_file(filename, folder):
    src = SOURCE / filename
    task = ue.AssetImportTask()
    task.filename = str(src)
    task.destination_path = ROOT + "/" + folder
    task.destination_name = src.stem
    task.replace_existing = True
    task.automated = True
    task.save = False
    if src.suffix == ".fbx":
        o = ue.FbxImportUI()
        o.import_mesh, o.import_as_skeletal = True, False
        o.import_materials, o.import_textures = False, False
        o.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
        d = o.static_mesh_import_data
        d.combine_meshes = True
        d.convert_scene_unit = True
        d.auto_generate_collision = False
        d.generate_lightmap_u_vs = False
        d.vertex_color_import_option = ue.VertexColorImportOption.REPLACE
        d.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = o
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return load("{0}/{1}/{2}.{2}".format(ROOT, folder, src.stem))


def materials(T, half):
    mf = ROOT + "/Materials"
    old = lambda n: load("/Game/IslandStyle/Prototype03/Textures/" + n)
    floor = mats.instance(mf, "MI_Ground06_Island", mats.floor(mf, old, T, half),
                          vectors={"TurfTint": (1.15, 1.25, 1.1), "EarthTint": (1.05, 1.05, 1.05), "LitterTint": (1.15, 1.15, 1.1)})
    g = mats.grass(mf)
    noise = old("T_Noise")
    plant = mats.cover(mf, "M_GroundPlant06", noise, True)
    debris = mats.cover(mf, "M_GroundDebris06", noise, False)
    M = {
        "Meadow": mats.instance(mf, "MI_Grass06_Meadow", g),
        "Tall": mats.instance(mf, "MI_Grass06_Tall", g, {"Dryness": 0.05, "WindStrength": 6.0}),
        "Shade": mats.instance(mf, "MI_Grass06_Shade", g, vectors={"ColorA": (0.04, 0.11, 0.03), "ColorB": (0.07, 0.16, 0.035), "TipColor": (0.12, 0.24, 0.05)}),
        "Dune": mats.instance(mf, "MI_Grass06_Dune", g, {"Dryness": 0.35}, {"ColorA": (0.10, 0.15, 0.04), "ColorB": (0.17, 0.21, 0.06), "TipColor": (0.30, 0.30, 0.10)}),
        "Wetland": mats.instance(mf, "MI_Grass06_Wetland", g, {"WindStrength": 6.0}, {"ColorA": (0.05, 0.13, 0.035), "ColorB": (0.10, 0.18, 0.04), "TipColor": (0.20, 0.27, 0.07)}),
        "Plants": mats.instance(mf, "MI_GroundPlant06", plant),
        "Litter": mats.instance(mf, "MI_GroundLitter06", plant, {"Transmission": 0.25, "WindStrength": 0.0, "Detail": 0.3}),
        "Debris": mats.instance(mf, "MI_GroundDebris06", debris),
    }
    return floor, M


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("GROUND06_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype06 assets")
    data = json.loads((SAVED / "ground.json").read_text())
    kit = json.loads((SOURCE / "manifest.json").read_text())

    T = {}
    for f in sorted(SOURCE.glob("T_*.png")):
        tex = import_file(f.name, "Textures")
        if f.stem.endswith(("_Normal", "_Masks")):
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
        if f.stem.endswith("_Masks"):
            tex.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
        EAL.save_loaded_asset(tex)
        T[f.stem] = tex
    floor, M = materials(T, data["mask_half"])

    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    tools = ue.AssetToolsHelpers.get_asset_tools()
    types, report = {}, []
    for name, info in kit.items():
        fam = info["family"]
        mesh = import_file(name + ".fbx", "Meshes/" + fam)
        key = GRASS_MI.get(name, "Meadow") if fam == "Grass" else "Litter" if name.startswith("SM_Litter_L") or "Petals" in name else fam
        mesh.set_material(0, M[key])
        ns = sub.get_nanite_settings(mesh)
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(mesh, ns, True)
        b = mesh.get_bounding_box()
        err = max(abs(b.min.x / 100 - info["min"][0]), abs(b.min.y / 100 + info["max"][1]), abs(b.max.z / 100 - info["max"][2]))
        check(err < 0.1, "import axes " + name + str(b))
        EAL.save_loaded_asset(mesh)

        cull, shadow, wind, scaling, dens, rad = FAMILIES[fam]
        ft = check(tools.create_asset("FT_" + name[3:], ROOT + "/FoliageTypes/" + fam, ue.FoliageType_InstancedStaticMesh,
                                      ue.FoliageType_InstancedStaticMeshFactory()), "foliage type")
        iv = ue.Int32Interval()
        iv.set_editor_property("min", 0)
        iv.set_editor_property("max", cull)
        sc = ue.FloatInterval()
        sc.set_editor_property("min", 0.85)
        sc.set_editor_property("max", 1.35)
        props = dict(mesh=mesh, cull_distance=iv, cast_shadow=shadow, affect_dynamic_indirect_lighting=False,
                     affect_distance_field_lighting=False, visible_in_ray_tracing=False, receives_decals=False,
                     evaluate_world_position_offset=wind > 0, world_position_offset_disable_distance=wind,
                     shadow_cache_invalidation_behavior=ue.ShadowCacheInvalidationBehavior.RIGID,
                     enable_density_scaling=scaling, enable_cull_distance_scaling=True,
                     density=dens, radius=rad, scale_x=sc, align_max_angle=20.0 if fam == "Grass" else 45.0)
        props.update(OVERRIDE.get(name, {}))
        for k, v in props.items():
            ft.set_editor_property(k, v)
        EAL.save_loaded_asset(ft)
        types[name] = ft

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    removed, land = 0, None
    actors = eas.get_all_level_actors()
    for a in actors:
        if isinstance(a, ue.LandscapeProxy):
            land = a
        elif isinstance(a, ue.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            if sm and sm.get_name() in data["remove"]:
                eas.destroy_actor(a)
                removed += 1
    check(land, "landscape")
    land.modify()
    land.set_editor_property("landscape_material", floor)
    check(land.get_editor_property("landscape_material") == floor, "landscape material")

    total = 0
    for name, rows in data["instances"].items():
        xf = [ue.Transform(ue.Vector(r[0], r[1], r[2]),
                           ue.MathLibrary.make_rot_from_zx(ue.Vector(r[6], r[7], r[8]), ue.Vector(r[3], r[4], r[5])),
                           ue.Vector(r[9], r[9], r[10])) for r in rows]
        ue.InstancedFoliageActor.add_instances_and_wait(world, types[name], xf)
        report.append("{0} instances={1} tris={2} blades={3}".format(name, len(xf), kit[name]["tris"], kit[name]["blades"]))
        total += len(xf)
    placed = 0
    for a in eas.get_all_level_actors():
        if isinstance(a, ue.InstancedFoliageActor):
            a.modify()
            placed += sum(c.get_instance_count() for c in a.get_components_by_class(ue.InstancedStaticMeshComponent))
    check(placed == total, "placed {0} of {1}".format(placed, total))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report.append("actors_before={0} removed={1} instances={2}".format(len(actors), removed, total))
    (SAVED / "import_report.txt").write_text("\n".join(report) + "\n")
    ue.log("Ground06 built {0}: {1} instances, removed {2}".format(LEVEL, total, removed))


build()
