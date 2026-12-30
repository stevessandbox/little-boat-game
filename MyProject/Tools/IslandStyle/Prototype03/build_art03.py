"""Build the isolated Sheltered Isle Art 03 map from layout.json. Never writes outside Prototype03."""
import json
import os
import sys
from math import atan2, cos, hypot, pi, sin
from pathlib import Path

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials_art03 as mats  # noqa: E402

ROOT = "/Game/IslandStyle/Prototype03"
LEVEL = ROOT + "/L_ShelteredIsle_Art03"
PROTECTED = (
    "/Game/IslandStyle/Prototype01",
    "/Game/IslandStyle/Prototype02",
    "/Game/Archipelago/Prototype01",
    "/Game/Archipelago/Prototype02",
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v086VanillaWater",
    "/Game/WaterLab_v088NativeWaterArt",
    "/Game/BoatFactory/Tern",
    "/Game/BoatFactory/TernDryInterior",
    "/Game/BoatFactory/TernWaterLook",
    "/Game/BoatFactory/StylisedWater",
    "/Game/BoatFactory/PainterlyWater",
    "/Game/RegionalWaterRamp",
)
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype03"
SOURCE = SAVED / "source"
ZONE_EXTENT = 51200.0

OCEAN_MAT = "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean"
OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD"
UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume.M_UnderWater_PostProcess_Volume"
WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo"
FAR_MESH = "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh"
HLOD = "/Water/Materials/HLOD/HLODWater.HLODWater"
OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean"
TERN = "/Game/BoatFactory/Tern/BP_Rowboat.BP_Rowboat_C"

OCEAN_VECTORS = {
    "Water Albedo": (0.42, 0.62, 0.80, 0.40),
    "Scattering": (0.12, 0.44, 0.88, 0.52),
    "Absorption": (10.0, 92.0, 380.0, 7.0),
}
OCEAN_SCALARS = {
    "Water Roughness": 0.046,
    "Water Specular": 0.17,
    "Water Fresnel Roughness": 0.11,
    "Water Fresnel Specular": 0.17,
    "Default Near Normal Strength": 0.20,
    "Default Distant Normal Strength": 0.23,
    "Default Distant Normal StrengthB": 0.17,
    "Refraction": 1.10,
    "Foam Opacity": 0.58,
    "Foam Boost": 0.62,
    "FoamContrast": 0.70,
}

ROCK_MESHES = (
    "SM_CoastFormationA", "SM_CoastFormationB", "SM_ArchA", "SM_ArchB",
    "SM_CliffA", "SM_CliffB", "SM_CliffC",
    "SM_BoulderA", "SM_BoulderB", "SM_BoulderC",
    "SM_ShoreRockA", "SM_ShoreRockB", "SM_SubmergedA", "SM_SubmergedB", "SM_Pebbles",
)
FOLIAGE_MESHES = (
    "SM_TreeHero", "SM_TreeTall", "SM_TreeSpread", "SM_TreeFlower", "SM_Palm",
    "SM_BushDense", "SM_BushOpen", "SM_Broadleaf", "SM_Fern", "SM_Grass",
    "SM_Flower", "SM_Roots", "SM_Reed",
)


def check(result, operation):
    if not result:
        raise RuntimeError("Art03: " + operation)
    return result


def vector(point):
    return ue.Vector(*(v * 100.0 for v in point))


def spawn(kind, label, point, yaw=0.0, pitch=0.0, roll=0.0):
    actor = check(
        ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
            kind, vector(point), ue.Rotator(roll=roll, pitch=pitch, yaw=yaw)),
        label)
    actor.set_actor_label(label)
    return actor


def load_asset(path):
    asset = ue.load_asset(path)
    if asset is None:
        raise RuntimeError("Missing asset " + path)
    return asset



def import_file(filename, folder):
    source = SOURCE / filename
    name = source.stem
    if not source.exists():
        raise RuntimeError("Missing source " + str(source))
    task = ue.AssetImportTask()
    task.filename = str(source)
    task.destination_path = ROOT + "/" + folder
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = False
    if filename.lower().endswith(".fbx"):
        options = ue.FbxImportUI()
        options.import_mesh = True
        options.import_as_skeletal = False
        options.import_materials = False
        options.import_textures = False
        options.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = True
        data.convert_scene_unit = True
        data.auto_generate_collision = False
        data.generate_lightmap_u_vs = False
        data.vertex_color_import_option = ue.VertexColorImportOption.REPLACE
        data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = options
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return load_asset("{0}/{1}/{2}.{2}".format(ROOT, folder, name))


def import_textures():
    out = {}
    for f in sorted(SOURCE.glob("T_*.png")):
        tex = import_file(f.name, "Textures")
        if f.stem.endswith(("_Normal", "_Masks", "_Noise", "_GroundMask")):
            # Sampled raw inside Custom nodes, so keep them linear RGBA.
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
        if f.stem == "T_GroundMask":
            tex.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
        if f.stem == "T_Foliage_Atlas":
            tex.set_editor_property("do_scale_mips_for_alpha_coverage", True)
            tex.set_editor_property("alpha_coverage_thresholds", ue.Vector4(0, 0, 0, 0.4))
        ue.EditorAssetLibrary.save_loaded_asset(tex)
        out[f.stem] = tex
    return out


def duplicate_to(source, dest_name):
    dest = ROOT + "/Water/" + dest_name
    check(ue.EditorAssetLibrary.duplicate_asset(source, dest), "duplicate " + dest_name)
    return load_asset(dest + "." + dest_name)


def tune_water(material):
    for name, value in OCEAN_SCALARS.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(material, name, float(value))
    for name, rgba in OCEAN_VECTORS.items():
        ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            material, name, ue.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3]))
    ue.MaterialEditingLibrary.update_material_instance(material)
    ue.EditorAssetLibrary.save_asset(material.get_path_name())


def look_at(origin, target):
    dx, dy, dz = (target[i] - origin[i] for i in range(3))
    return atan2(dz, max(0.01, hypot(dx, dy))) * 180.0 / pi, atan2(dy, dx) * 180.0 / pi

def apply_ocean(body, ocean_mi, lod_mi):
    component = body.get_water_body_component()
    component.set_water_material(ocean_mi)
    component.set_water_static_mesh_material(lod_mi)
    component.set_editor_property("water_hlod_material", load_asset(HLOD))
    component.set_underwater_post_process_material(load_asset(UNDERWATER))
    component.set_water_info_material(load_asset(WATER_INFO))
    if component.get_water_waves() is None:
        reference = ue.WaterWavesAssetReference()
        reference.set_editor_property("water_waves_asset", load_asset(OCEAN_WAVES))
        body.set_water_waves(reference)
    component.set_editor_property("affects_landscape", False)
    return component



def lighting():
    # Light travels toward +X and -Y, so it comes from the front left of the main view.
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 40), -55, -40)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=7.0, atmosphere_sun_light=True, light_source_angle=1.5))
    light.set_light_color(ue.LinearColor(1.0, 0.88, 0.70, 1.0))
    sky_atmo = spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 20))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=2.6))
    fog = spawn(ue.ExponentialHeightFog, "Haze", (0, 0, 0))
    fog_comp = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
    fog_comp.set_editor_properties(dict(fog_density=0.004, fog_height_falloff=0.2))
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in (
        ("auto_exposure_min_brightness", 0.5),
        ("auto_exposure_max_brightness", 0.5),
        ("auto_exposure_bias", 0.35),
        ("motion_blur_amount", 0.0),
        ("color_saturation", ue.Vector4(1.04, 1.04, 1.04, 1.0)),
    ):
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))
    for a in (sun, sky_atmo, sky, fog, volume):
        a.set_folder_path("Lighting")


def setup_mesh(mesh, material, is_rock, report, info):
    mesh.set_material(0, material)
    sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    ns = sub.get_nanite_settings(mesh)
    if is_rock and info["tris"] > 20000:
        ns.set_editor_property("enabled", True)
        sub.set_nanite_settings(mesh, ns, True)
    if not is_rock:
        ns.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        sub.set_nanite_settings(mesh, ns, True)
    else:
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    b = mesh.get_bounding_box()
    # Layout assumes Blender (x, y) imports as Unreal (x, -y).
    err = max(abs(b.min.x / 100 - info["min"][0]), abs(b.min.y / 100 + info["max"][1]), abs(b.max.z / 100 - info["max"][2]))
    report.append("{0} nanite={1} bounds_err_m={2:.3f}".format(mesh.get_name(), ns.get_editor_property("enabled"), err))
    if err > 0.3:
        raise RuntimeError("Unexpected import axes for " + mesh.get_name() + " " + str(b))
    ue.EditorAssetLibrary.save_loaded_asset(mesh)


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    layout = json.loads((SAVED / "layout.json").read_text())
    rocks = json.loads((SOURCE / "manifest.json").read_text())
    veg = json.loads((SOURCE / "manifest_veg.json").read_text())
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        if os.environ.get("ART03_REBUILD") != "1":
            raise RuntimeError("Refusing to replace assets in " + ROOT)
        ue.EditorAssetLibrary.delete_directory(ROOT)
        for a in ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
            ue.EditorAssetLibrary.delete_asset(a)
        check(not ue.EditorAssetLibrary.list_assets(ROOT, recursive=True), "clear previous Art 03 assets")

    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new art 03 map")
    T = import_textures()
    mf = ROOT + "/Materials"
    m_rock, m_land, m_fol = mats.rock(mf, T), mats.land(mf, T, layout["mask_half"]), mats.foliage(mf, T)
    mi_cliff = mats.instance(mf, "MI_Basalt_Cliff", m_rock, {"MossAmount": 0.9})
    mi_small = mats.instance(mf, "MI_Basalt_Small", m_rock, {"TileSize": 4.0, "MossAmount": 0.8})
    mi_reef = mats.instance(mf, "MI_Basalt_Reef", m_rock, {"TileSize": 5.0, "Brightness": 2.6, "MossAmount": 0.0},
                            {"Tint": (1.05, 1.0, 0.9)})
    mi_land = mats.instance(mf, "MI_Ground_Island", m_land)
    mi_fol = mats.instance(mf, "MI_Foliage", m_fol)

    meshes, report = {}, []
    for name, info in rocks.items():
        big = info["tris"] > 20000
        mesh = import_file(name + ".fbx", "Rocks/Formations" if big else "Rocks/Small")
        mat = mi_cliff if big else mi_reef if "Submerged" in name else mi_small
        setup_mesh(mesh, mat, True, report, info)
        meshes[name] = mesh
    for name, info in veg.items():
        mesh = import_file(name + ".fbx", "Vegetation/Trees" if ("Tree" in name or "Palm" in name) else "Vegetation/Plants")
        setup_mesh(mesh, mi_fol, False, report, info)
        meshes[name] = mesh
    (SAVED / "import_report.txt").write_text("\n".join(report) + "\n")

    ocean_mi = duplicate_to("/Water/Materials/WaterSurface/Water_Material_Ocean", "MI_Water_Ocean")
    lod_mi = duplicate_to("/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD", "MI_Water_Ocean_LOD")
    far_mi = duplicate_to("/Water/Materials/WaterSurface/Water_FarMesh", "MI_Water_FarMesh")
    for material in (ocean_mi, lod_mi, far_mi):
        tune_water(material)

    L = layout["landscape"]
    sub = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    landscape = check(sub.create_landscape(
        ue.Vector(0.0, 0.0, 0.0), ue.Rotator(0.0, 0.0, 0.0), ue.Vector(L["scale"], L["scale"], L["scale"]),
        ue.IntPoint(L["components"], L["components"]), L["sections"], L["quads"], mi_land, 2), "create landscape")
    landscape.set_actor_label("Landscape | Island")
    landscape.set_folder_path("Island")
    sub.import_heightmap_from_file(landscape, "Layer", str(SAVED / "island_height.png"), False, False)

    zone = spawn(ue.WaterZone, "Water | Zone", (0, 0, 0))
    zone.set_folder_path("Water")
    zone.set_editor_property("zone_extent", ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT))
    wm = zone.get_editor_property("water_mesh")
    wm.set_editor_property("far_distance_material", far_mi)
    wm.set_editor_property("far_distance_mesh_extent", 4000000.0)
    zone.set_far_mesh_material(far_mi)
    zone.set_editor_property("render_target_resolution", ue.IntPoint(2048, 2048))

    ocean = spawn(ue.WaterBodyOcean, "Water | Ocean", (0, 0, 0))
    ocean.set_folder_path("Water")
    comp = apply_ocean(ocean, ocean_mi, lod_mi)
    # The ocean spline is a cut-out; park it in a far corner so pools fill with native water.
    c = ZONE_EXTENT * 0.5 - 700
    pts = [ue.Vector(c + 280 * cos(2 * pi * i / 8), c + 280 * sin(2 * pi * i / 8), 0) for i in range(8)]
    spline = comp.get_water_spline()
    spline.set_spline_points(pts, ue.SplineCoordinateSpace.LOCAL, True)
    spline.k2_synchronize_and_broadcast_data_change()
    comp.set_editor_property("collision_extents", ue.Vector(ZONE_EXTENT * 0.5, ZONE_EXTENT * 0.5, 8000.0))
    comp.set_editor_property("ocean_extents", ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT))
    if hasattr(comp, "fill_water_zone_with_ocean"):
        comp.fill_water_zone_with_ocean()

    counts = {}
    for it in layout["items"]:
        n = it["mesh"]
        counts[n] = counts.get(n, 0) + 1
        a = spawn(ue.StaticMeshActor, it["label"] or "{0}_{1:03d}".format(n[3:], counts[n]), it["p"], it["yaw"])
        a.set_folder_path("Island/" + it["folder"])
        a.set_actor_scale3d(ue.Vector(it["s"], it["s"], it["s"]))
        smc = a.static_mesh_component
        smc.set_static_mesh(meshes[n])
        smc.set_mobility(ue.ComponentMobility.STATIC)
        if n in veg and "Tree" not in n:
            smc.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)

    boat = spawn(check(ue.load_class(None, TERN), "BP_Rowboat class"), "Tern scale reference", layout["boat"], -70.0)
    boat.set_folder_path("Scale")
    lighting()
    for cam in layout["cameras"]:
        pitch, yaw = look_at(cam["eye"], cam["target"])
        camera = spawn(ue.CameraActor, cam["name"], cam["eye"], yaw, pitch)
        camera.set_folder_path("Cameras")
        camera.set_editor_property("tags", [cam["name"]])
        camera.camera_component.set_editor_properties(dict(field_of_view=cam["fov"], constrain_aspect_ratio=False))
        if cam["name"] == "SailApproach":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
    b = layout["boat"]
    spawn(ue.PlayerStart, "Player start", (b[0], b[1] + 6, 1.2), -90.0).set_folder_path("Scale")

    ue.get_editor_subsystem(ue.EditorActorSubsystem).select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "save art 03 content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save art 03 map")
    ue.log("Art03 built: {0} with {1} meshes placed".format(LEVEL, len(layout["items"])))


if __name__ == "__main__":
    build()
