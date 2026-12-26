"""Dump native buoyancy setup on the vanilla float blueprint and instances."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "buoyancy_setup.txt"


def dump_comp(comp, lines, prefix):
    if comp is None:
        lines.append(prefix + "None")
        return
    data = comp.get_editor_property("buoyancy_data")
    pontoons = data.get_editor_property("pontoons")
    lines.append(prefix + f"pontoons={len(pontoons) if pontoons is not None else 'None'}")
    lines.append(prefix + f"coeff={data.get_editor_property('buoyancy_coefficient')}")
    lines.append(prefix + f"damp={data.get_editor_property('buoyancy_damp')}")
    try:
        lines.append(prefix + f"async={comp.get_editor_property('use_async_path')}")
    except Exception:
        lines.append(prefix + "async=default")
    if pontoons:
        for i, pontoon in enumerate(pontoons):
            lines.append(prefix + f"  [{i}] loc={pontoon.get_editor_property('relative_location')} r={pontoon.get_editor_property('radius')}")


def main():
    lines = []
    bp = ue.load_asset("/Game/WaterLab_v086VanillaWater/BP_VanillaFloat.BP_VanillaFloat")
    generated = bp.generated_class()
    defaults = ue.get_default_object(generated)
    lines.append("CDO " + generated.get_name())
    mesh = defaults.static_mesh_component
    lines.append(f"  simulate={mesh.is_simulating_physics()} mass={mesh.get_mass()}")
    dump_comp(defaults.get_component_by_class(ue.BuoyancyComponent), lines, "  ")
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if "Float" not in actor.get_actor_label():
            continue
        lines.append(actor.get_actor_label())
        mesh = actor.static_mesh_component
        lines.append(f"  simulate={mesh.is_simulating_physics()} mass={mesh.get_mass()}")
        dump_comp(actor.get_component_by_class(ue.BuoyancyComponent), lines, "  ")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla buoyancy setup written")


main()
