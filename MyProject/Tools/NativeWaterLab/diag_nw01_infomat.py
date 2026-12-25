"""Dump NW01 water info mesh materials. Does not modify WaterLab assets."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "diag_nw01_infomat.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def main():
    lines = []
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
    for component in ocean.get_components_by_class(ue.StaticMeshComponent):
        mats = []
        try:
            mats = [component.get_material(i) for i in range(component.get_num_materials())]
        except Exception as exc:
            mats = [str(exc)]
        log(lines, f"{component.get_name()} visible={component.is_visible()} mats={mats}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))


if __name__ == "__main__":
    main()
