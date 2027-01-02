"""Import the Prototype 18 shore bird. Writes only under Prototype18."""
import json
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import Graph, _link, _node, _prop  # noqa: E402

ROOT = "/Game/IslandStyle/Prototype18"
LIFE = ROOT + "/ShoreBird"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype18"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty


def check(r, op):
    if not r:
        raise RuntimeError("BIRD18: " + op)
    return r


def ensure_folder(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def import_texture(stem, srgb):
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / (stem + ".png"))
    task.destination_path = LIFE + "/Textures"
    task.destination_name = stem
    task.replace_existing, task.automated, task.save = True, True, False
    TOOLS.import_asset_tasks([task])
    tex = check(ue.load_asset(f"{LIFE}/Textures/{stem}.{stem}"), "import " + stem)
    tex.set_editor_property("srgb", srgb)
    tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_DEFAULT)
    EAL.save_loaded_asset(tex)
    return tex


def import_skeletal():
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / "SK_ShoreBird.fbx")
    task.destination_path = LIFE + "/Meshes"
    task.destination_name = "SK_ShoreBird"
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
    return check(ue.load_asset(LIFE + "/Meshes/SK_ShoreBird.SK_ShoreBird"), "import skeletal mesh")


def find_anims():
    found = {}
    for path in EAL.list_assets(ROOT, recursive=True):
        asset = ue.load_asset(path)
        if not asset or asset.get_class().get_name() != "AnimSequence":
            continue
        name = asset.get_name()
        key = None
        for token, label in (("Idle", "idle"), ("Hop", "hop"), ("Fly", "fly"), ("Takeoff", "takeoff"), ("Land", "land")):
            if token.lower() in name.lower():
                key = label
                break
        if key:
            found[key] = asset
        else:
            found.setdefault("other", []).append(path)
    return found


def rename_anim(asset, dest_name):
    ensure_folder(LIFE + "/Anims")
    dest = LIFE + "/Anims/" + dest_name
    current = asset.get_path_name().split(".")[0]
    if current == dest:
        return check(ue.load_asset(dest + "." + dest_name), "load " + dest_name)
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    check(EAL.rename_asset(asset.get_path_name(), dest), "rename " + dest_name)
    return check(ue.load_asset(dest + "." + dest_name), "load " + dest_name)


def bird_material(albedo, rough):
    folder = LIFE + "/Materials"
    name = "M_ShoreBird"
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    g = Graph(folder, name)
    m = g.mat
    m.set_editor_property("used_with_skeletal_mesh", True)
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
    vc = _node(m, ue.MaterialExpressionVertexColor, -420, 80)
    mul_tex = _node(m, ue.MaterialExpressionMultiply, -160, 40)
    _link(alb, "RGB", mul_tex, "A")
    _link(g.inputs["Tint"][0], "", mul_tex, "B")
    mul_vc = _node(m, ue.MaterialExpressionMultiply, -40, 40)
    _link(mul_tex, "", mul_vc, "A")
    _link(vc, "", mul_vc, "B")
    _prop(mul_vc, "", MP.MP_BASE_COLOR)
    _prop(rgh, "R", MP.MP_ROUGHNESS)
    errs = MEL.recompile_material(m)
    if errs:
        raise RuntimeError(name + ": " + "\n".join(errs))
    EAL.save_asset(m.get_path_name())
    inst_name = "MI_ShoreBird"
    inst_path = folder + "/" + inst_name
    if EAL.does_asset_exist(inst_path):
        EAL.delete_asset(inst_path)
    mi = TOOLS.create_asset(inst_name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", m)
    EAL.save_asset(mi.get_path_name())
    return m, mi


def build():
    check(hasattr(ue, "ShoreBirdManager"), "ShoreBirdManager is not loaded")
    check((SOURCE / "SK_ShoreBird.fbx").exists(), "missing skeletal fbx")
    albedo = import_texture("T_Bird_Albedo", True)
    rough = import_texture("T_Bird_Rough", False)
    mesh = import_skeletal()
    anims = find_anims()
    needed = ("idle", "hop", "fly")
    missing = [k for k in needed if k not in anims]
    if missing:
        listed = list(EAL.list_assets(ROOT, recursive=True))
        raise RuntimeError("missing clips " + json.dumps(missing) + " found=" + json.dumps({k: str(v) for k, v in anims.items()}) + " assets=" + json.dumps(listed))
    idle = rename_anim(anims["idle"], "A_Bird_Idle")
    hop = rename_anim(anims["hop"], "A_Bird_Hop")
    fly = rename_anim(anims["fly"], "A_Bird_Fly")
    takeoff = rename_anim(anims["takeoff"], "A_Bird_Takeoff") if "takeoff" in anims else None
    land = rename_anim(anims["land"], "A_Bird_Land") if "land" in anims else None
    master, inst = bird_material(albedo, rough)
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
    for clip in (idle, hop, fly, takeoff, land, master, inst, albedo, rough):
        if clip:
            EAL.save_loaded_asset(clip)
    report = dict(
        mesh=mesh.get_path_name(),
        idle=idle.get_path_name(),
        hop=hop.get_path_name(),
        fly=fly.get_path_name(),
        takeoff=takeoff.get_path_name() if takeoff else None,
        land=land.get_path_name() if land else None,
        material=inst.get_path_name(),
    )
    (SAVED / "import_bird.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ue.log("BIRD18 import " + json.dumps(report))


build()
