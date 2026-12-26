"""Build a factory-default native Water diagnostic map. Does not touch protected maps."""
import unreal as ue

ROOT = "/Game/WaterLab_v086VanillaWater"
LEVEL = ROOT + "/L_WaterLab_v086VanillaDiag"


def main():
    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if not world:
        raise RuntimeError("Could not create diagnostic map")
    landscape = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem).create_landscape(
        ue.Vector(0.0, 0.0, -800.0),
        ue.Rotator(0.0, 0.0, 0.0),
        ue.Vector(100.0, 100.0, 100.0),
        ue.IntPoint(8, 8),
        1,
        63,
        None,
        2)
    if landscape:
        landscape.set_actor_label("Diag landscape")
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    sun = actors.spawn_actor_from_class(ue.DirectionalLight, ue.Vector(0, 0, 4000), ue.Rotator(roll=0, pitch=-50, yaw=-109))
    sun.set_actor_label("Sun")
    actors.spawn_actor_from_class(ue.SkyAtmosphere, ue.Vector(0, 0, 0), ue.Rotator()).set_actor_label("Sky")
    sky = actors.spawn_actor_from_class(ue.SkyLight, ue.Vector(0, 0, 2000), ue.Rotator())
    sky.set_actor_label("Sky fill")
    zone = actors.spawn_actor_from_class(ue.WaterZone, ue.Vector(0, 0, 0), ue.Rotator())
    zone.set_actor_label("Water Zone")
    ocean = actors.spawn_actor_from_class(ue.WaterBodyOcean, ue.Vector(0, 0, 0), ue.Rotator())
    ocean.set_actor_label("Water Ocean")
    ocean.get_water_body_component().set_editor_property("affects_landscape", False)
    camera = actors.spawn_actor_from_class(
        ue.CameraActor, ue.Vector(0, -18000, 2500), ue.Rotator(roll=0, pitch=-20, yaw=90))
    camera.set_actor_label("Gameplay")
    camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
    if not ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("Could not save diagnostic map")
    ue.log("Vanilla diag built: " + LEVEL)


main()
