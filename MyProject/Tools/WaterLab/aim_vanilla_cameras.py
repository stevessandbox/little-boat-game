"""Re-aim vanilla investigation cameras that missed their targets. Water is unchanged."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
AIMS = {
    # East headland is inland of x=155. Yaw -10 looked out to sea.
    "RockShore": ((176.0, 12.0, 11.0), -10.0, 188.0, 58.0),
    # North camera sat close to the steep rise; lift and look south along the coast.
    "SteepCoast": ((18.0, 168.0, 14.0), -16.0, -100.0, 58.0),
    "BuoyancyLake": ((10.0, 44.0, 8.0), -28.0, 20.0, 60.0),
    "BuoyancyOcean": ((-55.0, -175.0, 4.0), -10.0, 50.0, 55.0),
}


def main():
    world = ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
    if not world:
        raise RuntimeError("Could not load " + MAP_PATH)
    cameras = {
        actor.get_actor_label(): actor
        for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
        if isinstance(actor, ue.CameraActor)
    }
    for label, (point, pitch, yaw, fov) in AIMS.items():
        camera = cameras.get(label)
        if camera is None:
            raise RuntimeError("Missing camera " + label)
        camera.set_actor_location(ue.Vector(point[0] * 100.0, point[1] * 100.0, point[2] * 100.0), False, True)
        camera.set_actor_rotation(ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
        camera.camera_component.set_editor_property("field_of_view", fov)
        loc = camera.get_actor_location()
        rot = camera.get_actor_rotation()
        ue.log(f"Aimed {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) yaw={rot.yaw:.1f}")
    if not ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True):
        raise RuntimeError("Could not save dirty camera packages")
    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
        raise RuntimeError("Could not save camera aims")
    ue.log("Vanilla camera aims saved")


main()
