"""Build filmstrips and GIFs from outline motion captures."""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "CrabOutline"
MOTION = ROOT / "captures" / "motion"
OUT = ROOT / "captures" / "motion_review"


def load_frames(folder):
    paths = sorted(folder.glob("*.png"))
    return [Image.open(p).convert("RGB") for p in paths]


def metrics(images):
    if len(images) < 2:
        return dict(frames=len(images))
    diffs = []
    for a, b in zip(images, images[1:]):
        delta = ImageChops.difference(a, b)
        diffs.append(sum(ImageStat.Stat(delta).mean) / 3.0)
    return dict(frames=len(images), mean_abs=round(sum(diffs) / len(diffs), 4), pair_mean_abs=[round(v, 4) for v in diffs])


def filmstrip(images, dest, crop=None, tile_width=320):
    tiles = []
    for im in images:
        tile = im.crop(crop) if crop else im
        scale = tile_width / float(tile.size[0])
        tile = tile.resize((tile_width, max(1, int(tile.size[1] * scale))), Image.Resampling.BICUBIC)
        tiles.append(tile)
    tw, th = tiles[0].size
    sheet = Image.new("RGB", (tw * len(tiles), th + 18), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (i * tw, 18))
        draw.text((i * tw + 4, 2), str(i), fill=(230, 230, 230))
    sheet.save(dest)


def gif(images, dest):
    frames = [im.resize((800, 450), Image.Resampling.BICUBIC) for im in images]
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=120, loop=0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    if not MOTION.exists():
        raise SystemExit("missing motion captures")
    for folder in sorted(p for p in MOTION.iterdir() if p.is_dir()):
        images = load_frames(folder)
        if not images:
            continue
        filmstrip(images, OUT / (folder.name + "_strip.png"))
        gif(images, OUT / (folder.name + ".gif"))
        row = dict(name=folder.name, **metrics(images))
        rows.append(row)
        print(folder.name, row)
    (ROOT / "motion_metrics.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
