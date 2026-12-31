"""Create Prototype 14.2 from a copy of Prototype 14. Only writes under Prototype14_2."""
import json
import os
import re
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import material_crab14_2 as crab_mats  # noqa: E402
import material_print14_2 as print_mats  # noqa: E402

OLD = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
ROOT = "/Game/IslandStyle/Prototype14_2"
LEVEL = ROOT + "/L_WildlifeLab"
LIFE = ROOT + "/LandWildlife"
SRC_MESH = "/Game/IslandStyle/Prototype14/LandWildlife/Meshes/SM_Crab_Beach"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_2"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
LOOKS = {
    "Coral": dict(ShellColor=(0.74, 0.28, 0.14), BellyColor=(0.88, 0.64, 0.40), ClawColor=(0.80, 0.34, 0.16)),
    "Sand": dict(ShellColor=(0.62, 0.42, 0.24), BellyColor=(0.80, 0.66, 0.44), ClawColor=(0.70, 0.46, 0.26)),
    "Rock": dict(ShellColor=(0.42, 0.28, 0.22), BellyColor=(0.62, 0.48, 0.36), ClawColor=(0.50, 0.32, 0.24)),
}
PLACEMENTS = [
    dict(label="WestSand", center=(-2600, 1400, 70), radius=620, count=4, variant=0),
    dict(label="MidSand", center=(-1800, 1600, 55), radius=640, count=4, variant=1),
    dict(label="EastSand", center=(-1000, 1800, 50), radius=560, count=3, variant=0),
    dict(label="RockyShore", center=(-3000, 1900, 40), radius=520, count=3, variant=2),
    dict(label="TideLine", center=(-2000, 2200, 30), radius=540, count=3, variant=1),
]


def check(r, op):
    if not r:
        raise RuntimeError("LIFE142: " + op)
    return r


def snake(k):
    k = k[1:] if re.match(r"b[A-Z]", k) else k
    return re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower()


def fill(obj, props):
    for k, v in props.items():
        obj.set_editor_property(snake(k), ue.Vector2D(*v) if isinstance(v, tuple) else v)
    return obj


def data(folder, name, cls, props=None):
    path = f"{LIFE}/{folder}/{name}"
    a = ue.load_asset(path) if EAL.does_asset_exist(path) else None
    if not a:
        f = ue.DataAssetFactory()
        f.set_editor_property("data_asset_class", cls)
        a = check(TOOLS.create_asset(name, f"{LIFE}/{folder}", cls, f), "create " + name)
    fill(a, props or {})
    EAL.save_loaded_asset(a)
    return a


def import_mesh(filename, dest_name):
    task = ue.AssetImportTask()
    task.filename = str(filename)
    task.destination_path = LIFE + "/Meshes"
    task.destination_name = dest_name
    task.replace_existing, task.automated, task.save = True, True, False
    TOOLS.import_asset_tasks([task])
    return check(ue.load_asset(f"{LIFE}/Meshes/{dest_name}.{dest_name}"), "import " + dest_name)


def inspect_surface(mgr):
    samples = []
    walk_above = []
    for x in range(-3200, -800, 80):
        for y in range(1200, 2400, 80):
            loc = ue.Vector(float(x), float(y), 40.0)
            walk = bool(mgr.is_walkable(loc))
            z = float(mgr.get_ground_height(loc))
            if walk:
                walk_above.append(z)
            if len(samples) < 24 and (x, y) in ((-2600, 1400), (-1800, 1600), (-2000, 2200), (-3000, 1900), (-1600, 2800)):
                samples.append(dict(xy=[x, y], walk=walk, z=round(z, 1)))
    grass = ue.Vector(-1600.0, 2800.0, 40.0)
    return dict(
        samples=samples,
        walkable_samples=len(walk_above),
        walk_z_min=round(min(walk_above), 1) if walk_above else None,
        walk_z_max=round(max(walk_above), 1) if walk_above else None,
        inland_grass_walkable=bool(mgr.is_walkable(grass)),
        inland_grass_z=round(float(mgr.get_ground_height(grass)), 1),
        beach_print=bool(mgr.is_walkable(ue.Vector(-1800.0, 1600.0, 40.0))),
    )


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    check(os.environ.get("LIFE142_REBUILD") == "1", "refusing to replace " + ROOT)
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        for a in list(EAL.list_assets(ROOT, recursive=True)):
            EAL.delete_asset(a)
        EAL.delete_directory(ROOT)

    master = crab_mats.master(LIFE + "/Materials", "M_Crab")
    variants = [crab_mats.instance(LIFE + "/Materials", "MI_Crab_" + k, master, v) for k, v in LOOKS.items()]
    print_mat = print_mats.master(LIFE + "/Materials", "M_CrabPrint")
    print_mesh = import_mesh(SOURCE / "SM_CrabPrint.obj", "SM_CrabPrint")
    print_mesh.set_material(0, print_mat)
    EAL.save_loaded_asset(print_mesh)

    mesh = check(EAL.duplicate_asset(SRC_MESH, LIFE + "/Meshes/SM_Crab_Beach"), "duplicate crab mesh")
    mesh.set_material(0, variants[0])
    EAL.save_loaded_asset(mesh)

    move = data("Movement", "DA_Move_Scuttle", ue.LandMovementProfile, dict(
        WalkSpeed=52, BurstSpeed=135, Acceleration=240, TurnRate=260, StepRate=8.6, BodyBob=1.55))
    mind = data("Behaviour", "DA_Behaviour_Beach", ue.LandBehaviourProfile, dict(
        BurstTime=(0.7, 1.7), PauseTime=(0.9, 2.5), ForageChance=0.3, ForageTime=(1.5, 3.0),
        Awareness=720, ReactionDelay=(0.12, 0.58), CalmDownTime=3.2, MaxRetreatTime=9,
        ShelterChance=0.86, ShelterRange=950, ShelterHold=(1.8, 3.4)))
    home = data("Habitats", "DA_Habitat_Beach", ue.LandHabitatDefinition, dict(
        HeightRange=(8, 280), MaxSlopeDegrees=28, ShoreAffinity=0.75, RockAffinity=0.55, DefaultRadius=600))
    species = data("Species", "DA_Crab_Beach", ue.LandSpecies, dict(
        Mesh=mesh, Variants=variants, Size=32, SizeVariation=0.12, Movement=move, Behaviour=mind, Habitat=home))
    places = [fill(ue.LandPlacement(), dict(
        Label=p["label"], Species=species, Center=ue.Vector(*p["center"]),
        Radius=p["radius"], Count=p["count"], Variant=p["variant"])) for p in PLACEMENTS]
    pop = data("Regions/ShelteredIsle", "DA_Population_BeachCrabs", ue.LandPopulation, dict(
        Placements=places, Seed=14, MaxAnimals=48))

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
        FootprintMesh=print_mesh,
        FootprintMaterial=print_mat,
        FootprintStride=17.0,
        FootprintLife=8.5,
        MaxFootprints=640,
        FootprintSandMaxHeight=130.0,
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
        draw_debug=bool(mgr.get_editor_property("draw_debug")),
        debug_meshes=bool(mgr.get_editor_property("debug_meshes")),
        surface=surface,
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        source_map=OLD,
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE142 built " + LEVEL + " " + json.dumps(report))


build()
