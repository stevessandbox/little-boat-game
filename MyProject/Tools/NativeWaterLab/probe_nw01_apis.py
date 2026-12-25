"""Check UE 5.9 Python APIs needed for Landscape and PIE water probes."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "probe_nw01_apis.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


for name in (
    "LandscapeEditorSubsystem",
    "Landscape",
    "LandscapeProxy",
    "LandscapePlaceholder",
    "LevelEditorSubsystem",
):
    log(f"hasattr {name}={hasattr(ue, name)}")

if hasattr(ue, "LandscapeEditorSubsystem"):
    subsystem = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    log(f"LandscapeEditorSubsystem={subsystem}")
    if subsystem:
        methods = [m for m in dir(subsystem) if "land" in m.lower() or "height" in m.lower() or "create" in m.lower()]
        log("methods=" + ",".join(methods))

if hasattr(ue, "LevelEditorSubsystem"):
    subsystem = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    methods = [m for m in dir(subsystem) if "play" in m.lower() or "simulate" in m.lower()]
    log("pie_methods=" + ",".join(methods))

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
ue.log("Wrote " + str(OUT))
