"""Write a tiny oval footprint mesh as OBJ. Distances in centimetres for Unreal import."""
from pathlib import Path
import math

OUT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype14_2" / "source"
OUT.mkdir(parents=True, exist_ok=True)
path = OUT / "SM_CrabPrint.obj"

# 10.4 cm by 6.4 cm oval, slightly inset, facing +Z.
rx, ry, segs = 5.2, 3.2, 16
verts = [(0.0, 0.0, -0.15)]
uvs = [(0.5, 0.5)]
for i in range(segs):
    a = i * math.tau / segs
    x, y = math.cos(a) * rx, math.sin(a) * ry
    verts.append((x, y, 0.0))
    uvs.append((0.5 + x / (rx * 2), 0.5 + y / (ry * 2)))

lines = ["# Prototype 14.2 crab footprint", "o SM_CrabPrint"]
for v in verts:
    lines.append("v %.5f %.5f %.5f" % v)
for uv in uvs:
    lines.append("vt %.5f %.5f" % uv)
for i in range(segs):
    a = 1
    b = 2 + i
    c = 2 + ((i + 1) % segs)
    lines.append("f %d/%d %d/%d %d/%d" % (a, a, b, b, c, c))
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(path)
