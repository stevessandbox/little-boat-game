"""Measure frame-to-frame outline change in diagnose captures."""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "CrabOutline"
DIAG = ROOT / "captures" / "diagnose"
OUT = ROOT / "flicker_metrics.json"


def frames(folder):
    paths = sorted((DIAG / folder).glob("*.png"))
    return [Image.open(p).convert("RGB") for p in paths]


def edge_mask(im, thresh=18):
    g = im.convert("L")
    px = g.load()
    w, h = g.size
    mask = Image.new("L", (w, h), 0)
    mp = mask.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            v = px[x, y]
            if (abs(v - px[x + 1, y]) > thresh or abs(v - px[x, y + 1]) > thresh
                    or abs(v - px[x - 1, y]) > thresh or abs(v - px[x, y - 1]) > thresh):
                mp[x, y] = 255
    return mask


def sequence_metrics(folder):
    ims = frames(folder)
    if len(ims) < 2:
        return dict(folder=folder, frames=len(ims), error="need 2 frames")
    diffs = []
    edge_diffs = []
    changed = []
    for a, b in zip(ims, ims[1:]):
        delta = ImageChops.difference(a, b)
        stat = ImageStat.Stat(delta)
        diffs.append(sum(stat.mean) / 3.0)
        mask = edge_mask(a)
        edge = ImageStat.Stat(delta, mask)
        edge_diffs.append(sum(edge.mean) / 3.0)
        hist = delta.convert("L").point(lambda v: 255 if v >= 12 else 0)
        changed.append(sum(1 for v in hist.getdata() if v) / float(hist.size[0] * hist.size[1]))
    return dict(
        folder=folder,
        frames=len(ims),
        mean_abs=round(sum(diffs) / len(diffs), 4),
        mean_edge_abs=round(sum(edge_diffs) / len(edge_diffs), 4),
        changed_frac=round(sum(changed) / len(changed), 5),
        pair_mean_abs=[round(v, 4) for v in diffs],
    )


def filmstrip(folder, dest):
    ims = frames(folder)
    if not ims:
        return
    tiles = []
    for im in ims:
        scale = 320 / float(im.size[0])
        tiles.append(im.resize((320, max(1, int(im.size[1] * scale))), Image.Resampling.BICUBIC))
    tw, th = tiles[0].size
    sheet = Image.new("RGB", (tw * len(tiles), th + 18), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (i * tw, 18))
        draw.text((i * tw + 4, 2), str(i), fill=(230, 230, 230))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest)


def main():
    rows = []
    strips = ROOT / "captures" / "diagnose_strips"
    for folder in sorted(p.name for p in DIAG.iterdir() if p.is_dir()):
        rows.append(sequence_metrics(folder))
        filmstrip(folder, strips / (folder + ".png"))
    OUT.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
