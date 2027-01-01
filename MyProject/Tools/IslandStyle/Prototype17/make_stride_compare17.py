"""Build static vs animated Prototype 17 comparison sheets."""
from pathlib import Path

from PIL import Image, ImageDraw

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype17"
SRC = SAVED / "captures" / "stride"
OUT = SAVED / "captures" / "stride_pairs"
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


def main():
    for view in VIEWS:
        still_l = SRC / f"static_still_{view}.png"
        still_r = SRC / f"stride_still_{view}.png"
        if still_l.exists() and still_r.exists():
            pair(still_l, still_r, OUT / f"still_{view}.png", ("Static", "Animated"))
        move_l = SRC / f"static_move_{view}_f02.png"
        move_r = SRC / f"stride_move_{view}_f02.png"
        if move_l.exists() and move_r.exists():
            pair(move_l, move_r, OUT / f"move_{view}.png", ("Static moving", "Animated moving"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
