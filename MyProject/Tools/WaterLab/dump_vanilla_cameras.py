"""Dump vanilla camera and float transforms after investigation aims."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "cameras.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        label = actor.get_actor_label()
        if isinstance(actor, ue.CameraActor) or "Float" in label:
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            extra = ""
            if isinstance(actor, ue.CameraActor):
                extra = f" fov={actor.camera_component.field_of_view} auto={actor.get_editor_property('auto_activate_for_player')}"
            lines.append(
                f"{label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) rot=({rot.roll:.1f},{rot.pitch:.1f},{rot.yaw:.1f}){extra}"
            )
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla cameras written")


main()
