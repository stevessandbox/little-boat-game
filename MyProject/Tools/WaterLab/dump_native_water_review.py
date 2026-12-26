"""Dump v08.7 native Water review actors and settings."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / "dump.txt"


def prop(obj, name, default="?"):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = [f"map={MAP_PATH}"]
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    lines.append(f"actors={len(actors)}")
    for actor in actors:
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        lines.append(
            f"ACTOR {actor.get_actor_label()} class={actor.get_class().get_name()} "
            f"loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) rot=({rot.pitch:.1f},{rot.yaw:.1f},{rot.roll:.1f})"
        )
        if hasattr(actor, "get_water_body_component"):
            try:
                comp = actor.get_water_body_component()
            except Exception:
                comp = None
            if comp:
                spline = comp.get_water_spline()
                lines.append(f"  spline_points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
                for name in (
                    "target_wave_mask_depth",
                    "collision_height_offset",
                    "shape_dilation",
                    "affects_landscape",
                    "overlap_material_priority",
                    "curve_settings",
                    "water_heightmap_settings",
                    "collision_extents",
                    "ocean_extents",
                ):
                    lines.append(f"  {name}={prop(comp, name)}")
                try:
                    lines.append(f"  collision_profile={comp.get_collision_profile_name()}")
                    lines.append(f"  generate_overlap={prop(comp, 'generate_overlap_events')}")
                except Exception as exc:
                    lines.append(f"  collision=<{exc}>")
        if actor.get_class().get_name() == "WaterZone":
            lines.append(f"  zone_extent={prop(actor, 'zone_extent')}")
            lines.append(f"  render_target_resolution={prop(actor, 'render_target_resolution')}")
        if "Boat" in actor.get_actor_label() or "NativeTestBoat" in actor.get_class().get_name():
            mesh = actor.static_mesh_component if hasattr(actor, "static_mesh_component") else None
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            if mesh:
                lines.append(
                    "  mesh simulate={0} profile={1} object={2} overlap={3} mass={4}".format(
                        mesh.is_simulating_physics(),
                        mesh.get_collision_profile_name(),
                        mesh.get_collision_object_type(),
                        prop(mesh, "generate_overlap_events"),
                        mesh.get_mass(),
                    )
                )
            if buoyancy:
                data = prop(buoyancy, "buoyancy_data")
                pontoons = prop(data, "pontoons", [])
                lines.append(
                    "  buoyancy pontoons={0} coeff={1} damp={2} damp2={3} max_force={4} center_com={5}".format(
                        len(pontoons) if pontoons != "?" else "?",
                        prop(data, "buoyancy_coefficient"),
                        prop(data, "buoyancy_damp"),
                        prop(data, "buoyancy_damp2"),
                        prop(data, "max_buoyant_force"),
                        prop(data, "center_pontoons_on_com"),
                    )
                )
                if pontoons and pontoons != "?":
                    for index, pontoon in enumerate(pontoons):
                        loc = prop(pontoon, "relative_location")
                        lines.append(
                            "  pontoon{0} loc={1} radius={2} enabled={3}".format(
                                index, loc, prop(pontoon, "radius"), prop(pontoon, "enabled")
                            )
                        )
            scale = actor.get_actor_scale3d()
            lines.append(f"  scale=({scale.x:.2f},{scale.y:.2f},{scale.z:.2f})")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native water review dump written")


main()
