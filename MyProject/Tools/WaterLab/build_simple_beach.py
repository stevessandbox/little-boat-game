"""Generate the isolated simple-beach prototype. Never write v07 or v08."""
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

ROOT = "/Game/WaterLab_v081SimpleBeach"
LEVEL = ROOT + "/L_WaterLab_v081SimpleBeach"
PROTECTED_V07 = "/Game/WaterLab_v07Terrain"
PROTECTED_V08 = "/Game/WaterLab_v08LivingCoast"


def build():
    if not lab.assets.does_asset_exist(PROTECTED_V07 + "/L_WaterLab_v07Terrain"):
        raise RuntimeError("v07Terrain must remain present and untouched.")
    if not lab.assets.does_asset_exist(PROTECTED_V08 + "/L_WaterLab_v08LivingCoast"):
        raise RuntimeError("v08LivingCoast must remain present and untouched.")
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new simple beach")

    # Vertex-colour sand only. No inverse Gerstner wash, wetness or leading edge.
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
    proxy = spawn(ue.StaticMeshActor, "Boat proxy", (-28, -10, 0), 150)
    proxy.static_mesh_component.set_mobility(ue.ComponentMobility.MOVABLE)
    proxy.static_mesh_component.set_static_mesh(boat_mesh)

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
    cameras = [
        ("Gameplay", (-24, -20, 16), -32, 42, 62),
        ("Overhead", (1, 0, 62), -90, 90, 68),
        ("BeachClose", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("BeachOverhead", (-4.0, -28.0, 16.0), -90, 90, 58),
        ("SteepClose", (-7.2, 24.8, 4.2), -10, 28, 50),
        ("SteepOverhead", (0.0, 28.0, 16.0), -90, 90, 58),
        ("RockClose", (-13.8, -26.4, 2.7), -16, 0, 48),
        ("InletClose", (-20.5, 0.15, 3.3), -12, 0, 52),
        ("InletOverhead", (-4.0, 0.15, 16.0), -90, 90, 58),
        ("LakeClose", (7.2, 0.4, 3.3), -14, 0, 52),
        ("LakeOverhead", (16.2, 0.4, 16.0), -90, 90, 58),
        ("Shore", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("Low", (-16.0, -18.0, 4.0), -16, 28, 54),
        ("CurveShore", (-10.5, -24.0, 4.8), -18, 12, 52),
        ("SteepContact", (-3.4, 21.6, 1.85), -8, 78, 48),
        ("CloseShore", (-11.8, -27.4, 1.55), -10, 8, 46),
        ("RockContact", (-14.2, -26.4, 2.05), -12, 0, 44),
        ("CliffFace", (-1.6, 20.2, 2.35), -10, 90, 48),
        ("RockWaterline", (-9.8, -20.4, 2.65), -22, -90, 46),
    ]
    for label, point, pitch, yaw, fov in cameras:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    boat = check(lab.actors.spawn_actor_from_class(
        ue.FloatingBoat, proxy.get_actor_location(), proxy.get_actor_rotation()), "floating boat")
    boat.set_actor_label("Boat | Moored sailboat")
    boat.get_editor_property("visual").set_static_mesh(boat_mesh)
    boat.get_editor_property("visual").set_render_custom_depth(True)
    boat.get_editor_property("buoyancy").set_editor_property("water", lagoon)
    check(lab.actors.destroy_actor(proxy), "remove static presentation")

    shore = spawn(ue.LivingShore, "Contact | Terrain shoreline", (0, 0, 0))
    shore.set_editor_properties(dict(water=lagoon, rock_material=rock))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "simple beach content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "simple beach map")
    ue.log(f"Simple beach built: {LEVEL}")


if __name__ == "__main__":
    build()
