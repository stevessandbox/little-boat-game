"""Create Prototype 14 from a copy of Prototype 13.2. Only writes under Prototype14."""
import json
import math
import os
import re
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import material_crab14 as mats  # noqa: E402
from habitat14 import DISTURB, PLACEMENTS, VIEWS  # noqa: E402

OLD = "/Game/IslandStyle/Prototype13_2/L_GroundLab"
ROOT = "/Game/IslandStyle/Prototype14"
LEVEL = ROOT + "/L_WildlifeLab"
LIFE = ROOT + "/LandWildlife"
HYBRID = "/Game/IslandStyle/Prototype13_2/Materials/MI_Ground13_2_Hybrid"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
LOOKS = {
    "Coral": dict(ShellColor=(0.74, 0.28, 0.14), BellyColor=(0.88, 0.64, 0.40), ClawColor=(0.80, 0.34, 0.16)),
    "Sand": dict(ShellColor=(0.62, 0.42, 0.24), BellyColor=(0.80, 0.66, 0.44), ClawColor=(0.70, 0.46, 0.26)),
    "Rock": dict(ShellColor=(0.42, 0.28, 0.22), BellyColor=(0.62, 0.48, 0.36), ClawColor=(0.50, 0.32, 0.24)),
}


def check(r, op):
    if not r:
        raise RuntimeError("LIFE14: " + op)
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


def snapshot(eas):
    out = {}
    for a in eas.get_all_level_actors():
        l, r, s = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        row = [a.get_class().get_name(), [round(v, 2) for v in (l.x, l.y, l.z, r.pitch, r.yaw, r.roll, s.x, s.y, s.z)]]
        if isinstance(a, ue.LandscapeProxy):
            mat = a.get_editor_property("landscape_material")
            row.append(mat.get_path_name() if mat else None)
        elif isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            row += [w.get_editor_property(k).get_path_name() for k in ("water_material", "underwater_post_process_material")]
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("LIFE14_REBUILD") == "1", "refusing to replace " + ROOT)
        for a in list(EAL.list_assets(ROOT, recursive=True)):
            EAL.delete_asset(a)
        EAL.delete_directory(ROOT)
        leftover = EAL.list_assets(ROOT, recursive=True) if EAL.does_directory_exist(ROOT) else []
        check(not leftover, "clear previous Prototype14 assets: " + str(leftover[:6]))

    master = mats.master(LIFE + "/Materials", "M_Crab")
    variants = [mats.instance(LIFE + "/Materials", "MI_Crab_" + k, master, v) for k, v in LOOKS.items()]
    stats = ue.MaterialEditingLibrary.get_statistics(master)
    mesh = import_mesh("SM_Crab_Beach")
    mesh.set_material(0, variants[0])
    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    ns = sub.get_nanite_settings(mesh)
    if ns.get_editor_property("enabled"):
        ns.set_editor_property("enabled", False)
        sub.set_nanite_settings(mesh, ns, True)
    mesh.set_editor_property("positive_bounds_extension", ue.Vector(8, 8, 8))
    mesh.set_editor_property("negative_bounds_extension", ue.Vector(8, 8, 4))
    EAL.save_loaded_asset(mesh)

    move = data("Movement", "DA_Move_Scuttle", ue.LandMovementProfile, dict(
        WalkSpeed=52, BurstSpeed=135, Acceleration=240, TurnRate=260, StepRate=8.2, BodyBob=1.3))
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
    before = snapshot(eas)

    hybrid = check(ue.load_asset(HYBRID), "hybrid material")
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)][0]
    land.modify()
    land.set_editor_property("landscape_material", hybrid)
    land.set_editor_property("use_dynamic_material_instance", True)

    mgr = eas.spawn_actor_from_class(ue.LandWildlifeManager, ue.Vector(-1800, 1600, 40))
    mgr.set_actor_label("LandWildlife_ShelteredIsle")
    mgr.set_folder_path("LandWildlife")
    fill(mgr, dict(Population=pop))
    mgr.rebuild(1.0)
    st = mgr.get_stats()
    check(st.animals == sum(p["count"] for p in PLACEMENTS), f"spawned {st.animals}")

    dist = eas.spawn_actor_from_class(ue.LandDisturbanceActor, ue.Vector(*DISTURB["start"]))
    dist.set_actor_label("DevDisturbance_BeachPass")
    dist.set_folder_path("LandWildlife")
    fill(dist, dict(Start=ue.Vector(*DISTURB["start"]), End=ue.Vector(*DISTURB["end"]), Speed=DISTURB["speed"],
                    AutoStart=True, AutoStartDelay=6.0, ShowMarker=True))

    for v in VIEWS:
        eye, t = v["eye"], v["target"]
        dx, dy, dz = (t[i] - eye[i] for i in range(3))
        rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
        cam = eas.spawn_actor_from_class(ue.CameraActor, ue.Vector(*(q * 100 for q in eye)), rot)
        cam.set_actor_label("Life_" + v["name"])
        cam.set_folder_path("LandWildlife/ReviewCameras")
        cam.camera_component.set_editor_properties(dict(field_of_view=v["fov"], constrain_aspect_ratio=False))

    after = snapshot(eas)
    changed = []
    for key, row in before.items():
        if key not in after:
            changed.append("missing " + key)
        elif "Landscape" in row[0] or "Landscape" in key:
            continue
        elif before[key] != after[key]:
            changed.append(key)
    check(not changed, "existing actors changed: " + str(changed[:6]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    water = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBody)][0]
    life = [a.get_actor_label() for a in eas.get_all_level_actors() if a.get_class().get_name() == "AquaticLifeManager"]
    report = dict(
        actors_before=len(before), actors_after=len(after),
        animals=st.animals, walkable=st.walkable_cells, shelters=st.shelters, batches=st.batches,
        landscape=land.get_editor_property("landscape_material").get_path_name(),
        water=water.get_water_body_component().get_water_material().get_path_name(),
        aquatic=life,
        pixel_instructions=stats.get_editor_property("num_pixel_shader_instructions"),
        vertex_instructions=stats.get_editor_property("num_vertex_shader_instructions"),
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        hybrid=HYBRID,
    )
    (SAVED / "views.json").write_text(json.dumps(VIEWS, indent=1))
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE14 built " + LEVEL + " " + json.dumps(report))


build()
