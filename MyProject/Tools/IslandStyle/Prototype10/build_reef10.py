"""Create the isolated Prototype 10 map from a copy of Prototype 09 and replace
only its underwater foliage. Only writes under /Game/IslandStyle/Prototype10."""
import json
import math
import os
from pathlib import Path

import unreal as ue

KIT_ROOT = "/Game/IslandStyle/Prototype09"
OLD_LEVEL = KIT_ROOT + "/L_ShelteredIsle_UnderwaterLife"
ROOT = "/Game/IslandStyle/Prototype10"
LEVEL = ROOT + "/L_ShelteredIsle_ReefComposition"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype10"
EAL = ue.EditorAssetLibrary


def check(r, op):
    if not r:
        raise RuntimeError("UW10: " + op)
    return r


def ours(c):
    return c.static_mesh is not None and c.static_mesh.get_path_name().startswith(KIT_ROOT)


def comps(eas):
    return [c for a in eas.get_all_level_actors() if isinstance(a, ue.InstancedFoliageActor)
            for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)]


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
                              for c in a.get_components_by_class(ue.InstancedStaticMeshComponent) if not ours(c)))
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
        check(os.environ.get("UW10_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype10 assets")
    data = json.loads((SAVED / "reef.json").read_text())
    kit = json.loads((SAVED.parent / "Prototype09" / "source" / "manifest.json").read_text())

    types, created = {}, []
    for key in data["instances"]:
        name, pal = key.split("|")
        fam = kit[name]["family"]
        base = f"FoliageTypes/{fam}/FT_{name[3:]}"
        rel = base + ("" if pal == kit[name]["palette"] else "_" + pal)
        if EAL.does_asset_exist(f"{KIT_ROOT}/{rel}"):
            types[key] = ue.load_asset(f"{KIT_ROOT}/{rel}")
            continue
        # A colour combination Prototype 09 never used gets its own type here.
        ft = check(EAL.duplicate_asset(f"{KIT_ROOT}/{base}", f"{ROOT}/{rel}"), "duplicate " + rel)
        mi = None if pal == kit[name]["palette"] else check(ue.load_asset(f"{KIT_ROOT}/Materials/{fam}/MI_UW_{fam}_{pal}"), pal)
        ft.set_editor_property("override_materials", [mi] if mi else [])
        EAL.save_loaded_asset(ft)
        types[key] = ft
        created.append(rel)

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD_LEVEL), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    removed = sum(c.get_instance_count() for c in comps(eas) if ours(c))
    for a in EAL.list_assets(KIT_ROOT + "/FoliageTypes", recursive=True):
        ue.InstancedFoliageActor.remove_all_instances(world, ue.load_asset(a))
    left = sum(c.get_instance_count() for c in comps(eas) if ours(c))
    check(left == 0, f"{left} old instances remain")

    total = 0
    for key, rows in data["instances"].items():
        xf = [ue.Transform(ue.Vector(*r[:3]), ue.MathLibrary.make_rot_from_zx(ue.Vector(*r[6:9]), ue.Vector(*r[3:6])),
                           ue.Vector(r[9], r[9], r[10])) for r in rows]
        ue.InstancedFoliageActor.add_instances_and_wait(world, types[key], xf)
        total += len(xf)
    for a in eas.get_all_level_actors():
        if isinstance(a, ue.InstancedFoliageActor):
            a.modify()
    mine = [c for c in comps(eas) if ours(c) and c.get_instance_count()]
    placed = sum(c.get_instance_count() for c in mine)
    check(placed == total, f"placed {placed} of {total}")

    for v in json.loads((SAVED / "views.json").read_text()):
        e, t = v["eye"], v["target"]
        dx, dy, dz = (t[i] - e[i] for i in range(3))
        rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
        cam = eas.spawn_actor_from_class(ue.CameraActor, ue.Vector(*(q * 100 for q in e)), rot)
        cam.set_actor_label("Reef_" + v["name"])
        cam.set_folder_path("Underwater/CompositionCameras")
        cam.camera_component.set_editor_properties(dict(field_of_view=v["fov"], constrain_aspect_ratio=False))

    after = snapshot(eas)
    changed = [k for k in before if before[k] != after.get(k)]
    check(not changed, "existing actors changed: " + str(changed[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    report = dict(actors_before=len(before), actors_after=len(after), removed=removed, instances=total, components=len(mine),
                  new_foliage_types=len(created), collision=sorted({str(c.get_collision_enabled()) for c in mine}))
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log(f"UW10 built {LEVEL}: {report}")


build()
