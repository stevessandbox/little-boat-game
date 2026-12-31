"""Blender 4.5: encode each recorded image sequence to MP4."""
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype11" / "motion"
for d in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    files = sorted(d.glob("*.jpg"))
    out = ROOT / (d.name + ".mp4")
    if not files or (out.exists() and out.stat().st_mtime > files[-1].stat().st_mtime):
        continue
    sc = bpy.data.scenes.new(d.name)
    ed = sc.sequence_editor_create()
    strips = ed.strips if hasattr(ed, "strips") else ed.sequences
    s = strips.new_image(d.name, str(files[0]), 1, 1)
    for f in files[1:]:
        s.elements.append(f.name)
    sc.frame_start, sc.frame_end = 1, len(files)
    r = sc.render
    r.fps, r.resolution_x, r.resolution_y, r.resolution_percentage = 30, 960, 540, 100
    sc.view_settings.view_transform = "Standard"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
    r.filepath = str(ROOT / (d.name + ".mp4"))
    bpy.ops.render.render(animation=True, scene=sc.name)
    print("ENCODED", d.name)
