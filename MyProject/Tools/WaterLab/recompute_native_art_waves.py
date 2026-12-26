"""Recompute isolated v08.8 Gerstner caches after generator edits. Does not write protected maps."""
from pathlib import Path

import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v088NativeWaterArt" / "wave_recompute.txt"
ASSETS = (
    "/Game/WaterLab_v088NativeWaterArt/GerstnerWaves_Ocean_Art.GerstnerWaves_Ocean_Art",
    "/Game/WaterLab_v088NativeWaterArt/GerstnerWaves_Lake_Art.GerstnerWaves_Lake_Art",
)


def source_of(asset):
    return asset.get_editor_property("WaterWaves")


def main():
    lines = []
    for path in ASSETS:
        asset = ue.load_asset(path)
        source = source_of(asset)
        lines.append(path)
        lines.append("  methods=" + ",".join(name for name in dir(source) if "wave" in name.lower() or "recompute" in name.lower() or "edit" in name.lower()))
        before = source.get_editor_property("max_wave_height")
        waves_before = source.get_editor_property("gerstner_waves")
        first_before = None
        if waves_before:
            first_before = waves_before[0].get_editor_property("amplitude")
        lines.append(f"  before max={before} first_amp={first_before} count={len(waves_before) if waves_before else 0}")
        recomputed = False
        for method_name in ("recompute_waves", "RecomputeWaves"):
            method = getattr(source, method_name, None)
            if callable(method):
                method(False)
                recomputed = True
                lines.append("  called " + method_name)
                break
        if not recomputed:
            try:
                source.call_method("RecomputeWaves", (False,))
                recomputed = True
                lines.append("  called call_method RecomputeWaves")
            except Exception as exc:
                lines.append("  call_method failed: " + str(exc))
        if not recomputed:
            generator = source.get_editor_property("gerstner_wave_generator")
            source.set_editor_properties({"gerstner_wave_generator": generator})
            lines.append("  set_editor_properties generator to trigger PostEditChange")
        after = source.get_editor_property("max_wave_height")
        waves_after = source.get_editor_property("gerstner_waves")
        first_after = None
        if waves_after:
            first_after = waves_after[0].get_editor_property("amplitude")
        lines.append(f"  after max={after} first_amp={first_after} count={len(waves_after) if waves_after else 0}")
        ue.EditorAssetLibrary.save_asset(asset.get_path_name())
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native water art dump written to " + str(OUT))


main()
