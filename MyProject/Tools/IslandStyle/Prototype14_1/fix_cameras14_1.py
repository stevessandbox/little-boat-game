"""Retarget review cameras that missed runtime crab clusters. Does not rebuild assets."""
import json
import math
from pathlib import Path

import unreal as ue

LEVEL = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_1"
# Distances in cm. Aimed at verified MidSand and WestSand clusters from diagnose.json.
FIXES = {
    "Life_05_CloseCrab": dict(eye=(-1780.0, 1980.0, 145.0), target=(-2000.0, 1750.0, 42.0), fov=46.0),
    "Life_02_WestSand": dict(eye=(-2480.0, 1880.0, 165.0), target=(-2660.0, 1580.0, 60.0), fov=52.0),
}


def look(eye, target):
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    return ue.Rotator(
        roll=0.0,
        pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))),
        yaw=math.degrees(math.atan2(dy, dx)),
    )


def fix():
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(LEVEL)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    changed = []
    for actor in eas.get_all_level_actors():
        label = actor.get_actor_label()
        if label not in FIXES:
            continue
        spec = FIXES[label]
        actor.set_actor_location_and_rotation(ue.Vector(*spec["eye"]), look(spec["eye"], spec["target"]), False, True)
        actor.camera_component.set_field_of_view(spec["fov"])
        changed.append(label)
    if not ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("failed to save camera fix")
    report = dict(changed=changed, fixes=FIXES)
    (SAVED / "camera_fix.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE141 cameras " + json.dumps(changed))


fix()
