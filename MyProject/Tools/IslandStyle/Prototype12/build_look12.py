"""Copy Prototype 11 and assign isolated Prototype 12 water instances.

Only writes under /Game/IslandStyle/Prototype12. Prototype 03 water assets
and the Prototype 11 map stay untouched.
"""
import json
import math
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks12 import LOOKS, UNDERWATER  # noqa: E402

OLD = "/Game/IslandStyle/Prototype11/L_ShelteredIsle_ReefLife"
ROOT = "/Game/IslandStyle/Prototype12"
LEVEL = ROOT + "/L_ShelteredIsle_ReefLook"
WATER = ROOT + "/Water"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()

OCEAN = "/Game/IslandStyle/Prototype03/Water/MI_Water_Ocean"
LOD = "/Game/IslandStyle/Prototype03/Water/MI_Water_Ocean_LOD"
FAR = "/Game/IslandStyle/Prototype03/Water/MI_Water_FarMesh"
UNDER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume"

VIEWS = [
    dict(name="01_SailingReef", eye=[-14, 82, 5.5], target=[-22, 62, -1], fov=65),
    dict(name="02_SailingShallow", eye=[-10, 58, 4.2], target=[-16, 50, -0.6], fov=62),
    dict(name="03_SailingDeep", eye=[-18, 92, 5.8], target=[-22, 78, -4], fov=62),
    dict(name="04_AboveReef", eye=[-25, 74, 13], target=[-27, 58, -2.5], fov=58),
    dict(name="05_NearSurface", eye=[-17, 72, 1.8], target=[-19, 66, -2], fov=65),
    dict(name="06_UnderCoral", eye=[-24.32, 68.38, -1.34], target=[-25.5, 62.5, -2.24], fov=70),
    dict(name="07_Overhead", eye=[-22, 74, 16], target=[-24, 56, -2.5], fov=55),
]


def check(r, op):
    if not r:
        raise RuntimeError("UW12: " + op)
    return r


def duplicate(src, name):
    dest = WATER + "/" + name
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    return check(EAL.duplicate_asset(src, dest), "duplicate " + name)


def apply(mi, spec):
    for k, v in spec["scalars"].items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in spec["vectors"].items():
        MEL.set_material_instance_vector_parameter_value(mi, k, ue.LinearColor(*v))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def snapshot(eas):
    out = {}
    for a in eas.get_all_level_actors():
        l, r, s = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        row = [a.get_class().get_name(), [round(v, 2) for v in (l.x, l.y, l.z, r.pitch, r.yaw, r.roll, s.x, s.y, s.z)]]
        if isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            row += [w.get_editor_property(k).get_path_name() for k in ("water_material", "underwater_post_process_material")]
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("UW12_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_asset(LEVEL)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype12 assets")

    ocean, lod, far, under = {}, {}, {}, {}
    for name, spec in LOOKS.items():
        ocean[name] = apply(duplicate(OCEAN, "MI_Water_Ocean_" + name), spec)
        lod[name] = apply(duplicate(LOD, "MI_Water_Ocean_LOD_" + name), spec)
        far[name] = apply(duplicate(FAR, "MI_Water_FarMesh_" + name), spec)
    for name, spec in UNDERWATER.items():
        mi = TOOLS.create_asset("MI_Underwater_" + name, WATER, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, ue.load_asset(UNDER))
        if spec["vectors"] or spec["scalars"]:
            under[name] = apply(mi, spec)
        else:
            MEL.update_material_instance(mi)
            EAL.save_loaded_asset(mi)
            under[name] = mi

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    w = body.get_water_body_component()
    w.set_water_material(ocean["Original"])
    w.set_water_static_mesh_material(lod["Original"])
    w.set_underwater_post_process_material(under["Original"])
    zone = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterZone)][0]
    zone.set_far_mesh_material(far["Original"])
    zone.get_editor_property("water_mesh").set_editor_property("far_distance_material", far["Original"])

    for v in VIEWS:
        eye, t = v["eye"], v["target"]
        dx, dy, dz = (t[i] - eye[i] for i in range(3))
        rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
        cam = eas.spawn_actor_from_class(ue.CameraActor, ue.Vector(*(q * 100 for q in eye)), rot)
        cam.set_actor_label("Look_" + v["name"])
        cam.set_folder_path("Look/ReviewCameras")
        cam.camera_component.set_editor_properties(dict(field_of_view=v["fov"], constrain_aspect_ratio=False))

    after = snapshot(eas)
    changed = [k for k in before if k in after and before[k][:2] != after[k][:2]]
    check(not changed, "existing actors moved: " + str(changed[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    (SAVED / "views.json").write_text(json.dumps(VIEWS, indent=1))
    report = dict(actors_before=len(before), actors_after=len(after), looks=list(LOOKS), assets=len(EAL.list_assets(ROOT, recursive=True)),
                  water=w.get_water_material().get_path_name(), underwater=w.get_editor_property("underwater_post_process_material").get_path_name())
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("UW12 built " + LEVEL + " " + json.dumps(report))


build()
