"""Dump v08.7 or v08.8 native Water materials, waves and body setup. Does not save."""
from pathlib import Path
import os

import unreal as ue

MAP_PATH = os.environ.get(
    "WATERLAB_ART_MAP",
    "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview",
)
OUT_NAME = os.environ.get("WATERLAB_ART_DUMP", "v087_dump.txt")
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v088NativeWaterArt" / OUT_NAME

WAVE_FIELDS = (
    "num_waves", "seed", "randomness",
    "min_wavelength", "max_wavelength", "wavelength_falloff",
    "min_amplitude", "max_amplitude", "amplitude_falloff",
    "wind_angle_deg", "direction_angular_spread_deg",
    "small_wave_steepness", "large_wave_steepness", "steepness_falloff",
)


def prop(obj, name, default="?"):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default


def asset_path(value):
    if value is None:
        return "None"
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def wave_info(waves):
    if waves is None:
        return "None"
    lines = [asset_path(waves), waves.get_class().get_name()]
    asset = prop(waves, "WaterWavesAsset")
    if asset in (None, "?"):
        asset = prop(waves, "water_waves_asset")
    if asset in (None, "?") and hasattr(waves, "get_water_waves_asset"):
        try:
            asset = waves.get_water_waves_asset()
        except Exception:
            asset = "?"
    if asset not in (None, "?"):
        lines.append("asset=" + asset_path(asset))
        source = prop(asset, "WaterWaves")
        if source in (None, "?"):
            source = prop(asset, "water_waves")
        if source in (None, "?") and hasattr(asset, "get_water_waves"):
            try:
                source = asset.get_water_waves()
            except Exception:
                source = None
        if source not in (None, "?"):
            lines.append("source=" + source.get_class().get_name())
            lines.append("max_wave_height=" + str(prop(source, "max_wave_height")))
            generator = prop(source, "gerstner_wave_generator")
            if generator not in (None, "?"):
                lines.append("generator=" + generator.get_class().get_name())
                for name in WAVE_FIELDS:
                    lines.append(f"  {name}={prop(generator, name)}")
    else:
        for name in ("water_waves_asset", "WaterWavesAsset", "gerstner_waves"):
            lines.append(f"prop.{name}={prop(waves, name)}")
    return "\n    ".join(lines)


def material_params(material):
    if material is None:
        return ["None"]
    lines = [asset_path(material), material.get_class().get_name()]
    parent = prop(material, "parent")
    if parent not in (None, "?"):
        lines.append("parent=" + asset_path(parent))
    for kind, getter in (
        ("scalar", "get_scalar_parameter_names"),
        ("vector", "get_vector_parameter_names"),
        ("texture", "get_texture_parameter_names"),
        ("static_switch", "get_static_switch_parameter_names"),
    ):
        names = []
        if hasattr(ue.MaterialEditingLibrary, getter):
            try:
                names = list(getattr(ue.MaterialEditingLibrary, getter)(material))
            except Exception:
                names = []
        for name in names:
            value = "?"
            try:
                if kind == "scalar":
                    value = ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(material, name)
                elif kind == "vector":
                    value = ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(material, name)
                elif kind == "texture":
                    tex = ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(material, name)
                    value = asset_path(tex)
                elif kind == "static_switch":
                    value = ue.MaterialEditingLibrary.get_material_instance_static_switch_parameter_value(material, name)
            except Exception as exc:
                value = f"error:{exc}"
            lines.append(f"  {kind} {name}={value}")
    return lines


def dump_named_asset(lines, path):
    asset = ue.load_asset(path)
    lines.append("ASSET " + path)
    if asset is None:
        lines.append("  missing")
        return
    lines.append("  class=" + asset.get_class().get_name())
    if isinstance(asset, ue.MaterialInstanceConstant) or asset.get_class().get_name() == "MaterialInstanceConstant":
        lines.extend("  " + item for item in material_params(asset))
    elif asset.get_class().get_name() == "Material":
        lines.append("  parent_material_graph_not_edited")
        try:
            names = list(ue.MaterialEditingLibrary.get_scalar_parameter_names(asset))
            lines.append("  scalar_count=" + str(len(names)))
            for name in names[:40]:
                lines.append("  scalar " + str(name))
        except Exception as exc:
            lines.append(f"  scalar_names=<{exc}>")
        try:
            names = list(ue.MaterialEditingLibrary.get_vector_parameter_names(asset))
            lines.append("  vector_count=" + str(len(names)))
            for name in names[:40]:
                lines.append("  vector " + str(name))
        except Exception as exc:
            lines.append(f"  vector_names=<{exc}>")


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    lines = [f"map={MAP_PATH}", f"actors={len(actors)}"]
    for actor in actors:
        label = actor.get_actor_label()
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        lines.append(
            f"ACTOR {label} class={actor.get_class().get_name()} "
            f"loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) "
            f"rot=({rot.pitch:.1f},{rot.yaw:.1f},{rot.roll:.1f})"
        )
        if isinstance(actor, ue.Landscape):
            lines.append("  landscape_material=" + asset_path(prop(actor, "landscape_material")))
        if isinstance(actor, ue.WaterZone):
            mesh = prop(actor, "water_mesh")
            lines.append(f"  zone_extent={prop(actor, 'zone_extent')}")
            lines.append(f"  render_target_resolution={prop(actor, 'render_target_resolution')}")
            if mesh not in (None, "?"):
                for name in ("tile_size", "tessellation_factor", "lod_scale", "far_distance_mesh_extent", "far_distance_material"):
                    value = prop(mesh, name)
                    lines.append(f"  mesh.{name}={asset_path(value) if name.endswith('material') else value}")
        if isinstance(actor, (ue.WaterBodyOcean, ue.WaterBodyLake, ue.WaterBodyRiver)):
            component = actor.get_water_body_component()
            spline = component.get_water_spline()
            lines.append(f"  spline_points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
            for name in (
                "water_material", "water_static_mesh_material", "water_hlod_material",
                "underwater_post_process_material", "water_info_material",
                "target_wave_mask_depth", "shape_dilation", "collision_height_offset",
            ):
                value = prop(component, name)
                lines.append(f"  {name}={asset_path(value) if 'material' in name else value}")
            if isinstance(actor, ue.WaterBodyRiver):
                lines.append(f"  river_to_ocean={asset_path(prop(component, 'river_to_ocean_transition_material'))}")
                lines.append(f"  river_to_lake={asset_path(prop(component, 'river_to_lake_transition_material'))}")
            waves = component.get_water_waves()
            lines.append("  waves=" + wave_info(waves))
            material = prop(component, "water_material")
            lines.append("  material_params:")
            lines.extend("    " + item for item in material_params(material if material != "?" else None))
        if "Boat" in label or "NativeTestBoat" in actor.get_class().get_name():
            lines.append("  class_path=" + actor.get_class().get_path_name())
            mesh = actor.static_mesh_component if hasattr(actor, "static_mesh_component") else None
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            if mesh:
                lines.append(
                    "  mesh simulate={0} mass={1}".format(
                        mesh.is_simulating_physics(), mesh.get_mass()
                    )
                )
            if buoyancy:
                data = prop(buoyancy, "buoyancy_data")
                pontoons = prop(data, "pontoons", [])
                lines.append(
                    "  buoyancy pontoons={0} coeff={1}".format(
                        len(pontoons) if pontoons != "?" else "?",
                        prop(data, "buoyancy_coefficient"),
                    )
                )
            scale = actor.get_actor_scale3d()
            lines.append(f"  scale=({scale.x:.2f},{scale.y:.2f},{scale.z:.2f})")
        if isinstance(actor, ue.CameraActor):
            lines.append("  auto_activate=" + str(prop(actor, "auto_activate_for_player")))

    lines.append("")
    lines.append("ENGINE_AND_EXPERIMENT_ASSETS")
    for path in (
        "/Water/Materials/WaterSurface/Water_Material.Water_Material",
        "/Water/Materials/WaterSurface/Water_Material_Inst.Water_Material_Inst",
        "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean",
        "/Water/Materials/WaterSurface/Water_Material_Lake.Water_Material_Lake",
        "/Water/Materials/WaterSurface/Water_Material_River.Water_Material_River",
        "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh",
        "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD",
        "/Water/Materials/WaterSurface/LODs/Water_Material_Lake_LOD.Water_Material_Lake_LOD",
        "/Water/Materials/WaterSurface/LODs/Water_Material_River_LOD.Water_Material_River_LOD",
        "/Water/Materials/WaterSurface/Transitions/Water_Material_River_To_Ocean_Transition.Water_Material_River_To_Ocean_Transition",
        "/Water/Materials/WaterSurface/Transitions/Water_Material_River_To_Lake_Transition.Water_Material_River_To_Lake_Transition",
        "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume.M_UnderWater_PostProcess_Volume",
        "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean",
        "/Water/Waves/GerstnerWaves_Lake.GerstnerWaves_Lake",
    ):
        dump_named_asset(lines, path)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native water art dump written to " + str(OUT))


main()
