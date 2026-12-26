"""Query v08.8 native water at review locations. Does not save the map."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v088NativeWaterArt/L_WaterLab_v088NativeWaterArt"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v088NativeWaterArt" / "water_queries.txt"
POINTS = (
    ("offshore", ue.Vector(-17000.0, -18500.0, 0.0)),
    ("beach", ue.Vector(-800.0, -15000.0, 0.0)),
    ("inlet", ue.Vector(0.0, -10800.0, 0.0)),
    ("lake", ue.Vector(400.0, 4600.0, 20.0)),
    ("island_dry", ue.Vector(0.0, 0.0, 200.0)),
)


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    bodies = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, (ue.WaterBodyOcean, ue.WaterBodyLake, ue.WaterBodyRiver)):
            bodies.append(actor)
    lines = [f"map={MAP_PATH}", f"bodies={len(bodies)}"]
    for actor in bodies:
        component = actor.get_water_body_component()
        lines.append(actor.get_actor_label() + " material=" + str(component.get_water_material().get_path_name()))
        waves = component.get_water_waves()
        if waves:
            asset = waves.get_editor_property("WaterWavesAsset")
            lines.append("  waves=" + (asset.get_path_name() if asset else "None"))
            if asset:
                source = asset.get_editor_property("WaterWaves")
                lines.append("  max_wave_height=" + str(source.get_editor_property("max_wave_height")))
        for label, point in POINTS:
            try:
                info = component.get_water_surface_info_at_location(point)
                lines.append(f"  query {label}={info}")
            except Exception as exc:
                lines.append(f"  query {label}=<{exc}>")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native water art dump written to " + str(OUT))


main()
