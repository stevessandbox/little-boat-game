"""Dump diagnostic landscape bounds."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaDiag"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "diag_bounds.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        origin, extent = actor.get_actor_bounds(False)
        lines.append(f"{actor.get_actor_label()} class={actor.get_class().get_name()} loc={actor.get_actor_location()} z=[{origin.z - extent.z:.1f},{origin.z + extent.z:.1f}]")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Diag bounds written")


main()
