# WaterLab v08.4 — Terrain-Aware Water Boundary

Date: 2026-12-26.

This is an isolated investigation of whether the existing Gerstner
ocean can be clipped against the terrain so water only renders
where it should be visible. It keeps the v08.1 wave model. It does
not promote a shoreline system, change the reference maps, or
replace the preferred live water reference.

Open `/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary`.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
v08 remains the comparison baseline. v08.1 remains the simplified
beach prototype under review.

`L_WaterLab_v07Terrain`, `L_WaterLab_v08LivingCoast`,
`L_WaterLab_v081SimpleBeach` and `L_WaterLab_v083ShallowWaves`
were not modified. SHA-256 hashes after build, material rebuild,
capture, Play and documentation match the pre-work baselines in
`MyProject/Saved/WaterLab_v084TerrainBoundary/WaterLab_v07Terrain_hashes_before.txt`,
`WaterLab_v08LivingCoast_hashes_before.txt`,
`WaterLab_v081SimpleBeach_hashes_before.txt` and
`WaterLab_v083ShallowWaves_hashes_before.txt`.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V081_SIMPLE_BEACH.md`
- `docs/WATERLAB_V082_BEACH_DIAGNOSTICS.md`
- `docs/WATERLAB_V083_SHALLOW_WAVES.md`

Then inspected the live v08.1 and v08.3 maps, generators, water
graphs, materials and meshes.

### Documentation and code discrepancies

These were recorded before isolation:

- `docs/ENGINEERING_NOTES.md` still lists retired maps
  `WaterLab_v08Beach` and `WaterLab_v09Swash`. Those packages are
  not in the working tree.
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
  `/Game/WaterLab_v08Beach/L_WaterLab_v08Beach` and the retired
  swash maps.
- `MyProject/Tools/WaterLab/README.md` still describes v07 sand
  contact scalars as the live shoreline path. Live v08.1 has no
  `M_ContactSand`.
- v08.2, v08.3 and `ENGINEERING_NOTES.md` say opaque terrain
  already clips fragments whose displaced water Z sits below the
  shelf. The v08.4 brief says that clipping is unreliable. Live
  review cameras support the earlier notes for views from above
  the shelf: inland sand stays dry, and the remaining beach
  coverage is run-up where water Z is above terrain Z. Underside
  captures in this investigation show the brief is right for
  views from below the shelf.

Implemented on live v08.1, confirmed from the map and generators:

- One analytical Gerstner lagoon, four waves, Single Layer Water.
- `WaveVariation = 0.55` and horizontal ratio `1.30`.
- A 100 m, 25 cm water grid drawn across land as well as water.
- Opaque two-sided `M_Coast` terrain and rock contact materials.
- `SampleWaterSurface` rejects points outside the patch. It does
  not reject land.

Live v08.3 adds an isolated height texture and a default-off shoal
path. Commandlet captures showed that Single Layer Water did not
consume `T_ShelfHeight` in the displacement shader. Rock contact
still samples that texture in a Default Lit pixel shader.

## Isolation

Created `/Game/WaterLab_v084TerrainBoundary/` with a dedicated map,
coast material, rock contact material, water material, height
texture and meshes. The first water material was the unchanged
v08.1 opaque graph. The review prototype then rebuilt only the
isolated `M_Water` as Masked Single Layer Water with a terrain
opacity mask.

Shared materials, reference maps and global rendering settings
were left unchanged.

The requested Overview camera is the existing `Overhead` camera.

## Terrain representation

The generator is `terrain_lab.height(x, y)`. It is a procedural
shelf function in metres. The visible shelf is the baked 25 cm
`SM_Shelf` mesh sampled from that function. Rocks are separate
meshes and are not in the heightfield.

Available representations:

- Procedural `terrain_lab.height`. This is the source of the shelf.
- Baked mesh vertices. These are the visible shelf surface.
- Isolated `T_ShelfHeight`, 401×401, 16-bit grayscale, covering
  the 100 m patch. Decode is `Encoded * 1200 - 800` cm.
- Collision. `build_lab.bake()` disables collision on the shelf.
  Collision is not a rendering source.

The visible shelf is the mesh. On this 25 cm grid the mesh follows
the generator closely, especially on the 0.09 beach. The clip uses
the generator evaluated at the displaced water XY, because that
query stays correct after Gerstner horizontal motion and does not
depend on a texture sample.

## Clipping investigation

The intended rule is: if terrain is above the water surface, the
water should not render through that terrain.

### Option B — existing terrain depth

From the review cameras, opaque terrain already hides water whose
displaced Z is below the shelf. Inland sand stays dry. Hidden-water
BeachClose shows dry sand under the run-up band. Grazing views
keep inland sand dry while the waterline advances and retreats.

That depth test fails when the camera is under the shelf. With
clipping off, UnderBeach and UnderInlet show water covering the
underside of the land. Hidden-water captures of those views show
the dry underside. Depth occlusion is therefore camera-dependent.
Single Layer Water also does not use a depth pre-pass for masking.

### Option A — terrain-height comparison

Single Layer Water materials must be opaque or masked. Masked
opacity clipping was proven live: a hide-all mask removed the
water, and a `WorldPos.z >= 0` mask produced a hard displaced
intersection.

A height-texture comparison did not work on this Single Layer
Water material. Both a custom `SampleLevel` path and a
`TextureSampleParameter2D` path left the image unchanged.
`ClipBiasCm = -40` and a debug mask `TerrainZ < 0` also left the
run-up unchanged. The same texture is valid: the exported height
image shows the beach, inlet, lake and cliff. v08.3 already
recorded that Single Layer Water did not consume this texture.

The working clip evaluates the shelf function at Absolute World
Position after world-position offset. That XY is the displaced
Gerstner location. The pixel stays visible when
`WaterZ + ClipBiasCm >= TerrainZ`. `TerrainClip` defaults to 1.
`ClipBiasCm` defaults to 0, so run-up remains wherever the water
surface is above the sand.

A rest-grid or vertex-RG height would be wrong after horizontal
displacement. Inverse Gerstner mapping is unnecessary for this
clip, because the water pixel already has displaced XY.

### Option C — hybrid

The review prototype uses one shelf clip: the procedural height
mask. Terrain depth remains the ordinary occlusion path for rocks,
the boat and any shelf pixels the mask still draws. Rocks are
absent from the heightfield, so rock contact still depends on
depth. No second shelf mask was added.

## Gerstner horizontal displacement

Gerstner motion moves vertices in XY as well as Z. A comparison
against terrain height at the undeformed grid XY would test the
wrong shelf point. The clip therefore samples terrain at the
displaced world XY of the water pixel. World Position uses
Absolute World Position including material shader offsets, so the
query follows the displaced surface.

Horizontal ratio 1.30 makes that offset large enough to matter at
the waterline. The debug mask `TerrainZ < 0` moved the visible
waterline seaward to the rest shore, which is the expected result
when water over positive beach is discarded.

## Prototype result

The review material is Masked Single Layer Water. Waves, colour
and `SampleWaterSurface` stay on the v08.1 baseline. Wave
attenuation was not combined with this clip.

Probe evidence that the height clip is live:

- `ClipBiasCm = -40` removed the BeachClose and GrazingWaterline
  run-up. Water had to sit 40 cm above the shelf to remain.
- Debug `TerrainZ < 0` kept offshore water and removed coverage
  over positive land.
- Bias 0 kept the natural beach run-up.

From the review cameras, bias-0 clip stills match the opaque
baseline. Pixel mean absolute difference is 0.00 on BeachClose,
CloseShore, LakeClose and GrazingWaterline at t = 2.50. InletClose
and Overhead differ by a few shoreline pixels, mean below 0.01.
That match is expected: from above, depth already hid water below
the shelf, and the height clip keeps water that is above the sand.

The clip changes the underside views. With clipping on, UnderBeach
and UnderInlet match the hidden-water captures. With clipping off,
water remains visible under the land.

## Results by terrain type

Matching cameras and wave phases. Stills at t = 0.00, 1.50 and
2.50 s. Motion from 0.00 to 3.00 s at 0.25 s steps.

Captures:

- `MyProject/Saved/WaterLab_v084TerrainBoundary/baseline/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/clip/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/clipoff/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/clip_hidden/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/baseline_motion/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/clip_motion/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/probe/`
- `MyProject/Saved/WaterLab_v084TerrainBoundary/underside/`

### Gentle sandy beach

BeachClose and CloseShore keep a pale shallow band and run-up at
t = 2.50. At t = 0.00 the water has retreated and more sand is
dry. Hidden-water BeachClose shows dry sand under that coverage.
No detached shoreline sheet appeared.

### Curved beach

CurveShore keeps the curved waterline and the shallow colour
transition. Inland sand stays dry.

### Steep sandy terrain

This test bed has no steep sand face. The northern steep shore is
the rocky cliff. SteepClose and SteepContact stay dark in
SceneCapture, as they did on the opaque baseline. The water still
meets the cliff toe. Grazing and contact views show a hard
intersection rather than a painted patch.

### Rocky shoreline

RockWaterline keeps the rock volume in front of the water. The
heightfield does not include the rock mesh, so the rock boundary
is still depth occlusion. Water remains visible around the rock
where the shelf is below the surface.

### Narrow inlet

InletClose keeps water in the channel and dry banks above it.
The inlet rock remains a depth-tested obstacle. Underside
UnderInlet hides water under the bank when the clip is on.

### Sheltered lake

LakeClose and Overhead keep lake water inside the basin. The rim
stays dry. The low lake diagnostic camera looked across the basin
rather than under the rim; clip and clip-off matched on that view.

### Grazing waterline

GrazingWaterline at t = 0.00 and t = 2.50 shows retreat and
approach. Inland sand stays dry. The dark wedge on the right is
the two-sided shelf underside, confirmed by the hidden-water
capture.

## Remaining artifacts

- SceneCapture still darkens inlet, lake and steep banks. That
  lighting limit was already present on the opaque baseline.
- The shelf is a single two-sided surface. From below, the
  underside remains visible after the water is clipped.
- The clip uses the generator height. Mesh interpolation on the
  25 cm grid can differ from that function by a small amount on
  curved banks.
- Masked clipping is a hard cutoff. There is no foam or wet-sand
  treatment at the new mask edge.
- Rocks are outside the heightfield. A camera under a rock could
  still see water through that volume unless depth hides it.
- `SampleWaterSurface` still reports water under land. The clip
  is visual only.

No artificial detached shoreline sheets or painted patches were
seen on the review cameras.

## Performance and memory

Same-session Play CSV, 1920×1080, 720 frames, skip first 60.
The live map used the masked clip material.

| Run | Frame median / p95 ms | GameThread median / max ms | GPU median / p95 ms | PhysicalUsedMB |
| --- | --- | --- | --- | --- |
| Clip Play | 4.994 / 6.251 | 2.012 / 4.005 | 4.422 / 4.690 | 3143 |

Single Layer Water GPU median is 0.346 ms. Single Layer Water
depth-prepass median is 0.133 ms. GPU local memory median is
2456 MB.

CSV:

- `MyProject/Saved/WaterLab_v084TerrainBoundary/play/UserDir/Saved/Profiling/CSV/Profile(20261226_093209).csv`

This session did not recapture an opaque-baseline Play after the
material rebuild. v08.3 Play A on a similar isolated lagoon was
4.882 ms frame median and 4.413 ms GPU median. The clip Play sits
in that same range. `T_ShelfHeight` is 46 KB on disk and is not
sampled by the review clip. No world-sized simulation grid was
added.

## Gameplay query consistency

Wave height and displacement were not changed. Rendering and
`SampleWaterSurface` still use the same packed v08.1 waves,
`WaveVariation = 0.55` and horizontal ratio 1.30. The clip does
not feed the gameplay query. A query under the beach can still
return a water height.

## Proven and unproven

Proven on this isolated map:

- Opaque terrain depth hides water below the shelf from the
  review cameras above the land.
- Opaque terrain depth does not hide water under the shelf from
  cameras below the land.
- Masked Single Layer Water opacity clipping works in SceneCapture.
- Single Layer Water on this map did not consume `T_ShelfHeight`.
- A procedural shelf query at displaced world XY can clip water
  where terrain is above the surface.
- Bias 0 keeps beach run-up. A negative bias or a `TerrainZ < 0`
  debug mask removes that run-up.
- Waves, shallow colour and gameplay queries stayed on the
  baseline model.

Unproven, or still a hypothesis:

- The same procedural clip on a different terrain generator.
- A production height source that is not a copy of this shelf
  function.
- Whether a later engine or material path can make Single Layer
  Water sample `T_ShelfHeight` reliably.
- Play cost versus an opaque baseline on this same map.
- Residual wave attenuation after this clip. That experiment was
  left separate and was not run.

## Stopping point

This is a visual prototype for review. It is not promoted. The
reference maps were not modified. No beach simulation was added.
Wave attenuation remains a separate variable.
