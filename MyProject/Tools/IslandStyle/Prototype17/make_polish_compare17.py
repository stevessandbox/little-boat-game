"""Build Prototype 17 polish comparison sheets."""
from pathlib import Path

from PIL import Image, ImageDraw

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype17"
BEFORE = SAVED / "captures" / "polish_before"
POLISH = SAVED / "captures" / "polish"
OUT = SAVED / "captures" / "polish_pairs"
OUT.mkdir(parents=True, exist_ok=True)
VIEWS = ("Close", "CloseWide", "Mid", "Far")


def pair(left, right, dest, labels):
    a = Image.open(left).convert("RGB")
    b = Image.open(right).convert("RGB")
    w, h = a.size
    canvas = Image.new("RGB", (w * 2, h + 28), (16, 16, 16))
    canvas.paste(a, (0, 28))
    canvas.paste(b, (w, 28))
    draw = ImageDraw.Draw(canvas)
    draw.text((8, 6), labels[0], fill=(240, 240, 240))
    draw.text((w + 8, 6), labels[1], fill=(240, 240, 240))
    canvas.save(dest)


def strip(paths, dest, labels):
    images = [Image.open(p).convert("RGB") for p in paths if p.exists()]
    if len(images) < 2:
        return
    w, h = images[0].size
    canvas = Image.new("RGB", (w * len(images), h + 28), (16, 16, 16))
    draw = ImageDraw.Draw(canvas)
    for i, im in enumerate(images):
        canvas.paste(im, (i * w, 28))
        draw.text((i * w + 8, 6), labels[i] if i < len(labels) else str(i), fill=(240, 240, 240))
    canvas.save(dest)


def main():
    for view in VIEWS:
        static_p = BEFORE / f"static_still_{view}.png"
        old_p = BEFORE / f"stride_still_{view}.png"
        new_p = POLISH / f"idle_{view}.png"
        if static_p.exists() and new_p.exists():
            pair(static_p, new_p, OUT / f"idle_static_{view}.png", ("Static rest", "Polished idle"))
        if old_p.exists() and new_p.exists():
            pair(old_p, new_p, OUT / f"idle_before_{view}.png", ("Previous idle", "Polished idle"))
        walk = POLISH / f"walk_{view}_f02.png"
        if new_p.exists() and walk.exists():
            pair(new_p, walk, OUT / f"walk_{view}.png", ("Idle", "Walking"))
    start = [POLISH / f"start_CloseWide_f{i:02d}.png" for i in range(4)]
    stop = [POLISH / f"stop_CloseWide_f{i:02d}.png" for i in range(4)]
    turn = [POLISH / f"turn_CloseWide_f{i:02d}.png" for i in range(5)]
    retreat = [POLISH / f"retreat_Shelter_f{i:02d}.png" for i in range(5)]
    abrupt = [POLISH / f"abrupt_CloseWide_f{i:02d}.png" for i in range(5)]
    strip(start, OUT / "start_CloseWide.png", [f"start {i}" for i in range(4)])
    strip(stop, OUT / "stop_CloseWide.png", [f"stop {i}" for i in range(4)])
    strip(turn, OUT / "turn_CloseWide.png", [f"turn {i}" for i in range(5)])
    strip(abrupt, OUT / "abrupt_CloseWide.png", [f"abrupt {i}" for i in range(5)])
    strip(retreat, OUT / "retreat_Shelter.png", [f"retreat {i}" for i in range(5)])
    strip([POLISH / f"start_Mid_f{i:02d}.png" for i in range(4)], OUT / "start_Mid.png", [f"start {i}" for i in range(4)])
    strip([POLISH / f"stop_Mid_f{i:02d}.png" for i in range(4)], OUT / "stop_Mid.png", [f"stop {i}" for i in range(4)])
    strip([POLISH / f"walk_Mid_f{i:02d}.png" for i in range(4)], OUT / "walk_Mid.png", [f"walk {i}" for i in range(4)])
    strip([POLISH / f"turn_Mid_f{i:02d}.png" for i in range(5)], OUT / "turn_Mid.png", [f"turn {i}" for i in range(5)])
    strip([POLISH / f"abrupt_Mid_f{i:02d}.png" for i in range(5)], OUT / "abrupt_Mid.png", [f"abrupt {i}" for i in range(5)])
    strip([POLISH / f"shelter_Shelter_f{i:02d}.png" for i in range(3)], OUT / "shelter_Shelter.png", [f"shelter {i}" for i in range(3)])
    strip([POLISH / f"retreat_Far_f{i:02d}.png" for i in range(3)], OUT / "retreat_Far.png", [f"retreat {i}" for i in range(3)])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
