# WaterLab v08.7 — Native UE Water shoreline and buoyancy review

Date: 2026-12-26.

This is an isolated review of Unreal Engine 5.9 native Water as a
possible foundation for Little Boat Game. It continues the v08.6
vanilla baseline. The work uses standard Water Body, Water Zone,
Water Info, landscape and `UBuoyancyComponent` configuration. It
does not replace water materials, build custom shoreline shaders,
or introduce the v08.5 hybrid adapter.

Open `/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview`.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
Useful comparisons remain
`/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach`,
`/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary`,
`/Game/WaterLab_v085HybridWater/L_WaterLab_v085HybridWater`
and
`/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater`.

Those protected maps were not modified. SHA-256 hashes after
build, diagnosis, capture, Play and documentation match the
pre-work baselines in
`MyProject/Saved/WaterLab_v087NativeWaterReview/`.

Horizon artifacts from v08.6 remain a known limitation. This
review did not investigate or fix Water Zone joins, far-mesh LOD,
horizon striping or distant specular discontinuities.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V086_VANILLA_WATER.md`
- `docs/WATERLAB_V085_HYBRID_WATER.md`

Then inspected the v08.6 map, Water Body and Water Info setup,
landscape, buoyancy actors, and the UE 5.9 Water plugin at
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
- `WaterLab_v083ShallowWaves` and `WaterLab_v08LivingCoast` still
  exist on disk. They are outside this protect list.
- Water Zone C++ defaults are extent 51200 cm and Water Info 512.
  The editor factory uses Water Info 1024.
- `MyProject.uproject` enables Water. The Experimental Buoyancy
  plugin is not listed, but Play still mounted `Engine plugin
  Buoyancy`. Native pontoon buoyancy used here is
  `UBuoyancyComponent` from the Water plugin.
- The v08.6 dump recorded ocean `Enable Ocean Foam` as False,
  while the v08.6 report recorded True. This review left the
  default materials unchanged and did not reopen that material
  question.

Implemented on the live custom water, confirmed from earlier labs:

- One analytical Gerstner lagoon on v07Terrain, with later isolated
  shoreline, boundary and hybrid experiments.
- Native Water plugin enabled. No project C++ boat module.

Experimental, isolated here:

- Native Water shoreline configuration on a dedicated island.
- Native `UBuoyancyComponent` on a simple scaled hull.

Planned, not started here:

- Custom water materials, custom shoreline simulation, production
  boats, horizon repair, and promotion of this map.

## What was built

Isolated content:

- `/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview`
- `/Game/WaterLab_v087NativeWaterReview/M_Island` — sand-coloured
  landscape material only. It is not a water material.
- `/Game/WaterLab_v087NativeWaterReview/BP_NativeTestBoat` — scaled
  cube hull with native `UBuoyancyComponent` and eight pontoons.

The island is a 504 m landscape with a long south beach, a curved
south-west shelf, an irregular east headland, a winding south
inlet, a sheltered lake and a steep north coast. The ocean spline
is a 32-point coast. The lake is a 16-point bowl. The river spline
runs through the inlet.

Default engine water materials, Gerstner wave assets and the
underwater post-process were left unchanged. Global renderer
settings were not changed.

Two WaterBrushManager actors are present after the editor build.
They fail to load in `-game` because WaterEditor is editor-only.
The carved landscape is already baked into the map.

## Native functionality and experimental changes

Native, left as engine Water:

- Ocean, lake and river bodies, Water Zone, Water Info, landscape
  brushes, default materials, default waves and default underwater
  post-process.
- `UBuoyancyComponent` overlap registration, water queries and
  pontoon forces.

Normal configuration used on this isolated map:

- Spline placement, Water Info 2048, curve ramp widths, river
  `AffectsLandscape`, and `CollisionHeightOffset`.
- Boat collision, mass, pontoons, damping and spawn height.

Lab-only, not a game architecture change:

- The review island heightmap and `M_Island`.
- `BP_NativeTestBoat` as a buoyancy probe, not a production boat.
- Capture, dump and probe scripts under
  `MyProject/Tools/WaterLab/`.

No custom water material, custom buoyancy force, or v08.5 hybrid
adapter was added.

## 1. Shoreline findings

Standard Water Info clipping still keeps most of the island dry.
The native shoreline is readable from gameplay height. It is still
not a clean beach.

### A. Gentle sandy beach

`BeachGentle.png` and `BeachGentle_later.png` look north from the
south waterline. The foreground shows pale shallow water meeting
sand, and the later frame shows the shallow surface moving. Sand
stays visible through the shallows. The contact is a thin pale
band. The camera then looks inland across a long dry shelf toward
the inlet, so the gentle beach reads as a wide carved terrace
rather than a soft swash zone.

### B. Curved beach

`BeachCurved.png` shows water in the foreground and a curved sand
bank beyond. The bank is steep and stepped. Water follows the
curve at the base. Water Info still leaves a hard, slightly
jagged contact. The curved shelf did not become a gentle cove
under the tested ramp widths.

### C. Rocky coastline

The lab still uses one sand landscape material. The east headland
is irregular sand, not rock. `RockShore.png` shows water meeting
that slope with a pale shallow edge. Native clipping follows the
irregular height. There is no rock-specific shoreline.

### D. Narrow inlet

Turning the river landscape brush off kept the sculpted inlet
instead of the v08.6 rectangular river slot. `Overhead.png` now
shows a winding cyan channel. `InletClose.png` and
`InletOcean.png` show continuous water through that channel, with
steep sand walls and jagged Water Info edges. The river workflow
is the better native tool for a narrow inlet. The ocean workflow
alone does not cut a readable channel. The remaining inlet is a
trench, not an attractive creek.

The inlet test boat floated in the channel, then native river
forces carried it out of the water onto the sand. See
`BoatInlet.png` and `InletClose_later.png`.

### E. Sheltered lake

`LakeClose.png` and `LakeClose_later.png` show a contained cyan
lake. The lake boat floats. The shoreline is still a steep bowl
with blocky Water Info edges. Lake waves remain visible and are
not a quiet sheltered surface. Default lake Gerstner settings
still use the same broad amplitude range as the ocean.

### Overhead and gameplay

`Overhead.png` still shows jagged coastal notches, a circular
brush falloff, and an inland cyan leak on the west side of the
island. `Gameplay.png` shows the default ocean, the island, a
small floating boat, and the deferred pale horizon band.

## 2. Native settings that improved the result

Each change was applied only on this isolated map. Effects were
judged from dumps, Simulate probes and later Play captures.

| Adjustment | Effect |
| --- | --- |
| Water Info 1024 → 2048 | Coast texels are finer. Overhead edges remain jagged. |
| Ocean `CurveRampWidth` 8000 → 10000 | Beach banks stayed steep. No soft swash appeared. |
| Lake `CurveRampWidth` 2000 → 2800 | Lake remained a steep contained bowl. |
| River `AffectsLandscape` True → False | Inlet kept the sculpted channel. The rectangular river carve went away. |
| River ramp 512 → 1800, depth 256 → 180 | Channel water stayed continuous. Walls stayed steep. |
| `CollisionHeightOffset` 0 → 400, later 180 | Collision volume rose above the water plane so a floating hull can stay overlapped. Spawn must start above that volume. |
| Camera re-aim | Close cameras now see waterlines. Some still look inland across the island. |

Water Info 2048 and the river landscape-brush switch were the
useful shoreline changes. Wider ramps did not produce a gentle
native beach.

## 3. Remaining beach and inlet limitations

- Ocean and lake landscape brushes still carve steep banks.
- Water Info clipping still produces jagged, blocky contacts.
- Inland water still leaks into a sculpted hollow.
- The inlet is continuous, and still a steep trench with hard
  edges.
- Lake waves still read as open-water chop.
- The east coast has no rock material, so native clipping of
  irregular sand is the only rock-coast evidence.
- Native configuration did not create moving swash, wet sand, or
  a soft depth-colour beach.

Smallest follow-up, if shoreline work continues: keep this map
isolated, leave parent water graphs unchanged, and test one
change at a time. The first useful native candidates are a
landscape that is already a gentle beach before the ocean brush
runs, and a river whose spline width matches the sculpted inlet
without a second carve. Custom shoreline shaders are a later
decision.

## 4. Buoyancy failure diagnosis from v08.6

The v08.6 map was loaded read-only and was not saved.

The default crate used `UBuoyancyComponent` with four pontoons,
radius 28 cm, coefficient 0.1, damp 1000 and mass 40 kg. The mesh
was `BlockAll` / WorldStatic and did not generate overlaps in the
editor. Water collision is QueryOnly and overlaps PhysicsBody.

Findings:

1. Physics was simulating. The crate fell under gravity.
2. Water Body overlap never registered. Pontoon water height
   stayed at -10000. The crate passed through z = 0.
3. After a runtime PhysicsBody + overlap probe, overlap and water
   queries worked. The crate still sank.
4. Turning the async buoyancy path off produced the same sink.
5. Coefficient 0.1 with four 28 cm pontoons cannot support 40 kg
   even when fully submerged. Recorded force was about 36781
   against weight 39200.

The v08.6 sink had two causes: overlap never registered on the
default WorldStatic crate, and the default coefficient and
pontoon volume were too small even after queries started.
Simulate and later Play frames agreed: the crate did not remain
on the surface.

Evidence:

- `MyProject/Saved/WaterLab_v087NativeWaterReview/v086_buoyancy_diag.txt`
- `v086_buoyancy_diag.csv`
- `v086_buoyancy_collision_probe.csv`
- `v086_buoyancy_async_off.csv`

## 5. Successful buoyancy configuration

Native buoyancy can float a simple hull when overlap, pontoon
placement and force are all set.

`BP_NativeTestBoat`:

- Cube scaled to `(4.0, 1.4, 0.5)`, about 4.0 m x 1.4 m x 0.5 m.
- Mass 80 kg. PhysicsBody. Query and physics. Overlap events on.
- Eight pontoons. Actor scale transforms pontoon local offsets,
  so the authored offsets are `(±40, ±36/40, -24/-26)`. World
  stations sit inside the hull at about `(±160, ±50, -12)` cm.
- Radii 34 cm and 36 cm. Coefficient 1.4. Damp 800. Damp2 1.
- Linear damping 0.25. Angular damping 1.6.
- Spawn heights: ocean z = 230, lake z = 250, inlet z = 90, all
  above the current collision volumes.

A first pontoon pass used radii 22–24 cm and coefficient 1.2.
The inlet boat overlapped the river, queries worked, and fully
submerged pontoon forces summed to 61504 against weight 78400.
The hull sat on the channel floor. Raising radius and
coefficient produced a floating hull.

Ocean and lake boats spawned inside a raised collision volume
never received `BeginOverlap`. `UBuoyancyComponent` stays
inactive until `AWaterBody::NotifyActorBeginOverlap` calls
`EnteredWaterBody`. Spawning above the volume restored overlap
as the hull fell in.

### Tests

Editor Simulate,
`MyProject/Saved/WaterLab_v087NativeWaterReview/buoyancy_probe.csv`:

1. **Rest.** After the drop, ocean, lake and inlet boats stayed
   in water. Inlet rest height settled near z = 22 cm.
2. **Waves.** Ocean pontoon water height moved from about
   -109 cm to +87 cm. Boat Z followed those crests and troughs.
   Lake boat Z followed lake waves.
3. **Stability.** Pitch and roll stayed within about 10 degrees.
   The hulls heave with the default waves. That heave is wave
   following, not a capsize.
4. **Ocean movement.** A physics impulse moved the ocean boat
   about 10 m toward shore. It remained floating.
   `boat_motion_probe.csv`.
5. **Shallows.** The ocean boat placed at `(-2000, -14800)`
   floated at z ≈ 18–25 cm. Local wave height fell to about
   ±2 cm. `boat_shallows_probe.csv`.
6. **Inlet.** The inlet boat floated and drifted with native
   river forces toward the mouth. In Play it left the channel
   and grounded on the sand.

Play captures `BoatOcean.png` and `BoatOcean_later.png` show the
ocean hull partly submerged, with the waterline changing between
frames. `LakeClose.png` shows the lake hull floating.

This is a basic floating response. It is not production boat
handling.

## 6. Underwater validation

The default underwater post-process was left untouched.

- `Underwater.png` at z = -260 cm shows the default blue fog and
  the surface from below, with wave distortion.
- `UnderwaterUp.png` looks up through the same fog and shows the
  sun disc.
- `SurfaceCross.png` at z = 40 cm sits on the surface transition
  and shows the underside of the waves above a darker submerged
  field.
- Camera entry and exit still switch the native underwater state.
  Shoreline and buoyancy changes did not replace that pass.

The default underwater look remains the stock Water plugin.

## 7. Water fidelity

No material instance or parent graph was edited. The default
ocean remains a bright Single Layer Water surface with Gerstner
waves, depth colour, foam and refraction.

Normal parameters that can still change the look, without
replacing the material, remain the v08.6 list: albedo,
scattering, absorption, roughness, foam, wave amplitude and
count, Water Info resolution, and Water Zone extent. A simpler
or softer style would start as an isolated material-instance
experiment. That experiment was not run here.

## 8. Performance measurements

Machine: AMD Ryzen 7 7700X, NVIDIA GeForce RTX 4080, Windows 11.
Play: 1920x1080, DX12 SM6, offscreen, Gameplay camera
`(-17000, -18500, 1400)`, WaterLab custom plugins disabled.

With three buoyancy boats:
`MyProject/Saved/WaterLab_v087NativeWaterReview/play_with_boats.csv`

Without those boats:
`MyProject/Saved/WaterLab_v087NativeWaterReview/play_without_boats.csv`

The first 60 frames were skipped.

| Metric | With boats, median | With boats, p95 | Without boats, median | Without boats, p95 |
| --- | ---: | ---: | ---: | ---: |
| Frame time | 5.506 ms | 6.302 ms | 5.343 ms | 6.261 ms |
| GPU time | 5.149 ms | 5.388 ms | 5.015 ms | 5.159 ms |
| Game thread | 2.118 ms | 3.093 ms | 1.533 ms | 2.274 ms |
| Render thread | 5.506 ms | 6.275 ms | 5.340 ms | 6.198 ms |
| Physical memory | 3135.1 MB | 3140.2 MB | 3111.2 MB | 3116.5 MB |
| GPU local memory | 2498.5 MB | 2498.6 MB | 2489.4 MB | 2489.5 MB |
| Single Layer Water GPU | 1.114 ms | 1.145 ms | 1.065 ms | 1.092 ms |

The three boats add about 0.16 ms median frame time and 0.59 ms
median game-thread time on this map. Water Info 2048 is part of
the shoreline setup, so these numbers are not a same-settings
repeat of the v08.6 1024 baseline.

## 9. Screenshots and captures

Live Play captures, after Water Info was ready:

`MyProject/Saved/WaterLab_v087NativeWaterReview/play_capture/`

- `Gameplay.png`, `Overhead.png`
- `BeachGentle.png`, `BeachGentle_later.png`, `BeachCurved.png`
- `RockShore.png`, `SteepCoast.png`
- `InletClose.png`, `InletClose_later.png`, `InletOcean.png`
- `LakeClose.png`, `LakeClose_later.png`
- `Underwater.png`, `UnderwaterUp.png`, `SurfaceCross.png`
- `BoatOcean.png`, `BoatOcean_later.png`, `BoatShallow.png`,
  `BoatInlet.png`, `BoatLake.png`

Dumps and probes:

- `dump.txt`, `native_collision_dump.txt`
- `shoreline_adjustments.txt`
- `buoyancy_probe.csv`, `boat_motion_probe.csv`,
  `boat_shallows_probe.csv`
- `native_buoyancy_diag.txt`, `native_buoyancy_diag.csv`

## 10. Recommended next steps

1. Review whether native Water should become the foundation, a
   query backend, or only a reference. This map is not promoted.
2. Native buoyancy is usable for a basic floating hull after
   overlap, pontoon scale, force and spawn height are set. Inlet
   containment still needs a river or collision setup that keeps
   the hull in the channel.
3. Native shoreline configuration improved the inlet carve and
   Water Info density. Gentle beaches, curved shelves and lake
   edges remain steep or jagged. The smallest shoreline follow-up
   is a landscape that is already gentle before the ocean brush
   runs.
4. If native Water stays in consideration, the next visual
   experiment can change only exposed material-instance and wave
   parameters on an isolated copy. Do not edit parent graphs in
   that first follow-up.
5. Keep horizon repair as a separate investigation.
6. Keep v07Terrain as the preferred visual reference until a
   reviewed decision says otherwise.

Do not promote this map.

## Exact reproduction settings

Map: `/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview`

Builder: `MyProject/Tools/WaterLab/build_native_water_review.py`

Shoreline pass: `adjust_native_shoreline.py`

Boat pass: `adjust_native_boat.py`

Play captures: `capture_native_play.ps1`

Performance: `run_native_water_review.ps1 -Mode Play`

## Stopping point

This is a shoreline and buoyancy review. Water materials were not
customised. Horizon artifacts were not fixed. Custom shoreline
simulation was not added. Production boats were not built. The
map was not promoted. The protected maps were not modified.
