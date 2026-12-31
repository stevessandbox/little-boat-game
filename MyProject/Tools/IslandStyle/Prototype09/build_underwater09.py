"""Create the underwater kit and the isolated Prototype 09 map from a copy of
Prototype 08. Only writes under /Game/IslandStyle/Prototype09."""
import json
import math
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bubbles09  # noqa: E402
import materials_underwater09 as mats  # noqa: E402
from palettes09 import PALETTES, linear  # noqa: E402

OLD_LEVEL = "/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration"
ROOT = "/Game/IslandStyle/Prototype09"
LEVEL = ROOT + "/L_ShelteredIsle_UnderwaterLife"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype09"
SOURCE = SAVED / "source"
EAL = ue.EditorAssetLibrary
COLORS = ("BaseColor", "BodyColor", "TipColor", "AccentColor")
TWEAKS = {"Shell": {"Roughness": 0.4, "DetailAmount": 0.3, "DetailScale": 0.3}, "Stone": {"Roughness": 0.85},
          "Golden": {"SwayStrength": 18.0}, "Muted": {"FillAmount": 0.2, "UnderwaterFill": 0.15}, "Teal": {"FillAmount": 0.4}}
COMP = {"Teal": {"Compensation": (1.5, 1.0, 1.0), "UnderwaterCompensation": (1.0, 0.9, 0.9)},
        "Muted": {"Compensation": (2.0, 0.9, 0.9), "UnderwaterCompensation": (1.1, 0.8, 0.85)}}


def check(r, op):
    if not r:
        raise RuntimeError("UW09: " + op)
    return r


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
    return check(ue.load_asset("{0}/{1}/{2}.{2}".format(ROOT, folder, src.stem)), "import " + filename)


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
                              for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)
                              if not c.static_mesh.get_path_name().startswith(ROOT)))
        elif isinstance(a, ue.LandscapeProxy):
            row.append(a.get_editor_property("landscape_material").get_path_name())
        elif isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            row += [w.get_editor_property(k).get_path_name() for k in ("water_material", "underwater_post_process_material")]
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def foliage_type(tools, name, info, mesh, pal, mi):
    fam, h = info["family"], info["max"][2]
    big, small = h > 1.1 or info["radius"] > 0.9, h < 0.25 and fam != "Coral"
    cull = 6000 if small else 16000 if big else 11000
    label = "FT_" + name[3:] + ("" if pal == info["palette"] else "_" + pal)
    ft = check(tools.create_asset(label, ROOT + "/FoliageTypes/" + fam, ue.FoliageType_InstancedStaticMesh,
                                  ue.FoliageType_InstancedStaticMeshFactory()), "foliage type")
    iv = ue.Int32Interval()
    iv.set_editor_property("min", 0)
    iv.set_editor_property("max", cull)
    sc = ue.FloatInterval()
    sc.set_editor_property("min", 0.8)
    sc.set_editor_property("max", 1.4)
    sway = fam == "Seaweed"
    props = dict(mesh=mesh, cull_distance=iv, cast_shadow=not small, affect_dynamic_indirect_lighting=False,
                 affect_distance_field_lighting=False, visible_in_ray_tracing=False, receives_decals=False,
                 evaluate_world_position_offset=sway, world_position_offset_disable_distance=5000 if sway else 0,
                 shadow_cache_invalidation_behavior=ue.ShadowCacheInvalidationBehavior.RIGID,
                 enable_density_scaling=not big, enable_cull_distance_scaling=True,
                 density=max(2.0, 20.0 / (info["radius"] * 2 + 0.3) ** 2), radius=info["radius"] * 90, scale_x=sc,
                 align_max_angle=15.0 if sway else 35.0)
    if pal != info["palette"]:
        props["override_materials"] = [mi]
    for k, v in props.items():
        ft.set_editor_property(k, v)
    EAL.save_loaded_asset(ft)
    return ft


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("UW09_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype09 assets")
    data = json.loads((SAVED / "underwater.json").read_text())
    kit = json.loads((SOURCE / "manifest.json").read_text())
    report = dict(materials={}, niagara=[])

    tex = import_file("T_Underwater09.png", "Textures")
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
    EAL.save_loaded_asset(tex)

    MI = {}
    for fam, pals in PALETTES.items():
        mf = f"{ROOT}/Materials/{fam}"
        m = mats.master(mf, fam, tex, [linear(c) for c in next(iter(pals.values()))])
        for p, cols in pals.items():
            MI[fam, p] = mats.instance(mf, f"MI_UW_{fam}_{p}", m, TWEAKS.get(p), {**dict(zip(COLORS, map(linear, cols))), **COMP.get(p, {})})
        report["materials"][fam] = ue.MaterialEditingLibrary.get_statistics(m).get_editor_property("num_pixel_shader_instructions")
    fx = ROOT + "/Effects"
    bmi = mats.instance(fx, "MI_UW_Bubble", mats.bubble(fx))
    NS = {k: bubbles09.build(fx, k, bmi, report["niagara"] if k == "Sparse" else []) for k in bubbles09.PRESETS}
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))

    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    tools = ue.AssetToolsHelpers.get_asset_tools()
    meshes, types = {}, {}
    for name, info in kit.items():
        fam = info["family"]
        mesh = import_file(name + ".fbx", "Meshes/" + fam)
        mesh.set_material(0, MI[fam, info["palette"]])
        ns = sub.get_nanite_settings(mesh)
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(mesh, ns, True)
        b = mesh.get_bounding_box()
        err = max(abs(b.min.x / 100 - info["min"][0]), abs(b.min.y / 100 + info["max"][1]), abs(b.max.z / 100 - info["max"][2]))
        check(err < 0.1, "import axes " + name + str(b))
        EAL.save_loaded_asset(mesh)
        meshes[name] = mesh
        types[name + "|" + info["palette"]] = foliage_type(tools, name, info, mesh, info["palette"], None)
    for key in data["instances"]:
        if key not in types:
            name, pal = key.split("|")
            types[key] = foliage_type(tools, name, kit[name], meshes[name], pal, MI[kit[name]["family"], pal])

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    total = 0
    for key, rows in data["instances"].items():
        xf = [ue.Transform(ue.Vector(*r[:3]), ue.MathLibrary.make_rot_from_zx(ue.Vector(*r[6:9]), ue.Vector(*r[3:6])),
                           ue.Vector(r[9], r[9], r[9])) for r in rows]
        ue.InstancedFoliageActor.add_instances_and_wait(world, types[key], xf)
        total += len(xf)
    comps = []
    for a in eas.get_all_level_actors():
        if isinstance(a, ue.InstancedFoliageActor):
            a.modify()
            comps += [c for c in a.get_components_by_class(ue.InstancedStaticMeshComponent) if c.static_mesh.get_path_name().startswith(ROOT)]
    placed = sum(c.get_instance_count() for c in comps)
    check(placed == total, f"placed {placed} of {total}")

    for i, e in enumerate(data["emitters"]):
        a = eas.spawn_actor_from_class(ue.NiagaraActor, ue.Vector(*e["p"]), ue.Rotator(0, 0, i * 47.0))
        a.set_actor_label(f"Bubbles_{i + 1:02d}_{e['rock']}")
        a.set_folder_path("Underwater/Bubbles")
        a.set_actor_scale3d(ue.Vector(e["size"], e["size"], e["size"]))
        c = a.niagara_component
        c.set_asset(NS[e["kind"]])
        c.set_cast_shadow(False)
    for v in json.loads((SAVED / "views.json").read_text()):
        e, t = v["eye"], v["target"]
        dx, dy, dz = (t[i] - e[i] for i in range(3))
        rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
        cam = eas.spawn_actor_from_class(ue.CameraActor, ue.Vector(*(q * 100 for q in e)), rot)
        cam.set_actor_label("UW_" + v["name"])
        cam.set_folder_path("Underwater/ReviewCameras")
        cam.camera_component.set_editor_properties(dict(field_of_view=v["fov"], constrain_aspect_ratio=False))

    after = snapshot(eas)
    changed = [k for k in before if before[k] != after.get(k)]
    check(not changed, "existing actors changed: " + str(changed[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report.update(actors_before=len(before), actors_after=len(after), instances=total, components=len(comps),
                  collision=sorted({str(c.get_collision_enabled()) for c in comps}),
                  component_class=sorted({c.get_class().get_name() for c in comps}))
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log(f"UW09 built {LEVEL}: {total} instances")


build()
