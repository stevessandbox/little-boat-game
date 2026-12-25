"""Offline check of the v0.8 beach sheet and raised sill."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import diag_beach_inlet as waves
import terrain_beach as terrain


def main():
    print("Raised sill head at approach (-4, 8)")
    for seconds in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.4, 2.8):
        height = waves.inverse_sample(-400.0, 800.0, seconds)["height"]
        print(f"t={seconds:.2f} approachWater={height:.1f}cm head={height - 8.0:.1f}cm "
              f"terrain={terrain.height(-4.0, 8.0):.3f}")
    print()
    print("Beach y=-28 DepthNow cm")
    for seconds in (0.0, 0.8, 1.6, 2.0, 2.4):
        parts = []
        for x in (-8.0, -6.0, -5.0, -4.0, -3.0, -2.0, -1.0, 0.0, 1.0):
            sample = waves.inverse_sample(x * 100.0, -2800.0, seconds)
            depth = sample["height"] - terrain.height(x, -28.0) * 100.0
            parts.append(f"{x:.0f}:{depth:.1f}")
        print(f"t={seconds:.2f} " + " ".join(parts))
    print()
    print("Sill centreline terrain")
    x = -8.0
    while x <= 8.0:
        print(f"x={x:.1f} z={terrain.height(x, 8.0):.3f} hide={terrain.hide_lagoon(x, 8.0)}")
        x += 0.8


if __name__ == "__main__":
    main()
