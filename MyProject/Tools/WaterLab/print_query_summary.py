import json
from pathlib import Path

rows = json.loads(Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v083ShallowWaves\query_heights.json").read_text())
want = ("offshore", "beach", "runup", "inlet", "inlet_bank", "lake", "lake_shore", "steep", "cliff", "rock")
for exp in ("A_baseline", "B_vertical", "C_horizontal", "D_combined"):
    print("==", exp)
    for row in rows:
        if row["experiment"] == exp and row["t"] == 1.5 and row["point"] in want:
            print(
                f"{row['point']:12} terr={row['terrain_cm']:7.2f} h={row['offline_height_cm']:7.2f} "
                f"d={row['offline_depth_cm']:7.2f} vf={row['vertical_factor']:.2f} hf={row['horizontal_factor']:.2f}"
            )
