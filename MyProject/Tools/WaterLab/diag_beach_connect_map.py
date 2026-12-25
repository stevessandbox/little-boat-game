"""Print beach coverage maps and leftover disconnected sheet cells."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import diag_beach_connect as diag

TIMES = (0.00, 1.60, 2.00, 2.40, 2.80)
XS = [i * 0.25 for i in range(-48, 9)]
YS = [j * 0.25 for j in range(-128, -87)]


def glyph(candidate, connected):
    if connected:
        return "#"
    if candidate:
        return "+"
    return "."


def main():
    for seconds in TIMES:
        print(f"=== t={seconds:.2f}  # connected  + candidate rejected  . dry ===")
        leftovers = []
        for y in reversed(YS):
            row = []
            for x in XS:
                cand, depth, _ = diag.cover(x, y, seconds, 0.0, True)
                raw_depth = diag.depth_now(x, y, seconds)
                mag_cover = cand
                candidate = False
                # Candidate without connectivity: reuse cover with forced connect.
                depth = raw_depth
                from math import sqrt
                import terrain_beach as terrain
                mag, normal = terrain.slope(x, y)
                slope = sqrt(normal[0] ** 2 + normal[1] ** 2) / max(normal[2], 0.08)
                gentle = 1.0 - diag.smoothstep(0.22, 0.70, slope)
                inland = diag.smoothstep(-diag.FILM_CM, -1.2, depth)
                seaward = 1.0 - diag.smoothstep(5.0, 16.0, depth)
                leading = max(0.0, min(1.0, (depth + diag.FILM_CM) / diag.FILM_CM))
                candidate = inland * seaward * leading * gentle > 0.20
                connected = mag_cover > 0.20
                row.append(glyph(candidate, connected))
                if connected:
                    leftovers.append((x, y, depth))
            print(f"{y:6.2f} {''.join(row)}")
        print("x     " + "".join(str(int(abs(x)))[-1] if abs(x - round(x)) < 1e-6 else " " for x in XS))
        print()
        # Connected components of connected mask, report small ones.
        mask = []
        cells = []
        for y in YS:
            row = []
            for x in XS:
                value, depth, _ = diag.cover(x, y, seconds, 0.0, True)
                on = value > 0.20
                row.append(on)
                if on:
                    cells.append((x, y, depth))
            mask.append(row)
        count, sizes = diag.components(mask, len(XS), len(YS))
        print(f"connected components={count} sizes={sizes}")
        if count > 1:
            # Flood fill and print cells of components smaller than the largest.
            seen = [[False] * len(XS) for _ in range(len(YS))]
            comps = []
            from collections import deque
            for j, y in enumerate(YS):
                for i, x in enumerate(XS):
                    if not mask[j][i] or seen[j][i]:
                        continue
                    queue = deque([(i, j)])
                    seen[j][i] = True
                    members = []
                    while queue:
                        cx, cy = queue.popleft()
                        members.append((XS[cx], YS[cy], diag.depth_now(XS[cx], YS[cy], seconds)))
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < len(XS) and 0 <= ny < len(YS) and mask[ny][nx] and not seen[ny][nx]:
                                seen[ny][nx] = True
                                queue.append((nx, ny))
                    comps.append(members)
            comps.sort(key=len, reverse=True)
            for members in comps[1:]:
                xs = [p[0] for p in members]
                ys = [p[1] for p in members]
                ds = [p[2] for p in members]
                print(f"  leftover n={len(members)} x={min(xs):.2f}..{max(xs):.2f} "
                      f"y={min(ys):.2f}..{max(ys):.2f} depth={min(ds):.1f}..{max(ds):.1f}")
                sample = members[len(members) // 2]
                conn, reason = diag.connected(sample[0], sample[1], seconds, 0.0, True)
                print(f"    sample {sample} connected={conn} {reason}")
        print()


if __name__ == "__main__":
    main()
