# WaterLab v08.6 — Vanilla UE5 Water Baseline

Date: 2026-12-26.

This is an isolated baseline investigation. It records what Unreal
Engine 5.9's standard Water system does on a compact island, using
engine Water Body actors, materials, waves, underwater settings and
`UBuoyancyComponent`. It does not customise water, hide artifacts,
promote a map, or replace the preferred live water reference.

Open `/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater`.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
Useful comparisons remain
`/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach`,
`/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary`
and
`/Game/WaterLab_v085HybridWater/L_WaterLab_v085HybridWater`.

Those protected maps were not modified. SHA-256 hashes after build,
capture, Play and documentation match the pre-work baselines in
`MyProject/Saved/WaterLab_v086VanillaWater/WaterLab_v07Terrain_hashes_before.txt`,
`WaterLab_v081SimpleBeach_hashes_before.txt`,
`WaterLab_v084TerrainBoundary_hashes_before.txt` and
`WaterLab_v085HybridWater_hashes_before.txt`.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V085_HYBRID_WATER.md`

Then inspected the current project, enabled plugins, UE 5.9 at
`D:\UnrealEngine\UE_5.9`, and the installed Water plugin at
`D:\UnrealEngine\UE_5.9\Engine\Plugins\Experimental\Water`.

### Documentation and code discrepancies

These were recorded before isolation:

- `docs/ENGINEERING_NOTES.md` still lists retired maps and still
  presents `/Game/WaterLab_v08LivingCoast/L_WaterLab_v08LivingCoast`
  as an isolated shoreline refinement.
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
  retired maps after its cleanup header.
- `MyProject/Tools/WaterLab/README.md` still describes v07 sand
  contact scalars and still lists `WaterLab_v08LivingCoast` as a
  current comparison map.
- The retired NW/SW maps are gone. Horizon findings below use the
  preserved history, not those assets.
- Water Zone C++ defaults are extent 51200 cm and Water Info 512.
  The editor factory uses Water Info 1024, far mesh
  `/Water/Materials/WaterSurface/Water_FarMesh`, and far-mesh
  extent 4000000 cm. This baseline uses the editor factory values.
- `MyProject.uproject` enables Water. The Experimental Buoyancy
  plugin is not listed, but Play still mounted `Engine plugin
  Buoyancy`. Native pontoon buoyancy used here is
  `UBuoyancyComponent` from the Water plugin.

Implemented on the live custom water, confirmed from earlier labs:

- One analytical Gerstner lagoon on v07Terrain, with later isolated
  shoreline, boundary and hybrid experiments.
- Native Water plugin enabled. No project C++ boat module.

Experimental, isolated here:

- Untouched UE 5.9 Water Bodies, default materials and default
  Gerstner wave assets.
- A compact landscape island used only as a Water investigation
  stage.

Planned, not started here:

- Any material, wave, shoreline or buoyancy customisation.
- Promotion of native Water into the main game architecture.

## What was built

Isolated content:

- `/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater`
- `/Game/WaterLab_v086VanillaWater/M_Island` — sand-coloured
  landscape material only. It is not a water material.
- `/Game/WaterLab_v086VanillaWater/BP_VanillaFloat` — cube with
  native `UBuoyancyComponent` and four pontoons.

Engine Water actors and assets:

- Water Zone, extent 51200 x 51200 cm, Water Info 1024, tile 2400,
  tessellation 6, LOD scale 1.0, far mesh 4000000 cm,
  `Water_FarMesh`.
- Ocean: `Water_Material_Ocean`, `GerstnerWaves_Ocean`,
  `M_UnderWater_PostProcess_Volume`, `DrawWaterInfo`.
- Lake: `Water_Material_Lake`, `GerstnerWaves_Lake`, same
  underwater and Water Info materials.
- River: `Water_Material_River`, river-to-ocean and river-to-lake
  transition materials, no Gerstner waves. Factory river default
  is `Enable Waves = False`.
- Landscape 8 x 8 components, 63 quads, scale 100, 504 m square
  centred on the origin.

The ocean spline is the landscape-brush shoreline. The factory
200 m square would have carved away the sculpted island, so the
spline was set to a 24-point coast around the intended island.
That is normal Water Body configuration, not a custom shoreline
effect. Ocean extents were left at the zone size, 51200 cm.

River spline runs from the lake bowl through the south inlet to
the ocean. Default river width 2048 cm and depth 150 cm were left
unchanged.

Two WaterBrushManager actors are present after the editor build.
They fail to load in `-game` because WaterEditor is editor-only.
The carved landscape is already baked into the map.

Lighting is a movable directional sun, SkyAtmosphere and a
real-time SkyLight. Global renderer settings were not changed:
Substrate, Lumen, ray tracing, DX12 SM6.

## 1. What works out of the box

- A Water Zone plus Ocean, Lake and River bodies render with the
  default Single Layer Water materials.
- Default ocean Gerstner waves animate and catch specular
  highlights.
- Water Info clips water where the landscape is at or above the
  water plane, so the island, lake bowl and inlet stay readable.
- The default underwater post-process turns on when the camera is
  below the surface.
- The default far mesh extends the ocean to 40 km.
- Native Water Info, ocean foam and lake/river material switches
  arrive with the factory actors.

## 2. What required normal engine configuration

These settings are not C++ constructor defaults. They are the
normal editor-factory or map-setup values needed for a Water Body
to function on this landscape:

| Item | Value used | Why |
| --- | --- | --- |
| Water Info resolution | 1024 | Editor factory default. C++ default is 512. |
| Far mesh material / extent | `Water_FarMesh`, 40 km | Editor factory default. |
| Ocean spline | 24-point coast | Factory 200 m square would erase the sculpted island. |
| Ocean extents | 51200 cm | Match the Water Zone so the ocean fills the zone. |
| Lake / river splines | placed on the sculpted bowls | Factory splines are generic starter shapes. |
| River spline sync | `k2_synchronize_and_broadcast_data_change` | `SetSplinePoints` does not rebuild river meshes. |
| Landscape brushes | WaterBrushManager + Landmass | Required for Water Bodies to carve the landscape. |

No water material, wave asset or renderer setting was edited to
improve the look.

## 3. What looks visually appealing

- Offshore ocean colour, wave shape and specular response read as
  a convincing default UE ocean from gameplay height.
- The low camera shows a continuous water surface out to the
  horizon, with waves flattening in the distance.
- Gentle and curved beaches have a pale foam or wet-edge line
  where water meets sand.
- The lake is a contained cyan pool with a visible shoreline.
- Underwater, the surface is visible from below and the default
  blue fog gives a clear submerged state.

## 4. What looks unsuitable for our game

- The default look is a bright plugin ocean. It is closer to a
  tech demo than to the softer v07Terrain lagoon.
- Inland water leaks into sculpted hollows: the inlet is a
  straight carved slot, and extra cyan patches appear on the
  island interior.
- Overhead, the coast is jagged and blocky. Water Info at 1024
  over a 512 m zone is about 50 cm per texel.
- Default lake waves use the same 16-wave, 4–80 cm amplitude
  range as the ocean. The lake does not read as sheltered.
- The default crate with native buoyancy sank. That is not a
  usable boat baseline without further setup work.
- Horizon views show a pale band and, on east/west/rock views,
  jagged dark streaks on the water.

## 5. Whether the previous horizon artifacts reappeared

Yes. The untouched 512 m / 1024 Water Zone still shows horizon
problems. They are milder than the old jagged dark join on some
cameras, and clearly present on others.

Historical NW05 found that the jagged dark horizon on NW01–NW04.1
was the join between the tessellated ocean and the native far mesh
at the Water Zone edge. Those maps were retired. This baseline
kept the factory 512 m zone and 40 km far mesh.

Observed on this map, without changing renderer settings:

- **Pale horizon band.** Present from Gameplay, Low, HorizonSouth,
  HorizonHigh and DistantHorizon. Camera examples: Gameplay
  `(-18000, -19000, 1600)` pitch -18 yaw 42; DistantHorizon
  `(-4000, -23000, 800)` pitch -1 yaw 70. Condition: default
  factory zone, 1920x1080 Play, DX12 SM6, Lumen, Substrate.
- **Jagged dark streaks / broken wave faces.** Clearest on
  HorizonEast `(21000, 0, 400)` yaw 0, HorizonWest
  `(-21000, 0, 400)` yaw 180, and the first RockShore view that
  looked out to sea. The streaks sit on the near-to-mid water,
  not only at the sky line.
- **No water disappearance.** The ocean still reached the horizon
  on the captured views. The defect is a band and broken surface
  shading, not a missing far mesh.
- **Likely cause.** Same family as NW05: Water Zone edge, far-mesh
  join, Water Info resolution, and default water LOD. This
  investigation did not enlarge the zone or raise Water Info, and
  did not implement a fix.

Captures:

- `MyProject/Saved/WaterLab_v086VanillaWater/play_capture/HorizonEast.png`
- `HorizonWest.png`, `HorizonSouth.png`, `HorizonHigh.png`,
  `DistantHorizon.png`, `Low.png`, `Gameplay.png`

## 6. How the water behaves on beaches

Standard Water Info clipping does keep most of the island dry.
That is different from the custom lagoon, which still rendered
through land unless a later experiment clipped it. The native
result is still not a clean beach.

- **Gentle south beach.** Water meets sand with a pale edge.
  Foreground shallows show sand through the waves, so coverage
  looks patchy. See `BeachGentle.png` and `BeachGentle_later.png`.
- **Curved beach.** The contact line follows the curve. Foam is
  thin and a bit hard. See `BeachCurved.png`.
- **Rocky / east headland.** The lab uses one sand landscape
  material, so the raised east coast is irregular sand rather
  than a rock shader. Water meets the slope. See `RockShore.png`.
- **Steep north coast.** Water meets a steep sand wall with a
  fairly clean line. See `SteepCoast.png`.
- **Narrow inlet.** The river brush carved a straight slot.
  Water sits in rectangular pools rather than a natural channel.
  See `InletClose.png` and `Overhead.png`.
- **Lake shoreline.** Contained cyan water against a steep bowl.
  The right-hand edge is blocky. See `LakeClose.png`.

Also visible from Overhead: jagged coastal notches, extra inland
water, and a circular brush falloff around the island. Native
Water did not reproduce the custom beach-sheet or wash problems,
and it also did not produce a stable, game-ready shoreline.

No shoreline fix was attempted.

## 7. How the underwater experience looks

Native underwater rendering works with the default post-process
material. No custom underwater pass was added.

- Camera entering water: `Underwater.png` at
  `(-7000, -15000, -240)` shows the default blue fog and the
  surface from below, including wave distortion.
- Looking up: `UnderwaterUp.png` is mostly flat blue with a sun
  disc. Surface detail is weak from that angle.
- Colour and visibility: short-range blue fog, darker toward the
  lower frame. The seabed is not a detailed underwater scene.
- Surface from below: readable as a refractive lid, with a darker
  distant band.
- Transition: Play cameras placed below z = 0 received the
  underwater state. A dedicated surface-crossing capture was not
  recorded as a separate still.

The default underwater look is usable as an engine feature and
still looks like the stock Water plugin.

## 8. How native buoyancy performs

`BP_VanillaFloat` uses native `UBuoyancyComponent`, four pontoons
at (±30, ±30, -20) cm, radius 28 cm, coefficient 0.1, damp 1000,
mass 40 kg. No custom buoyancy was added. The Water plugin has no
ready boat example that could be dropped in unchanged.

Editor Simulate probe,
`MyProject/Saved/WaterLab_v086VanillaWater/buoyancy_probe.csv`:

- Both crates fell from their spawn heights.
- Ocean crate crossed z = 0 at 4.40 s and reached z = -604 cm by
  18.07 s, then rolled and drifted.
- Lake crate crossed z = 0 at 4.74 s and settled near the lake
  floor, about z = -436 cm.

Play captures from `BuoyancyOcean` at 10, 14, 18 and 22 s do not
show a crate resting on the surface. `BuoyancyOcean_t22.png` shows
faint dark shapes under the water. `BuoyancyLake.png` shows the
lake with no crate on the surface. One earlier Play frame did show
a dark crate near the south shore; later frames from the same
camera did not.

On this minimal setup, native buoyancy did not keep the test
object floating at rest, and wave-following could not be judged
because the crate did not stay at the surface. The coefficients
were left at the component defaults. No production boat was built.

## 9. Performance measurements

Machine: AMD Ryzen 7 7700X, NVIDIA GeForce RTX 4080, Windows 11.
Play: 1920x1080, DX12 SM6, offscreen, Gameplay camera
`(-18000, -19000, 1600)`, default factory Water Zone, WaterLab
custom plugins disabled.

CSV:
`MyProject/Saved/WaterLab_v086VanillaWater/play/UserDir/Saved/Profiling/CSV/Profile(20261226_122559).csv`

720 frames were requested. The 20 s benchmark wrote 431 frames.
The first 60 were skipped, leaving 371 frames.

| Metric | Median | p95 | Notes |
| --- | ---: | ---: | --- |
| Frame time | 5.475 ms | 6.153 ms | Max 8.314 ms |
| GPU time | 5.145 ms | 5.415 ms | |
| Game thread | 1.601 ms | 2.053 ms | |
| Render thread | 5.476 ms | 6.107 ms | |
| Physical memory | 3097.5 MB | 3104.2 MB | |
| GPU local memory | 2480.8 MB | 2480.9 MB | |
| Single Layer Water GPU | 1.161 ms | 1.387 ms | Depth prepass 0.151 ms |
| Draw calls | 225 | 334 | |

These numbers belong to this isolated 512 m zone and this
Gameplay camera. Older WaterLab or NW measurements used different
maps, zone sizes and capture conditions, so they are not a
same-session comparison.

## 10. Limitations and recommended next steps

Limitations:

- One sand landscape material; no rock, vegetation or boat art.
- Factory Water Zone 512 m / Water Info 1024, not a world-scale
  ocean.
- SceneCapture and early HighResShot were not valid water
  captures. The review stills are live Play window captures after
  Water Info was ready.
- Buoyancy was tested with one default crate setup only.
- No style variants were rendered. The baseline stayed untouched.

Recommended next steps, after review:

1. Decide whether native Water is a candidate surface, a query
   backend, or only a reference.
2. If native Water stays in consideration, the smallest follow-up
   is an isolated material-instance experiment that changes only
   exposed instance parameters. Do not edit the parent graphs in
   that first follow-up.
3. Treat horizon, Water Info resolution and zone size as a
   separate investigation. Do not hide the current artifacts.
4. If native buoyancy is reconsidered, first confirm overlap,
   pontoon volume and mass on a default engine setup before any
   boat work.
5. Keep v07Terrain as the preferred visual reference until a
   reviewed decision says otherwise.

Do not promote this map.

## 11. Exact reproduction settings

Map: `/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater`

Builder: `MyProject/Tools/WaterLab/build_vanilla_water.py`

Play captures:
`MyProject/Tools/WaterLab/capture_vanilla_play.ps1`

Performance:
`MyProject/Tools/WaterLab/run_vanilla_water.ps1 -Mode Play`

Dumps:

- `MyProject/Saved/WaterLab_v086VanillaWater/dump.txt`
- `extents.txt`, `waves.txt`, `cameras.txt`
- `buoyancy_setup.txt`, `buoyancy_probe.csv`
- `play_summary.json`

Default ocean / lake Gerstner assets, dumped from the engine:

| Parameter | Ocean | Lake |
| --- | ---: | ---: |
| NumWaves | 16 | 16 |
| Min / max wavelength | 521 / 6000 | 521 / 6000 |
| Min / max amplitude | 4 / 80 | 4 / 80 |
| Small / large steepness | 0.1 / 0.2 | 0.4 / 0.2 |
| Max wave height | 508.125 cm | 508.125 cm |

Default ocean material instance, unchanged:

- Water Albedo `(0.85, 0.85, 0.85, 0.5)`
- Absorption `(10, 150, 350, 8)`
- Scattering `(1, 1, 1, 0.5)`
- Roughness 0.02, Specular 0.225, Refraction 1.15
- Enable Ocean Foam True, Enable Waves True
- Lake: Enable Ocean Foam False, Enable Waves True
- River: Enable River True, Enable Waves False

Cameras are listed in `cameras.txt`. Gameplay is the saved Play
camera.

## 12. Water fidelity and visual-style capabilities

The baseline materials and wave assets were inspected and left
unchanged. No style variant was rendered.

### Available visual controls

These are already exposed on the default Water material instances
or on the default wave assets. Changing them is normal asset
configuration. Editing the parent graphs is material work.

**Colour, depth, transparency**

- `Water Albedo`, `Scattering`, `Absorption`
- Depth-related refraction: `Depth for Min Refraction`,
  `Refraction`, `Refraction Far`
- Shallow masking: `Water Depth to Mask Waves`,
  `Water Opacity Mask Offset`

**Reflections and refraction**

- `Water Roughness`, `Water Specular`
- Fresnel roughness, specular and exponent
- Anisotropy, refraction downsample

**Waves**

- Wave asset: count, wavelength, amplitude, falloff, wind angle,
  spread, steepness, seed
- Material: `Enable Waves`, near/far normal scales and strengths,
  distant normal offset and length

**Foam and shoreline**

- `Enable Ocean Foam`, foam opacity, roughness, contrast, scale
- Depth foam thresholds
- River flow and foam scalars when `Enable River` is on

**Underwater**

- Default post-process material parameters include absorption,
  fog colours, max depth, wetness and band controls
- Water Body underwater blend radius and blend weight

**Distance**

- Water Zone extent and Water Info resolution
- Mesh tile, tessellation, LOD scale
- Far mesh extent and `Water_FarMesh`
- Distant normal scale and strength

Custom rendering would be required for a different wave model, a
different shoreline solver, a non-Single-Layer water path, or a
rewritten underwater pass.

### Fidelity ranges

**Simplified / stylised.** Partly reachable without replacing the
system: lower wave amplitude, fewer waves, higher roughness, less
foam, flatter normals, stronger or simpler albedo. The default
materials still use Single Layer Water, Water Info clipping and
the plugin lighting model, so the result would remain a simplified
UE Water look rather than the v07Terrain lagoon.

**Semi-realistic.** This is the stock target. The current baseline
already sits here: Gerstner waves, depth colour, foam, refraction
and underwater fog.

**Realistic.** The same system can be pushed with more wave
detail, stronger absorption and the existing underwater and
reflection features. Photoreal surf, swash, and a authored art
style would still need material or shoreline work beyond instance
tweaks.

### What normal configuration can and cannot do

Lower visual fidelity can be approached through wave-asset and
material-instance parameters. It cannot, by itself, remove the
plugin shoreline, the Water Info coast, or the far-mesh horizon
join.

Performance: fewer waves and lower Water Info resolution reduce
cost. Larger zones and higher Water Info resolution increase
memory, as NW05 already recorded. This baseline did not measure
those variants.

Smallest proposed follow-up, not done here: duplicate the default
ocean, lake and river material instances onto an isolated map and
change only exposed instance parameters and wave-asset values.
Leave the parent graphs, renderer settings and this vanilla map
untouched.

## Screenshots

Live Play captures, after Water Info was ready:

`MyProject/Saved/WaterLab_v086VanillaWater/play_capture/`

- `Gameplay.png`, `Low.png`, `Overhead.png`
- `HorizonSouth.png`, `HorizonEast.png`, `HorizonNorth.png`,
  `HorizonWest.png`, `HorizonHigh.png`, `DistantHorizon.png`
- `BeachGentle.png`, `BeachGentle_later.png`, `BeachCurved.png`
- `RockShore.png`, `SteepCoast.png`, `InletClose.png`,
  `LakeClose.png`
- `Underwater.png`, `UnderwaterUp.png`
- `BuoyancyOcean_t10.png` through `BuoyancyOcean_t22.png`,
  `BuoyancyLake.png`

## Stopping point

This is a vanilla baseline for review. The water was not
customised. Artifacts were not fixed. The custom lagoon was not
introduced. The map was not promoted. The protected maps were not
modified.
