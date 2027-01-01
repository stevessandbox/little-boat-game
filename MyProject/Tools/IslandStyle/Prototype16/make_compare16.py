"""Place Prototype 15 and Prototype 16 comparison stills side by side."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype16"
SRC = ROOT / "captures" / "compare"
OUT = ROOT / "captures" / "pairs"
VIEWS = ("Close", "CloseWide", "Mid", "Far", "Shelter", "Shore")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for view in VIEWS:
        old = SRC / f"old_{view}.png"
        new = SRC / f"new_{view}.png"
        if not old.exists() or not new.exists():
            continue
        a = Image.open(old).convert("RGB")
        b = Image.open(new).convert("RGB")
        w, h = a.size
        sheet = Image.new("RGB", (w * 2, h + 28), (18, 18, 18))
        sheet.paste(a, (0, 28))
        sheet.paste(b, (w, 28))
        draw = ImageDraw.Draw(sheet)
        draw.text((12, 6), f"Prototype 15  {view}", fill=(230, 230, 230))
        draw.text((w + 12, 6), f"Prototype 16  {view}", fill=(230, 230, 230))
        sheet.save(OUT / f"{view}.png")
        print(view)


if __name__ == "__main__":
    main()
