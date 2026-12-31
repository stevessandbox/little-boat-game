"""Create the isolated Prototype 13.2 maps from a copy of Prototype 13.

Only writes under /Game/IslandStyle/Prototype13_2. Prototype 13, 13.1 and
all earlier assets stay untouched. The new landscape starts from
Prototype 13 Combined scalars on the isolated 13.2 master.
"""
import json
import math
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials_ground13_2 as mats  # noqa: E402
from looks13_2 import BUBBLE_HIDE, LOOKS, RESTRAINED_HIDE, VIEWS  # noqa: E402

OLD = "/Game/IslandStyle/Prototype13/L_GroundLab"
ROOT = "/Game/IslandStyle/Prototype13_2"
LEVEL = ROOT + "/L_GroundLab"
ROCKS = ROOT + "/L_GroundLab_Rocks"
ROCKS_NOBUBBLE = ROOT + "/L_GroundLab_RocksNoBubble"
MAT = ROOT + "/Materials"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13_2"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary
TINTS = dict(TurfTint=(1.25, 1.3, 1.1), EarthTint=(1.05, 1.05, 1.05), LitterTint=(1.15, 1.15, 1.1))
START = "/Game/IslandStyle/Prototype13/Materials/MI_Ground13_Combined"


def check(r, op):
    if not r:
        raise RuntimeError("GROUND13_2: " + op)
    return r


def load(path):
    return check(ue.load_asset(path), "missing " + path)


def textures():
    t = {}
    for name in ("T_GroundMask", "T_Noise", "T_Sand_Albedo", "T_Sand_Normal", "T_Basalt_Albedo"):
        t[name] = load("/Game/IslandStyle/Prototype03/Textures/" + name)
    for k in ("Turf", "Earth", "Litter"):
        for s in ("Albedo", "Normal"):
            t[f"T_{k}_{s}"] = load(f"/Game/IslandStyle/Prototype06/Textures/T_{k}_{s}")
    t["T_Floor07_Masks"] = load("/Game/IslandStyle/Prototype07/Textures/T_Floor07_Masks")
    return t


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


def spawn_camera(eas, view):
    eye = ue.Vector(*[c * 100 for c in view["eye"]])
    target = ue.Vector(*[c * 100 for c in view["target"]])
    delta = target - eye
    rot = ue.Rotator(
        roll=0.0,
        pitch=math.degrees(math.atan2(delta.z, math.hypot(delta.x, delta.y))),
        yaw=math.degrees(math.atan2(delta.y, delta.x)),
    )
    cam = eas.spawn_actor_from_class(ue.CameraActor, eye, rot)
    cam.set_actor_label("Look_" + view["name"])
    cam.set_folder_path("Look/GroundCameras")
    cam.camera_component.set_field_of_view(view["fov"])
    return cam


def hide_actors(eas, labels):
    hidden = []
    for actor in eas.get_all_level_actors():
        if actor.get_actor_label() in labels:
            actor.modify()
            actor.set_actor_hidden_in_game(True)
            actor.set_is_temporarily_hidden_in_editor(True)
            hidden.append(actor.get_actor_label())
    check(sorted(hidden) == sorted(labels), "missing actors to hide: " + str(sorted(set(labels) - set(hidden))))
    return hidden


def prepare_level(level, source, material, hide=()):
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(level, source), "copy map " + level)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)
    for actor in list(eas.get_all_level_actors()):
        if actor.get_actor_label() in ("GroundReview", "PatternReview", "WaterLookViewer"):
            eas.destroy_actor(actor)
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)][0]
    land.modify()
    land.set_editor_property("landscape_material", material)
    land.set_editor_property("use_dynamic_material_instance", True)
    existing = {a.get_actor_label() for a in eas.get_all_level_actors() if isinstance(a, ue.CameraActor)}
    added = []
    for view in VIEWS:
        label = "Look_" + view["name"]
        if label not in existing:
            spawn_camera(eas, view)
            added.append(label)
    hidden = hide_actors(eas, hide) if hide else []
    after = snapshot(eas)
    moved = []
    for key, row in before.items():
        if "GroundReview" in key or "PatternReview" in key or "WaterLookViewer" in key:
            continue
        if key not in after:
            moved.append("missing " + key)
        elif before[key][:2] != after[key][:2]:
            moved.append(key)
    check(not moved, "existing actors moved: " + str(moved[:5]))
    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    water = body.get_water_body_component().get_water_material().get_path_name()
    check("MI_Water_Ocean_Control" in water, "saved water is not Control: " + water)
    organic = coral = 0
    for actor in eas.get_all_level_actors():
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            for i in range(comp.get_num_materials()):
                slot = comp.get_material(i)
                if slot and "MI_UW_Coral_" in slot.get_path_name():
                    coral += 1
                    if "_Organic" in slot.get_path_name():
                        organic += 1
    check(organic == coral and coral > 0, "coral is not Organic")
    assigned = land.get_editor_property("landscape_material")
    check(assigned and "MI_Ground13_2_Combined" in assigned.get_path_name(), "landscape is not 13.2 Combined")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, level), "save map " + level)
    return dict(
        actors_before=len(before),
        actors_after=len(after),
        added_cameras=added,
        hidden=hidden,
        water=water,
        coral_slots=coral,
        organic_slots=organic,
        landscape=assigned.get_path_name(),
        landscape_parent=assigned.get_editor_property("parent").get_path_name(),
    )


def verify_start():
    start = load(START)
    parent = start.get_editor_property("parent")
    check(parent and parent.get_path_name().startswith("/Game/IslandStyle/Prototype13/Materials/M_Ground13"), "Combined parent mismatch")
    scalars = {}
    for name in (
        "FloorTile", "SandTile", "SandTile2", "RockTile", "WarpAmount",
        "MacroAmount", "SoftAmount", "BedAmount", "SandMix", "NearTurf", "FloorNormal",
    ):
        scalars[name] = float(MEL.get_material_instance_scalar_parameter_value(start, name))
    expect = dict(
        FloorTile=4.6, SandTile=5.8, SandTile2=14.0, RockTile=9.5,
        WarpAmount=0.16, MacroAmount=0.78, SoftAmount=0.62, BedAmount=0.78,
        SandMix=0.48, NearTurf=0.75, FloorNormal=0.80,
    )
    for key, value in expect.items():
        check(abs(scalars[key] - value) < 0.001, "Combined scalar mismatch " + key)
    return dict(path=start.get_path_name(), parent=parent.get_path_name(), scalars=scalars)


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    start = verify_start()
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("GROUND13_2_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype13_2 assets")

    tex = textures()
    master = mats.ground(MAT, "M_Ground13_2", tex)
    built = {}
    for spec in LOOKS:
        built[spec["name"]] = mats.instance(MAT, "MI_Ground13_2_" + spec["name"], master, spec["scalars"], TINTS)

    main = prepare_level(LEVEL, OLD, built["Combined"])
    rocks = prepare_level(ROCKS, LEVEL, built["Combined"], RESTRAINED_HIDE)
    nobubble = prepare_level(ROCKS_NOBUBBLE, LEVEL, built["Combined"], RESTRAINED_HIDE + BUBBLE_HIDE)
    (SAVED / "views.json").write_text(json.dumps(VIEWS, indent=1))
    report = dict(
        start=start,
        main=main,
        rocks=rocks,
        rocks_nobubble=nobubble,
        looks={name: {"path": mi.get_path_name(), "stats": mats.stats(mi)} for name, mi in built.items()},
        masters={
            "M_Ground13_2": mats.stats(master),
            "M_Ground13": mats.stats(load("/Game/IslandStyle/Prototype13/Materials/M_Ground13")),
            "M_Ground13_1": mats.stats(load("/Game/IslandStyle/Prototype13_1/Materials/M_Ground13_1")),
            "M_Ground07": mats.stats(load("/Game/IslandStyle/Prototype07/Materials/M_Ground07")),
        },
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        restrained_hide=list(RESTRAINED_HIDE),
        bubble_hide=list(BUBBLE_HIDE),
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1, default=str))
    ue.log("GROUND13_2 built " + LEVEL + " " + json.dumps({
        "start": start["path"],
        "landscape": main["landscape"],
        "assets": report["assets"],
        "hidden_rocks": rocks["hidden"],
        "hidden_nobubble": nobubble["hidden"],
    }))


build()
