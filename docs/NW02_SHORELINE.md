# NW02 — Native Water Shoreline Test Environment

NW02 is an isolated Unreal Engine 5.9 shoreline experiment. It asks how
well the native Water system handles coastlines and shallow water after
NW01 showed that the same system can render and animate an offshore
ocean. It does not replace WaterLab, and it does not start NW03.

The purpose is to learn what Unreal already provides before deciding
what the sailing game still needs to build.

## Isolation

Git was clean on `master` at the start of NW02, at `699829c`
(`NW01: Native Ocean Foundation`).

The experiment lives beside NW01:

- `MyProject/Content/NativeWaterLab/L_NW02_Shoreline`
- NW02 materials, waves and island mesh in the same folder
- `MyProject/Tools/NativeWaterLab/` NW02 scripts
- `docs/NW02_SHORELINE.md`
- `docs/nw02/` review stills

NW01 map, materials, waves and review captures were left in place.
WaterLab maps, wash systems and plugins were not modified.

The saved map opens in UE 5.9 with the Water plugin enabled. Python
tools rebuild, capture and diagnose the scene. They are not required
to play `L_NW02_Shoreline`.

## Documentation discrepancies found before implementation

These records were already out of date relative to the repository and
to this milestone. NW02 did not rewrite WaterLab history.

- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still hands over at
  WaterLab v0.6A. Later WaterLab maps exist and remain waiting for
  review. The NW01 pointer said NW02 had not started.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map.
- `docs/ENGINEERING_NOTES.md` and `docs/NW01_NATIVE_OCEAN.md` said NW02
  had not started. NW01 also reserved the name NW02 for later CPU/GPU
  surface-query accuracy.
- This milestone uses NW02 for the shoreline test environment:
  `/Game/NativeWaterLab/L_NW02_Shoreline` and this document. Query
  accuracy remains later work.

## NW01 review

NW01 was inspected before the shoreline map was built. The NW01
baseline map and review captures were preserved.

The visible square artefact is the 4 m ocean-spline hole on the origin.
A close camera shows a square pit through the water to the seabed. That
hole is a native `WaterBodyOcean` requirement of the NW01 fixture.
Changing it would alter the NW01 baseline, so NW01 was left isolated.
NW02 covers the origin with a dry island plateau instead.

The dark Overhead band is not primarily the 512 m Water Zone edge. A
high camera shows the 400 m NW01 seabed plane as a teal square. Outside
that plane the water is dark. Hiding the far mesh did not remove the
square. Hiding the seabed made the ocean dark and left the hole as a
black square. NW02 uses a 700 m seabed so the 512 m zone sits over
seabed. The NW01 seabed was not enlarged, because that would change
the baseline map.

The NW01 review probe was intended not to save. The editor still dirtied
`L_NW01_Ocean.umap`. That map was restored from git before shoreline
construction continued.

Review captures:
`MyProject/Saved/NativeWaterLab_NW02/nw01_review/`

## What was created

Map: `/Game/NativeWaterLab/L_NW02_Shoreline`

Project-owned assets:

| Asset | Role |
| --- | --- |
| `SM_NW02_Island` | Placeholder island heightfield, 240 m square, 2 m grid |
| `M_NW02_Sand` | Sand material for the island |
| `M_NW02_Rock` | Rock material for placeholder spheres and cubes |
| `M_NW02_Seabed` | Seabed material |
| `MI_NW02_Ocean` | Duplicate of `MI_NW01_Ocean` |
| `MI_NW02_Ocean_LOD` | Duplicate of `MI_NW01_Ocean_LOD` |
| `GW_NW02_Shore` | Duplicate of `GW_NW01_Boat` |

Scene contents:

- One `WaterZone`, extent 512 m
- One `WaterBodyOcean` using the island spline as the ocean hole
- Native adaptive water mesh and far mesh
- Seabed plane at z = -8 m, scale 700
- Island, seabed and rocks with `WaterTerrainComponent`
- Placeholder rocks and one rock cluster on the west shore
- Cameras `Overview`, `LowBeach`, `ShoreClose`, `Inlet`, `Ridge`, `Rocks`
- Empty actor `NW02 Query Origin` at the world origin

The island is a compact test fixture, not a production island.

| Area | Location | What it is for |
| --- | --- | --- |
| A | South | Gentle sandy beach, straight centre, curved southwest, steeper southeast, shallow shelf |
| B | East | Inlet with a wider mouth, narrower throat, curved banks and a sheltered cove |
| C | North | Raised ridge at 1.15 m and an inland basin at -0.85 m, with no carved channel over the ridge |
| D | West | Steeper rocky shore with exposed rocks and mixed contact angles |

Wave and material settings that are easy to change:

- `GW_NW02_Shore` for Gerstner waves
- `MI_NW02_Ocean` and `MI_NW02_Ocean_LOD` for colour and scattering
- `TargetWaveMaskDepth` on the ocean body, currently 2048 cm
- `ShapeDilation`, currently 256 cm so the inlet stays open

## How the environment was constructed

NW01 Landscape probes produced blank or sand-only views, so NW02 uses
the Geometry Script path already proven in WaterLab and compatible with
NW01 Water Info. `build_nw02.py` writes a heightfield mesh, assigns
sand, and adds `WaterTerrainComponent` so the mesh contributes to Water
Info.

The ocean spline is the island coastline, including a cut for the inlet.
Water exists outside that spline. `ShapeDilation` is 256 cm.
`FillWaterZoneWithOcean` rebuilds the Water Info mesh after the spline
is written. Default 4096 cm dilation would close the inlet.

The origin plateau stays dry so any residual ocean-spline hole is
covered. The ridge and basin sit inside the spline so they are island
terrain rather than open ocean.

Placeholder geometry is intentional. The island is readable enough to
judge water, clipping and shoreline shape.

## Native systems used

Verified against the installed UE 5.9 plugins:

- Water, experimental, enabled in the uproject
- `AWaterZone` / `UWaterMeshComponent`
- `AWaterBodyOcean` / `UWaterBodyOceanComponent`
- Water Info mesh and dilated Water Info mesh
- `UWaterTerrainComponent` on non-landscape primitives
- Native Gerstner waves through `GW_NW02_Shore`
- Native ocean, LOD, Water Info and underwater materials
- `r.Water.OverrideWavesTime` for deterministic captures

Water plugin dependencies that mount with Water: Landmass, Niagara,
GeometryProcessing, BlueprintMaterialTextureNodes.

Inspected and not used for this shoreline:

- Water Advanced, experimental, depends on Niagara Fluids, Water and
  Buoyancy. It contains `ShallowWaterRiverActor` and
  `BasicShallowWaterSubsystem`.
- Niagara Fluids, beta. Templates include Grid2D shallow water.
- Buoyancy, experimental, not enabled in the uproject.
- Water Extras sample maps, including `WaterTestMap`. That map was
  opened only as a native Landscape plus ocean/lake/river reference.

No custom fluid solver, wash system, wetness simulation or Landscape
carve was added.

## Shoreline research

Native Water can render a water surface that is clipped by terrain.
That is a different thing from simulating water moving across terrain.

**A. Rendered clipping.** `WaterBodyOcean` uses its spline as an island
hole. Water Info stores water height and ground height. The water mesh
is pushed below terrain where the ground is above the water. Terrain
from `WaterTerrainComponent` writes into that heightfield. This is what
makes the beach, inlet banks and rocks cut the surface.

**B. Simulated transport.** The ocean body does not move a volume of
water up a beach, through an inlet as a flow solve, or over a ridge.
Gerstner waves animate the surface. Depth can attenuate those waves
through `TargetWaveMaskDepth`. Attenuation uses
`1 - exp(-max(depth, 0) / (TargetWaveMaskDepth / 2))`. That is a
surface-wave mask, not a shallow-water solver.

Water Info is a heightfield, not a connectivity solve. A basin below
sea level can appear wet because the ground is below the ocean plane,
even when a dry ridge stands between that basin and the sea.

Water Advanced and Niagara Fluids can simulate local shallow flow, foam
and collisions. They were not enabled here, and they were not used to
fake overtopping.

Native water queries exist on the water body. Their reliability next to
this island terrain was not measured in NW02.

## Visual results

Fixed-camera stills, 1280×720, at wave times 0.00 s and 1.00 s:

`MyProject/Saved/NativeWaterLab_NW02/captures/`

Copies used by this report:

`docs/nw02/`

### Overview

![Overview at 0.00 s](nw02/Overview_t0.00.png)

The island reads as one connected ocean around four test shores. A
turquoise shallow ring sits against deeper blue water. The inlet, south
beach and west rocks are visible. The placeholder terraces are coarse,
which is acceptable for this experiment. A dark band remains on the
right side of the overview, similar to the NW01 far-water issue. The
inland basin is small from this height and is easier to read from the
Ridge camera.

### Low beach

![Low beach at 0.00 s](nw02/LowBeach_t0.00.png)

From boat height the water approaches the south beach and meets the
sand on a hard line. Waves are visible on the near water. The sand
stays dry. There is no swash running up the beach.

### Shore close-up

![Shore close-up at 0.00 s](nw02/ShoreClose_t0.00.png)

The close camera shows the same hard contact. Shallow water is pale
over the sand shelf. The shoreline does not feather, foam or wet the
sand.

### Inlet

![Inlet at 0.00 s](nw02/Inlet_t0.00.png)

Water continues from the mouth through the narrower throat into the
cove. The banks clip the surface. The clip is jagged in places. Waves
remain visible inside the channel. The inlet is a rendered opening in
the ocean hole, not a separate river solve.

### Ridge and basin

![Ridge and basin at 0.00 s](nw02/Ridge_t0.00.png)

Ocean water reaches the north beach and stops at the dry sand. Behind
the ridge, the inland basin appears as a wet rectangle. No channel was
cut over the ridge, and no static blue mask was added. The basin sits
inside the ocean island spline, yet it still renders as water because
its floor is below sea level. Water Info treats that height as water.
That is rendered height, not water crossing the ridge.

![Basin overhead probe](nw02/basin_overhead.png)

The overhead probe shows the same dry ridge and wet rectangular basin.

### Rocks

![Rocky shore at 0.00 s](nw02/Rocks_t0.00.png)

Water meets the steeper west bank and the placeholder rocks. Contact
angles differ between the sphere, cube and cluster. The water mesh
around the cube is jagged. There is no localised foam or splash. The
rocks are useful later as anchors for those effects, if a later
milestone adds them.

Wave time 1.00 s stills show the same shorelines with the surface
moved. They do not show water climbing the sand or crossing the ridge.

## Simulated versus rendered

| Observation | What NW02 actually shows |
| --- | --- |
| Ocean around the island | Native rendered ocean, clipped by terrain and the island spline |
| Shallow to deep colour | Rendered depth colour over the shelf and seabed |
| Waves near shore | Animated Gerstner surface; attenuation is depth-based, not a surf solve |
| Inlet continuity | Rendered water in a spline cut, clipped by banks |
| Ridge and basin | Basin can look wet from heightfield depth; this is not overtopping |
| Wet sand, swash, foam, splash | Not produced by the native ocean in this map |
| Water flowing across terrain | Not simulated |

A visually convincing shoreline here is a clipped water surface. It is
not evidence that water is being transported onto the beach or into the
basin.

## What native Unreal appears to support

Supported well enough to keep using:

- One connected ocean around an island
- Terrain clipping of the water surface
- Readable shallow and deep colour
- An inlet cut that keeps water continuous through a narrow channel
- Depth-based wave attenuation as a built-in mask
- Repeatable captures with `r.Water.OverrideWavesTime`

Needs further testing:

- How strongly waves actually flatten in these shallows
- Native water queries beside banks, rocks and the waterline
- Landscape as the terrain source, which NW01 did not get working from
  Python
- Water Advanced local shallow water on one beach or inlet, as a later
  isolated test

Appears to need additional systems:

- Water moving onto sand
- Wet sand
- Shore foam and rock splash
- True overtopping of a ridge
- Basin filling by flow rather than by height

## Known limitations and bugs

- Shorelines are hard clips. Close cameras show a clean but abrupt
  water-sand edge.
- Inlet and rock contacts can look jagged.
- Pale sand under shallow water can read as dry beach from a nearly
  level camera. Review cameras look slightly downward so the water
  surface stays readable.
- The basin behind the ridge looks wet without water crossing the
  ridge. The basin is inside the ocean island spline. Native Water
  still draws a surface there because the floor is below sea level.
  Do not treat that as successful overtopping.
- The Overview camera still shows a dark band on the right side of
  the water zone.
- Placeholder rocks are engine spheres and cubes.
- Island terraces are coarse 2 m steps.
- NW01 square hole and dark seabed edge remain on `L_NW01_Ocean`.
- Native Landscape creation from Python remains unreliable in this
  project, so NW02 did not use Landscape.
- Water Info Python reads still cannot export the texture array
  directly.

## Performance

Measured on AMD Ryzen 7 7700X and NVIDIA GeForce RTX 4080, DX12/SM6,
1920×1080, screen percentage 100, VSync off, Overview camera. CSV:
`MyProject/Saved/NativeWaterLab_NW02/bench/UserDir/Saved/Profiling/CSV/Profile(20261225_183603).csv`

Summary:
`MyProject/Saved/NativeWaterLab_NW02/bench/bench_summary.txt`

Stable window: 270 frames after skipping 30 warmup frames.

| Metric | Measurement |
| --- | --- |
| Frame time | avg 5.045 ms, p50 4.905 ms, p95 7.769 ms |
| FPS | 198.21 from average frame time; 203.89 from median frame time |
| Game thread | avg 1.434 ms, p50 1.385 ms, p95 1.789 ms |
| Render thread | avg 5.044 ms, p50 4.909 ms, p95 7.726 ms |
| GPU | avg 4.723 ms, p50 4.677 ms, p95 5.070 ms |
| Water render-thread exclusive | avg 0.040 ms, p95 0.056 ms |
| Single Layer Water GPU | avg 0.820 ms, p95 0.859 ms |
| Single Layer Water depth prepass GPU | avg 0.136 ms |
| Physical used memory | avg 3144.5 MB, p95 3151.0 MB |
| Draw calls | p50 73 |

These figures are CSV measurements. A dedicated Water Mesh GPU timer
was not present in the CSV. `DrawCall/WaterInfoTexture` was 0 on every
stable bench frame. No optimisation was attempted.

The shoreline map is in the same performance range as the NW01 ocean
fixture. The extra island, rocks and shoreline clipping did not make
this 1080p bench expensive on this machine.

## Diagnostics recorded

`MyProject/Saved/NativeWaterLab_NW02/diag_nw02.txt` records engine
5.9.0, 23 actors, Water Zone extent 512 m, tile size 2400, tessellation
6, ocean material `MI_NW02_Ocean`, `shape_dilation` 256,
`target_wave_mask_depth` 2048, 27 island spline points, and the six
camera poses. The Ridge camera is at `(22, 54, 18)` m with FOV 80 so
the ocean, ridge and basin share one frame.

`MyProject/Saved/NativeWaterLab_NW02/build_nw02.txt` records the island
mesh, sample heights, Water Info rebuild and dilation.

## How to open and reproduce

1. Open `MyProject/MyProject.uproject` in Unreal Engine 5.9.
2. Confirm the Water plugin is enabled.
3. Open **Content → NativeWaterLab → L_NW02_Shoreline**.
4. Play, or pilot `Overview`, `LowBeach`, `ShoreClose`, `Inlet`,
   `Ridge` and `Rocks`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw02.ps1" -Mode Build
& "$tools\run_nw02.ps1" -Mode Capture
& "$tools\run_nw02.ps1" -Mode Diag
& "$tools\run_nw02.ps1" -Mode Bench
```

`Build` deletes only `L_NW02_Shoreline` and `SM_NW02_Island` if they
already exist. It does not delete NW01 or WaterLab assets.

## Stop

NW02 stops here for review. NW03 has not started. Native Water can
give this game a clipped, coloured, wave-bearing shoreline. It does
not yet give moving swash, wet sand, foam, splash or genuine
overtopping. Those remain later decisions, after review.
