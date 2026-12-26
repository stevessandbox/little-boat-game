"""Generate the isolated v08.5 hybrid-water prototype. Never write reference maps."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import build_living_coast as living
import coast
import terrain_lab
from build_lab import check, spawn

ROOT = "/Game/WaterLab_v085HybridWater"
LEVEL = ROOT + "/L_WaterLab_v085HybridWater"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v084TerrainBoundary",
)


def cameras():
    return [
        ("Gameplay", (-24, -20, 16), -32, 42, 62),
        ("Overhead", (1, 0, 62), -90, 90, 68),
        ("BeachClose", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("InletClose", (-20.5, 0.15, 3.3), -12, 0, 52),
        ("LakeClose", (7.2, 0.4, 3.3), -14, 0, 52),
        ("Low", (-16.0, -18.0, 4.0), -16, 28, 54),
        ("CrateClose", (-20.4, -13.6, 2.4), -12, 28, 48),
        ("BoatClose", (-26.2, -11.4, 2.6), -10, 40, 46),
        ("ShoreFloat", (-14.8, -26.2, 2.8), -12, 8, 48),
        ("DebugHeights", (-22.0, -8.0, 6.5), -22, 20, 55),
    ]


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new hybrid water")

    sand = lab.coast_material()
    rock = living.instance("MI_ContactRock", living.contact_material("M_ContactRock", rock=True))
    living.apply_defaults(rock, True)

    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = living.instance("MI_Lagoon", water_mat)

    shelf = lab.bake("Shelf", terrain_lab.shelf(), sand)
    actor = spawn(ue.StaticMeshActor, "Sand shelf", (0, 0, 0))
    actor.static_mesh_component.set_static_mesh(shelf)

    rock_mesh = lab.bake("Rock", coast.rock(), rock)
    for label, point, yaw, scale in terrain_lab.rock_placements():
        placed = spawn(ue.StaticMeshActor, label, point, yaw)
        placed.static_mesh_component.set_static_mesh(rock_mesh)
        placed.static_mesh_component.set_render_custom_depth(True)
        placed.set_actor_scale3d(ue.Vector(*scale))

    boat_mesh = lab.bake("Boat", coast.boat(), sand)

    def grid(cm):
        mesh = lab.bake(f"WaterGrid_{cm}", coast.water_grid(cm), water)
        pad = ue.Vector(60, 60, 60)
        mesh.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
        return mesh

    profile = ue.LabWaveProfile()
    for slot, (a, length, period, direction, phase) in blue.PROFILE.items():
        wave = ue.LabWave()
        wave.set_editor_properties(dict(amplitude_cm=a, wavelength_m=length, period_seconds=period,
                                        direction_degrees=direction, phase_degrees=phase))
        profile.set_editor_property(slot, wave)
    fine, coarse = grid(25), grid(50)
    lagoon = spawn(ue.LagoonSurface, "Water | Blue lagoon", (0, 0, 0))
    lagoon.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse, profile=profile,
                                      horizontal_ratio=blue.RATIO, wave_variation=0.55))
    lagoon.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lab.lighting()
    for label, point, pitch, yaw, fov in cameras():
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    proxy = spawn(ue.HybridWaterProxy, "Water | Hybrid proxy", (0, 0, 0))
    proxy.set_editor_property("lagoon", lagoon)

    crate = spawn(ue.HybridBuoyantActor, "Float | Crate", (-22, -12, 0.6), 20)
    crate.set_editor_property("kind", ue.HybridFloatKind.CRATE)

    boat = spawn(ue.HybridBuoyantActor, "Float | Native boat", (-28, -10, 0.5), 150)
    boat.set_editor_property("kind", ue.HybridFloatKind.BOAT)
    boat.set_editor_property("visual_mesh", boat_mesh)
    boat.set_editor_property("drive_forward", True)
    boat.set_editor_property("drive_force", 45000.0)

    shore_crate = spawn(ue.HybridBuoyantActor, "Float | Shore crate", (-13.2, -26.4, 0.5), 0)
    shore_crate.set_editor_property("kind", ue.HybridFloatKind.CRATE)

    inlet_crate = spawn(ue.HybridBuoyantActor, "Float | Inlet crate", (-20.5, 0.2, 0.5), 0)
    inlet_crate.set_editor_property("kind", ue.HybridFloatKind.CRATE)

    probe = spawn(ue.HybridWaterProbe, "Probe | Hybrid heights", (0, 0, 0))
    probe.set_editor_property("lagoon", lagoon)
    probe.set_editor_property("proxy", proxy)

    shore = spawn(ue.LivingShore, "Contact | Terrain shoreline", (0, 0, 0))
    shore.set_editor_properties(dict(water=lagoon, rock_material=rock))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "hybrid water content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "hybrid water map")
    ue.log(f"Hybrid water built: {LEVEL}")


if __name__ == "__main__":
    build()
