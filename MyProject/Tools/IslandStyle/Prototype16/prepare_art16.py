"""Key magenta cut-out parts to transparent production PNGs."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
SAVED = ROOT / "Saved" / "IslandStyle" / "Prototype16"
SOURCE = SAVED / "source"
PREVIEW = SAVED / "previews"
ASSETS = Path(r"C:\Users\Kuro Gaming\.cursor\projects\d-GitHubRepos-little-boat-game\assets")
REF = ASSETS / "Hostile_Beach_Crab_Concept_Sheet-e933e474-4c33-43e3-bcea-d2397df2016d.jpg"

PARTS = {
    "shell": ("crab16_shell.jpg", "centroid"),
    "underside": ("crab16_underside.jpg", "centroid"),
    "claw_left": ("crab16_claw_left.jpg", "bottom"),
    "claw_right": ("crab16_claw_right.jpg", "left"),
    "leg_upper": ("crab16_leg_upper.jpg", "top"),
    "leg_mid": ("crab16_leg_mid.jpg", "top"),
    "leg_tip": ("crab16_leg_tip.jpg", "top"),
    "eye": ("crab16_eye.jpg", "bottom"),
}


def border_key_colour(rgb: np.ndarray) -> np.ndarray:
    border = np.concatenate(
        [rgb[0, :, :], rgb[-1, :, :], rgb[:, 0, :], rgb[:, -1, :]],
        axis=0,
    )
    return np.median(border, axis=0)


def flood_background(close: np.ndarray) -> np.ndarray:
    mask = np.zeros_like(close, dtype=bool)
    mask[0, :] = close[0, :]
    mask[-1, :] = close[-1, :]
    mask[:, 0] = close[:, 0]
    mask[:, -1] = close[:, -1]
    while True:
        grown = mask.copy()
        grown[1:, :] |= mask[:-1, :]
        grown[:-1, :] |= mask[1:, :]
        grown[:, 1:] |= mask[:, :-1]
        grown[:, :-1] |= mask[:, 1:]
        grown &= close
        if np.array_equal(grown, mask):
            return mask
        mask = grown


def magenta_key(im: Image.Image) -> Image.Image:
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    key = border_key_colour(rgb)
    dist = np.sqrt(((rgb - key) ** 2).sum(axis=2))
    close = dist < 48.0
    background = flood_background(close)
    # Soft edge: nearby non-flood pixels still fade if they sit close to the key colour.
    alpha = np.ones(dist.shape, dtype=np.float32)
    alpha[background] = 0.0
    fringe = (~background) & (dist < 78.0)
    alpha[fringe] = np.clip((dist[fringe] - 36.0) / 42.0, 0.0, 1.0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    spill = np.clip((np.minimum(r, b) - g - 6.0) / 70.0, 0.0, 1.0) * (alpha > 0.02) * (alpha < 0.98)
    r = r - spill * np.maximum(r - np.maximum(g, 40.0), 0.0) * 0.7
    b = b - spill * np.maximum(b - np.maximum(g, 40.0), 0.0) * 0.7
    out = np.dstack([r, g, b, alpha * 255.0]).astype(np.uint8)
    keyed = Image.fromarray(out, "RGBA")
    a = keyed.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.55))
    keyed.putalpha(a)
    return keyed


def opaque_mask(im: Image.Image, thresh: int = 24) -> np.ndarray:
    return np.asarray(im.getchannel("A")) >= thresh


def crop_opaque(im: Image.Image, pad: int = 10) -> Image.Image:
    mask = opaque_mask(im)
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise RuntimeError("keyed image is empty")
    x0 = max(int(xs.min()) - pad, 0)
    y0 = max(int(ys.min()) - pad, 0)
    x1 = min(int(xs.max()) + pad + 1, im.width)
    y1 = min(int(ys.max()) + pad + 1, im.height)
    return im.crop((x0, y0, x1, y1))


def pivot_of(im: Image.Image, mode: str) -> tuple[float, float]:
    mask = opaque_mask(im)
    ys, xs = np.where(mask)
    if mode == "centroid":
        return float(xs.mean() / im.width), float(ys.mean() / im.height)
    if mode == "top":
        band = ys <= ys.min() + max(8, int(0.12 * (ys.max() - ys.min() + 1)))
        return float(xs[band].mean() / im.width), float(ys[band].mean() / im.height)
    if mode == "bottom":
        band = ys >= ys.max() - max(8, int(0.14 * (ys.max() - ys.min() + 1)))
        return float(xs[band].mean() / im.width), float(ys[band].mean() / im.height)
    if mode == "left":
        band = xs <= xs.min() + max(8, int(0.14 * (xs.max() - xs.min() + 1)))
        return float(xs[band].mean() / im.width), float(ys[band].mean() / im.height)
    raise ValueError(mode)


def make_shadow() -> Image.Image:
    w, h = 512, 384
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.ellipse((36, 48, w - 36, h - 48), fill=(28, 16, 10, 150))
    return im.filter(ImageFilter.GaussianBlur(radius=18))


def composite_preview(parts: dict[str, Image.Image], meta: dict) -> Image.Image:
    canvas = Image.new("RGBA", (900, 700), (214, 186, 132, 255))
    cx, cy = 450, 360

    def paste(name: str, x: float, y: float, scale: float, angle: float = 0.0, flip: bool = False):
        im = parts[name]
        if flip:
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        w = max(1, int(im.width * scale))
        h = max(1, int(im.height * scale))
        im = im.resize((w, h), Image.Resampling.LANCZOS)
        px, py = meta[name]["pivot"]
        if flip:
            px = 1.0 - px
        if angle:
            im = im.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            # Keep the joint near the requested point after rotation.
            canvas.alpha_composite(im, (int(x - im.width * 0.5), int(y - im.height * 0.5)))
            return
        canvas.alpha_composite(im, (int(x - px * w), int(y - py * h)))

    paste("underside", cx, cy + 18, 0.42)
    for i, ang in enumerate((-38, -18, 8, 28)):
        paste("leg_upper", cx - 70, cy - 10 + i * 8, 0.16, angle=ang, flip=True)
        paste("leg_upper", cx + 70, cy - 10 + i * 8, 0.16, angle=-ang)
    paste("claw_left", cx - 150, cy - 70, 0.28)
    paste("claw_right", cx + 40, cy - 90, 0.28)
    paste("shell", cx, cy - 10, 0.48)
    paste("eye", cx - 28, cy - 150, 0.22)
    paste("eye", cx + 28, cy - 150, 0.22)
    return canvas


def main() -> None:
    SOURCE.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REF, SAVED / "reference_hostile_beach_crab.jpg")
    keyed = {}
    meta = {}
    for name, (filename, pivot_mode) in PARTS.items():
        src = ASSETS / filename
        shutil.copy2(src, SOURCE / filename)
        cut = crop_opaque(magenta_key(Image.open(src)))
        if name == "claw_right":
            # Match the left claw: wrist at the bottom, tips up.
            cut = cut.rotate(90, expand=True, resample=Image.Resampling.BICUBIC)
            cut = crop_opaque(cut, pad=8)
            pivot_mode = "bottom"
        pivot = pivot_of(cut, pivot_mode)
        out = SOURCE / f"T_{name}.png"
        cut.save(out)
        keyed[name] = cut
        meta[name] = {
            "file": out.name,
            "pivot": [round(pivot[0], 4), round(pivot[1], 4)],
            "size": [cut.width, cut.height],
            "pivot_mode": pivot_mode,
        }
        print(name, cut.size, meta[name]["pivot"])
    shadow = make_shadow()
    shadow.save(SOURCE / "T_shadow.png")
    meta["shadow"] = {"file": "T_shadow.png", "pivot": [0.5, 0.5], "size": [shadow.width, shadow.height]}
    preview = composite_preview(keyed, meta)
    preview.save(PREVIEW / "assembled_top.png")
    contact = Image.new("RGBA", (1400, 900), (32, 24, 20, 255))
    x = 20
    y = 20
    row_h = 0
    for name, im in list(keyed.items()) + [("shadow", shadow)]:
        thumb = im.copy()
        thumb.thumbnail((240, 240), Image.Resampling.LANCZOS)
        if x + thumb.width > 1380:
            x = 20
            y += row_h + 24
            row_h = 0
        contact.alpha_composite(thumb, (x, y))
        x += thumb.width + 20
        row_h = max(row_h, thumb.height)
    contact.save(PREVIEW / "parts_contact.png")
    (SOURCE / "parts.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("wrote", SOURCE)


if __name__ == "__main__":
    main()
