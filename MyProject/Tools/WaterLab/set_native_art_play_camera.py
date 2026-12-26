"""Select which v08.8 camera auto-activates for Play screenshots. Does not write protected maps."""
import os

import unreal as ue

MAP_PATH = "/Game/WaterLab_v088NativeWaterArt/L_WaterLab_v088NativeWaterArt"
TARGET = os.environ.get("WATERLAB_PLAY_CAMERA", "Gameplay")
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v084TerrainBoundary",
    "/Game/WaterLab_v085HybridWater",
    "/Game/WaterLab_v086VanillaWater",
    "/Game/WaterLab_v087NativeWaterReview",
)


def main():
    for path in PROTECTED:
        if MAP_PATH.startswith(path):
            raise RuntimeError("Refusing to edit protected map")
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    found = False
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(actor, ue.CameraActor):
            continue
        label = actor.get_actor_label()
        receive = ue.AutoReceiveInput.PLAYER0 if label == TARGET else ue.AutoReceiveInput.DISABLED
        actor.set_editor_property("auto_activate_for_player", receive)
        if label == TARGET:
            found = True
    if not found:
        raise RuntimeError("Missing camera " + TARGET)
    if not ue.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("Could not save camera selection packages")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
        raise RuntimeError("Could not save camera selection")
    ue.log("Native art play camera set to " + TARGET)


main()
