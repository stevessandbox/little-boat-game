# WaterLab v08.3 — Shallow-Water Wave Behaviour Investigation

Date: 2026-12-26.

This is an isolated investigation of how the existing Gerstner
lagoon behaves as it approaches and covers shallow sloping beaches.
It does not promote a shoreline system, change v08.1, or replace
the preferred live water reference.

Open `/Game/WaterLab_v083ShallowWaves/L_WaterLab_v083ShallowWaves`.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
v08 remains the comparison baseline. v08.1 remains the simplified
beach prototype under review.

`L_WaterLab_v07Terrain`, `L_WaterLab_v08LivingCoast` and
`L_WaterLab_v081SimpleBeach` were not modified. SHA-256 hashes
after build, material rebuild, capture, Play and documentation
match the pre-work baselines in
`MyProject/Saved/WaterLab_v083ShallowWaves/WaterLab_v07Terrain_hashes_before.txt`,
`WaterLab_v08LivingCoast_hashes_before.txt` and
`WaterLab_v081SimpleBeach_hashes_before.txt`.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V08_LIVING_COAST.md`
- `docs/WATERLAB_V081_SIMPLE_BEACH.md`
- `docs/WATERLAB_V082_BEACH_DIAGNOSTICS.md`

Then inspected the live v08.1 map, water material, rock contact
material, terrain geometry and `WaterLabLagoon` runtime.

### Documentation and code discrepancies

These were recorded before the isolated experiments:

- `docs/ENGINEERING_NOTES.md` still lists retired maps
  `WaterLab_v08Beach` and `WaterLab_v09Swash` in the historical
  ownership record. Those packages are not in the working tree.
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
  `/Game/WaterLab_v08Beach/L_WaterLab_v08Beach` and
  `/Game/WaterLab_v09Swash/L_WaterLab_v09Swash`.
- `MyProject/Tools/WaterLab/README.md` still describes v07 contact
  scalars as the operational shoreline controls. v08.1 sand uses
  `M_Coast` and has no sand contact material.
- `docs/WATER_EXPERIMENT_HISTORY.md` recorded v08 and v08.1. It did
  not record the v08.2 residual-beach diagnostics.
- `docs/ENGINEERING_NOTES.md` already states that spatial amplitude
  was not implemented because it needs matching CPU/GPU
  derivatives, inversion and boat queries. That remains true of
  live v08.1.
- Native UE 5.9 Water lives in `Engine/Plugins/Experimental/Water`.
  The lagoon does not use that plugin.

Implemented on live v08.1, confirmed from the map, generator and
plugin source:

- One analytical Gerstner lagoon, four waves, Single Layer Water.
- Horizontal ratio 1.30 and `WaveVariation = 0.55`.
- XYZ displacement of a 100 m, 25 cm water grid, including under
  land. Opaque terrain clips fragments whose displaced water Z is
  below the shelf.
- Single Layer Water colours the remaining optical path. That
  shading uses depth. It does not change wave height.
- Rock contact on `MI_ContactRock`. Sand uses `M_Coast`.
- `SampleWaterSurface` inverts the same packed waves used by
  rendering, once `WaterMID` exists.

Documented or discussed, but not implemented on v08.1:

- Depth-based wave attenuation, shoaling, refraction or heading
  change near shore.
- A thin advancing beach sheet, backwash simulation, persistent
  wetness or a separate shoreline mesh.

## Existing wave attenuation

The live v08.1 Gerstner system does not attenuate with water depth.

Confirmed from `ALagoonSurface`, `M_Water` and the packed-wave
publication path:

- Amplitude does not change with rest depth or scene depth.
- Displacement is not faded vertically or horizontally near shore.
- Wave steepness does not change in shallow water, except for the
  existing global no-fold limit on horizontal ratio.
- Wave direction does not turn toward the shore. `WaveVariation`
  adds a slow shared heading drift. That drift is not a depth
  response.
- The water material uses depth for colour through Single Layer
  Water. Geometry is independent of that shading.
- Rendering and `SampleWaterSurface` share the same unattenuated
  packed waves. There is no separate visual-only displacement on
  v08.1.

Native versus custom:

- The four-wave Gerstner evaluation, inverse solve and Single Layer
  Water shading are the existing WaterLab lagoon, not the UE Water
  plugin.
- Native UE Gerstner shore damping exists only on Water bodies.
  `GetWaveAttenuationFactor` returns
  `1 - exp(-max(depth, 0) / (TargetWaveMaskDepth / 2))`.
  Default `TargetWaveMaskDepth` is 2048 cm. CPU and GPU use the
  same factor, and the factor scales the native wave offset.
- That native path is Experimental, belongs to Water bodies, and
  is not a drop-in for this lagoon. No plugin was added.

The existing system does not provide shallow-water breaking or
run-up. Beach coverage on v08.1 is the unattenuated Gerstner
surface crossing the 0.09 shelf, as recorded in v08.2.

## Isolation

Created `/Game/WaterLab_v083ShallowWaves/` with a dedicated map,
water material, rock contact material, height texture and water
grids. Shoal scalars on `ALagoonSurface` default to 0, so v07, v08
and v08.1 keep the original unattenuated solve.

The first isolated water material sampled `T_ShelfHeight` in the
vertex shader. Commandlet captures of experiments A–E were then
pixel-identical. A debug material using the same sample showed the
correct height field, and forcing rest height to 0 flattened the
water. The Single Layer Water displacement path was not consuming
that texture sample. The isolated water grids therefore store
16-bit rest height in vertex RG. Rock contact still samples
`T_ShelfHeight` in the pixel shader.

Rest depth is `max(-TerrainZ, 0)`. The fade is a smoothstep over
`ShoalDepthCm = 100`.

The first isolated water graph scaled height by the vertical
factor and scaled the Gerstner orbit by the horizontal factor
only. `SampleWaterSurface` and the rock inverse solve already
scaled the orbit by vertical times horizontal, because Gerstner
orbit length is proportional to amplitude. That mismatch was
corrected in the isolated water material before the captures
reported here. After the correction, amplitude fade scales both
height and the orbit derived from that amplitude. Horizontal
shoal remains an extra orbit scale.

Combined D uses vertical 0.85 and horizontal 0.70.

## Experiment results

Matching cameras, lighting and wave times. Stills at t = 0.00,
1.00, 1.50 and 2.50 s. Motion from 0.00 to 3.00 s at 0.25 s steps.
The requested Overview comparison uses the existing `Overhead`
camera.

Pixel mean absolute difference versus baseline A, BeachClose
t = 1.50:

| Experiment | Mean | Max |
| --- | --- | --- |
| B vertical | 2.90 | 54 |
| C horizontal | 0.53 | 23 |
| D combined | 2.54 | 49 |
| E run-up visual | 2.33 | 15 |

### A. Existing behaviour

Baseline uses the current v08.1 wave settings. Offshore water
keeps the rolling Gerstner character. On the gentle beach the
surface still climbs and retreats across the sand. At t = 1.50 s
the inverse height at x = -4 m, y = -28 m is +7.63 cm over terrain
at -1.30 cm. Motion from 0.00 to 3.00 s shows the waterline
advancing and retreating. At t = 2.50 s the BeachClose waterline
is still a moving, vertically pronounced edge.

This is the reference for B–E.

### B. Depth-based amplitude attenuation

Vertical shoal 1.0 over 100 cm rest depth flattens the beach
water. At the same beach sample the vertical factor is 0.0005 and
the inverse height is +0.005 cm. Offshore at x = -22 m the height
stays -18.90 cm, identical to A.

BeachClose and BeachOverhead show a smoother, lower waterline and
less inland coverage. Motion from 0.00 to 3.00 s shows much less
run-up than A. The waves become thinner because their height is
removed, not because a sheet continues inland.

This fade is too strong for the requested beach behaviour. On a
0.09 slope, 100 cm of rest depth is about 11 m of horizontal
approach, and amplitude reaches nearly zero at the rest
waterline.

### C. Depth-based horizontal displacement attenuation

Horizontal shoal 1.0 keeps full vertical height. BeachClose
t = 1.50 differs from A by only 0.53 mean pixels. At t = 2.50 s
the beach still carries the offshore wave character and a similar
run-up edge. Inverse height at the beach sample is +9.75 cm. That
height differs from A because the inverse solve changes when the
orbit is reduced, not because vertical amplitude was faded.

Reducing horizontal orbit alone does not stop the wave looking
like an ordinary offshore wave travelling over sand.

### D. Combined attenuation

Vertical 0.85 and horizontal 0.70 produce a BeachClose result
close to B. At t = 1.50 s the beach vertical factor is 0.15,
horizontal factor 0.30, and inverse height +1.45 cm. Combined
attenuation is dominated by the vertical fade. The extra
horizontal fade does not restore run-up or create a thin sheet.

### E. Beach run-up appearance

`RunupVisual` boosts transmitted light by up to 18 percent where
rest depth is below 45 cm. It does not change water height or
`SampleWaterSurface`. BeachClose t = 1.50 differs from A by 2.33
mean pixels, with a small max of 15. The shallow band is slightly
brighter. The waterline geometry stays the baseline Gerstner
intersection.

This is a visual-only experiment. It is independent of the
underlying water height. It does not produce an advancing sheet
or backwash.

## Inlet, rock and other shores

The 100 cm fade is driven by rest depth, so different terrain
already produces different responses.

- Gentle sandy beach: B and D strongly flatten coverage and
  reduce run-up. C and E stay close to A.
- Curved beach: B CurveShore t = 1.50 mean diff is 0.76. D is
  0.64. C stays closer to A at 0.10. The B waterline sits
  slightly lower along the curve.
- Steeper beach / cliff: the test bed has a northern cliff, not a
  second sandy beach with a steeper slope. SteepClose is a weak
  view of that cliff: mostly dark water and a strip of land.
  Mean diffs stay near 0. The steep-water sample at x = -1.2 m,
  y = 24.8 m is 235 cm deep, so the 100 cm fade leaves those
  waves at full amplitude.
- Rocky shoreline: RockWaterline B t = 1.50 mean diff is 5.37.
  The rock at x = -9.8 m, y = -26.4 m sits in about 58 cm rest
  depth, so B scales amplitude by 0.62. The rock mesh is
  unchanged. The surrounding water becomes calmer and paler, and
  more sand is visible. That is a readable shallow response, and
  it is stronger than a beach-only tweak.
- Narrow inlet: InletClose B t = 1.50 mean diff is 0.11. The
  channel sample at x = -10 m, y = 0.15 m is about 112 cm deep,
  so a 100 cm fade leaves inlet waves at full amplitude. The
  inlet stills remain visually the same as A. SceneCapture still
  darkens the inlet wall.
- Sheltered basin: LakeClose stills remain visually the same as
  A. The lake floor sample is about 144 cm deep. LakeClose
  t = 1.50 mean diffs of about 0.08 appear on B, C, D and E,
  including the visual-only E run, so that small number is
  capture noise rather than a lake-wave change.

The inlet and lake were not made worse in these captures. The
rocky shallows did change, because they are shallow. A later
tuning pass must treat rock shelves as a first-class shore, not
as leftover beach.

## Rendering and gameplay consistency

B, C and D change actual Gerstner height and displacement.
`SampleWaterSurface` uses the same rest-height grid, smoothstep
and vertical/horizontal factors as the corrected shader. The
Gerstner orbit is scaled by vertical factor times horizontal
factor in rendering, rock contact and the gameplay query.

Commandlets skip `WaterMID` creation, so editor queries cannot
call `SampleWaterSurface`. Play dumps at t = 1.50 s confirm the
runtime solve:

| Point | Play A height cm | Play D height cm | D vertical / horizontal |
| --- | --- | --- | --- |
| Offshore x=-22 m | -18.90 | -18.90 | 1.00 / 1.00 |
| Beach x=-4 m | 7.63 | 1.45 | 0.15 / 0.30 |
| Run-up x=-2 m | -19.44 | -2.47 | 0.15 / 0.30 |

Those Play D heights match the offline inverse solve. Offshore
heights match A. Boat queries therefore follow the same modified
model when shoal scalars are enabled.

E does not change `SampleWaterSurface`. It only scales transmitted
light. That distinction is visual-only.

## Native Unreal capabilities

UE 5.9 Water can damp Gerstner waves by water-body depth, with
matching CPU and GPU factors. That system expects Water bodies,
Water Info and the Experimental Water plugin. It does not drive
this lagoon, this terrain clip, or `SampleWaterSurface`.

A small extension of the existing wave model is the practical
path. The isolated experiment did that with default-off shoal
scalars, a rest-height field and matching inverse solves. It did
not add a plugin or a new framework.

## Performance

Same-session Play CSV, 1920×1080, 720 frames, skip first 60.
Play A is the isolated map with shoal off. Play D enables
combined shoal through `-ShoalV=0.85 -ShoalH=0.70`.

| Run | Frame median / p95 ms | GameThread median / max ms | GPU median / p95 ms | PhysicalUsedMB |
| --- | --- | --- | --- | --- |
| Play A | 4.882 / 6.001 | 1.623 / 3.841 | 4.413 / 5.235 | 3087 |
| Play D | 4.824 / 6.201 | 1.583 / 4.326 | 4.388 / 5.237 | 3067 |

Play D is not slower than Play A in this pair. Frame, GameThread
and GPU medians sit inside run-to-run noise. Single Layer Water
GPU median is 0.349 ms on A and 0.352 ms on D. GPU local memory
median is 2488 MB on both runs.

The extra work is the rest-height decode, smoothstep and
amplitude/orbit scale on the existing Gerstner vertices, plus
the same fade inside `SampleWaterSurface` and rock inverse
solves. No wetness grid, large render target or beach simulation
was added.

CSV files:

- `MyProject/Saved/WaterLab_v083ShallowWaves/play_a/UserDir/Saved/Profiling/CSV/Profile(20261226_085202).csv`
- `MyProject/Saved/WaterLab_v083ShallowWaves/play_d/UserDir/Saved/Profiling/CSV/Profile(20261226_085223).csv`

## Successful findings

- Live v08.1 Gerstner waves do not attenuate with depth.
- Native Water shore damping is Experimental and not usable as a
  lagoon drop-in.
- Vertical depth fade can remove the offshore character of waves
  on the gentle beach and keep offshore waves unchanged.
- Horizontal fade alone barely changes the beach look.
- Combined fade looks like the vertical fade.
- Inlet and lake interiors stay close to baseline at
  `ShoalDepthCm = 100`, because those waters are deeper than the
  fade distance.
- Rock shallows do change, because they are shallow.
- After the isolated shader correction, Play `SampleWaterSurface`
  matches the shoaled inverse heights, and rendering uses the
  same orbit scale as the query.
- E can tint shallow water without changing gameplay height.
- The isolated shoal path has no measurable Play cost in this
  comparison.

## Hypotheses, not yet shown

- A milder fade that keeps residual amplitude at the rest
  waterline might thin the beach waves without killing run-up.
- A residual amplitude floor, rather than a fade to zero, might
  leave a shallow sheet that still advances and retreats.
- Horizontal fade might matter more after vertical height is only
  partly reduced.
- Rest-depth fade cannot by itself create backwash. Backwash on
  this lagoon is still the Gerstner surface retreating.
- Vertex-colour rest height is an investigation workaround for
  Single Layer Water vertex sampling. A later production path
  would still need a reviewed CPU/GPU height source.

## Recommended next direction

Do not promote B, C, D or E into v08.1.

If the beach investigation continues, keep one Gerstner model for
rendering and `SampleWaterSurface`, and try a restrained vertical
fade that does not reach zero at the rest waterline. Judge that
fade on the gentle beach, the rock shelf, the inlet and the lake
together. Keep any thin-edge or brightness treatment visual-only
and documented as independent of water height.

Do not start a persistent shoreline simulation from these
results.

## Known limitations

- `ShoalDepthCm = 100` with a fade to nearly zero is too strong
  for the requested run-up.
- The experiments do not create a thin advancing sheet or a
  separate backwash.
- SceneCapture still darkens the inlet wall and the SteepClose
  water, as on earlier maps. SteepClose is a poor view of the
  cliff waterline.
- Commandlet `SampleWaterSurface` remains unavailable because
  `WaterMID` is not created. Play dumps were used instead.
- The first texture-sampled water material did not change
  commandlet captures. The reported stills use vertex-colour rest
  height.
- Rest depth is taken from the rest terrain, not from the
  displaced water surface. A crest can still cover sand after the
  rest-depth fade has reduced amplitude.
- No refraction, breaking foam or obstacle deflection was added.
- Capture times use the existing packed-wave publisher.
  `WaveVariation = 0.55` is included.
- The first isolated water graph scaled orbit by the horizontal
  factor only. The reported captures use the corrected graph that
  matches `SampleWaterSurface`.

## Captures and tools

Stills: `MyProject/Saved/WaterLab_v083ShallowWaves/{A_baseline,B_vertical,C_horizontal,D_combined,E_runup}/`

Motion: `MyProject/Saved/WaterLab_v083ShallowWaves/{A_baseline,B_vertical,C_horizontal,D_combined,E_runup}_motion/`

Queries: `MyProject/Saved/WaterLab_v083ShallowWaves/query_heights.json`,
`play_a_sample.json`, `play_d_sample.json`

Pixel diffs: `MyProject/Saved/WaterLab_v083ShallowWaves/pixel_diffs.json`

Tools:

- `MyProject/Tools/WaterLab/build_shallow_waves.py`
- `MyProject/Tools/WaterLab/capture_shallow_waves.py`
- `MyProject/Tools/WaterLab/query_shallow_waves.py`
- `MyProject/Tools/WaterLab/run_shallow_waves.ps1`

Stop for review. Do not promote any experiment into v08.1 or
another reference version. Do not build a beach fluid simulation
or a persistent shoreline system from this investigation.
