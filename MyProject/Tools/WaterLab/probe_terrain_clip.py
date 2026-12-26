"""Prove the v08.4 terrain clip is live. Does not save the map."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture
import capture_terrain_boundary as boundary

MAP = boundary.MAP
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v084TerrainBoundary" / "probe"


def set_bias(world_actors, bias, debug=0.0):
    lagoon = next(actor for actor in world_actors if isinstance(actor, ue.LagoonSurface))
    water = lagoon.get_component_by_class(ue.StaticMeshComponent)
    mid = capture.ensure_mid(water)
    mid.set_scalar_parameter_value("TerrainClip", 1.0)
    mid.set_scalar_parameter_value("ClipBiasCm", float(bias))
    mid.set_scalar_parameter_value("DebugForce", float(debug))
    rest = ue.EditorAssetLibrary.load_asset(boundary.HEIGHT)
    if rest:
        try:
            mid.set_texture_parameter_value("RestHeight", rest)
        except Exception:
            pass


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    world = ue.EditorLevelLibrary.get_editor_world()
    water_mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v084TerrainBoundary/M_Water")
    ue.log("blend_mode=" + str(water_mat.get_editor_property("blend_mode")))
    cases = (
        ("bias0", 0.0, 0.0),
        ("bias-40", -40.0, 0.0),
        ("hide", 0.0, 2.0),
        ("zclip", 0.0, 1.0),
        ("texclip", 0.0, 3.0),
    )
    for name, bias, debug in cases:
        boundary.apply_state(actors, 2.50, 1.0, False)
        set_bias(actors, bias, debug)
        for view in ("BeachClose", "GrazingWaterline", "Overhead"):
            path = OUT / f"{view}_t2.50_{name}.png"
            capture.capture_view(world, cameras[view], path)
            ue.log(f"Wrote {path}")
    ue.log("Terrain clip probe written to " + str(OUT))


if __name__ == "__main__":
    main()
