"""Dump NW01 water body components from a rendering editor process."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "diag_nw01_components.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def main():
    lines = []
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
    zone = next(a for a in actors if isinstance(a, ue.WaterZone))
    body = ocean.get_water_body_component()
    zone_ptr = None
    if hasattr(body, "get_water_zone"):
        zone_ptr = body.get_water_zone()
    log(lines, f"ocean={ocean.get_name()} zone={zone_ptr}")
    for name in ("owning_water_zone", "water_zone_override"):
        try:
            log(lines, f"body.{name}={body.get_editor_property(name)}")
        except Exception as exc:
            log(lines, f"body.{name} failed: {exc}")
    for component in ocean.get_components_by_class(ue.ActorComponent):
        extra = ""
        if isinstance(component, ue.StaticMeshComponent):
            mesh = component.static_mesh
            extra = f" mesh={mesh}"
            if mesh:
                extra += f" lods={mesh.get_num_lods()}"
                try:
                    extra += f" bounds={mesh.get_bounds()}"
                except Exception as exc:
                    extra += f" bounds_failed={exc}"
        log(lines, f"  {component.get_class().get_name()} '{component.get_name()}'{extra}")
    mesh = zone.get_editor_property("WaterMesh")
    log(lines, f"mesh.enabled={mesh.is_enabled() if hasattr(mesh, 'is_enabled') else 'n/a'}")
    log(lines, f"mesh.far_distance_material={mesh.get_editor_property('far_distance_material')}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))
    ue.SystemLibrary.quit_editor()


if __name__ == "__main__":
    main()
