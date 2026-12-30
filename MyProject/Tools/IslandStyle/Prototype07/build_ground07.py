"""Create the isolated Prototype 07 map from a copy of Prototype 06.
Grass and ground cover keep using the Prototype 06 foliage types.
Only writes under /Game/IslandStyle/Prototype07.
"""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials_ground07 as mats  # noqa: E402

OLD = "/Game/IslandStyle/Prototype06"
OLD_LEVEL = OLD + "/L_ShelteredIsle_GroundPolish"
ROOT = "/Game/IslandStyle/Prototype07"
LEVEL = ROOT + "/L_ShelteredIsle_GroundIntegration"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype07"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary


def check(r, op):
    if not r:
        raise RuntimeError("Ground07: " + op)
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


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("GROUND07_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype07 assets")
    data = json.loads((SAVED / "ground.json").read_text())
    kit = json.loads((SAVED.parent / "Prototype06" / "source" / "manifest.json").read_text())
    trees = json.loads((SAVED / "trees.json").read_text())

    mask = import_file("T_Floor07_Masks.png", "Textures")
    mask.set_editor_property("srgb", False)
    mask.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
    mask.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
    mask.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
    EAL.save_loaded_asset(mask)
    T = {f"T_{k}_{s}": load(f"{OLD}/Textures/T_{k}_{s}") for k in ("Turf", "Earth", "Litter") for s in ("Albedo", "Normal")}
    T["T_Floor06_Masks"] = mask
    mf = ROOT + "/Materials"
    floor = mats.m6.instance(mf, "MI_Ground07_Island", mats.floor(mf, lambda n: load("/Game/IslandStyle/Prototype03/Textures/" + n), T, data["mask_half"]),
                             vectors={"TurfTint": (1.25, 1.3, 1.1), "EarthTint": (1.05, 1.05, 1.05), "LitterTint": (1.15, 1.15, 1.1)})

    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    bark = load("/Game/IslandStyle/Prototype03/Materials/MI_Foliage")
    meshes = {}
    for name, info in json.loads((SOURCE / "manifest.json").read_text()).items():
        mesh = import_file(name + ".fbx", "Roots" if name.startswith("SM_Root07") else "Trees")
        mesh.set_material(0, bark)
        # Same settings as the Prototype 03 trees.
        ns = sub.get_nanite_settings(mesh)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(mesh, ns, True)
        b = mesh.get_bounding_box()
        err = max(abs(b.min.x / 100 - info["min"][0]), abs(b.min.y / 100 + info["max"][1]), abs(b.max.z / 100 - info["max"][2]))
        check(err < 0.3, "import axes " + name)
        EAL.save_loaded_asset(mesh)
        meshes[name] = mesh

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
    land = [a for a in actors.values() if isinstance(a, ue.LandscapeProxy)][0]
    land.modify()
    land.set_editor_property("landscape_material", floor)
    for label in trees["remove"]:
        eas.destroy_actor(actors[label])
    for e in trees["edits"]:
        a = actors[e["label"]]
        a.modify()
        if "mesh" in e:
            a.static_mesh_component.set_static_mesh(meshes[e["mesh"]])
        if e["drop"] > 0:
            l = a.get_actor_location()
            a.set_actor_location(ue.Vector(l.x, l.y, e["z"]), False, True)

    total, report = 0, []
    for name, info in kit.items():
        ft = load(f"{OLD}/FoliageTypes/{info['family']}/FT_{name[3:]}")
        ue.InstancedFoliageActor.remove_all_instances(world, ft)
        rows = data["instances"].get(name, [])
        if rows:
            xf = [ue.Transform(ue.Vector(r[0], r[1], r[2]),
                               ue.MathLibrary.make_rot_from_zx(ue.Vector(r[6], r[7], r[8]), ue.Vector(r[3], r[4], r[5])),
                               ue.Vector(r[9], r[9], r[10])) for r in rows]
            ue.InstancedFoliageActor.add_instances_and_wait(world, ft, xf)
        total += len(rows)
        report.append(f"{name} {len(rows)}")
    placed = 0
    for a in eas.get_all_level_actors():
        if isinstance(a, ue.InstancedFoliageActor):
            a.modify()
            placed += sum(c.get_instance_count() for c in a.get_components_by_class(ue.InstancedStaticMeshComponent))
    check(placed == total, f"placed {placed} of {total}")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    (SAVED / "import_report.txt").write_text("\n".join(report) + "\n")
    ue.log(f"Ground07 built {LEVEL}: {total} instances")


build()
