"""Create the isolated Prototype 04 map: a copy of Art 03 with polished rocks.

Only writes under /Game/IslandStyle/Prototype04. Water, terrain, foliage and
lighting in the copy keep referencing the unchanged Prototype 03 assets.
"""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials_rock04 as mats  # noqa: E402

OLD = "/Game/IslandStyle/Prototype03"
OLD_LEVEL = OLD + "/L_ShelteredIsle_Art03"
ROOT = "/Game/IslandStyle/Prototype04"
LEVEL = ROOT + "/L_ShelteredIsle_RockPolish"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype04"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary


def check(r, op):
    if not r:
        raise RuntimeError("Rock04: " + op)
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
    old_info = json.loads((SAVED.parent / "Prototype03" / "source" / "manifest.json").read_text())
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("ROCK04_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype04 assets")

    T = {}
    for f in sorted(SOURCE.glob("T_*.png")):
        tex = import_file(f.name, "Textures")
        if f.stem.endswith(("_Normal", "_Masks")):
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
        EAL.save_loaded_asset(tex)
        T[f.stem] = tex

    mf = ROOT + "/Materials"
    m = mats.rock(mf, T, load(OLD + "/Textures/T_Noise"))
    cliff = mats.instance(mf, "MI_Basalt04_Cliff", m, {"MossAmount": 0.95})
    small = mats.instance(mf, "MI_Basalt04_Small", m, {"TileSize": 4.0, "MossAmount": 0.85, "StrataAmount": 0.4})
    reef = mats.instance(mf, "MI_Basalt04_Reef", m, {"TileSize": 5.0, "Brightness": 2.7, "MossAmount": 0.0,
                                                      "StrataAmount": 0.0}, {"Tint": (1.05, 1.0, 0.9)})
    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    meshes, report = {}, []
    for name, oi in old_info.items():
        if name == "SM_Pebbles":
            continue
        info = json.loads((SOURCE / (name + ".json")).read_text())
        big = oi["tris"] > 20000
        folder = "Rocks/Formations" if big else "Rocks/Small"
        mesh = import_file(name + ".fbx", folder)
        mesh.set_material(0, cliff if big else reef if "Submerged" in name else small)
        # Keep the same Nanite setting each mesh had in Prototype 03.
        was = sub.get_nanite_settings(load(OLD + "/" + folder + "/" + name)).get_editor_property("enabled")
        ns = sub.get_nanite_settings(mesh)
        ns.set_editor_property("enabled", was)
        sub.set_nanite_settings(mesh, ns, True)
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        b = mesh.get_bounding_box()
        err = max(abs(b.min.x / 100 - info["min"][0]), abs(b.min.y / 100 + info["max"][1]), abs(b.max.z / 100 - info["max"][2]))
        check(err < 0.3, "import axes " + name)
        report.append("{0} nanite={1} tris={2} bounds_err_m={3:.3f}".format(name, was, info["tris"], err))
        EAL.save_loaded_asset(mesh)
        meshes[name] = mesh

    # Copy the map from a template so the Prototype 03 package is never edited.
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    swapped = total = 0
    for a in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        total += 1
        if not isinstance(a, ue.StaticMeshActor):
            continue
        c = a.static_mesh_component
        sm = c.static_mesh
        if sm and sm.get_name() in meshes and sm.get_path_name().startswith(OLD):
            a.modify()
            c.set_static_mesh(meshes[sm.get_name()])
            swapped += 1
    check(swapped > 50, "too few rocks swapped")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report.append("actors={0} swapped={1}".format(total, swapped))
    (SAVED / "import_report.txt").write_text("\n".join(report) + "\n")
    ue.log("Rock04 built {0}: swapped {1} of {2} actors".format(LEVEL, swapped, total))


build()
