"""Compare matched Gerstner Check frames from the two lagoons. Desktop NumPy + Pillow."""
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SAVED = Path(__file__).resolve().parents[2] / "Saved"
OUT = SAVED / "WaterLab_v032" / "25"
BEFORE = SAVED / "WaterLab_v031" / "25"


def frame(folder, view, prefix="Gerstner"):
    image = Image.open(folder / f"{prefix}_{view}.png").convert("RGB")
    if image.size != (1600, 900):
        raise ValueError("Expected 1600 x 900 Check output")
    return image


def compare(view, old, new, label="v0.3.2"):
    result = Image.new("RGB", (1920, 540))
    draw = ImageDraw.Draw(result)
    font = ImageFont.truetype("arial.ttf", 20)
    for x, image, text in ((0, old, "v0.3.1" if label == "v0.3.2" else "Foam off"), (960, new, label)):
        result.paste(image.resize((960, 540), Image.Resampling.LANCZOS), (x, 0))
        draw.rectangle((x+14, 14, x+34+draw.textlength(text, font=font), 54), fill="#112b3b")
        draw.text((x+24, 34), text, fill="white", font=font, anchor="lm")
    result.save(OUT / f"Compare_{view}.png")


def metrics(folder):
    # Fixed water-only regions, excluding the boat, dock, shore and sky.
    print(folder.parent.name)
    for view, box in (("Low", (1130, 40, 1550, 280)), ("Crest", (1130, 400, 1550, 675)),
                      ("Overhead", (1100, 180, 1550, 715))):
        crop = frame(folder, view).crop(box)
        gray = crop.convert("L")
        detail = np.asarray(gray, float) - np.asarray(gray.filter(ImageFilter.GaussianBlur(4)), float)
        print(view, "mean RGB", np.round(np.asarray(crop).mean((0, 1)), 1),
              "detail RMS", round(np.sqrt(np.mean(detail**2)), 2))
    sun = frame(folder, "Gameplay").crop((470, 505, 920, 850)).convert("L")
    print("Gameplay >240", round(100*np.mean(np.asarray(sun) > 240), 3), "%")
    normals = np.asarray(frame(folder, "Normal"), float)[100:800:5, 1200:1500:5] / 255
    xyz = 2*normals**2.2 - 1
    angles = np.degrees(np.arctan2(np.linalg.norm(xyz[..., :2], axis=-1), xyz[..., 2]))
    print("physical tilt degrees p50/p98", np.round(np.percentile(angles, [50, 98]), 2))


def movies():
    for view in ("Crest", "Low"):
        name = f"Gerstner_{view}.mp4"
        filters = []
        for i, version in enumerate(("v0.3.1", "v0.3.2")):
            filters.append(f"[{i}:v]scale=960:540,drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':"
                           f"text={version}:fontsize=21:fontcolor=white:box=1:boxcolor=black@0.6:"
                           f"boxborderw=8:x=20:y=18[v{i}]")
        filters.append("[v0][v1]hstack=inputs=2:shortest=1")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", BEFORE / name, "-i", OUT / name, "-filter_complex", ";".join(filters),
                        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", OUT / f"Compare_{view}.mp4"], check=True)


if __name__ == "__main__":
    for folder in (BEFORE, OUT):
        metrics(folder)
    for view in ("Low", "Overhead", "Crest", "Gameplay"):
        compare(view, frame(BEFORE, view), frame(OUT, view))
    if (OUT / "Foam_Overhead.png").exists():
        default, preview = frame(OUT, "Overhead"), frame(OUT, "Overhead", "Foam")
        compare("Foam", default, preview, "Foam preview (1.0)")
        delta = np.asarray(preview.convert("L"), float) - np.asarray(default.convert("L"), float)
        print("Overhead preview pixels brighter by >15 levels", round(100*np.mean(delta > 15), 3), "%")
    if "--movies" in sys.argv:
        movies()
