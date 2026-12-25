"""Reframe v0.9 swash cameras. Coordinates are metres. Does not touch protected maps."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v09Swash/L_WaterLab_v09Swash"
POSES = {
    "Gameplay": ((-16.5, -28.0, 5.4), -16.0, 8.0, 56.0),
    "Overhead": ((-4.0, -28.0, 28.0), -90.0, 90.0, 62.0),
    "BeachClose": ((-8.6, -32.4, 1.72), -11.0, 58.0, 52.0),
    "BeachOverhead": ((-4.8, -28.0, 11.2), -90.0, 90.0, 46.0),
    "Shore": ((-8.6, -32.4, 1.72), -11.0, 58.0, 52.0),
    "Low": ((-13.4, -26.8, 2.8), -12.0, 10.0, 50.0),
}

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
for actor in actors.get_all_level_actors():
    if not isinstance(actor, ue.CameraActor):
        continue
    pose = POSES.get(actor.get_actor_label())
    if pose is None:
        continue
    point, pitch, yaw, fov = pose
    location = ue.Vector(point[0] * 100.0, point[1] * 100.0, point[2] * 100.0)
    actor.set_actor_location(location, False, False)
    actor.set_actor_rotation(ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
    actor.camera_component.set_editor_property("field_of_view", fov)
    placed = actor.get_actor_location()
    ue.log(f"Moved {actor.get_actor_label()} loc=({placed.x:.1f},{placed.y:.1f},{placed.z:.1f}) "
           f"pitch {pitch} yaw {yaw}")
if not ue.EditorLoadingAndSavingUtils.save_map(
        ue.EditorLevelLibrary.get_editor_world(), MAP_PATH):
    raise RuntimeError("Could not save " + MAP_PATH)
ue.log("Swash cameras updated")
