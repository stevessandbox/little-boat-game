"""Dump imported Prototype 16 texture settings. Does not save assets."""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/IslandStyle/Prototype16/Textures"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype16"
NAMES = [
    "T_pose_idle",
    "T_pose_scuttle_a",
    "T_pose_scuttle_b",
    "T_pose_alert",
    "T_pose_threat",
    "T_pose_retreat",
    "T_shadow",
]


def prop(obj, name):
    try:
        value = obj.get_editor_property(name)
    except Exception as exc:
        return "ERR " + str(exc)
    return str(value)


rows = []
for name in NAMES:
    tex = ue.load_asset(f"{ROOT}/{name}.{name}")
    if not tex:
        rows.append({"name": name, "missing": True})
        continue
    try:
        tex.set_editor_property("never_stream", True)
    except Exception:
        pass
    row = {
        "name": name,
        "resident_x": int(tex.blueprint_get_size_x()),
        "resident_y": int(tex.blueprint_get_size_y()),
        "srgb": prop(tex, "srgb"),
        "compression_settings": prop(tex, "compression_settings"),
        "lod_group": prop(tex, "lod_group"),
        "mip_gen_settings": prop(tex, "mip_gen_settings"),
        "filter": prop(tex, "filter"),
        "lod_bias": prop(tex, "lod_bias"),
        "never_stream": prop(tex, "never_stream"),
        "max_texture_size": prop(tex, "max_texture_size"),
        "power_of_two_mode": prop(tex, "power_of_two_mode"),
        "mip_load_options": prop(tex, "mip_load_options"),
    }
    for attr in ("imported_size", "source"):
        try:
            value = tex.get_editor_property(attr) if attr != "source" else tex.source
            row[attr] = str(value)
        except Exception as exc:
            row[attr] = "ERR " + str(exc)
    try:
        row["source_size"] = [int(tex.source.get_size_x()), int(tex.source.get_size_y())]
    except Exception as exc:
        row["source_size"] = "ERR " + str(exc)
    rows.append(row)
    ue.log("LIFE16 tex " + json.dumps(row))

(SAVED / "audit_textures.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
ue.log("LIFE16 texture audit done")
