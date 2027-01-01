"""Import the Prototype 17 skeletal crab, clips and stride material. Isolated writes only."""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import Graph, _link, _node, _prop  # noqa: E402

ROOT = "/Game/IslandStyle/Prototype17/LandWildlife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty


def check(r, op):
    if not r:
        raise RuntimeError("STRIDE17: " + op)
    return r


def prefer_cluster_bind_pose():
    try:
        settings = ue.get_default_object(ue.InterchangeFbxTranslatorSettings)
        settings.set_editor_property("consider_cluster_before_pose_for_mesh_bind_pose", True)
        ue.log("LIFE17 using cluster bind pose")
    except Exception as exc:
        ue.log_warning("LIFE17 bind pose setting unavailable: " + str(exc))


def clear_old_stride_assets():
    for path in (
        ROOT + "/Anims/A_Crab_Walk",
        ROOT + "/Anims/A_Crab_Idle",
        ROOT + "/Meshes/SK_Crab_Beach",
        ROOT + "/Meshes/SK_Crab_Beach_Skeleton",
    ):
        if EAL.does_asset_exist(path):
            EAL.delete_asset(path)


def import_skeletal():
    prefer_cluster_bind_pose()
    clear_old_stride_assets()
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / "SK_Crab_Beach.fbx")
    task.destination_path = ROOT + "/Meshes"
    task.destination_name = "SK_Crab_Beach"
    task.replace_existing, task.automated, task.save = True, True, False
    o = ue.FbxImportUI()
    o.import_mesh = True
    o.import_as_skeletal = True
    o.import_animations = True
    o.import_materials = False
    o.import_textures = False
    o.mesh_type_to_import = ue.FBXImportType.FBXIT_SKELETAL_MESH
    o.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
    o.skeletal_mesh_import_data.set_editor_property("vertex_color_import_option", ue.VertexColorImportOption.REPLACE)
    o.skeletal_mesh_import_data.set_editor_property("update_skeleton_reference_pose", True)
    o.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
    task.options = o
    TOOLS.import_asset_tasks([task])
    mesh = check(ue.load_asset(ROOT + "/Meshes/SK_Crab_Beach.SK_Crab_Beach"), "import skeletal mesh")
    return mesh


def find_anims():
    found = {}
    for path in EAL.list_assets(ROOT, recursive=True):
        asset = ue.load_asset(path)
        if not asset:
            continue
        name = asset.get_name()
        if asset.get_class().get_name() != "AnimSequence":
            continue
        if "Walk" in name or "walk" in name:
            found["walk"] = asset
        elif "Idle" in name or "idle" in name:
            found["idle"] = asset
        else:
            found.setdefault("other", []).append(path)
    return found


def ensure_folder(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def rename_anim(asset, dest_name):
    ensure_folder(ROOT + "/Anims")
    dest = ROOT + "/Anims/" + dest_name
    current = asset.get_path_name().split(".")[0]
    if current == dest:
        return check(ue.load_asset(dest + "." + dest_name), "load " + dest_name)
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    check(EAL.rename_asset(asset.get_path_name(), dest), "rename " + dest_name)
    return check(ue.load_asset(dest + "." + dest_name), "load " + dest_name)


def stride_material(albedo, rough):
    folder = ROOT + "/Materials"
    name = "M_Crab_Stride"
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    g = Graph(folder, name)
    m = g.mat
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("used_with_morph_targets", True)
    g.vec("Tint", (1, 1, 1))
    alb = g.add("Albedo", ue.MaterialExpressionTextureSampleParameter2D, "RGB", parameter_name="Albedo", texture=albedo)
    rgh = g.add(
        "RoughTex",
        ue.MaterialExpressionTextureSampleParameter2D,
        "R",
        parameter_name="RoughnessMap",
        texture=rough,
        sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
    )
    mul = _node(m, ue.MaterialExpressionMultiply, -160, 40)
    _link(alb, "RGB", mul, "A")
    _link(g.inputs["Tint"][0], "", mul, "B")
    _prop(mul, "", MP.MP_BASE_COLOR)
    _prop(rgh, "R", MP.MP_ROUGHNESS)
    errs = MEL.recompile_material(m)
    if errs:
        raise RuntimeError(name + ": " + "\n".join(errs))
    EAL.save_asset(m.get_path_name())
    inst_name = "MI_Crab_Stride"
    inst_path = folder + "/" + inst_name
    if EAL.does_asset_exist(inst_path):
        EAL.delete_asset(inst_path)
    mi = TOOLS.create_asset(inst_name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", m)
    EAL.save_asset(mi.get_path_name())
    return m, mi


def build():
    check((SOURCE / "SK_Crab_Beach.fbx").exists(), "missing skeletal fbx")
    mesh = import_skeletal()
    anims = find_anims()
    if "walk" not in anims or "idle" not in anims:
        # Interchange may name clips from actions or from the file.
        listed = list(EAL.list_assets(ROOT + "/Meshes", recursive=True))
        raise RuntimeError("missing walk/idle clips: " + json.dumps({k: str(v) for k, v in anims.items()}) + " assets=" + json.dumps(listed))
    walk = rename_anim(anims["walk"], "A_Crab_Walk")
    idle = rename_anim(anims["idle"], "A_Crab_Idle")
    albedo = check(ue.load_asset(ROOT + "/Textures/T_Crab_Albedo.T_Crab_Albedo"), "albedo")
    rough = check(ue.load_asset(ROOT + "/Textures/T_Crab_Rough.T_Crab_Rough"), "rough")
    master, inst = stride_material(albedo, rough)
    materials = list(mesh.get_editor_property("materials"))
    if not materials:
        raise RuntimeError("skeletal mesh has no material slots")
    slot = materials[0]
    slot.set_editor_property("material_interface", inst)
    materials[0] = slot
    mesh.set_editor_property("materials", materials)
    EAL.save_loaded_asset(mesh)
    skeleton = mesh.get_editor_property("skeleton")
    if skeleton:
        EAL.save_loaded_asset(skeleton)
    EAL.save_loaded_asset(walk)
    EAL.save_loaded_asset(idle)
    report = dict(
        mesh=mesh.get_path_name(),
        walk=walk.get_path_name(),
        idle=idle.get_path_name(),
        material=inst.get_path_name(),
        bones=int(mesh.get_editor_property("skeleton").get_editor_property("bone_tree").__len__())
        if hasattr(mesh.get_editor_property("skeleton"), "get_editor_property")
        else None,
    )
    try:
        report["walk_frames"] = int(walk.get_editor_property("number_of_sampled_keys"))
        report["idle_frames"] = int(idle.get_editor_property("number_of_sampled_keys"))
    except Exception as exc:
        report["frames_error"] = str(exc)
    (SAVED / "import_stride.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ue.log("LIFE17 stride " + json.dumps(report))


build()
