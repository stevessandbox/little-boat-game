"""Create Prototype 14.4 from a copy of Prototype 14.3. Only writes under Prototype14_4."""
import json
import os
import re
from pathlib import Path

import unreal as ue

OLD = "/Game/IslandStyle/Prototype14_3/L_WildlifeLab"
OLD_ROOT = "/Game/IslandStyle/Prototype14_3"
ROOT = "/Game/IslandStyle/Prototype14_4"
LEVEL = ROOT + "/L_WildlifeLab"
LIFE = ROOT + "/LandWildlife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_4"
EAL = ue.EditorAssetLibrary
LOOKS = ("Coral", "Sand", "Rock")
PLACEMENTS = [
    dict(label="WestSand", center=(-2600, 1400, 70), radius=620, count=4, variant=0),
    dict(label="MidSand", center=(-1800, 1600, 55), radius=640, count=4, variant=1),
    dict(label="EastSand", center=(-1000, 1800, 50), radius=560, count=3, variant=0),
    dict(label="RockyShore", center=(-3000, 1900, 40), radius=520, count=3, variant=2),
    dict(label="TideLine", center=(-2000, 2200, 30), radius=540, count=3, variant=1),
]


def check(r, op):
    if not r:
        raise RuntimeError("LIFE144: " + op)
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


def inspect_surface(mgr):
    walk_above = []
    for x in range(-3200, -800, 80):
        for y in range(1200, 2400, 80):
            loc = ue.Vector(float(x), float(y), 40.0)
            if mgr.is_walkable(loc):
                walk_above.append(float(mgr.get_ground_height(loc)))
    grass = ue.Vector(-1600.0, 2800.0, 40.0)
    return dict(
        walkable_samples=len(walk_above),
        walk_z_min=round(min(walk_above), 1) if walk_above else None,
        walk_z_max=round(max(walk_above), 1) if walk_above else None,
        inland_grass_walkable=bool(mgr.is_walkable(grass)),
        beach_print=bool(mgr.is_walkable(ue.Vector(-1800.0, 1600.0, 40.0))),
    )


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    check(os.environ.get("LIFE144_REBUILD") == "1", "refusing to replace " + ROOT)
    check(hasattr(ue, "LandWildlifeManager"), "LandWildlifeManager is not loaded")
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        for a in list(EAL.list_assets(ROOT, recursive=True)):
            EAL.delete_asset(a)
        EAL.delete_directory(ROOT)

    master = dup(OLD_ROOT + "/LandWildlife/Materials/M_Crab", LIFE + "/Materials/M_Crab")
    variants = [
        dup(OLD_ROOT + "/LandWildlife/Materials/MI_Crab_" + k, LIFE + "/Materials/MI_Crab_" + k)
        for k in LOOKS
    ]
    print_mat = dup(OLD_ROOT + "/LandWildlife/Materials/M_CrabPrint", LIFE + "/Materials/M_CrabPrint")
    print_mesh = dup(OLD_ROOT + "/LandWildlife/Meshes/SM_CrabPrint", LIFE + "/Meshes/SM_CrabPrint")
    print_mesh.set_material(0, print_mat)
    EAL.save_loaded_asset(print_mesh)
    mesh = dup(OLD_ROOT + "/LandWildlife/Meshes/SM_Crab_Beach", LIFE + "/Meshes/SM_Crab_Beach")
    mesh.set_material(0, variants[0])
    EAL.save_loaded_asset(mesh)

    move = dup(OLD_ROOT + "/LandWildlife/Movement/DA_Move_Scuttle", LIFE + "/Movement/DA_Move_Scuttle")
    mind = dup(OLD_ROOT + "/LandWildlife/Behaviour/DA_Behaviour_Beach", LIFE + "/Behaviour/DA_Behaviour_Beach")
    home = dup(OLD_ROOT + "/LandWildlife/Habitats/DA_Habitat_Beach", LIFE + "/Habitats/DA_Habitat_Beach")
    species = dup(OLD_ROOT + "/LandWildlife/Species/DA_Crab_Beach", LIFE + "/Species/DA_Crab_Beach")
    fill(species, dict(Mesh=mesh, Variants=variants, Movement=move, Behaviour=mind, Habitat=home))
    EAL.save_loaded_asset(species)
    pop = dup(OLD_ROOT + "/LandWildlife/Regions/ShelteredIsle/DA_Population_BeachCrabs", LIFE + "/Regions/ShelteredIsle/DA_Population_BeachCrabs")
    places = [fill(ue.LandPlacement(), dict(
        Label=p["label"], Species=species, Center=ue.Vector(*p["center"]),
        Radius=p["radius"], Count=p["count"], Variant=p["variant"])) for p in PLACEMENTS]
    fill(pop, dict(Placements=places, Seed=14, MaxAnimals=48))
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
    check(st.animals == 17, f"spawned {st.animals}")

    for actor in eas.get_all_level_actors():
        if actor.get_class().get_name() == "LandDisturbanceActor":
            actor.set_editor_property("show_marker", False)

    surface = inspect_surface(mgr)
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report = dict(
        animals=st.animals, walkable=st.walkable_cells, shelters=st.shelters, batches=st.batches,
        footprints=bool(mgr.get_editor_property("enable_footprints")),
        anatomical=bool(mgr.get_editor_property("anatomical_footprints")),
        separation=bool(mgr.get_editor_property("enable_separation")),
        improved_separation=bool(mgr.get_editor_property("improved_separation")),
        max_footprints=int(mgr.get_editor_property("max_footprints")),
        draw_debug=bool(mgr.get_editor_property("draw_debug")),
        debug_meshes=bool(mgr.get_editor_property("debug_meshes")),
        surface=surface,
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        source_map=OLD,
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE144 built " + LEVEL + " " + json.dumps(report))


build()
