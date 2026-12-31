"""Copy Prototype 12.1 and assign isolated Prototype 12.2 water and coral instances.

Only writes under /Game/IslandStyle/Prototype12_2. Earlier prototypes, production
water and original coral materials stay untouched.
"""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks12_2 import CORAL_REFINED, WATER_LOOKS  # noqa: E402

OLD = "/Game/IslandStyle/Prototype12_1/L_ShelteredIsle_ReefClear"
ROOT = "/Game/IslandStyle/Prototype12_2"
LEVEL = ROOT + "/L_ShelteredIsle_ReefTune"
WATER = ROOT + "/Water"
CORAL = ROOT + "/Coral"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_2"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary

OCEAN = "/Game/IslandStyle/Prototype03/Water/MI_Water_Ocean"
LOD = "/Game/IslandStyle/Prototype03/Water/MI_Water_Ocean_LOD"
FAR = "/Game/IslandStyle/Prototype03/Water/MI_Water_FarMesh"
UNDER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume"
SRC_CORAL = "/Game/IslandStyle/Prototype09/Materials/Coral/MI_UW_Coral_"

VIEWS = [
    dict(name="01_SailingReef", eye=[-14, 82, 5.5], target=[-22, 62, -1], fov=65),
    dict(name="02_SailingShallow", eye=[-10, 58, 4.2], target=[-16, 50, -0.6], fov=62),
    dict(name="03_SailingDeep", eye=[-18, 92, 5.8], target=[-22, 78, -4], fov=62),
    dict(name="04_AboveReef", eye=[-25, 74, 13], target=[-27, 58, -2.5], fov=58),
    dict(name="05_NearSurface", eye=[-17, 72, 1.8], target=[-19, 66, -2], fov=65),
    dict(name="07_Overhead", eye=[-22, 74, 16], target=[-24, 56, -2.5], fov=55),
]


def check(r, op):
    if not r:
        raise RuntimeError("UW122: " + op)
    return r


def duplicate(src, dest):
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    return check(EAL.duplicate_asset(src, dest), "duplicate " + dest)


def apply_water(mi, spec):
    for k, v in spec["scalars"].items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in spec["vectors"].items():
        MEL.set_material_instance_vector_parameter_value(mi, k, ue.LinearColor(*v))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def apply_coral(mi, spec):
    for k, v in spec.get("scalars", {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in spec.get("vectors", {}).items():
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
        check(os.environ.get("UW122_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_asset(LEVEL)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype12_2 assets")

    ocean, lod, far = {}, {}, {}
    for name, spec in WATER_LOOKS.items():
        ocean[name] = apply_water(duplicate(OCEAN, WATER + "/MI_Water_Ocean_" + name), spec)
        lod[name] = apply_water(duplicate(LOD, WATER + "/MI_Water_Ocean_LOD_" + name), spec)
        far[name] = apply_water(duplicate(FAR, WATER + "/MI_Water_FarMesh_" + name), spec)
    under = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_Underwater_Original", WATER, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()
    )
    MEL.set_material_instance_parent(under, ue.load_asset(UNDER))
    MEL.update_material_instance(under)
    EAL.save_loaded_asset(under)

    coral = {}
    for name, spec in CORAL_REFINED.items():
        coral[name] = apply_coral(duplicate(SRC_CORAL + name, CORAL + "/MI_UW_Coral_" + name + "_Refined"), spec)

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    w = body.get_water_body_component()
    w.set_water_material(ocean["ClearRead"])
    w.set_water_static_mesh_material(lod["ClearRead"])
    w.set_underwater_post_process_material(under)
    zone = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterZone)][0]
    zone.set_far_mesh_material(far["ClearRead"])

    after = snapshot(eas)
    changed = [k for k in before if k in after and before[k][:2] != after[k][:2]]
    check(not changed, "existing actors moved: " + str(changed[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    (SAVED / "views.json").write_text(json.dumps(VIEWS, indent=1))
    report = dict(
        actors_before=len(before),
        actors_after=len(after),
        water_looks=list(WATER_LOOKS),
        coral=list(coral),
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        water=w.get_water_material().get_path_name(),
        underwater=w.get_editor_property("underwater_post_process_material").get_path_name(),
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("UW122 built " + LEVEL + " " + json.dumps(report))


build()
