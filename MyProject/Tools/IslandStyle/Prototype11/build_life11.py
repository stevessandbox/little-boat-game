"""Create the fish assets and the isolated Prototype 11 map from a copy of
Prototype 10. Only writes under /Game/IslandStyle/Prototype11."""
import json
import math
import os
import re
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import material_fish11 as mats  # noqa: E402
from species11 import BEHAVIOUR, HABITAT, LOOKS, MOVEMENT, SPECIES, linear  # noqa: E402

OLD_LEVEL = "/Game/IslandStyle/Prototype10/L_ShelteredIsle_ReefComposition"
ROOT = "/Game/IslandStyle/Prototype11"
LEVEL = ROOT + "/L_ShelteredIsle_ReefLife"
LIFE = ROOT + "/AquaticLife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype11"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()


def check(r, op):
    if not r:
        raise RuntimeError("UW11: " + op)
    return r


def snake(k):
    k = k[1:] if re.match(r"b[A-Z]", k) else k
    return re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower()


def fill(obj, props):
    for k, v in props.items():
        obj.set_editor_property(snake(k), ue.Vector2D(*v) if isinstance(v, tuple) else v)
    return obj


def data(folder, name, cls, props=None):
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
        if isinstance(a, ue.StaticMeshActor):
            c = a.static_mesh_component
            row += [c.static_mesh.get_path_name(), c.get_material(0).get_path_name(), str(c.get_collision_enabled())]
        elif isinstance(a, ue.InstancedFoliageActor):
            row.append(sorted((c.static_mesh.get_path_name(), c.get_instance_count())
                              for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)))
        elif isinstance(a, ue.LandscapeProxy):
            row.append(a.get_editor_property("landscape_material").get_path_name())
        elif isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            row += [w.get_editor_property(k).get_path_name() for k in ("water_material", "underwater_post_process_material")]
        elif isinstance(a, ue.NiagaraActor):
            row.append(a.niagara_component.get_asset().get_path_name())
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("UW11_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_asset(LEVEL)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype11 assets")
    load = lambda n: json.loads((SAVED / n).read_text())
    man = load("source/manifest.json")
    lin = lambda d: {k: linear(v) for k, v in d.items()}

    first = next(iter(LOOKS.values()))
    master = mats.master(LIFE + "/Materials", "M_Fish", dict(vectors=lin(first["vectors"]), scalars=first["scalars"]))
    MI = {k: mats.instance(f"{LIFE}/Materials/{k.split('_')[0]}", "MI_Fish_" + k, master, v["scalars"], lin(v["vectors"])) for k, v in LOOKS.items()}
    stats = ue.MaterialEditingLibrary.get_statistics(master)

    MV = {k: data("Movement", "DA_Move_" + k, ue.AquaticMovementProfile, v) for k, v in MOVEMENT.items()}
    BH = {k: data("Behaviour", "DA_Behaviour_" + k, ue.AquaticBehaviourProfile, v) for k, v in BEHAVIOUR.items()}
    HB = {k: data("Habitats", "DA_Habitat_" + k, ue.AquaticHabitatDefinition, v) for k, v in HABITAT.items()}
    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    SP = {}
    for name, s in SPECIES.items():
        s = dict(s)
        mesh = import_mesh("SM_Fish_" + name)
        looks = [MI[f"{name}_{l}"] for l in s.pop("Looks")]
        mesh.set_material(0, looks[0])
        ns = sub.get_nanite_settings(mesh)
        if ns.get_editor_property("enabled"):
            ns.set_editor_property("enabled", False)
            sub.set_nanite_settings(mesh, ns, True)
        b = mesh.get_bounding_box()
        check(abs(b.max.x - 50) < 2 and abs(b.max.z / 100 - man[name]["max"][2]) < 0.02, f"import axes {name} {b}")
        check(sub.get_num_uv_channels(mesh, 0) == 2, "uv channels " + name)
        mesh.set_editor_property("positive_bounds_extension", ue.Vector(0, 30, 10))
        mesh.set_editor_property("negative_bounds_extension", ue.Vector(0, 30, 20))
        EAL.save_loaded_asset(mesh)
        s.update(Mesh=mesh, Variants=looks, HalfHeight=man[name]["half_height"], Movement=MV[s["Movement"]],
                 Behaviour=BH[s["Behaviour"]], Habitat=HB[s["Habitat"]])
        SP[name] = data("Species", "DA_Fish_" + name, ue.AquaticSpecies, s)

    e = load("environment.json")
    env = data("Regions/ShelteredIsle", "DA_Env_ShelteredIsle", ue.AquaticEnvironment)
    kinds = dict(coral=ue.AquaticFeatureType.CORAL, weed=ue.AquaticFeatureType.WEED, rock=ue.AquaticFeatureType.ROCK)
    feats = [fill(ue.AquaticFeature(), dict(Location=ue.Vector(*f["p"]), Radius=f["r"], Type=kinds[f["type"]])) for f in e["features"]]
    check(env.set_grid(ue.Vector2D(*e["origin"]), e["cell"], e["nx"], e["ny"], e["water"], e["floor"], e["cover"],
                       e["coral"], e["weed"], e["rock"], feats), "environment grid")
    EAL.save_loaded_asset(env)
    places = [fill(ue.AquaticPlacement(), dict(Label=p["label"], Species=SP[p["species"]], Center=ue.Vector(*p["center"]),
                                               Radius=p["radius"], Count=p["count"], Variant=p["variant"])) for p in load("population.json")]
    pop = data("Regions/ShelteredIsle", "DA_Population_ShelteredIsle", ue.AquaticPopulation, dict(Placements=places, Seed=11))

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    mgr = eas.spawn_actor_from_class(ue.AquaticLifeManager, ue.Vector(-2000, 6500, 0))
    mgr.set_actor_label("AquaticLife_ShelteredIsle")
    mgr.set_folder_path("AquaticLife")
    fill(mgr, dict(Population=pop, Environment=env))
    mgr.rebuild(1.0)
    st = mgr.get_stats()
    check(st.individuals + st.school_fish == sum(p["count"] for p in load("population.json")), f"spawned {st.individuals}+{st.school_fish}")
    # Compare the baked floor with the native water query.
    w = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBody)][0].get_water_body_component()
    diffs = []
    for x, y in ((-1600, 4000), (-4200, 5600), (-1700, 6600), (300, 7500)):
        diffs.append(round(-w.get_water_surface_info_at_location(ue.Vector(x, y, 0), True)[3] - mgr.get_floor_height(ue.Vector(x, y, 0)), 1))

    for v in load("views.json"):
        eye, t = v["eye"], v["target"]
        dx, dy, dz = (t[i] - eye[i] for i in range(3))
        rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
        cam = eas.spawn_actor_from_class(ue.CameraActor, ue.Vector(*(q * 100 for q in eye)), rot)
        cam.set_actor_label("Life_" + v["name"])
        cam.set_folder_path("AquaticLife/ReviewCameras")
        cam.camera_component.set_editor_properties(dict(field_of_view=v["fov"], constrain_aspect_ratio=False))

    after = snapshot(eas)
    changed = [k for k in before if before[k] != after.get(k)]
    check(not changed, "existing actors changed: " + str(changed[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report = dict(actors_before=len(before), actors_after=len(after), individuals=st.individuals, school_fish=st.school_fish,
                  schools=st.schools, batches=st.batches, water_level=st.water_level, floor_vs_query_cm=diffs,
                  pixel_instructions=stats.get_editor_property("num_pixel_shader_instructions"),
                  vertex_instructions=stats.get_editor_property("num_vertex_shader_instructions"),
                  assets=len(EAL.list_assets(ROOT, recursive=True)))
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log(f"UW11 built {LEVEL}: {report}")


build()
