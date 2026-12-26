"""Dump v08.7 water collision bounds and boat overlap responses."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / "native_collision_dump.txt"


def prop(obj, name, default="?"):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default


def bounds_text(comp):
    try:
        origin, extent, radius = ue.SystemLibrary.get_component_bounds(comp)
        return "origin=({0:.1f},{1:.1f},{2:.1f}) extent=({3:.1f},{4:.1f},{5:.1f}) radius={6:.1f}".format(
            origin.x, origin.y, origin.z, extent.x, extent.y, extent.z, radius
        )
    except Exception as exc:
        return f"bounds=<{exc}>"


def response_text(comp):
    channels = (
        ("world_static", ue.CollisionChannel.ECC_WORLD_STATIC),
        ("world_dynamic", ue.CollisionChannel.ECC_WORLD_DYNAMIC),
        ("physics_body", ue.CollisionChannel.ECC_PHYSICS_BODY),
        ("pawn", ue.CollisionChannel.ECC_PAWN),
    )
    parts = []
    for name, channel in channels:
        try:
            parts.append(f"{name}={comp.get_collision_response_to_channel(channel)}")
        except Exception as exc:
            parts.append(f"{name}=<{exc}>")
    return " ".join(parts)


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        label = actor.get_actor_label()
        if "Water |" in label or label.startswith("Boat |"):
            loc = actor.get_actor_location()
            lines.append(f"ACTOR {label} class={actor.get_class().get_name()} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
            for child in actor.get_components_by_class(ue.PrimitiveComponent):
                lines.append(
                    "  {0} class={1} enabled={2} overlap={3} profile={4} object={5}".format(
                        child.get_name(),
                        child.get_class().get_name(),
                        child.get_collision_enabled(),
                        prop(child, "generate_overlap_events"),
                        child.get_collision_profile_name(),
                        child.get_collision_object_type(),
                    )
                )
                lines.append("    " + bounds_text(child))
                lines.append("    " + response_text(child))
                if hasattr(child, "get_unscaled_box_extent"):
                    try:
                        extent = child.get_unscaled_box_extent()
                        lines.append(f"    box_extent=({extent.x:.1f},{extent.y:.1f},{extent.z:.1f})")
                    except Exception:
                        pass
        if actor.get_class().get_name() == "WaterZone":
            lines.append(f"ZONE info={prop(actor, 'render_target_resolution')} extent={prop(actor, 'zone_extent')}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native collision dump written")


main()
