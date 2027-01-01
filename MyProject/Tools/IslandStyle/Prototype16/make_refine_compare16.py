"""Build Prototype 16 refinement comparison sheets."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype16"
OUT = ROOT / "captures" / "refine_pairs"
OUT.mkdir(parents=True, exist_ok=True)


def pair(left_path, right_path, left_label, right_label, dest):
    if not left_path.exists() or not right_path.exists():
        print("missing", left_path.name, right_path.name)
        return
    a = Image.open(left_path).convert("RGB")
    b = Image.open(right_path).convert("RGB")
    w, h = a.size
    sheet = Image.new("RGB", (w * 2, h + 28), (18, 18, 18))
    sheet.paste(a, (0, 28))
    sheet.paste(b, (w, 28))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 6), left_label, fill=(230, 230, 230))
    draw.text((w + 12, 6), right_label, fill=(230, 230, 230))
    sheet.save(dest)
    print(dest.name)


def row(paths, labels, dest):
    images = [Image.open(p).convert("RGB") for p in paths if p.exists()]
    if len(images) != len(paths):
        print("missing row", dest.name)
        return
    w, h = images[0].size
    sheet = Image.new("RGB", (w * len(images), h + 28), (18, 18, 18))
    draw = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(zip(images, labels)):
        sheet.paste(im, (i * w, 28))
        draw.text((i * w + 12, 6), label, fill=(230, 230, 230))
    sheet.save(dest)
    print(dest.name)


def main():
    baseline = ROOT / "captures" / "baseline"
    refine = ROOT / "captures" / "refine"
    size = ROOT / "captures" / "size"
    for view in ("Close", "CloseWide", "Mid", "Far", "Shelter"):
        pair(
            baseline / f"new_{view}.png",
            refine / f"still_{view}.png",
            f"Existing  {view}",
            f"Proposed  {view}",
            OUT / f"{view}.png",
        )
    row(
        [size / "s1p0_Close.png", size / "s1p25_Close.png", size / "s1p5_Close.png", size / "s2p0_Close.png"],
        ["1.0x Close", "1.25x Close", "1.5x Close", "2.0x Close"],
        OUT / "Size_Close.png",
    )
    row(
        [size / "s1p0_CloseWide.png", size / "s1p25_CloseWide.png", size / "s1p5_CloseWide.png", size / "s2p0_CloseWide.png"],
        ["1.0x CloseWide", "1.25x CloseWide", "1.5x CloseWide", "2.0x CloseWide"],
        OUT / "Size_CloseWide.png",
    )
    row(
        [size / "s1p0_Far.png", size / "s1p25_Far.png", size / "s1p5_Far.png", size / "s2p0_Far.png"],
        ["1.0x Far", "1.25x Far", "1.5x Far", "2.0x Far"],
        OUT / "Size_Far.png",
    )
    row(
        [size / "s1p0_Mid.png", size / "s1p25_Mid.png", size / "s1p5_Mid.png", size / "s2p0_Mid.png"],
        ["1.0x Mid", "1.25x Mid", "1.5x Mid", "2.0x Mid"],
        OUT / "Size_Mid.png",
    )
    pair(
        ROOT / "captures" / "audit" / "shadow_orbit_90.png",
        refine / "orbit_90.png",
        "Existing orbit 90",
        "Proposed orbit 90",
        OUT / "Shadow_Orbit90.png",
    )
    pair(
        ROOT / "captures" / "audit" / "shadow_orbit_0.png",
        refine / "orbit_0.png",
        "Existing orbit 0",
        "Proposed orbit 0",
        OUT / "Shadow_Orbit0.png",
    )
    pair(
        ROOT / "captures" / "audit" / "shadow_orbit_180.png",
        refine / "orbit_180.png",
        "Existing orbit 180",
        "Proposed orbit 180",
        OUT / "Shadow_Orbit180.png",
    )
    pair(
        ROOT / "captures" / "audit" / "shadow_orbit_270.png",
        refine / "orbit_270.png",
        "Existing orbit 270",
        "Proposed orbit 270",
        OUT / "Shadow_Orbit270.png",
    )
    poses = ROOT / "captures" / "poses"
    for index in range(4):
        pair(
            poses / f"motion_{index}.png",
            refine / f"walk_{index}.png",
            f"Existing walk {index}",
            f"Proposed walk {index}",
            OUT / f"Walk_{index}.png",
        )


if __name__ == "__main__":
    main()
