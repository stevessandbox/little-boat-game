"""Reposition review cameras on the isolated terrain-contact map."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain"
CAMERAS = {
    "Gameplay": ((-24.0, -20.0, 16.0), -32.0, 42.0, 62.0),
    "Overhead": ((1.0, 0.0, 62.0), -90.0, 90.0, 68.0),
    "BeachClose": ((-13.5, -28.0, 3.1), -14.0, 0.0, 50.0),
    "BeachOverhead": ((-4.0, -28.0, 16.0), -90.0, 90.0, 58.0),
    "SteepClose": ((-7.2, 24.8, 4.2), -10.0, 28.0, 50.0),
    "SteepOverhead": ((0.0, 28.0, 16.0), -90.0, 90.0, 58.0),
    "RockClose": ((-13.8, -26.4, 2.7), -16.0, 0.0, 48.0),
    "InletClose": ((-20.5, 0.15, 3.3), -12.0, 0.0, 52.0),
    "InletOverhead": ((-4.0, 0.15, 16.0), -90.0, 90.0, 58.0),
    "LakeClose": ((7.2, 0.4, 3.3), -14.0, 0.0, 52.0),
    "LakeOverhead": ((16.2, 0.4, 16.0), -90.0, 90.0, 58.0),
    "Shore": ((-13.5, -28.0, 3.1), -14.0, 0.0, 50.0),
    "Low": ((-16.0, -18.0, 4.0), -16.0, 28.0, 54.0),
}


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    cameras = {actor.get_actor_label(): actor for actor in actors.get_all_level_actors()
               if isinstance(actor, ue.CameraActor)}
    for label, (point, pitch, yaw, fov) in CAMERAS.items():
        camera = cameras.get(label)
        if camera is None:
            raise RuntimeError("Missing camera " + label)
        location = ue.Vector(point[0] * 100.0, point[1] * 100.0, point[2] * 100.0)
        rotation = ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
        camera.set_actor_location_and_rotation(location, rotation, False, True)
        camera.camera_component.set_editor_property("field_of_view", fov)
        ue.log(f"Moved {label} to {point} pitch {pitch} yaw {yaw}")
    if not ue.EditorLoadingAndSavingUtils.save_current_level():
        raise RuntimeError("Could not save terrain cameras")
    ue.log("Terrain cameras updated: " + MAP_PATH)


main()
