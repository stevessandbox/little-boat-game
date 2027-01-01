"""Create Prototype 15 from a copy of Prototype 14.4. Only writes under Prototype15."""
import json
import os
import re
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import material_crab15 as mats  # noqa: E402

OLD = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
OLD_ROOT = "/Game/IslandStyle/Prototype14_4"
ROOT = "/Game/IslandStyle/Prototype15"
LEVEL = ROOT + "/L_WildlifeLab"
LIFE = ROOT + "/LandWildlife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype15"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
LOOKS = {
    "Coral": dict(ShellColor=(0.88, 0.27, 0.12), BellyColor=(0.92, 0.72, 0.48), ClawColor=(0.92, 0.38, 0.16)),
    "Rust": dict(ShellColor=(0.72, 0.18, 0.10), BellyColor=(0.84, 0.58, 0.38), ClawColor=(0.78, 0.24, 0.12)),
    "Orange": dict(ShellColor=(0.90, 0.42, 0.10), BellyColor=(0.94, 0.74, 0.42), ClawColor=(0.86, 0.36, 0.12)),
}
PLACEMENTS = [
    dict(label="WestSand", center=(-2600, 1400, 70), radius=620, count=2, variant=0),
    dict(label="MidSand", center=(-1800, 1600, 55), radius=640, count=2, variant=1),
    dict(label="EastSand", center=(-1000, 1800, 50), radius=560, count=2, variant=2),
    dict(label="RockyShore", center=(-3000, 1900, 40), radius=520, count=2, variant=0),
    dict(label="TideLine", center=(-2000, 2200, 30), radius=540, count=1, variant=1),
]


def check(r, op):
    if not r:
        raise RuntimeError("LIFE15: " + op)
    return r


def snake(k):
    k = k[1:] if re.match(r"b[A-Z]", k) else k
    return re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower()


def fill(obj, props):
    for k, v in props.items():
        obj.set_editor_property(snake(k), ue.Vector2D(*v) if isinstance(v, tuple) else v)
    return obj


def dup(src, dst):
    if EAL.does_asset_exist(dst):
        EAL.delete_asset(dst)
    return check(EAL.duplicate_asset(src, dst), "duplicate " + dst)


def import_mesh(name):
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / (name + ".fbx"))
    task.destination_path = LIFE + "/Meshes"
    task.destination_name = name
    task.replace_existing, task.automated, task.save = True, True, False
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
    TOOLS.import_asset_tasks([task])
    return check(ue.load_asset(f"{LIFE}/Meshes/{name}.{name}"), "import " + name)


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    check(os.environ.get("LIFE15_REBUILD") == "1", "refusing to replace " + ROOT)
    check(hasattr(ue, "LandWildlifeManager"), "LandWildlifeManager is not loaded")
    check((SOURCE / "SM_Crab_Beach.fbx").exists(), "missing exported crab mesh")
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        for a in list(EAL.list_assets(ROOT, recursive=True)):
            EAL.delete_asset(a)
        EAL.delete_directory(ROOT)

    master = mats.master(LIFE + "/Materials", "M_Crab")
    variants = [mats.instance(LIFE + "/Materials", "MI_Crab_" + k, master, v) for k, v in LOOKS.items()]
    print_mat = dup(OLD_ROOT + "/LandWildlife/Materials/M_CrabPrint", LIFE + "/Materials/M_CrabPrint")
    print_mesh = dup(OLD_ROOT + "/LandWildlife/Meshes/SM_CrabPrint", LIFE + "/Meshes/SM_CrabPrint")
    print_mesh.set_material(0, print_mat)
    EAL.save_loaded_asset(print_mesh)
    mesh = import_mesh("SM_Crab_Beach")
    mesh.set_material(0, variants[0])
    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    ns = sub.get_nanite_settings(mesh)
    if ns.get_editor_property("enabled"):
        ns.set_editor_property("enabled", False)
        sub.set_nanite_settings(mesh, ns, True)
    mesh.set_editor_property("positive_bounds_extension", ue.Vector(10, 10, 10))
    mesh.set_editor_property("negative_bounds_extension", ue.Vector(10, 10, 4))
    EAL.save_loaded_asset(mesh)

    move = dup(OLD_ROOT + "/LandWildlife/Movement/DA_Move_Scuttle", LIFE + "/Movement/DA_Move_Scuttle")
    mind = dup(OLD_ROOT + "/LandWildlife/Behaviour/DA_Behaviour_Beach", LIFE + "/Behaviour/DA_Behaviour_Beach")
    home = dup(OLD_ROOT + "/LandWildlife/Habitats/DA_Habitat_Beach", LIFE + "/Habitats/DA_Habitat_Beach")
    species = dup(OLD_ROOT + "/LandWildlife/Species/DA_Crab_Beach", LIFE + "/Species/DA_Crab_Beach")
    fill(species, dict(Mesh=mesh, Variants=variants, Size=64, SizeVariation=0.10, Movement=move, Behaviour=mind, Habitat=home))
    EAL.save_loaded_asset(species)
    pop = dup(OLD_ROOT + "/LandWildlife/Regions/ShelteredIsle/DA_Population_BeachCrabs", LIFE + "/Regions/ShelteredIsle/DA_Population_BeachCrabs")
    places = [fill(ue.LandPlacement(), dict(
        Label=p["label"], Species=species, Center=ue.Vector(*p["center"]),
        Radius=p["radius"], Count=p["count"], Variant=p["variant"])) for p in PLACEMENTS]
    fill(pop, dict(Placements=places, Seed=15, MaxAnimals=24))
    EAL.save_loaded_asset(pop)
    for asset in (master, print_mat, move, mind, home):
        EAL.save_loaded_asset(asset)
    for variant in variants:
        EAL.save_loaded_asset(variant)

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)

    managers = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "LandWildlifeManager"]
    check(managers, "copied map is missing LandWildlifeManager")
    mgr = managers[0]
    mgr.set_actor_label("LandWildlife_ShelteredIsle")
    fill(mgr, dict(
        Population=pop,
        DrawDebug=False,
        DebugMeshes=False,
        EnableFootprints=True,
        AnatomicalFootprints=True,
        FootprintMesh=print_mesh,
        FootprintMaterial=print_mat,
        FootprintStride=17.0,
        FootprintLife=7.2,
        MaxFootprints=3072,
        FootprintSandMaxHeight=130.0,
        EnableSeparation=True,
        ImprovedSeparation=True,
        SeparationRadius=54.0,
        SeparationStrength=0.58,
        PersonalRadius=36.0,
        SocialRadius=72.0,
    ))
    mgr.rebuild(1.0)
    st = mgr.get_stats()
    check(st.animals == 9, f"spawned {st.animals}")

    for actor in eas.get_all_level_actors():
        if actor.get_class().get_name() == "LandDisturbanceActor":
            actor.set_editor_property("show_marker", False)

    bounds = mesh.get_bounds()
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report = dict(
        animals=st.animals, walkable=st.walkable_cells, shelters=st.shelters, batches=st.batches,
        size=64, size_variation=0.10, authored_width_cm=32,
        mesh_extent=[bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
        footprints=bool(mgr.get_editor_property("enable_footprints")),
        anatomical=bool(mgr.get_editor_property("anatomical_footprints")),
        separation=bool(mgr.get_editor_property("enable_separation")),
        improved_separation=bool(mgr.get_editor_property("improved_separation")),
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        source_map=OLD,
        looks=list(LOOKS),
        placements=PLACEMENTS,
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE15 built " + LEVEL + " " + json.dumps(report))


build()
