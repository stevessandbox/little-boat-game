"""Duplicate NW01 into an isolated NW05 horizon map and add cameras."""
from pathlib import Path

import unreal as ue


ROOT = "/Game/NativeWaterLab"
SOURCE = ROOT + "/L_NW01_Ocean"
LEVEL = ROOT + "/L_NW05_Horizon"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW05" / "build_nw05.txt"

assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LINES = []

# Metres, yaw looking -X so the 4 m origin hole stays out of the horizon frame.
# HorizonReview keeps the NW04.1 review seaward pose, which does include the hole.
CAMERAS = (
    ("HorizonClose", (-18.0, 0.0, 0.80), -4.0, 180.0, 60.0),
    ("HorizonDown", (-18.0, 0.0, 1.80), -12.0, 180.0, 60.0),
    ("HorizonFlat", (-18.0, 0.0, 1.80), -2.0, 180.0, 60.0),
    ("HorizonElevated", (-18.0, 0.0, 25.0), -8.0, 180.0, 60.0),
    ("NearField", (-18.0, 0.0, 12.0), -55.0, 180.0, 60.0),
    ("HorizonReview", (0.0, -18.0, 1.80), -2.0, 90.0, 60.0),
)


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def check(result, operation):
    if not result:
        raise RuntimeError("NW05: " + operation + " failed")
    return result


def spawn_camera(label, point, pitch, yaw, fov):
    rotation = ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
    location = ue.Vector(*(v * 100.0 for v in point))
    camera = check(actors.spawn_actor_from_class(ue.CameraActor, location, rotation), label)
    camera.set_actor_label(label)
    camera.set_editor_property("tags", [label])
    camera.camera_component.set_editor_properties(
        dict(field_of_view=fov, constrain_aspect_ratio=False))
    got = camera.get_actor_location()
    rot = camera.get_actor_rotation()
    log(
        f"camera {label} loc=({got.x:.1f},{got.y:.1f},{got.z:.1f}) "
        f"rot=({rot.pitch:.2f},{rot.yaw:.2f},{rot.roll:.2f}) fov={fov}"
    )
    return camera


def existing_labels():
    return {actor.get_actor_label() for actor in actors.get_all_level_actors()}


def current_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return ue.EditorLevelLibrary.get_editor_world()


def build():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    if not assets.does_asset_exist(SOURCE):
        raise RuntimeError("Missing baseline map " + SOURCE)
    if assets.does_asset_exist(LEVEL):
        raise RuntimeError("Refusing to replace existing " + LEVEL)
    check(assets.duplicate_asset(SOURCE, LEVEL), "duplicate " + LEVEL)
    # duplicate_asset opens the new map with unsaved changes, so save before reload.
    check(assets.save_asset(LEVEL), "save duplicated " + LEVEL)
    world = current_world()
    world_name = world.get_name() if world else ""
    if world_name != "L_NW05_Horizon":
        world = check(ue.EditorLoadingAndSavingUtils.load_map(LEVEL), "load " + LEVEL)
    labels = existing_labels()
    for required in ("WaterZone", "WaterBodyOcean", "Gameplay", "Low", "Crest", "Overhead"):
        check(required in labels, "baseline actor " + required)
    for label, point, pitch, yaw, fov in CAMERAS:
        if label in labels:
            raise RuntimeError("Camera already present: " + label)
        spawn_camera(label, point, pitch, yaw, fov)
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save " + LEVEL)
    log("NW05 built: " + LEVEL)
    log("NW01 source left unchanged: " + SOURCE)


if __name__ == "__main__":
    try:
        build()
    except Exception as exc:
        log("ERROR " + str(exc))
        REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        raise
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
