# Island Style Prototype 14: beach crabs and land-wildlife foundations

Builds `/Game/IslandStyle/Prototype14/L_WildlifeLab` from a copy of Prototype 13.2. The saved map uses Hybrid ground, NearBalanced water, Organic coral, existing aquatic life and Tern. Capture scripts do not save runtime assignments.

Output goes to `Saved/IslandStyle/Prototype14/`. Prototype 13.2, earlier Island Style maps, production water, coral, AquaticLife assets, Tern and B_Rot30 stay untouched.

This prototype is the first land-wildlife investigation. It does not promote a production wildlife system.

## Commands

```powershell
.\run_life14.ps1 -Mode Inspect
.\run_life14.ps1 -Mode Compile
.\run_life14.ps1 -Mode Export
.\run_life14.ps1 -Mode Build
.\run_life14.ps1 -Mode Capture
.\run_life14.ps1 -Mode Disturb
.\run_life14.ps1 -Mode Perf
.\run_life14.ps1 -Mode ReviewVerify
python -B make_review14.py
.\hash_protected14.ps1 -Stage after
```

`Build` regenerates every Prototype 14 asset. Keep hand edits outside this folder or add them to `habitat14.py` and the build scripts.

`-Only` accepts view names. Example: `.\run_life14.ps1 -Mode Capture -Only 05_CloseCrab`.

## How it fits together

The runtime is the `LandWildlife` plugin in `MyProject/Plugins/LandWildlife/`. It is enabled by default and idle on maps without a `LandWildlifeManager`. Assets are under `/Game/IslandStyle/Prototype14/LandWildlife/`.

| Concept | Asset | Holds |
| --- | --- | --- |
| Species | `DA_Crab_Beach` | Mesh, colour variants, size, default profiles |
| Movement | `DA_Move_Scuttle` | Walk and burst speed, turning, gait |
| Behaviour | `DA_Behaviour_Beach` | Wander, pause, forage, fear, shelter |
| Habitat | `DA_Habitat_Beach` | Height above water, slope, shore and rock affinity |
| Population | `DA_Population_BeachCrabs` | Named beach placements, counts, seed, cap |

One manager simulates and draws the population. Distances are in centimetres.

## Review

Restart Unreal Editor, then open `/Game/IslandStyle/Prototype14/L_WildlifeLab` and press **Play**. Default Play starts on the sailing camera. Pilot `Life_05_CloseCrab` or `Life_03_RockyShore` to see the beach crabs. After six seconds a development disturbance sphere crosses the beach. Crabs notice it at slightly different times, retreat toward rocks, hide beside shelter, then resume wandering. Prototype 14.1 records why an older editor session showed an empty beach.

The Tern is unchanged and still has no propulsion. The sphere is tagged `LandDisturbance` so the same manager can later receive boat movement.

Review cameras: `01_BeachApproach`, `02_WestSand`, `03_RockyShore`, `04_TideLine`, `05_CloseCrab`, `06_Shelter`, `07_SailingBeach`.

Population controls live on `DA_Population_BeachCrabs`: placement centres, radii, counts, seed and `MaxAnimals`. Habitat bake uses `DA_Habitat_Beach`.
