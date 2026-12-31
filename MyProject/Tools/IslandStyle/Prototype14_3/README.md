# Island Style Prototype 14.3: footprint pairing and crab separation

Corrects paired crab footprints and adds subtle local avoidance. Does not redesign the wildlife system.

The playable map is `/Game/IslandStyle/Prototype14_3/L_WildlifeLab`, copied from Prototype 14.2. Restart Unreal Editor before opening that map so `LandWildlife` is loaded. Do not save maps from an editor session that cannot load the plugin.

## Commands

```powershell
.\run_life14_3.ps1 -Mode Inspect
.\run_life14_3.ps1 -Mode Compile
.\run_life14_3.ps1 -Mode Build
.\run_life14_3.ps1 -Mode Capture
.\run_life14_3.ps1 -Mode Pause
.\run_life14_3.ps1 -Mode Disturb
.\run_life14_3.ps1 -Mode Separate
.\run_life14_3.ps1 -Mode Diagnose
.\run_life14_3.ps1 -Mode Perf
.\hash_protected14_3.ps1 -Stage after
```

`Build` writes only under `/Game/IslandStyle/Prototype14_3/`. Prototype 14, 14.1 and 14.2 stay in place.

## Review

Open `L_WildlifeLab`, press **Play**, then pilot `Life_05_CloseCrab` or `Life_03_RockyShore`. Default Play starts on the sailing camera.

Normal Play has `Draw Debug` and `Debug Meshes` off. Footprints and separation are enabled on this map only.

After six seconds the development disturbance still crosses the beach. The marker is hidden during ordinary review.
