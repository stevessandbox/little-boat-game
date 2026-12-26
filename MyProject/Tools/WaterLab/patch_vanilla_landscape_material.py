"""Diagnostic: assign the default landscape look so Water Info can be compared."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, ue.Landscape):
            actor.set_editor_property("landscape_material", None)
            ue.log("Landscape material cleared")
    if not ue.EditorLoadingAndSavingUtils.save_current_level():
        raise RuntimeError("Could not save landscape material patch")
    ue.log("Vanilla landscape material patched")


main()
