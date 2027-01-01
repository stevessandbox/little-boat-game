"""Extract complete pose sprites from the hostile beach-crab concept sheet."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
SAVED = ROOT / "Saved" / "IslandStyle" / "Prototype16"
SOURCE = SAVED / "source"
PREVIEW = SAVED / "previews"
SHEET = Path(
    r"C:\Users\Kuro Gaming\.cursor\projects\d-GitHubRepos-little-boat-game\assets"
    r"\Hostile_Beach_Crab_Concept_Sheet-2acebe59-0d25-4abf-8512-c81cd38a20dc.jpg"
)

# Native sheet crops around the key-pose row. Labels sit below y=468.
POSES = {
    "idle": (344, 366, 480, 468),
    "scuttle_a": (474, 366, 624, 468),
    "alert": (618, 346, 750, 468),
    "threat": (744, 336, 888, 468),
    "retreat": (890, 366, 1022, 468),
}
CANVAS = (1024, 768)
GROUND = 700
IDLE_BODY_HEIGHT = 430
UPSCALE = 8
PARCHMENT = np.array([234.6, 216.6, 202.2], dtype=np.float32)


def flood(close: np.ndarray) -> np.ndarray:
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


def label_components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    height, width = mask.shape
    labels = np.zeros((height, width), dtype=np.int32)
    parent = [0]

    def find(item: int) -> int:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    next_id = 1
    for y in range(height):
        row = mask[y]
        for x in range(width):
            if not row[x]:
                continue
            left = labels[y, x - 1] if x else 0
            up = labels[y - 1, x] if y else 0
            if left and up:
                labels[y, x] = left
                union(left, up)
            elif left:
                labels[y, x] = left
            elif up:
                labels[y, x] = up
            else:
                labels[y, x] = next_id
                parent.append(next_id)
                next_id += 1

    remap = {}
    count = 0
    for y in range(height):
        for x in range(width):
            label = labels[y, x]
            if not label:
                continue
            root = find(label)
            if root not in remap:
                count += 1
                remap[root] = count
            labels[y, x] = remap[root]
    return labels, count


def parchment_like(rgb: np.ndarray) -> np.ndarray:
    dist = np.sqrt(((rgb - PARCHMENT) ** 2).sum(axis=2))
    red = rgb[..., 0] - rgb[..., 1]
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    value = rgb.mean(axis=2)
    return (dist < 34.0) | ((dist < 48.0) & (red < 26.0) & (sat < 42.0) & (value > 168.0))


def cream_claw(rgb: np.ndarray) -> np.ndarray:
    red = rgb[..., 0]
    green = rgb[..., 1]
    blue = rgb[..., 2]
    # Sheet dust is beige with a weaker red-green split than the cream claw tips.
    return (red > 168.0) & (green > 108.0) & ((red - green) > 46.0) & ((red - blue) > 52.0)


def dilate(mask: np.ndarray, steps: int) -> np.ndarray:
    grown = mask.copy()
    for _ in range(steps):
        nxt = grown.copy()
        nxt[1:, :] |= grown[:-1, :]
        nxt[:-1, :] |= grown[1:, :]
        nxt[:, 1:] |= grown[:, :-1]
        nxt[:, :-1] |= grown[:, 1:]
        grown = nxt
    return grown


def erode(mask: np.ndarray, steps: int) -> np.ndarray:
    return ~dilate(~mask, steps)


def fill_holes(mask: np.ndarray) -> np.ndarray:
    inv = ~mask
    background = np.zeros_like(mask)
    background[0, :] = inv[0, :]
    background[-1, :] = inv[-1, :]
    background[:, 0] = inv[:, 0]
    background[:, -1] = inv[:, -1]
    while True:
        grown = background.copy()
        grown[1:, :] |= background[:-1, :]
        grown[:-1, :] |= background[1:, :]
        grown[:, 1:] |= background[:, :-1]
        grown[:, :-1] |= background[:, 1:]
        grown &= inv
        if np.array_equal(grown, background):
            return mask | ~background
        background = grown


def strip_ground_and_dust(rgb: np.ndarray, keep: np.ndarray) -> np.ndarray:
    red = rgb[..., 0] - rgb[..., 1]
    dark = rgb.mean(axis=2) < 78.0
    cream = cream_claw(rgb)
    core = keep & (cream | (red > 42.0) | dark)
    filled = fill_holes(erode(dilate(core, 8), 5))
    cleaned = keep & dilate(filled, 4)
    paint = cleaned & (cream | (red > 42.0) | dark)
    beige = cleaned & (rgb[..., 0] > 168.0) & (rgb[..., 1] > 138.0) & (rgb[..., 2] > 100.0) & (red < 40.0)
    cleaned &= ~(beige & ~dilate(paint, 5))
    if cleaned.any():
        ys, _ = np.where(cleaned)
        feet = int(ys.min()) + int(0.88 * (int(ys.max()) - int(ys.min()) + 1))
        yy = np.arange(cleaned.shape[0])[:, None]
        cleaned &= ~((yy >= feet) & (red < 28.0) & ~cream)
    labels, count = label_components(cleaned)
    if not count:
        return cleaned
    areas = [(labels == i).sum() for i in range(1, count + 1)]
    largest = int(np.argmax(areas)) + 1
    out = labels == largest
    for index, area in enumerate(areas, start=1):
        if index == largest or area < 18:
            continue
        component = labels == index
        if (rgb[component][..., 0] - rgb[component][..., 1]).mean() > 30.0:
            out |= component
    return out


def key_pose(im: Image.Image) -> Image.Image:
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    parchment = parchment_like(rgb)
    cream = cream_claw(rgb)
    close = parchment & ~cream
    background = flood(close) | close
    crab = ~background
    labels, count = label_components(crab)
    keep = np.zeros_like(crab)
    if count:
        areas = [(labels == i).sum() for i in range(1, count + 1)]
        largest = int(np.argmax(areas)) + 1
        min_area = max(24, int(areas[largest - 1] * 0.004))
        for index, area in enumerate(areas, start=1):
            if area < min_area:
                continue
            component = labels == index
            # Keep the crab and nearby painted marks. Drop leftover dust and label crumbs.
            if index == largest or (rgb[component][..., 0] - rgb[component][..., 1]).mean() > 28.0:
                keep |= component
    keep = strip_ground_and_dust(rgb, keep)
    alpha = np.zeros(crab.shape, dtype=np.float32)
    alpha[keep] = 1.0
    # Soften only the keyed fringe. Interior stays fully opaque.
    fringe = keep & (
        np.pad(~keep[1:, :], ((0, 1), (0, 0)), constant_values=True)
        | np.pad(~keep[:-1, :], ((1, 0), (0, 0)), constant_values=True)
        | np.pad(~keep[:, 1:], ((0, 0), (0, 1)), constant_values=True)
        | np.pad(~keep[:, :-1], ((0, 0), (1, 0)), constant_values=True)
    )
    dist = np.sqrt(((rgb - PARCHMENT) ** 2).sum(axis=2))
    alpha[fringe] = np.clip((dist[fringe] - 18.0) / 28.0, 0.35, 1.0)

    # Despill parchment from edge pixels so the sprite does not keep a beige halo.
    interior = keep & ~fringe
    if interior.any():
        filled = rgb.copy()
        known = interior.copy()
        for _ in range(6):
            grow = np.zeros_like(known)
            grow[1:, :] |= known[:-1, :]
            grow[:-1, :] |= known[1:, :]
            grow[:, 1:] |= known[:, :-1]
            grow[:, :-1] |= known[:, 1:]
            edge = keep & ~known & grow
            if not edge.any():
                break
            acc = np.zeros_like(rgb)
            weight = np.zeros(known.shape, dtype=np.float32)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                shifted = np.roll(np.roll(filled, dy, axis=0), dx, axis=1)
                mask = np.roll(np.roll(known, dy, axis=0), dx, axis=1)
                acc[mask] += shifted[mask]
                weight[mask] += 1.0
            usable = edge & (weight > 0)
            filled[usable] = acc[usable] / weight[usable, None]
            known[usable] = True
        rgb = np.where(keep[..., None], filled, rgb)

    rgb = np.where(alpha[..., None] > 0.0, rgb, 0.0)
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255.0]).astype(np.uint8)
    keyed = Image.fromarray(out, "RGBA")
    keyed.putalpha(keyed.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.6)))
    return keyed


def painted_dust(rgb: np.ndarray) -> np.ndarray:
    red = rgb[..., 0] - rgb[..., 1]
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    value = rgb.mean(axis=2)
    return (value > 128.0) & (red < 46.0) & (sat < 84.0) & ~cream_claw(rgb)


def final_cleanup(im: Image.Image) -> Image.Image:
    original = np.asarray(im).copy()
    arr = original.copy()
    rgb = arr[..., :3].astype(np.float32)
    alpha = arr[..., 3]
    keep = alpha >= 18
    red = rgb[..., 0] - rgb[..., 1]
    cream = cream_claw(rgb)
    dark = rgb.mean(axis=2) < 82.0
    core = keep & (cream | (red > 46.0) | dark)
    filled = fill_holes(erode(dilate(core, 7), 4))
    interior = erode(filled, 1)
    # Keep the enclosed underside. Drop beige foot dust even when it touches a leg.
    keep = keep & dilate(filled, 2) & ~(painted_dust(rgb) & ~interior)
    # Restore enclosed underside pixels that the dust key nicked.
    keep |= (alpha >= 18) & interior
    labels, count = label_components(keep)
    if count:
        areas = [(labels == i).sum() for i in range(1, count + 1)]
        largest = int(np.argmax(areas)) + 1
        cleaned = labels == largest
        body_ys, _ = np.where(cleaned)
        mark_cut = int(body_ys.min() + 0.42 * (int(body_ys.max()) - int(body_ys.min()) + 1))
        for index, area in enumerate(areas, start=1):
            if index == largest or area < 80:
                continue
            component = labels == index
            mean_red = (rgb[component][..., 0] - rgb[component][..., 1]).mean()
            cy = float(np.where(component)[0].mean())
            # Keep detached red alert marks above the shell. Drop foot crumbs.
            if mean_red > 42.0 and cy < mark_cut:
                cleaned |= component
        keep = cleaned
    arr[..., :3] = original[..., :3]
    arr[..., 3] = np.where(keep, original[..., 3], 0)
    arr[arr[..., 3] == 0] = 0
    return Image.fromarray(arr, "RGBA")


def crop_opaque(im: Image.Image, pad: int = 6) -> Image.Image:
    alpha = np.asarray(im.getchannel("A"))
    ys, xs = np.where(alpha >= 18)
    if len(xs) == 0:
        raise RuntimeError("pose keying produced an empty sprite")
    x0 = max(int(xs.min()) - pad, 0)
    y0 = max(int(ys.min()) - pad, 0)
    x1 = min(int(xs.max()) + pad + 1, im.width)
    y1 = min(int(ys.max()) + pad + 1, im.height)
    return im.crop((x0, y0, x1, y1))


def opaque_bbox(im: Image.Image) -> tuple[int, int, int, int]:
    alpha = np.asarray(im.getchannel("A"))
    ys, xs = np.where(alpha >= 18)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _sample_bilinear(prem: np.ndarray, src_x: np.ndarray, src_y: np.ndarray) -> np.ndarray:
    height, width = prem.shape[:2]
    x_i = np.floor(src_x).astype(np.int32)
    y_i = np.floor(src_y).astype(np.int32)
    x_f = (src_x - x_i)[..., None]
    y_f = (src_y - y_i)[..., None]
    x1 = np.clip(x_i + 1, 0, width - 1)
    y1 = np.clip(y_i + 1, 0, height - 1)
    x_i = np.clip(x_i, 0, width - 1)
    y_i = np.clip(y_i, 0, height - 1)
    top = prem[y_i, x_i] * (1.0 - x_f) + prem[y_i, x1] * x_f
    bot = prem[y1, x_i] * (1.0 - x_f) + prem[y1, x1] * x_f
    return top * (1.0 - y_f) + bot * y_f


def drop_retreat_crumb(im: Image.Image) -> Image.Image:
    """Remove the pale dust blob attached to the retreat rear foot."""
    arr = np.asarray(im).copy()
    rgb = arr[..., :3].astype(np.float32)
    alpha = arr[..., 3]
    height, width = alpha.shape
    value = rgb.mean(axis=2)
    red = rgb[..., 0] - rgb[..., 1]
    pale = (alpha >= 18) & (value > 118.0) & (red < 58.0)
    region = np.zeros_like(pale)
    region[int(height * 0.68) :, : int(width * 0.32)] = True
    drop = pale & region
    # Keep the darker rear leg. Only the pale blob and its thin strands go.
    arr[..., 3] = np.where(drop, 0, alpha)
    keep = arr[..., 3] >= 18
    labels, count = label_components(keep)
    if count:
        areas = [(labels == i).sum() for i in range(1, count + 1)]
        largest = int(np.argmax(areas)) + 1
        arr[..., 3] = np.where(labels == largest, arr[..., 3], 0)
    arr[arr[..., 3] == 0] = 0
    return Image.fromarray(arr, "RGBA")


def make_scuttle_b(scuttle_a: Image.Image) -> Image.Image:
    """Opposite gait from the sheet scuttle. Smooth-warp the walking legs on the complete sprite."""
    original = np.asarray(scuttle_a).astype(np.float32)
    height, width = original.shape[:2]
    x0, y0, x1, y1 = opaque_bbox(scuttle_a)
    body_h = y1 - y0 + 1
    body_w = x1 - x0 + 1
    hip = y0 + int(0.50 * body_h)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    reach = np.clip((yy - hip) / max(y1 - hip, 1), 0.0, 1.0)
    reach = reach * reach * (3.0 - 2.0 * reach)
    cx = 0.5 * (x0 + x1)
    side_amp = np.where(xx < cx, 1.0, 0.55)
    claw_soft = np.clip((xx - (x0 + 0.62 * body_w)) / (0.12 * body_w), 0.0, 1.0)
    claw_soft *= np.clip(((y0 + 0.78 * body_h) - yy) / (0.22 * body_h), 0.0, 1.0)
    amp = side_amp * (1.0 - 0.75 * claw_soft)
    shift = np.where(xx < cx, 42.0, -28.0) * reach * amp
    lift = np.where(xx < cx, -14.0, 8.0) * reach * amp
    src_x = np.clip(xx - shift, 0, width - 1)
    src_y = np.clip(yy - lift, 0, height - 1)
    alpha = original[..., 3] / 255.0
    prem = original.copy()
    prem[..., :3] *= alpha[..., None]
    warped = _sample_bilinear(prem, src_x, src_y)
    out_a = np.clip(warped[..., 3] / 255.0, 0.0, 1.0)
    rgb = np.zeros_like(warped[..., :3])
    visible = out_a > 0.01
    rgb[visible] = warped[..., :3][visible] / out_a[visible, None]
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(warped[..., 3], 0, 255)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def body_height(im: Image.Image) -> int:
    _, y0, _, y1 = opaque_bbox(im)
    return y1 - y0 + 1


def place_on_canvas(sprite: Image.Image, scale: float) -> Image.Image:
    width = max(1, int(round(sprite.width * scale)))
    height = max(1, int(round(sprite.height * scale)))
    sprite = sprite.resize((width, height), Image.Resampling.LANCZOS)
    _, _, _, feet = opaque_bbox(sprite)
    canvas = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    x = (CANVAS[0] - width) // 2
    y = GROUND - feet
    if y < 8 or x < 4 or x + width > CANVAS[0] - 4:
        raise RuntimeError(f"pose does not fit the shared canvas: {(width, height, x, y)}")
    canvas.alpha_composite(sprite, (x, y))
    return canvas


def contact_sheet(sprites: dict[str, Image.Image]) -> Image.Image:
    names = ["idle", "scuttle_a", "scuttle_b", "alert", "threat", "retreat"]
    sheet = Image.new("RGBA", (6 * 240 + 24, 280), (36, 28, 22, 255))
    for i, name in enumerate(names):
        thumb = sprites[name].copy()
        thumb.thumbnail((220, 220), Image.Resampling.LANCZOS)
        sheet.alpha_composite(thumb, (16 + i * 240, 30))
    return sheet


def make_shadow() -> Image.Image:
    size = 256
    yy, xx = np.mgrid[0:size, 0:size]
    nx = (xx - (size - 1) * 0.5) / (size * 0.42)
    ny = (yy - (size - 1) * 0.5) / (size * 0.28)
    falloff = np.clip(1.0 - (nx * nx + ny * ny), 0.0, 1.0) ** 1.35
    alpha = (falloff * 210.0).astype(np.uint8)
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    rgb[..., 0] = 22
    rgb[..., 1] = 12
    rgb[..., 2] = 8
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA")


def quality_compare(sheet: Image.Image, placed_idle: Image.Image) -> Image.Image:
    native = sheet.crop(POSES["idle"])
    native_nn = native.resize((native.width * 4, native.height * 4), Image.Resampling.NEAREST)
    hero = sheet.crop((8, 48, 420, 330))
    tq = sheet.crop((628, 48, 820, 198))
    idle = placed_idle.crop((136, 271, 887, 701))
    canvas = Image.new("RGB", (1280, 720), (36, 28, 22))
    canvas.paste(native_nn.convert("RGB"), (20, 40))
    canvas.paste(idle.convert("RGB"), (580, 40))
    canvas.paste(tq.convert("RGB"), (20, 470))
    hero_thumb = hero.copy()
    hero_thumb.thumbnail((420, 220), Image.Resampling.LANCZOS)
    canvas.paste(hero_thumb.convert("RGB"), (240, 470))
    return canvas


def main() -> None:
    SOURCE.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SHEET, SAVED / "reference_hostile_beach_crab.jpg")
    sheet = Image.open(SHEET).convert("RGB")
    extracted = {}
    native_sizes = {}
    for name, box in POSES.items():
        crop = sheet.crop(box)
        native_sizes[name] = list(crop.size)
        # Keying stays on the 8x working image. Native morphology ate legs and kept sand.
        work = crop.resize((crop.width * UPSCALE, crop.height * UPSCALE), Image.Resampling.LANCZOS)
        sprite = crop_opaque(final_cleanup(key_pose(work)))
        if name == "retreat":
            sprite = crop_opaque(drop_retreat_crumb(sprite))
        extracted[name] = sprite
        print(name, "native", crop.size, "keyed", extracted[name].size)
    extracted["scuttle_b"] = crop_opaque(final_cleanup(make_scuttle_b(extracted["scuttle_a"])))
    print("scuttle_b", extracted["scuttle_b"].size)

    scale = IDLE_BODY_HEIGHT / float(body_height(extracted["idle"]))
    placed = {}
    meta = {
        "canvas": list(CANVAS),
        "ground": GROUND,
        "scale": scale,
        "idle_body_height": IDLE_BODY_HEIGHT,
        "sheet": list(sheet.size),
        "upscale": UPSCALE,
        "native_crops": native_sizes,
        "poses": {},
    }
    for name, sprite in extracted.items():
        canvas = place_on_canvas(sprite, scale)
        path = SOURCE / f"T_pose_{name}.png"
        canvas.save(path)
        placed[name] = canvas
        x0, y0, x1, y1 = opaque_bbox(canvas)
        meta["poses"][name] = {
            "file": path.name,
            "source": "concept_sheet" if name != "scuttle_b" else "scuttle_a_opposite_gait",
            "bbox": [x0, y0, x1, y1],
            "width": x1 - x0 + 1,
            "height": y1 - y0 + 1,
            "native_crop": native_sizes.get(name),
        }
        print(name, "placed", meta["poses"][name]["width"], meta["poses"][name]["height"], "ground", y1)
    make_shadow().save(SOURCE / "T_shadow.png")
    contact_sheet(placed).save(PREVIEW / "pose_contact.png")
    quality_compare(sheet, placed["idle"]).save(PREVIEW / "quality_compare.png")
    (SOURCE / "poses.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("wrote", SOURCE)


if __name__ == "__main__":
    main()
