"""Dump vanilla Water baseline actors, materials and wave settings."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "dump.txt"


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
    asset = prop(waves, "water_waves_asset")
    if asset not in (None, "?"):
        lines.append("asset=" + asset_path(asset))
        source = prop(asset, "water_waves")
        if source not in (None, "?"):
            lines.append("source=" + source.get_class().get_name())
            generator = prop(source, "gerstner_wave_generator")
            if generator not in (None, "?"):
                for name in (
                    "num_waves", "seed", "randomness",
                    "min_wavelength", "max_wavelength",
                    "min_amplitude", "max_amplitude",
                    "wind_angle_deg", "direction_angular_spread_deg",
                    "small_wave_steepness", "large_wave_steepness",
                    "wave_amplitude_falloff", "wave_wavelength_falloff",
                ):
                    lines.append(f"  {name}={prop(generator, name)}")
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
        if hasattr(material, getter):
            try:
                names = list(getattr(material, getter)())
            except Exception:
                names = []
        elif hasattr(ue.MaterialEditingLibrary, getter):
            try:
                names = list(getattr(ue.MaterialEditingLibrary, getter)(material))
            except Exception:
                names = []
        for name in names:
            value = "?"
            try:
                if kind == "scalar":
                    value = material.get_scalar_parameter_value(name) if hasattr(material, "get_scalar_parameter_value") else ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(material, name)
                elif kind == "vector":
                    value = material.get_vector_parameter_value(name) if hasattr(material, "get_vector_parameter_value") else ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(material, name)
                elif kind == "texture":
                    tex = material.get_texture_parameter_value(name) if hasattr(material, "get_texture_parameter_value") else ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(material, name)
                    value = asset_path(tex)
                elif kind == "static_switch":
                    value = ue.MaterialEditingLibrary.get_material_instance_static_switch_parameter_value(material, name)
            except Exception as exc:
                value = f"error:{exc}"
            lines.append(f"  {kind} {name}={value}")
    return lines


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
            ):
                lines.append(f"  {name}={asset_path(prop(component, name))}")
            if isinstance(actor, ue.WaterBodyRiver):
                lines.append(f"  river_to_ocean={asset_path(prop(component, 'river_to_ocean_transition_material'))}")
                lines.append(f"  river_to_lake={asset_path(prop(component, 'river_to_lake_transition_material'))}")
                meshes = component.get_brush_renderable_components() if hasattr(component, "get_brush_renderable_components") else []
                lines.append(f"  brush_renderable={len(list(meshes))}")
            waves = component.get_water_waves()
            lines.append("  waves=" + wave_info(waves))
            material = prop(component, "water_material")
            lines.append("  material_params:")
            lines.extend("    " + item for item in material_params(material if material != "?" else None))
        buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
        if buoyancy:
            data = prop(buoyancy, "buoyancy_data")
            pontoons = prop(data, "pontoons") if data not in (None, "?") else []
            lines.append(f"  buoyancy pontoons={len(list(pontoons)) if pontoons not in (None, '?') else '?'}")
            if data not in (None, "?"):
                for name in ("buoyancy_coefficient", "buoyancy_damp", "buoyancy_damp2", "max_buoyant_force"):
                    lines.append(f"  buoyancy.{name}={prop(data, name)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log(f"Vanilla water dump written to {OUT}")


main()
