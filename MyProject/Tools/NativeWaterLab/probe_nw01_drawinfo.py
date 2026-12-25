"""Dump DrawWaterInfo custom HLSL and material outputs."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "probe_nw01_drawinfo.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


material = ue.load_object(None, "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo")
log(f"DrawWaterInfo={material}")
expressions = ue.MaterialEditingLibrary.get_material_expressions(material)
for expr in expressions:
    cls = expr.get_class().get_name()
    log(f"expr {cls}")
    for attr in (
        "parameter_name", "desc", "code", "description", "output_type",
        "r", "g", "b", "a", "coordinate_index", "const_coordinate",
    ):
        try:
            log(f"  {attr}={expr.get_editor_property(attr)}")
        except Exception:
            pass
    try:
        inputs = expr.get_editor_property("inputs")
        log(f"  inputs={inputs}")
    except Exception:
        pass

for prop_name in (
    "MP_EMISSIVE_COLOR", "MP_OPACITY", "MP_OPACITY_MASK", "MP_WORLD_POSITION_OFFSET",
    "MP_BASE_COLOR", "MP_CUSTOM_DATA_0",
):
    try:
        prop = getattr(ue.MaterialProperty, prop_name)
        node = ue.MaterialEditingLibrary.get_material_property_input_node(material, prop)
        log(f"output {prop_name}={node}")
    except Exception as exc:
        log(f"output {prop_name} failed: {exc}")

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
ue.log("Wrote " + str(OUT))
