"""Create the isolated Prototype 08 map from a copy of Prototype 07 and swap
in the rebuilt tree meshes. Only writes under /Game/IslandStyle/Prototype08.
"""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials_roots08 as mats  # noqa: E402

OLD = "/Game/IslandStyle/Prototype07"
OLD_LEVEL = OLD + "/L_ShelteredIsle_GroundIntegration"
ROOT = "/Game/IslandStyle/Prototype08"
LEVEL = ROOT + "/L_ShelteredIsle_RootIntegration"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype08"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary


def check(r, op):
    if not r:
        raise RuntimeError("Roots08: " + op)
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


def snapshot(eas):
    out = {}
    for a in eas.get_all_level_actors():
        l, r, s = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        row = [a.get_class().get_name(), [round(v, 2) for v in (l.x, l.y, l.z, r.pitch, r.yaw, r.roll, s.x, s.y, s.z)]]
        if isinstance(a, ue.StaticMeshActor):
            c = a.static_mesh_component
            row += [c.static_mesh.get_path_name(), c.get_material(0).get_path_name(), str(c.get_collision_enabled())]
        elif isinstance(a, ue.InstancedFoliageActor):
            row.append(sorted((c.static_mesh.get_path_name(), c.get_instance_count())
                              for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)))
        elif isinstance(a, ue.LandscapeProxy):
            row.append(a.get_editor_property("landscape_material").get_path_name())
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def mesh_info(sub, m):
    ns = sub.get_nanite_settings(m)
    return dict(tris=m.get_num_triangles(0), verts=m.get_num_vertices(0), lods=m.get_num_lods(),
                nanite=ns.get_editor_property("enabled"), shape=str(ns.get_editor_property("shape_preservation")),
                simple=sub.get_simple_collision_count(m), convex=sub.get_convex_collision_count(m),
                trace=str(sub.get_collision_complexity(m)))


def stats(mat):
    s = ue.MaterialEditingLibrary.get_statistics(mat)
    return {k: s.get_editor_property(k) for k in ("num_pixel_shader_instructions", "num_pixel_texture_samples")}


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("ROOTS08_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype08 assets")
    tex = import_file("T_Bark08.png", "Textures")
    EAL.save_loaded_asset(tex)
    mf = ROOT + "/Materials"
    mat = mats.m3.instance(mf, "MI_Tree08", mats.tree(mf, load("/Game/IslandStyle/Prototype03/Textures/T_Foliage_Atlas"), tex))
    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    meshes, report = {}, dict(meshes={}, old={})
    for name, info in json.loads((SOURCE / "manifest.json").read_text()).items():
        mesh = import_file(name + ".fbx", "Trees" if name.endswith("_Rooted") else "Roots")
        mesh.set_material(0, mat)
        # Same settings as the Prototype 03 and 07 trees.
        ns = sub.get_nanite_settings(mesh)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(mesh, ns, True)
        b = mesh.get_bounding_box()
        err = max(abs(b.min.x / 100 - info["min"][0]), abs(b.min.y / 100 + info["max"][1]), abs(b.max.z / 100 - info["max"][2]))
        check(err < 0.3, "import axes " + name)
        EAL.save_loaded_asset(mesh)
        meshes[name] = mesh
        report["meshes"][name] = mesh_info(sub, mesh)

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)
    actors = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
    trees = json.loads((SAVED / "trees.json").read_text())
    for e in trees:
        a = actors[e["label"]]
        old = a.static_mesh_component.static_mesh
        check(old.get_name() == e["old"], "unexpected mesh on " + e["label"])
        report["old"][e["old"]] = mesh_info(sub, old)
        a.modify()
        a.static_mesh_component.set_static_mesh(meshes[e["mesh"]])
    after = snapshot(eas)
    changed = [k for k in before if before[k] != after.get(k)]
    check(len(before) == len(after) and len(changed) == len(trees), "unexpected changes")
    check(all(before[k][:2] == after[k][:2] and before[k][4] == after[k][4] for k in changed), "transform or collision changed")
    report.update(actors=len(after), changed=changed, foliage=sum(n for r in after.values() if r[0] == "InstancedFoliageActor" for _, n in r[2]),
                  mat_old=stats(load("/Game/IslandStyle/Prototype03/Materials/MI_Foliage")), mat_new=stats(mat))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log(f"Roots08 built {LEVEL}: {len(changed)} trees replaced")


build()
