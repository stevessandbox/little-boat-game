"""Capture underside views of the v08.4 shelf. Does not save the map."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture
import capture_terrain_boundary as boundary

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v084TerrainBoundary" / "underside"


def spawn_camera(label, location, pitch, yaw, fov):
    actor = ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
        ue.CameraActor, ue.Vector(*location), ue.Rotator(pitch, yaw, 0.0))
    actor.set_actor_label(label)
    actor.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
    return actor


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(boundary.MAP):
        raise RuntimeError("Could not load " + boundary.MAP)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    world = ue.EditorLevelLibrary.get_editor_world()
    cameras = {
        "UnderBeach": spawn_camera("UnderBeach", (-180.0, -2800.0, -40.0), 18.0, 0.0, 70.0),
        "UnderInlet": spawn_camera("UnderInlet", (-200.0, 280.0, -40.0), 16.0, 0.0, 70.0),
        "UnderLake": spawn_camera("UnderLake", (1620.0, 40.0, -40.0), 20.0, 180.0, 70.0),
    }
    for clip, name in ((0.0, "clipoff"), (1.0, "clip")):
        boundary.apply_state(actors, 2.50, clip, False)
        for label, camera in cameras.items():
            path = OUT / f"{label}_t2.50_{name}.png"
            capture.capture_view(world, camera, path)
            ue.log(f"Wrote {path}")
        boundary.apply_state(actors, 2.50, clip, True)
        for label, camera in cameras.items():
            path = OUT / f"{label}_t2.50_{name}_nowater.png"
            capture.capture_view(world, camera, path)
            ue.log(f"Wrote {path}")
    ue.log("Underside captures written to " + str(OUT))


if __name__ == "__main__":
    main()
