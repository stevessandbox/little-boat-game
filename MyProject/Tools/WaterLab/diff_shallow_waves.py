"""Pixel diffs of v08.3 stills against the A baseline."""
from pathlib import Path
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2] / "Saved" / "WaterLab_v083ShallowWaves"
VIEWS = (
    "BeachClose", "CurveShore", "BeachOverhead", "InletClose",
    "RockWaterline", "Overhead", "SteepClose", "LakeClose",
)
TIMES = ("0.00", "1.50", "2.50")
EXPERIMENTS = ("B_vertical", "C_horizontal", "D_combined", "E_runup")


def read_png(path):
    data = Path(path).read_bytes()
    i = 8
    raw = b""
    width = height = color = None
    while i < len(data):
        size = struct.unpack(">I", data[i:i + 4])[0]
        tag = data[i + 4:i + 8]
        chunk = data[i + 8:i + 8 + size]
        i += 12 + size
        if tag == b"IHDR":
            width, height, _bit, color = struct.unpack(">IIBB", chunk[:10])
        elif tag == b"IDAT":
            raw += chunk
        elif tag == b"IEND":
            break
    pix = zlib.decompress(raw)
    bpp = 4 if color == 6 else 3
    stride = width * bpp
    rows = []
    prev = bytearray(stride)
    offset = 0
    for _y in range(height):
        filt = pix[offset]
        offset += 1
        row = bytearray(pix[offset:offset + stride])
        offset += stride
        if filt == 1:
            for x in range(stride):
                row[x] = (row[x] + (row[x - bpp] if x >= bpp else 0)) & 255
        elif filt == 2:
            for x in range(stride):
                row[x] = (row[x] + prev[x]) & 255
        elif filt == 3:
            for x in range(stride):
                left = row[x - bpp] if x >= bpp else 0
                row[x] = (row[x] + ((left + prev[x]) // 2)) & 255
        elif filt == 4:
            for x in range(stride):
                left = row[x - bpp] if x >= bpp else 0
                up = prev[x]
                up_left = prev[x - bpp] if x >= bpp else 0
                p = left + up - up_left
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - up_left)
                pred = left if pa <= pb and pa <= pc else (up if pb <= pc else up_left)
                row[x] = (row[x] + pred) & 255
        rows.append(row)
        prev = row
    return width, height, bpp, rows


def diff(a_path, b_path):
    aw, ah, abpp, arows = read_png(a_path)
    bw, bh, bbpp, brows = read_png(b_path)
    if (aw, ah, abpp) != (bw, bh, bbpp):
        raise RuntimeError(f"Size mismatch {a_path} {b_path}")
    total = 0
    peak = 0
    count = aw * ah * 3
    for y in range(ah):
        ar, br = arows[y], brows[y]
        for x in range(aw):
            for c in range(3):
                delta = abs(ar[x * abpp + c] - br[x * bbpp + c])
                total += delta
                if delta > peak:
                    peak = delta
    return {"mean": round(total / count, 4), "max": peak}


def main():
    out = {}
    for experiment in EXPERIMENTS:
        out[experiment] = {}
        for view in VIEWS:
            out[experiment][view] = {}
            for time in TIMES:
                a = ROOT / "A_baseline" / f"{view}_t{time}_contact.png"
                b = ROOT / experiment / f"{view}_t{time}_contact.png"
                out[experiment][view][time] = diff(a, b)
    path = ROOT / "pixel_diffs.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(path)
    for experiment in EXPERIMENTS:
        beach = out[experiment]["BeachClose"]["1.50"]
        print(experiment, "BeachClose t=1.50", beach)


if __name__ == "__main__":
    main()
