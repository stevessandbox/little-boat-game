# Island Style Prototype 12.4: water surface pattern investigation

Builds `/Game/IslandStyle/Prototype12_4/L_WaterPatternLab` from a copy of Prototype 12.3. The saved map uses isolated NearBalanced copies as the control, Organic coral, and an extra close-water review camera. Capture scripts swap the experimental looks at runtime and do not save those assignments.

Output goes to `Saved/IslandStyle/Prototype12_4/`. Production water, stock Water functions, Prototypes 09–12.3, original coral, Boat Factory, Tern and WaterLab stay untouched.

This prototype investigates the persistent diagonal surface pattern. It does not choose a production winner.

## Commands

```powershell
.\run_pattern12_4.ps1 -Mode Dump
$env:UW124_DUMPLINKS = '1'; .\run_pattern12_4.ps1 -Mode Dump
.\run_pattern12_4.ps1 -Mode Build
.\run_pattern12_4.ps1 -Mode Capture
.\run_pattern12_4.ps1 -Mode Motion
.\run_pattern12_4.ps1 -Mode AA
.\run_pattern12_4.ps1 -Mode Lighting
.\run_pattern12_4.ps1 -Mode Perf
python -B analyse_look12_4.py
python -B make_review12_4.py
.\hash_protected12_4.ps1 -Stage after
```

`Build` regenerates every Prototype 12.4 asset. Keep hand edits outside this folder or add them to `looks12_4.py` and the build script.

## Looks

NearBalanced is the control. Graph experiments duplicate `WaterTextureWaves`, `WaterTextureSurface` and `Water_Material` under `/Game/IslandStyle/Prototype12_4/`. Instance experiments duplicate the Prototype 12.2 NearBalanced ocean, LOD and far-mesh instances.

| Look | Kind | Change |
| --- | --- | --- |
| `Control` | instance | Isolated NearBalanced copy |
| `GraphControl` | graph | Duplicated graph chain, no edit |
| `A_Scale135` | graph | Panners 2 and 3 coordinates × 1.35 |
| `A_Scale065` | graph | Panners 2 and 3 coordinates × 0.65 |
| `A_EqualScale` | graph | Internal UV divisors set to 1.0 |
| `B_Rot15` / `B_Rot30` / `B_Rot45` | graph | Rotate panner 2 UVs |
| `C_Distort` | graph | Slow low-frequency UV offset, amplitude 0.035 |
| `D_Near10` / `D_Near12` / `D_Near16` | instance | Near normals 0.10 / 0.12 / 0.16 |

Review cameras: `01_SailingReef`, `05_NearSurface`, `07_Overhead`, `08_CloseWater`.

## Review

Open the map and press **Play** or **Simulate**. The saved water is `MI_Water_Ocean_Control`. Use the comparison sheets in `Saved/IslandStyle/Prototype12_4/comparisons/` and the full-size stills in `captures/`.
