"""Select which v08.7 camera auto-activates for Play screenshots."""
import os

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
TARGET = os.environ.get("WATERLAB_PLAY_CAMERA", "Gameplay")


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    found = False
    dirty = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(actor, ue.CameraActor):
            continue
        label = actor.get_actor_label()
        receive = ue.AutoReceiveInput.PLAYER0 if label == TARGET else ue.AutoReceiveInput.DISABLED
        actor.set_editor_property("auto_activate_for_player", receive)
        dirty.append(actor)
        if label == TARGET:
            found = True
    if not found:
        raise RuntimeError("Missing camera " + TARGET)
    if not ue.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("Could not save camera selection packages")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
        raise RuntimeError("Could not save camera selection")
    ue.log("Native play camera set to " + TARGET)


main()
