"""Dump v08.1 M_Water parent expressions. Does not save."""
from pathlib import Path
import json
import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v082BeachDiagnostics"
mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v081SimpleBeach/M_Water")
coast = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v081SimpleBeach/M_Coast")
payload = {"M_Water": [], "M_Coast": []}
for name, material in (("M_Water", mat), ("M_Coast", coast)):
    rows = []
    for expr in ue.MaterialEditingLibrary.get_material_expressions(material):
        row = {"class": expr.get_class().get_name()}
        for prop in ("parameter_name", "description", "code"):
            try:
                value = expr.get_editor_property(prop)
            except Exception:
                continue
            if value:
                text = str(value)
                row[prop] = text if len(text) < 400 else text[:400] + "..."
        rows.append(row)
    payload[name] = rows
path = OUT / "material_expressions.json"
path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
ue.log(f"Wrote {path}")
