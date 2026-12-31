# Island Style Prototype 14.4: anatomical crab tracks and improved separation

Replaces the paired oval trail with gait-timed walking-leg impressions and adds personal-space correction on top of social steering. Does not redesign the wildlife system.

The playable map is `/Game/IslandStyle/Prototype14_4/L_WildlifeLab`, copied from Prototype 14.3. Restart Unreal Editor before opening that map so `LandWildlife` is loaded. Do not save maps from an editor session that cannot load the plugin.

## Commands

```powershell
.\run_life14_4.ps1 -Mode Inspect
.\run_life14_4.ps1 -Mode Compile
.\run_life14_4.ps1 -Mode Build
.\run_life14_4.ps1 -Mode Capture
.\run_life14_4.ps1 -Mode Disturb
.\run_life14_4.ps1 -Mode Separate
.\run_life14_4.ps1 -Mode Perf
.\hash_protected14_4.ps1 -Stage after
```

`Build` writes only under `/Game/IslandStyle/Prototype14_4/`. Prototype 14, 14.1, 14.2 and 14.3 stay in place.

## Review

Open `L_WildlifeLab`, press **Play**, then pilot `Life_05_CloseCrab` or `Life_03_RockyShore`. Default Play starts on the sailing camera.

Normal Play has `Draw Debug` and `Debug Meshes` off. Anatomical footprints and improved separation are enabled on this map only.

After six seconds the development disturbance still crosses the beach. The marker is hidden during ordinary review.
