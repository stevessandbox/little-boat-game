# Visual clarity investigation

Isolated comparison of Sheltered Isle rendering on `/Game/IslandStyle/Prototype14_4/L_WildlifeLab`. Capture scripts change console variables at runtime and do not save the map.

Output goes to `Saved/IslandStyle/VisualClarity/`. Production water, ground materials, wildlife, Tern and earlier prototypes stay untouched.

The later Native 100% experiment sets project `r.ScreenPercentage=100` in `DefaultEngine.ini`. It writes to `Saved/IslandStyle/VisualClarity/Native100/` and does not overwrite the original investigation stills.

```powershell
.\hash_native100.ps1 -Stage before
.\run_native100.ps1 -Mode Inspect
.\run_native100.ps1 -Mode InspectPIE
.\run_native100.ps1 -Mode Capture
.\run_native100.ps1 -Mode Perf
python -B compare_native100.py
.\hash_native100.ps1 -Stage after
```

This investigation does not promote visual prototypes. The Native 100% setting is an experiment, not a final production-wide decision.

## Commands

```powershell
.\hash_protected_clarity.ps1 -Stage before
.\run_clarity.ps1 -Mode InspectMap
.\run_clarity.ps1 -Mode Inspect
.\run_clarity.ps1 -Mode Capture
.\run_clarity.ps1 -Mode Perf
python -B make_review_clarity.py
.\hash_protected_clarity.ps1 -Stage after
```

## Comparison set

All stills use 1600×900, the same review cameras, frozen waves and paused wildlife.

| Variant | Change |
| --- | --- |
| `Current` | Project defaults |
| `Native100` | `r.ScreenPercentage 100` |
| `TAA100` | Native resolution with TAA |
| `Aniso16` | Native resolution with 16× anisotropic filtering |
| `Sharpen035` | Native resolution with modest tonemapper sharpen 0.35 |

Review cameras: `Life_05_CloseCrab`, `Life_01_BeachApproach`, `Life_03_RockyShore`, `Life_07_SailingBeach`, `Look_08_SailingReef`, `Look_10_GrassSand`, `Life_04_UnderCoral`, `Silhouette`.
