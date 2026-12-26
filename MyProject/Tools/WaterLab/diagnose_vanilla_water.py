"""Diagnose vanilla Water landscape heights, water visibility and editor views."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater"
SAMPLES = (
    ("origin", 0.0, 0.0),
    ("south_beach", 0.0, -14000.0),
    ("gameplay_cam_xy", -18000.0, -19000.0),
    ("ocean_sw", -20000.0, -20000.0),
    ("lake", 400.0, 4600.0),
    ("inlet", 0.0, -7000.0),
    ("east_rock", 14000.0, 0.0),
    ("north_steep", 0.0, 14000.0),
    ("west", -14000.0, 0.0),
)


def height_at(heights, resolution, landscape, x, y):
    loc = landscape.get_actor_location()
    scale = landscape.get_actor_scale3d()
    ix = int(round((x - loc.x) / scale.x))
    iy = int(round((y - loc.y) / scale.y))
    ix = max(0, min(resolution.x - 1, ix))
    iy = max(0, min(resolution.y - 1, iy))
    return heights[iy * resolution.x + ix], ix, iy


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    try:
        if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
            raise RuntimeError("Could not load " + MAP_PATH)
        actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
        lines.append(f"actors={len(actors)}")
        landscape = None
        for actor in actors:
            label = actor.get_actor_label()
            hidden_ed = actor.is_hidden_ed() if hasattr(actor, "is_hidden_ed") else "?"
            hidden_game = "?"
            try:
                hidden_game = actor.get_editor_property("hidden")
            except Exception:
                pass
            lines.append(
                f"{label} class={actor.get_class().get_name()} hidden_ed={hidden_ed} "
                f"hidden_game={hidden_game}"
            )
            if isinstance(actor, ue.Landscape):
                landscape = actor
            if isinstance(actor, ue.WaterZone):
                mesh = actor.get_editor_property("water_mesh")
                lines.append(f"  water_mesh_visible={mesh.is_visible() if mesh else None}")
            if isinstance(actor, (ue.WaterBodyOcean, ue.WaterBodyLake, ue.WaterBodyRiver)):
                component = actor.get_water_body_component()
                lines.append(f"  body_visible={component.is_visible()}")
                for name in ("affects_landscape", "shape_dilation"):
                    try:
                        lines.append(f"  {name}={component.get_editor_property(name)}")
                    except Exception as exc:
                        lines.append(f"  {name}=error:{exc}")

        if landscape is None:
            raise RuntimeError("Missing landscape")
        loc = landscape.get_actor_location()
        scale = landscape.get_actor_scale3d()
        lines.append(f"landscape loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) scale=({scale.x:.1f},{scale.y:.1f},{scale.z:.1f})")
        subsystem = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
        resolution = subsystem.get_landscape_resolution(landscape)
        lines.append(f"resolution={resolution}")
        for layer in ("Layer", ""):
            try:
                heights = list(subsystem.get_heightmap_data(landscape, layer))
                label = layer or "merged"
                lines.append(
                    f"{label} count={len(heights)} min={min(heights):.1f} max={max(heights):.1f} "
                    f"mean={sum(heights)/len(heights):.1f}"
                )
                for name, x, y in SAMPLES:
                    value, ix, iy = height_at(heights, resolution, landscape, x, y)
                    lines.append(f"  {label} {name} ({x:.0f},{y:.0f}) idx=({ix},{iy}) h={value:.1f}")
            except Exception as exc:
                lines.append(f"heightmap {layer or 'merged'}=error:{exc}")
        try:
            subsystem.export_heightmap_to_file(landscape, "", str(OUT / "exported_merged_height.png"), True)
            lines.append("exported_merged=ok")
        except Exception as exc:
            lines.append(f"export_merged=error:{exc}")
        try:
            subsystem.export_heightmap_to_file(landscape, "Layer", str(OUT / "exported_layer_height.png"), True)
            lines.append("exported_layer=ok")
        except Exception as exc:
            lines.append(f"export_layer=error:{exc}")
    except Exception as exc:
        lines.append(f"fatal={exc}")
        raise
    finally:
        (OUT / "diagnose.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        ue.log("Vanilla water diagnose written")


main()
