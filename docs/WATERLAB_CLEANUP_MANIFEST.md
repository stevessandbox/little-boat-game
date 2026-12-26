# WaterLab cleanup manifest

Cleanup date: 2026-12-26.
Git at start: `master` at `e1695b7` (`SW01 - Stylised Water Prototype`).
Working tree at start: clean. No uncommitted user changes.

Preferred reference kept intact:

`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`

This is housekeeping. v07Terrain appearance and behaviour are not
changed.

## Dependency check

`L_WaterLab_v07Terrain` references only:

- `/Game/WaterLab_v07Terrain/*`
- `/Script/WaterLabLagoon` (`LagoonSurface`, `FloatingBoat`, `LivingShore`)
- `/Script/WaterLabWaves`
- engine actors, lighting and cameras

No v07Terrain package references another WaterLab version,
NativeWaterLab or StylisedWaterLab.

`build_terrain.py` imports `build_blue`, `build_lab`, `coast` and
`terrain_lab`. `build_blue` imports `build_lagoon`. Those generator
modules stay even though their original maps are retired.

## Retained paths

- `MyProject/Content/WaterLab_v07Terrain/`
- `MyProject/Content/SailorPrototype/`
- `MyProject/Content/Collections/`
- `MyProject/Content/Developers/`
- `MyProject/Plugins/WaterLabLagoon/`
- `MyProject/Plugins/WaterLabWaves/`
- `MyProject/Plugins/SailorPrototype/`
- `MyProject/Tools/WaterLab/` terrain generator, capture and helper
  scripts listed below
- `MyProject/Tools/SailorPrototype/`
- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `docs/WATER_RENDERING_STUDY.md`
- `docs/ENVIRONMENT_RESEARCH_FINDINGS.md`
- `docs/NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md`
- `docs/SAILOR_PROTOTYPE.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `MyProject/Saved/WaterLab_v07Terrain_review/`
- Unreal Saved folders that are not experiment captures: `Config`,
  `Logs`, `Crashes`, `ShaderDebugInfo`, `Autosaves`, `Collections`,
  `SourceControl`, `UnrealBuildTool`, `ToolsetDevManifests`

WaterLab generator modules retained because v07Terrain rebuild needs
them:

- `build_terrain.py`, `terrain_lab.py`, `coast.py`
- `build_lab.py`, `build_lagoon.py`, `build_blue.py`
- `run_terrain.ps1`, `capture_terrain.py`, `capture_terrain_editor.py`
- `set_terrain_contact.py`, `fix_terrain_cameras.py`,
  `diag_terrain_contact.py`

## Removed maps and assets

Retired because they belong exclusively to unused experiments.
Approximate sizes are working-tree content only.

| Path | Reason |
| --- | --- |
| `Content/WaterLab` | v0.1 baseline, superseded |
| `Content/WaterLab_v02` | v0.2 baseline, superseded |
| `Content/WaterLab_v03` | v0.3 Stage A, superseded |
| `Content/WaterLab_v031` | v0.3.1, superseded |
| `Content/WaterLab_v032` | v0.3.2, superseded |
| `Content/WaterLab_v04` | v0.4, superseded |
| `Content/WaterLab_v05` | v0.5 living-shore control, superseded |
| `Content/WaterLab_v06A` | v0.6A wash, superseded |
| `Content/WaterLab_v06ADbg` | temporary wash debug map |
| `Content/WaterLab_v06AFront` | wave-front wash, superseded |
| `Content/WaterLab_v06AFrontV5` | front wash v5, superseded |
| `Content/WaterLab_v06AShore` | shoreline wash, superseded |
| `Content/WaterLab_v06ALine` | waterline wash, superseded |
| `Content/WaterLab_v08Beach` | beach-sheet experiment, superseded |
| `Content/WaterLab_v09Swash` | swash experiment, superseded |
| `Content/NativeWaterLab` | NW01–NW05 maps and assets |
| `Content/StylisedWaterLab` | SW01 maps and assets |

## Removed plugins and tools

| Path | Reason |
| --- | --- |
| `Plugins/NativeWaterLab` | only used by retired NW04/NW04.1 maps |
| `Plugins/StylisedWaterLab` | only used by retired SW01 |
| `Tools/NativeWaterLab` | NW generators, captures and probes |
| `Tools/StylisedWaterLab` | SW01 generators, captures and bench |
| Retired WaterLab builders, wash/swash/beach scripts and runners | operate maps that are no longer in the project |

`MyProject.uproject` drops the retired `NativeWaterLab` and
`StylisedWaterLab` plugin entries. Engine `Water` stays enabled.
`WaterLabLagoon` and `WaterLabWaves` stay; they are enabled by
default and are required to open v07Terrain.

## Removed captures and temporary outputs

These live under gitignored `MyProject/Saved/` or `docs/` stills.

- All `Saved/NativeWaterLab_*` capture, bench and archive folders
- `Saved/StylisedWaterLab_SW01`
- All `Saved/WaterLab_v06*`, `WaterLab_v08*` and `WaterLab_v09*` folders
- `Saved/WaterLab_v07Terrain_hide` and empty `WaterLab_v07Terrain_game`
- Diagnostic scripts, GPU wash dumps and other files in `Saved/` root
- `Saved/__pycache__`
- `docs/nw02/`, `docs/nw04/`, `docs/nw041/`, `docs/sw01/`

`Saved/WaterLab_v07Terrain_review/` is kept as the retained
reference stills.

Measured working-tree size before cleanup: 16,913,488,850 bytes.
Measured working-tree size after cleanup: 3,216,635,825 bytes.
Approximate recovered space: 13.70 GB, mostly gitignored `Saved/`
captures and diagnostics.

## Documentation

Removed as operational records of retired maps, after consolidation:

- `docs/NW01_NATIVE_OCEAN.md`
- `docs/NW02_SHORELINE.md`
- `docs/NW04_NEARSHORE_WASH.md`
- `docs/NW041_WATER_OPTICS.md`
- `docs/NW041_REVIEW_DIAGNOSTICS.md`
- `docs/NW041_STABILITY_FIX.md`
- `docs/NW05_HORIZON_INVESTIGATION.md`
- `docs/SW01_STYLISED_WATER_PROTOTYPE.md`

Important findings are kept in `docs/WATER_EXPERIMENT_HISTORY.md`
and in the existing `docs/ENGINEERING_NOTES.md` measurement
sections. The roadmap is not rewritten.

## Uncertain files left untouched

- `MyProject/Saved/LabSDK/` — not identified as a water-experiment
  capture folder
- `MyProject/Saved/Logs/`, `Crashes/`, `ShaderDebugInfo/` — Unreal
  runtime outputs, not experiment stills
- `WaterLabLagoon` wash, swash and connectivity source — unused by
  v07Terrain, but part of the plugin required to open that map
- Engine `Water` plugin enablement in the uproject
- `docs/NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md` — architecture
  research, not a retired map dump
