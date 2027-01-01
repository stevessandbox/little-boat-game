"""Place Prototype 15, 16 and 17 comparison stills side by side."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype17"
SRC = ROOT / "captures" / "compare"
OUT = ROOT / "captures" / "pairs"
VIEWS = ("Close", "CloseWide", "Mid", "Far", "Shelter", "Shore")
LABELS = (("p15", "Prototype 15"), ("p16", "Prototype 16"), ("p17", "Prototype 17"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for view in VIEWS:
        images = []
        for key, title in LABELS:
            path = SRC / f"{key}_{view}.png"
            if not path.exists():
                print("missing", path.name)
                images = []
                break
            images.append((Image.open(path).convert("RGB"), title))
        if not images:
            continue
        w, h = images[0][0].size
        sheet = Image.new("RGB", (w * 3, h + 28), (18, 18, 18))
        draw = ImageDraw.Draw(sheet)
        for i, (im, title) in enumerate(images):
            sheet.paste(im, (i * w, 28))
            draw.text((i * w + 12, 6), f"{title}  {view}", fill=(230, 230, 230))
        sheet.save(OUT / f"{view}.png")
        print(view)


if __name__ == "__main__":
    main()
