"""Create Prototype 18 from a copy of Prototype 17. Only writes under Prototype18."""
import json
import os
import re
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True

OLD = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
ROOT = "/Game/IslandStyle/Prototype18"
LEVEL = ROOT + "/L_WildlifeLab"
LIFE = ROOT + "/ShoreBird"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype18"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
PLACEMENTS = [
    dict(label="RockyWest", center=(-3180, 3040, 50), radius=420, count=1, prefer=True),
    dict(label="RockyMid", center=(-2720, 1800, 48), radius=380, count=1, prefer=True),
    dict(label="BeachWest", center=(-2480, 1880, 46), radius=400, count=1, prefer=False),
    dict(label="BeachMid", center=(-2060, 1760, 44), radius=400, count=1, prefer=False),
    dict(label="TideRock", center=(-3480, 2680, 42), radius=420, count=1, prefer=True),
]


def check(r, op):
    if not r:
        raise RuntimeError("LIFE18: " + op)
    return r


def snake(k):
    k = k[1:] if re.match(r"b[A-Z]", k) else k
    return re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower()


def fill(obj, props):
    for k, v in props.items():
        obj.set_editor_property(snake(k), ue.Vector2D(*v) if isinstance(v, tuple) else v)
    return obj


def ensure_folder(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def create_asset(name, folder, cls):
    ensure_folder(folder)
    path = folder + "/" + name
    existing = ue.load_asset(path + "." + name)
    if existing:
        return existing
    factory = ue.DataAssetFactory()
    try:
        factory.set_editor_property("data_asset_class", cls)
    except Exception:
        pass
    asset = TOOLS.create_asset(name, folder, cls, factory)
    return check(asset, "create " + path)


def look_at(cam, target):
    loc = cam.get_actor_location()
    direction = target - loc
    rot = direction.rotator()
    cam.set_actor_rotation(rot, False)


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    check(os.environ.get("LIFE18_REBUILD") == "1", "refusing to replace " + ROOT)
    check(hasattr(ue, "ShoreBirdManager"), "ShoreBirdManager is not loaded")
    check(hasattr(ue, "LandWildlifeManager"), "LandWildlifeManager is not loaded")

    mesh = check(ue.load_asset(LIFE + "/Meshes/SK_ShoreBird.SK_ShoreBird"), "bird mesh")
    inst = check(ue.load_asset(LIFE + "/Materials/MI_ShoreBird.MI_ShoreBird"), "bird material")
    idle = check(ue.load_asset(LIFE + "/Anims/A_Bird_Idle.A_Bird_Idle"), "idle")
    hop = check(ue.load_asset(LIFE + "/Anims/A_Bird_Hop.A_Bird_Hop"), "hop")
    fly = check(ue.load_asset(LIFE + "/Anims/A_Bird_Fly.A_Bird_Fly"), "fly")
    takeoff = ue.load_asset(LIFE + "/Anims/A_Bird_Takeoff.A_Bird_Takeoff")
    land = ue.load_asset(LIFE + "/Anims/A_Bird_Land.A_Bird_Land")

    species = create_asset("DA_Bird_Shore", LIFE + "/Species", ue.BirdSpecies)
    fill(species, dict(
        Mesh=mesh, Material=inst, IdleAnim=idle, HopAnim=hop, FlyAnim=fly,
        TakeoffAnim=takeoff, LandAnim=land, Size=22.0, SizeVariation=0.08,
    ))
    EAL.save_loaded_asset(species)

    pop = create_asset("DA_Population_ShoreBirds", LIFE + "/Regions/ShelteredIsle", ue.BirdPopulation)
    places = [fill(ue.BirdPlacement(), dict(
        Label=p["label"], Center=ue.Vector(*p["center"]), Radius=p["radius"],
        Count=p["count"], PreferPerch=p["prefer"],
    )) for p in PLACEMENTS]
    fill(pop, dict(Species=species, Placements=places, Seed=18, MaxBirds=8))
    EAL.save_loaded_asset(pop)

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_asset_exist(LEVEL):
        EAL.delete_asset(LEVEL)
    check(les.new_level_from_template(LEVEL, OLD), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)

    existing = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "ShoreBirdManager"]
    for actor in existing:
        eas.destroy_actor(actor)

    mgr = eas.spawn_actor_from_class(ue.ShoreBirdManager, ue.Vector(-2600, 1860, 80), ue.Rotator(0, 0, 0))
    check(mgr, "spawn ShoreBirdManager")
    mgr.set_actor_label("ShoreBird_ShelteredIsle")
    fill(mgr, dict(Population=pop, DrawDebug=False))
    mgr.rebuild()
    st = mgr.get_stats()
    check(st.birds >= 4, f"spawned {st.birds}")

    cameras = {a.get_actor_label(): a for a in eas.get_all_level_actors() if a.get_class().get_name() == "CameraActor"}
    bird0 = mgr.get_bird(0)
    close_target = bird0.location + ue.Vector(0, 0, 12)
    if "Bird_01_Close" in cameras:
        close = cameras["Bird_01_Close"]
    else:
        close = eas.spawn_actor_from_class(ue.CameraActor, close_target + ue.Vector(70, -90, 28), ue.Rotator(-12, 130, 0))
        close.set_actor_label("Bird_01_Close")
    close.set_actor_location(close_target + ue.Vector(78, -96, 26), False, True)
    look_at(close, close_target)
    close.camera_component.set_field_of_view(50.0)

    mid_target = ue.Vector(-2700, 1860, 70)
    if "Bird_02_Mid" in cameras:
        mid = cameras["Bird_02_Mid"]
    else:
        mid = eas.spawn_actor_from_class(ue.CameraActor, mid_target + ue.Vector(420, -520, 180), ue.Rotator(-16, 130, 0))
        mid.set_actor_label("Bird_02_Mid")
    mid.set_actor_location(mid_target + ue.Vector(460, -540, 190), False, True)
    look_at(mid, mid_target)
    mid.camera_component.set_field_of_view(55.0)

    far_target = ue.Vector(-2400, 1800, 40)
    if "Bird_03_Far" in cameras:
        far = cameras["Bird_03_Far"]
    else:
        far = eas.spawn_actor_from_class(ue.CameraActor, far_target + ue.Vector(1400, -900, 420), ue.Rotator(-18, 145, 0))
        far.set_actor_label("Bird_03_Far")
    far.set_actor_location(far_target + ue.Vector(1500, -980, 460), False, True)
    look_at(far, far_target)
    far.camera_component.set_field_of_view(60.0)

    rows = []
    for i in range(mgr.get_bird_count()):
        b = mgr.get_bird(i)
        rows.append(dict(i=i, placement=str(b.placement), state=str(b.state), perch=b.perch,
                         x=round(b.location.x, 1), y=round(b.location.y, 1), z=round(b.location.z, 1),
                         nerve=round(b.nerve, 3)))
    perches = []
    for i in range(mgr.get_perch_count()):
        p = mgr.get_perch(i)
        perches.append(dict(i=i, label=str(p.label), x=round(p.location.x, 1), y=round(p.location.y, 1),
                            z=round(p.location.z, 1), score=round(p.score, 3)))

    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report = dict(
        birds=st.birds, perches=st.perches, walkable=st.walkable_cells,
        source_map=OLD, placements=PLACEMENTS, rows=rows, perch_rows=perches,
        assets=len(EAL.list_assets(ROOT, recursive=True)),
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ue.log("LIFE18 built " + LEVEL + " " + json.dumps(report))


build()
