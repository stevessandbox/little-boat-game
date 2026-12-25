"""Record NW04 wash configuration and a short wave/front history."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW04_NearshoreWash"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW04" / "diag_nw04.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def editor_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return ue.EditorLevelLibrary.get_editor_world()


def main():
    lines = []
    log(lines, f"engine={ue.SystemLibrary.get_engine_version()}")
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    log(lines, f"actor_count={len(actors)}")
    wash = None
    for actor in actors:
        loc = actor.get_actor_location()
        log(lines, f"{actor.get_class().get_name()} '{actor.get_actor_label()}' loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
        if actor.get_class().get_name() == "NearshoreWash":
            wash = actor
        if isinstance(actor, ue.WaterBodyOcean):
            body = actor.get_water_body_component()
            log(lines, f"  material={body.get_water_material()}")
            log(lines, f"  shape_dilation={body.get_editor_property('shape_dilation')}")
            try:
                log(lines, f"  target_wave_mask_depth={body.get_editor_property('target_wave_mask_depth')}")
            except Exception as exc:
                log(lines, f"  target_wave_mask_depth failed: {exc}")
    if wash is None:
        raise RuntimeError("Missing NearshoreWash actor")
    world = editor_world()
    for seconds in (0.0, 0.8, 1.6, 2.4, 3.2, 4.0, 5.6, 7.2):
        ue.SystemLibrary.execute_console_command(world, f"r.Water.OverrideWavesTime {seconds:.3f}")
        wash.call_method("ResimulateToTime", (seconds,))
        log(lines,
            "t={:.2f} water_time={:.3f} line={:.1f} front={:.1f} wave_h={:.2f} dir=({:.2f},{:.2f}) update_ms={:.3f} bound={}".format(
                seconds,
                wash.get_editor_property("water_time_seconds"),
                wash.get_editor_property("mean_line_y_cm"),
                wash.get_editor_property("mean_front_y_cm"),
                wash.get_editor_property("dominant_wave_height_cm"),
                wash.get_editor_property("dominant_direction").x,
                wash.get_editor_property("dominant_direction").y,
                wash.get_editor_property("wash_update_ms"),
                wash.get_editor_property("bound_meshes"),
            ))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))


if __name__ == "__main__":
    main()
