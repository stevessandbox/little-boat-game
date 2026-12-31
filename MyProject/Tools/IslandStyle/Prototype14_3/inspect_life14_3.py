"""Read-only inspection of Prototype 14.2 and the Prototype 14.3 copy."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_3"
MAPS = [
    "/Game/IslandStyle/Prototype14_2/L_WildlifeLab",
    "/Game/IslandStyle/Prototype14_3/L_WildlifeLab",
]


def inspect(path):
    if not ue.EditorAssetLibrary.does_asset_exist(path):
        return dict(map=path, exists=False)
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(path)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    managers = []
    for a in eas.get_all_level_actors():
        if a.get_class().get_name() != "LandWildlifeManager":
            continue
        row = dict(label=a.get_actor_label())
        for key in (
            "draw_debug", "debug_meshes", "enable_footprints", "max_footprints",
            "footprint_stride", "footprint_life", "enable_separation",
            "separation_radius", "separation_strength",
        ):
            try:
                row[key] = a.get_editor_property(key)
            except Exception as exc:
                row[key] = str(exc)
        managers.append(row)
    return dict(map=path, exists=True, actors=len(eas.get_all_level_actors()), managers=managers)


def main():
    SAVED.mkdir(parents=True, exist_ok=True)
    report = [inspect(p) for p in MAPS]
    (SAVED / "inspect.json").write_text(json.dumps(report, indent=1, default=str))
    ue.log("LIFE143 inspect " + json.dumps(report, default=str))


main()
