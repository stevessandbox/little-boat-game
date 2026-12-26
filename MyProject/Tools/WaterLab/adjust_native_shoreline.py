"""Apply native shoreline configuration on the isolated v08.7 map only."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v084TerrainBoundary",
    "/Game/WaterLab_v085HybridWater",
    "/Game/WaterLab_v086VanillaWater",
)

CAMERAS = {
    "Gameplay": ((-170.0, -185.0, 14.0), -16.0, 44.0, 70.0),
    "Overhead": ((0.0, 0.0, 240.0), -90.0, 90.0, 70.0),
    "BeachGentle": ((-8.0, -158.0, 2.8), -6.0, 90.0, 62.0),
    "BeachCurved": ((-132.0, -108.0, 2.8), -6.0, 42.0, 60.0),
    "RockShore": ((162.0, -6.0, 3.2), -6.0, 180.0, 58.0),
    "SteepCoast": ((6.0, 162.0, 4.0), -8.0, -90.0, 58.0),
    "InletClose": ((0.0, -142.0, 2.8), -5.0, 90.0, 62.0),
    "InletOcean": ((0.0, -158.0, 2.6), -4.0, 90.0, 64.0),
    "LakeClose": ((4.0, 18.0, 3.6), -10.0, 88.0, 60.0),
    "Underwater": ((-80.0, -160.0, -2.6), 6.0, 40.0, 80.0),
    "UnderwaterUp": ((-80.0, -160.0, -3.4), 58.0, 18.0, 80.0),
    "SurfaceCross": ((-80.0, -160.0, 0.4), -2.0, 40.0, 75.0),
    "BoatOcean": ((-52.0, -172.0, 3.2), -8.0, 42.0, 55.0),
    "BoatShallow": ((-6.0, -150.0, 3.0), -7.0, 78.0, 58.0),
    "BoatInlet": ((0.0, -128.0, 3.2), -8.0, 90.0, 58.0),
    "BoatLake": ((10.0, 32.0, 3.6), -10.0, 50.0, 55.0),
}


def set_curve(comp, ramp, depth=None, edge=None):
    curve = comp.get_editor_property("curve_settings")
    curve.set_editor_property("curve_ramp_width", ramp)
    if depth is not None:
        curve.set_editor_property("channel_depth", depth)
    if edge is not None:
        curve.set_editor_property("channel_edge_offset", edge)
    comp.set_editor_property("curve_settings", curve)


def main():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)

    notes = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        label = actor.get_actor_label()
        if actor.get_class().get_name() == "WaterZone":
            actor.set_editor_property("render_target_resolution", ue.IntPoint(2048, 2048))
            notes.append("Water Info 1024 -> 2048")
        if not hasattr(actor, "get_water_body_component"):
            continue
        try:
            comp = actor.get_water_body_component()
        except Exception:
            continue
        if comp is None:
            continue
        comp.set_editor_property("collision_height_offset", 400.0)
        notes.append(f"{label} CollisionHeightOffset 0 -> 400")
        if "River" in label:
            # Keep the sculpted inlet. The default river brush carved a rectangular slot.
            comp.set_editor_property("affects_landscape", False)
            notes.append("River AffectsLandscape True -> False so the sculpted inlet remains")
            set_curve(comp, 1800.0, 180.0, 0.0)
            notes.append("River CurveRampWidth 512 -> 1800, ChannelDepth 256 -> 180")
        elif "Lake" in label:
            set_curve(comp, 2800.0)
            notes.append("Lake CurveRampWidth 2000 -> 2800")
        elif "Ocean" in label:
            set_curve(comp, 10000.0)
            notes.append("Ocean CurveRampWidth 8000 -> 10000")

    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if actor.get_class().get_name() == "WaterBrushManager" and hasattr(actor, "force_update"):
            actor.force_update()

    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(actor, ue.CameraActor):
            continue
        label = actor.get_actor_label()
        if label not in CAMERAS:
            continue
        point, pitch, yaw, fov = CAMERAS[label]
        actor.set_actor_location(ue.Vector(point[0] * 100.0, point[1] * 100.0, point[2] * 100.0), False, False)
        actor.set_actor_rotation(ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
        actor.camera_component.set_editor_property("field_of_view", fov)

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if not ue.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("Could not save shoreline packages")
    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
        raise RuntimeError("Could not save shoreline map")
    out = ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()) + "/WaterLab_v087NativeWaterReview/shoreline_adjustments.txt"
    with open(out, "w", encoding="utf-8") as handle:
        handle.write("\n".join(notes) + "\n")
    ue.log("Native shoreline adjustments applied")


main()
