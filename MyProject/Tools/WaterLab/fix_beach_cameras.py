"""Reposition v0.8 review cameras. Does not touch protected maps."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v08Beach/L_WaterLab_v08Beach"
CAMERAS = {
    "SillClose": ((-9.2, 8.0, 5.4), -26.0, 0.0, 54.0),
    "SillOverhead": ((0.6, 8.0, 18.0), -90.0, 90.0, 48.0),
    "BasinClose": ((5.8, 8.0, 11.0), -90.0, 90.0, 50.0),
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
        placed = camera.get_actor_location()
        facing = camera.get_actor_rotation()
        ue.log(f"Moved {label} loc=({placed.x:.1f},{placed.y:.1f},{placed.z:.1f}) "
               f"pyr=({facing.pitch:.1f},{facing.yaw:.1f},{facing.roll:.1f})")
    if not ue.EditorLoadingAndSavingUtils.save_map(
            ue.EditorLevelLibrary.get_editor_world(), MAP_PATH):
        raise RuntimeError("Could not save " + MAP_PATH)
    ue.log("Beach cameras updated")


main()
