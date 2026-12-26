# SW01 — Stylised water prototype

SW01 is an isolated visual and technical prototype. It asks whether a
simpler, stylised ocean can be attractive, readable and cheap enough
to become the foundation for Little Boat Game, without the native
Water Info and Water Zone scaling costs recorded in NW01–NW05.

The artistic rule is: beautiful, readable and atmospheric beats
physically perfect. This is not a photoreal ocean, and it does not
replace NativeWaterLab or WaterLab.

The review map is `/Game/StylisedWaterLab/L_SW01_StylisedWater`.
Open **Content → StylisedWaterLab → L_SW01_StylisedWater**, then
press **Play** or **Simulate**. Named cameras are in the World
Outliner: `BoatLevel`, `BeachApproach`, `Elevated`, `SurfaceClose`,
`Wake`, `Gameplay` and `Overview`.

## Isolation

Git was on `master` at `53bdaf5` (`NW05.1 - Lightweight Review Map
Recovery`) when SW01 began.

The prototype lives only in:

- `MyProject/Content/StylisedWaterLab/`
- `MyProject/Plugins/StylisedWaterLab/`
- `MyProject/Tools/StylisedWaterLab/`
- `docs/SW01_STYLISED_WATER_PROTOTYPE.md`
- `docs/sw01/` review stills

`MyProject/MyProject.uproject` enables the project plugin
`StylisedWaterLab`. NW01, NW02, NW04, NW04.1, NW05, WaterLab maps,
shared production assets and global rendering settings were not
modified.

The saved map opens in UE 5.9 with `StylisedWaterLab` enabled. Python
tools rebuild and capture the scene. They are not required to play
`L_SW01_StylisedWater`.

## Documentation discrepancies found before changes

These records did not match the live project. SW01 investigated the
live maps and code. The older documents were left as historical
records.

- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still hands over at
  WaterLab v0.6A. Later WaterLab maps and NW01–NW05 exist.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map.
- `docs/ENGINEERING_NOTES.md` recorded WaterLab history and NW01–NW05,
  and did not yet mention a stylised alternative.
- `docs/NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md` recommended keeping
  native Water as the offshore ocean. SW01 is a deliberate alternative
  to that recommendation, not a continuation of it.
- WaterLab plugins `WaterLabLagoon` and `WaterLabWaves` exist on disk
  and are not listed in `MyProject.uproject`.
- `MyProject/Tools/NativeWaterLab/README.md` is current after NW05.1
  and lists NW01, NW02, NW04, NW04.1 and NW05.
- `docs/NW041_REVIEW_DIAGNOSTICS.md` named plugin ocean materials
  `Water_Material_Ocean` and `Water_Material_Ocean_LOD`. Live NW01
  uses project instances `MI_NW01_Ocean` and `MI_NW01_Ocean_LOD`.
- NW05 confirmed that native Water Info density scales with zone size.
  A 4 km zone at 8192 cost about 1.1 GB process memory and 544 MB GPU
  memory versus NW01. That scaling is the main reason SW01 does not
  use native Water Info.

Implemented NativeWaterLab features remain the NW01 ocean, NW02
shoreline island, NW04 wash, NW04.1 optics and NW05 horizon maps.
NW03 is research only. NW04.2 and a production water migration are
still unstarted.

## Architecture

Native Unreal capabilities were inspected first. Substrate Single
Layer Water, Sky Atmosphere, directional lighting, sky fill, height
fog and the existing project renderer are reused. Native
`AWaterZone`, `UWaterMeshComponent`, `AWaterBodyOcean`, Water Info
textures and native Gerstner ocean bodies are not used.

That choice is specific to this prototype. Native Water remains
available on the NW maps for comparison. SW01 needs a stylised look
and a cost that does not grow with Water Info resolution. A 1 km
near mesh plus a large undisplaced far plane meets that constraint
without a world-sized simulation grid.

Rendering, gameplay queries and shoreline colour stay separate:

- Rendering: near ocean mesh, far plane, Single Layer Water material
- Queries: the same four analytical waves, sampled on the CPU
- Shoreline: island height, depth colour through Single Layer Water,
  and a cheap wet-sand / foam band on the island material

No Water Info render target is allocated. The bench CSV reports
`DrawCall/WaterInfoTexture` p50 0.

## Visual approach and material design

The ocean uses a custom Single Layer Water material,
`M_SW01_Ocean` / `MI_SW01_Ocean`. Deep water is a rich, slightly
desaturated blue. Single Layer Water extinction then shifts the
colour through turquoise as the island shelf and seabed become
shallow. Very shallow coastal water reads lighter and lets sand
tint the surface. The transition is depth-based. There is no cyan
outline mesh around the island.

Current material values:

| Parameter | Value |
| --- | --- |
| Water albedo | `(0.028, 0.30, 0.58)` |
| Water extinction | `(0.016, 0.0046, 0.0024)` |
| Roughness | `0.13` |
| Specular | `0.24` |
| Ripple strength | `0.038` |
| Shallow light | `0.14` |

Surface normals combine the analytical wave slopes with a low-strength
animated ripple. The ripple is a visual pattern only. It does not
change gameplay height. Soft highlights come from the Single Layer
Water specular and roughness, plus Lumen reflections already enabled
in the project.

The far ocean is `MI_SW01_OceanFar`, the same material with
`WaveDisplacementScale = 0`. It is a 40 km engine plane sitting 8 cm
below still water so the near mesh can meet it without a Water Zone
edge.

## Waves

Four sine waves provide the surface motion. They are packed as
`(kx, ky, amplitude, phase)` and published every tick by
`AStylisedOcean`. The GPU world-position offset and the CPU
`SampleHeightCm` / `SampleNormal` queries use the same packed clock.

| Wave | Amplitude | Wavelength | Period | Direction |
| --- | --- | --- | --- | --- |
| Swell | 13 cm | 18 m | 3.60 s | 18° |
| Secondary | 7 cm | 11 m | 2.80 s | -28° |
| Cross | 4 cm | 7 m | 2.30 s | 62° |
| Chop | 1.6 cm | 4.2 m | 1.80 s | -50° |

The near mesh is 1000 m across, with 2.5 m spacing, 160801 vertices
and 320000 triangles. Waves are vertical sine displacement, not
Gerstner pinch. The result is broad, gentle rolling rather than
cinematic swell.

The editor viewport ticks the ocean, so the saved map animates
without Play. Capture stills freeze `SimulationSeconds` at 0.00 s
and 1.20 s.

## Depth and shoreline

The test island is a 240 m heightfield, 0.5 m spacing, 231361
vertices. It has a curved sandy beach, a raised dry beach above the
wave crests, a rocky west coast made from simple primitives, and a
shallow shelf that falls to an 8 m seabed over about 28 m.

Shore colour comes from three cheap pieces:

- Single Layer Water depth against the island and seabed
- Vertex colours blended from wet sand, dry sand, grass and rock
- A wet-sand darkening and a thin animated foam band on the island
  material, driven by world height and time

There is no water transport up the beach and no wash simulation.
The foam band is a visual shoreline effect only.

The dry beach was raised after early stills showed wave crests
covering a 4 cm shoreline and reading as stripes on the sand. The
current beach starts near 18 cm at the waterline and rises inland.

## Boat interaction

One placeholder boat, `AStylisedBoat`, sails an elliptical path
around the island. Cruise speed is 420 cm/s. A 22 s cycle cruises,
slows, stops and accelerates so the wake can be inspected in both
moving and stationary states.

Heave, pitch and roll come from four wave-height samples around the
hull, filtered by springs. This reuses the SW01 wave query. It does
not use the WaterLab buoyancy component or native Water queries.

The wake is a translucent card behind the hull. Scale and opacity
follow `CurrentSpeedCm / CruiseSpeedCm`. Below 4% of cruise speed
the wake is hidden. The wake is a visual effect. It is not a fluid
trail.

Visual water and gameplay queries share the same four waves. The
ripple normals are shading only, so a close look at the surface can
show slightly more detail than the boat samples.

## Native features reused

- Substrate Single Layer Water shading
- Sky Atmosphere, directional sun, sky light and exponential height fog
- Existing project renderer, Lumen and exposure settings
- Static mesh components, cameras and editor tick
- Engine plane, sphere, cube, cylinder and cone primitives for the
  far ocean, rocks and placeholder trees

## Custom functionality introduced

- `StylisedWaterLab` plugin with `AStylisedOcean` and `AStylisedBoat`
- Shared analytical wave pack and sample in `StylisedWaves.h`
- Custom Single Layer Water ocean materials and a translucent wake
- Generated island, ocean, boat and wake meshes
- Isolated build, capture and bench scripts under
  `MyProject/Tools/StylisedWaterLab/`

## Test scene and cameras

The map contains one island, a sandy beach, a rocky west coast, deep
water around the island, one boat, afternoon lighting and horizon
haze. Required review views:

1. Low boat-level view looking across the water
2. Low view approaching the beach
3. Elevated view of the island and surrounding shallows
4. Close view of the water surface
5. Boat wake while moving

Capture stills are 1280×720 editor screenshots. Copies used by this
report are in `docs/sw01/`.

### Boat level

![Boat level at 0.00 s](sw01/BoatLevel_t0.00.png)

![Boat level at 1.20 s](sw01/BoatLevel_t1.20.png)

The low camera sees the boat, rolling water, the island and a clean
horizon. Deep water is blue. The near shore lightens toward turquoise
and sand. Reflections of the island and boat are visible on the
surface.

### Beach approach

![Beach approach at 0.00 s](sw01/BeachApproach_t0.00.png)

![Beach approach at 1.20 s](sw01/BeachApproach_t1.20.png)

The beach, grass hill and west rocks read as one island. Shallow
water is lighter than the foreground. The waterline is continuous.
Grazing angles still show some shelf colour through the surface.

### Elevated

![Elevated at 0.00 s](sw01/Elevated_t0.00.png)

![Elevated at 1.20 s](sw01/Elevated_t1.20.png)

From above, the colour path is readable: deep blue, turquoise shelf,
pale coastal water, then sand. The rocky coast sits on the west
side. Wave bands remain visible on the open water.

### Surface close

![Surface close at 0.00 s](sw01/SurfaceClose_t0.00.png)

![Surface close at 1.20 s](sw01/SurfaceClose_t1.20.png)

The close camera shows gentle surface shape, turquoise shallows and
the sand edge. This is a stylised surface, not a noisy photoreal
sea.

### Wake

![Wake at 0.00 s](sw01/Wake_t0.00.png)

![Wake at 1.20 s](sw01/Wake_t1.20.png)

The moving boat leaves a readable pale trail. The 1.20 s still shows
the same boat later on the path, with a changed reflection and wake.

### Extra review views

![Gameplay at 0.00 s](sw01/Gameplay_t0.00.png)

![Overview at 0.00 s](sw01/Overview_t0.00.png)

## Performance measurements

Measured on AMD Ryzen 7 7700X and NVIDIA GeForce RTX 4080, DX12/SM6,
1920×1080, screen percentage 100, VSync off, Gameplay camera.
The Unreal Editor was also open. CSV:

`MyProject/Saved/StylisedWaterLab_SW01/bench/UserDir/Saved/Profiling/CSV/Profile(20261226_005036).csv`

Summary:

`MyProject/Saved/StylisedWaterLab_SW01/bench/bench_summary.txt`

Stable window: 270 frames after skipping 30 warmup frames.

| Metric | Measurement |
| --- | --- |
| Frame time | avg 4.712 ms, p50 4.237 ms, p95 7.760 ms |
| Game thread | avg 1.621 ms, p50 1.584 ms, p95 1.959 ms |
| Render thread | avg 4.711 ms, p50 4.303 ms, p95 7.759 ms |
| GPU | avg 4.367 ms, p50 4.290 ms, p95 4.798 ms |
| Single Layer Water GPU | avg 0.317 ms, p50 0.316 ms, p95 0.347 ms |
| Single Layer Water depth prepass GPU | avg 0.129 ms, p50 0.127 ms |
| Water render-thread exclusive | avg 0.041 ms, p50 0.039 ms |
| Draw calls | p50 78 |
| Water Info texture draw calls | p50 0 |
| Physical used memory | p50 3190.3 MB |
| GPU local used memory | p50 2486.4 MB |
| Render target pool peak | 1602.2 MB |
| RDG textures | p50 286 |

These figures are CSV measurements. They are a SW01 baseline, not a
controlled rematch against NW01. The maps, cameras and actor counts
differ. NW01 previously measured about 5.09 ms median GPU, 60 draw
calls, 3272 MB process memory and 1.15 ms Single Layer Water GPU on
the same machine. SW01 is in the same range, with no Water Info
texture pass.

The render target pool figure is the whole frame, including Lumen
and the project renderer. It is not a Water Info allocation. Ocean
cost in this prototype is the 1 km near mesh, the far plane and
Single Layer Water. Extending empty ocean beyond the near mesh does
not allocate a larger Water Info target. A larger displaced near
mesh would still cost more vertices.

No optimisation pass was done after the prototype became reviewable.

## Limitations and future opportunities

- The island, trees, rocks and boat are placeholders. The scene is
  reviewable, not a production environment.
- The wake is a speed-scaled card. Vessel-specific wakes are future
  work.
- Boat motion is a scripted path with spring bobbing. It is not a
  player-sailed hull.
- The far ocean is undisplaced. Distant waves are not represented.
- Shore foam is a height band, not a simulated swash.
- Grazing beach views can still show shelf colour through the water.
- The near mesh is a fixed 1 km grid. A later world would need a
  camera-following near patch or another cheap LOD, still without a
  world-sized Water Info target.
- Packaged builds, other GPUs and a player-controlled boat were not
  tested.
- NativeWaterLab remains the comparison baseline. SW01 does not
  migrate or replace those maps.

## Stopping point

SW01 stops here for visual and technical review. The isolated
prototype is complete enough to compare against the native Water
experiments. It does not start archipelago production, a boat
factory, crew systems or a water-system migration.
