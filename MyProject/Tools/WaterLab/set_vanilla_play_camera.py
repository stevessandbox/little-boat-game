"""Temporarily select which vanilla camera auto-activates for Play screenshots."""
import os

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
TARGET = os.environ.get("WATERLAB_PLAY_CAMERA", "Gameplay")


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    found = False
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(actor, ue.CameraActor):
            continue
        label = actor.get_actor_label()
        receive = ue.AutoReceiveInput.PLAYER0 if label == TARGET else ue.AutoReceiveInput.DISABLED
        actor.set_editor_property("auto_activate_for_player", receive)
        ue.log(f"Camera {label} auto_activate={receive} current={actor.get_editor_property('auto_activate_for_player')}")
        if label == TARGET:
            found = True
    if not found:
        raise RuntimeError("Missing camera " + TARGET)
    if not ue.EditorLoadingAndSavingUtils.save_current_level():
        raise RuntimeError("Could not save camera selection")
    ue.log("Vanilla play camera set to " + TARGET)


main()
