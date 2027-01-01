"""Create Prototype 16 from a copy of Prototype 15. Only writes under Prototype16."""
import json
import os
import re
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import material_cutout16 as mats  # noqa: E402

OLD = "/Game/IslandStyle/Prototype15/L_WildlifeLab"
OLD_ROOT = "/Game/IslandStyle/Prototype15"
ROOT = "/Game/IslandStyle/Prototype16"
LEVEL = ROOT + "/L_WildlifeLab"
LIFE = ROOT + "/LandWildlife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype16"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
PARTS = [
    ("T_shadow", "MI_Shadow", True),
    ("T_pose_idle", "MI_Idle", False),
    ("T_pose_scuttle_a", "MI_ScuttleA", False),
    ("T_pose_scuttle_b", "MI_ScuttleB", False),
    ("T_pose_alert", "MI_Alert", False),
    ("T_pose_threat", "MI_Threat", False),
    ("T_pose_retreat", "MI_Retreat", False),
]


def check(r, op):
    if not r:
        raise RuntimeError("LIFE16: " + op)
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


def import_texture(stem):
    task = ue.AssetImportTask()
    task.filename = str(SOURCE / (stem + ".png"))
    task.destination_path = ROOT + "/Textures"
    task.destination_name = stem
    task.replace_existing, task.automated, task.save = True, True, False
    TOOLS.import_asset_tasks([task])
    tex = check(ue.load_asset(f"{ROOT}/Textures/{stem}.{stem}"), "import " + stem)
    tex.set_editor_property("srgb", True)
    # Uncompressed RGBA keeps the keyed paint. Clamp stops the card edge from wrapping.
    tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("lod_group", ue.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property("filter", ue.TextureFilter.TF_BILINEAR)
    tex.set_editor_property("never_stream", True)
    tex.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
    EAL.save_loaded_asset(tex)
    return tex


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    check(os.environ.get("LIFE16_REBUILD") == "1", "refusing to replace " + ROOT)
    check(hasattr(ue, "LandWildlifeManager"), "LandWildlifeManager is not loaded")
    check((SOURCE / "T_pose_idle.png").exists(), "missing idle pose texture")
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        for a in list(EAL.list_assets(ROOT, recursive=True)):
            EAL.delete_asset(a)
        EAL.delete_directory(ROOT)

    textures = {stem: import_texture(stem) for stem, _, _ in PARTS}
    card = mats.master_card(ROOT + "/Materials")
    shadow = mats.master_shadow(ROOT + "/Materials")
    instances = {}
    for stem, mi_name, is_shadow in PARTS:
        parent = shadow if is_shadow else card
        instances[mi_name] = mats.instance(ROOT + "/Materials", mi_name, parent, textures[stem])

    mesh = dup(OLD_ROOT + "/LandWildlife/Meshes/SM_Crab_Beach", LIFE + "/Meshes/SM_Crab_Beach")
    print_mat = dup(OLD_ROOT + "/LandWildlife/Materials/M_CrabPrint", LIFE + "/Materials/M_CrabPrint")
    print_mesh = dup(OLD_ROOT + "/LandWildlife/Meshes/SM_CrabPrint", LIFE + "/Meshes/SM_CrabPrint")
    print_mesh.set_material(0, print_mat)
    EAL.save_loaded_asset(print_mesh)
    variants = [
        dup(OLD_ROOT + "/LandWildlife/Materials/MI_Crab_Coral", LIFE + "/Materials/MI_Crab_Coral"),
        dup(OLD_ROOT + "/LandWildlife/Materials/MI_Crab_Rust", LIFE + "/Materials/MI_Crab_Rust"),
        dup(OLD_ROOT + "/LandWildlife/Materials/MI_Crab_Orange", LIFE + "/Materials/MI_Crab_Orange"),
    ]
    master = dup(OLD_ROOT + "/LandWildlife/Materials/M_Crab", LIFE + "/Materials/M_Crab")
    move = dup(OLD_ROOT + "/LandWildlife/Movement/DA_Move_Scuttle", LIFE + "/Movement/DA_Move_Scuttle")
    mind = dup(OLD_ROOT + "/LandWildlife/Behaviour/DA_Behaviour_Beach", LIFE + "/Behaviour/DA_Behaviour_Beach")
    home = dup(OLD_ROOT + "/LandWildlife/Habitats/DA_Habitat_Beach", LIFE + "/Habitats/DA_Habitat_Beach")
    species = dup(OLD_ROOT + "/LandWildlife/Species/DA_Crab_Beach", LIFE + "/Species/DA_Crab_Beach")
    fill(species, dict(Mesh=mesh, Variants=variants, Size=64, SizeVariation=0.10, Movement=move, Behaviour=mind, Habitat=home))
    EAL.save_loaded_asset(species)
    pop = dup(OLD_ROOT + "/LandWildlife/Regions/ShelteredIsle/DA_Population_BeachCrabs", LIFE + "/Regions/ShelteredIsle/DA_Population_BeachCrabs")
    places = []
    old_pop = ue.load_asset(OLD_ROOT + "/LandWildlife/Regions/ShelteredIsle/DA_Population_BeachCrabs.DA_Population_BeachCrabs")
    for p in old_pop.get_editor_property("placements"):
        places.append(fill(ue.LandPlacement(), dict(
            Label=p.get_editor_property("label"),
            Species=species,
            Center=p.get_editor_property("center"),
            Radius=p.get_editor_property("radius"),
            Count=p.get_editor_property("count"),
            Variant=p.get_editor_property("variant"),
        )))
    fill(pop, dict(Placements=places, Seed=15, MaxAnimals=24))
    EAL.save_loaded_asset(pop)
    for asset in (master, print_mat, move, mind, home, mesh, card, shadow):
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

    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report = dict(
        animals=st.animals, walkable=st.walkable_cells, shelters=st.shelters, batches=st.batches,
        size=64, size_variation=0.10, authored_width_cm=32,
        source_map=OLD,
        textures=len(textures),
        materials=len(instances) + 2,
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        poses=json.loads((SOURCE / "poses.json").read_text(encoding="utf-8")),
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE16 built " + LEVEL + " " + json.dumps({k: report[k] for k in report if k != "poses"}))


build()
