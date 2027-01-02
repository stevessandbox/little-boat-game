# Island Style Prototype 18: Shore birds

Isolated visual prototype. Copies the Prototype 17 wildlife lab and adds one stylised shore-bird species. Prototype 17, LandWildlife, CrabStride, CrabFoliage and AquaticLife stay in place.

The playable map is `/Game/IslandStyle/Prototype18/L_WildlifeLab`. Restart Unreal Editor before opening that map. Enable the `ShoreBird` plugin for this lab. The plugin is disabled by default so earlier prototypes stay unchanged.

Ordinary Play draws five skeletal shore birds. They perch on validated rock tops, hop on beach sand, and take short playful flights when the existing `LandDisturbance` actor moves past. Nearby birds may take off together, but each bird keeps its own alertness, reaction delay and preferred resting place.

Compile the disabled plugin with `-EnablePlugin=ShoreBird`. Runtime scripts already pass `-EnablePlugins=ShoreBird`.

```powershell
.\hash_protected18.ps1 -Stage before
.\run_life18.ps1 -Mode Export
.\run_life18.ps1 -Mode Import
.\run_life18.ps1 -Mode Build
.\run_life18.ps1 -Mode Diagnose
.\run_life18.ps1 -Mode Capture
.\run_life18.ps1 -Mode Perf
.\hash_protected18.ps1 -Stage after
```

Review cameras: `Bird_01_Close`, `Bird_02_Mid`, `Bird_03_Far`, plus the copied `Life_03_RockyShore` and `Life_07_SailingBeach`.

Prototype 18 crabs remain the static LandWildlife instances. CrabStride and CrabFoliage tick only on Prototype 17.
