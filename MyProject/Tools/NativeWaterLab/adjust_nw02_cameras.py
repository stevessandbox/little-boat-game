"""Reposition NW02 review cameras without rebuilding the island."""
import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
VIEWS = {
    "Overview": ((0.0, -36.0, 128.0), -62.0, 90.0, 62.0),
    "LowBeach": ((0.0, -60.0, 6.0), -20.0, 90.0, 56.0),
    "ShoreClose": ((0.0, -52.0, 3.2), -18.0, 90.0, 50.0),
    "Inlet": ((54.0, 0.0, 5.4), -14.0, 180.0, 56.0),
    "Ridge": ((22.0, 54.0, 18.0), -28.0, -128.0, 80.0),
    "Rocks": ((-58.0, -2.0, 6.5), -18.0, 2.0, 52.0),
}


def vector_m(point):
    return ue.Vector(*(v * 100.0 for v in point))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
found = {actor.get_actor_label(): actor for actor in actors.get_all_level_actors()}
for label, (point, pitch, yaw, fov) in VIEWS.items():
    camera = found.get(label)
    if camera is None:
        raise RuntimeError("Missing camera " + label)
    camera.modify()
    camera.set_actor_location(vector_m(point), False, False)
    camera.set_actor_rotation(ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
    camera.camera_component.set_editor_property("field_of_view", fov)
    loc = camera.get_actor_location()
    ue.log(f"adjusted {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
    if label == "Overview" and "PlayerStart" in found:
        found["PlayerStart"].modify()
        found["PlayerStart"].set_actor_location(vector_m(point), False, False)
        found["PlayerStart"].set_actor_rotation(ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)

world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
if not ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True):
    raise RuntimeError("Could not save dirty packages for " + MAP_PATH)
if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
    raise RuntimeError("Could not save " + MAP_PATH)
ue.log("saved camera adjustments")
