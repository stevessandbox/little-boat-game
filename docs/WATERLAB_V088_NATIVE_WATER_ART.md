# WaterLab v08.8 — Native Water artistic tuning

Date: 2026-12-26.

This is an isolated visual experiment on Unreal Engine 5.9 native
Water. It continues the v08.7 Native Water Review. Native Water
is treated as a functional foundation. The question here is
whether exposed material-instance and Gerstner parameters can
move the stock look toward Little Boat Game’s stylised sailing
water.

Open `/Game/WaterLab_v088NativeWaterArt/L_WaterLab_v088NativeWaterArt`.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
Useful comparisons remain
`/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach`,
`/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary`,
`/Game/WaterLab_v085HybridWater/L_WaterLab_v085HybridWater`,
`/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater`
and
`/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview`.

Those protected maps were not modified. SHA-256 hashes after
build, tune, capture, dump, Play and documentation match the
pre-work baselines in
`MyProject/Saved/WaterLab_v088NativeWaterArt/`.
Engine Water parent materials and default Gerstner assets also
match `engine_water_hashes_before.txt`.

This map is not promoted. The roadmap preferred baseline is
unchanged. Horizon artifacts remain deferred.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V087_NATIVE_WATER_REVIEW.md`

Then inspected the v08.7 map, Water Body setup, landscape,
review cameras, default engine materials and Gerstner assets,
and the UE 5.9 Water plugin at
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
- v08.7 still references engine `/Water/...` materials and wave
  assets. That is the intended v08.7 baseline.

Implemented on the live custom water, confirmed from earlier labs:

- One analytical Gerstner lagoon on v07Terrain, with later isolated
  shoreline, boundary and hybrid experiments.
- Native Water plugin enabled. No project C++ boat module.

Experimental, isolated here:

- Duplicated native Water material instances and Gerstner assets
  on a copy of the v08.7 island, boats and cameras.

Planned, not started here:

- Parent-graph edits, custom shaders, custom shoreline simulation,
  production boats, horizon repair, and promotion of this map.

## Official documentation consulted

Engine: Unreal Engine 5.9, Water plugin.

- [Water System](https://dev.epicgames.com/documentation/unreal-engine/water-system-in-unreal-engine)
- [Water Body Actors](https://dev.epicgames.com/documentation/unreal-engine/water-body-actors-in-unreal-engine)
- [Water Meshing System and Surface Rendering](https://dev.epicgames.com/documentation/unreal-engine/water-meshing-system-and-surface-rendering-in-unreal-engine)
- [Simulating Waves Using the Water Waves Asset](https://dev.epicgames.com/documentation/unreal-engine/simulating-waves-using-the-water-waves-asset-in-unreal-engine)
- [Single Layer Water Shading Model](https://dev.epicgames.com/documentation/unreal-engine/single-layer-water-shading-model-in-unreal-engine)
- [Water Debugging and Scalability Options](https://dev.epicgames.com/documentation/unreal-engine/water-debugging-and-scalability-options-in-unreal-engine)

### Epic recommendations relevant to this look

- Water Bodies share `Water_Material`. Type-specific instances
  such as `Water_Material_Ocean`, `_Lake` and `_River` override
  appearance on child instances.
- A Water Zone is required for the water mesh. Water Info is used
  for rendering and clipping.
- Gerstner Water Waves expose count, seed, randomness, min/max
  wavelength and amplitude, falloff, wind angle and spread, and
  small/large steepness.
- Rivers use flow. Ocean and lake bodies use waves.
- `Wave Attenuation Water Depth` reduces waves in shallows.
- Far-mesh colour should match the ocean.
- Single Layer Water uses scattering, absorption, Phase G and
  opacity. Landscape brushes carve terrain when edit layers are
  enabled.

### Controls exposed on the existing instances and assets

Confirmed from the v08.7 dump and the duplicated v08.8 instances:

- Vectors: `Water Albedo`, `Scattering`, `Absorption`
- Scalars: `Water Roughness`, `Water Specular`, Fresnel roughness
  and specular, near/far normal strengths, `Refraction`,
  `Foam Opacity`, `Foam Boost`, `FoamContrast`
- Static switches already set by type: ocean foam on, lake foam
  off, river flow on, river waves off
- Gerstner generator fields listed above
- Water Body assignment of material, LOD material, far mesh and
  wave asset

Parent graphs were left unchanged. No parameter was assumed
without a dump or a successful instance write.

### Changes possible without editing parent materials

- Duplicate child instances and retune exposed colour, roughness,
  specular, refraction, foam and normal strengths.
- Duplicate Gerstner assets, retune generator fields, and
  recompute the cached wave set.
- Assign those assets on an isolated map.
- Keep underwater post-process, Water Info and HLOD on the engine
  assets.

### Limitations and caveats

- The look remains Single Layer Water with the plugin lighting
  model.
- Exposed parameters cannot add custom swash, wet sand, or a
  different shoreline solver.
- `set_editor_property` on a Gerstner generator does not rebuild
  the cached waves. `RecomputeWaves` is not BlueprintCallable.
  `set_editor_properties` on the generator did rebuild the cache.
- Python `UWaterWavesAsset` uses `WaterWaves`. The waves
  reference uses `WaterWavesAsset`. `unreal.WaterWavesAssetReference`
  is not exported.
- `AWaterBodyOcean.get_water_waves` is missing. The component
  method works.
- Commandlets crash on WaterBrushManager. Builds and dumps used
  `-ExecutePythonScript`.

## What was built

Isolated content under `/Game/WaterLab_v088NativeWaterArt/`:

- `L_WaterLab_v088NativeWaterArt` — copy of the v08.7 island,
  Water Zone, bodies, cameras and boat layout
- `M_Island`, `BP_NativeTestBoat`
- `MI_Water_Ocean_Art`, `_Lake_Art`, `_River_Art`
- matching LOD instances and river-to-ocean / river-to-lake
  transitions
- `MI_Water_FarMesh_Art`
- `GerstnerWaves_Ocean_Art`, `GerstnerWaves_Lake_Art`

Underwater post-process, Water Info draw material and HLOD water
remain the engine assets.

The current map uses Art B materials and the gentler wave assets.
Art A stills are kept as the first, more muted pass.

## Experiment A — material instances

Two variants were applied only to the v08.8 instances.

Default v08.7 / engine ocean instance:

- Albedo `(0.85, 0.85, 0.85, 0.5)`
- Scattering `(1, 1, 1, 0.5)`
- Absorption `(10, 150, 350, 8)`
- Roughness 0.02, Specular 0.225, Refraction 1.15
- Foam Opacity 1.0, Foam Boost 1.0
- Near Normal Strength 0.25

Art A, first pass:

- Albedo `(0.38, 0.58, 0.64, 0.42)`
- Scattering `(0.16, 0.70, 0.78, 0.52)`
- Absorption `(22, 78, 210, 6.5)`
- Roughness 0.075, Specular 0.155, Fresnel Roughness 0.145
- Near Normal 0.17, Refraction 1.08
- Foam Opacity 0.42, Foam Boost 0.48, FoamContrast 0.65

Art A softened specular and foam. Gameplay and beach stills read
as washed and milky. Shallows lost colour. That variant is
recorded and is not the current map look.

Art B, current map:

- Albedo `(0.62, 0.78, 0.80, 0.46)`
- Scattering `(0.28, 0.92, 0.95, 0.46)`
- Absorption `(14, 120, 300, 7.2)`
- Roughness 0.055, Specular 0.18, Fresnel Roughness 0.12
- Near Normal 0.20, Distant Normal 0.24 / 0.18
- Refraction 1.10
- Foam Opacity 0.50, Foam Boost 0.55, FoamContrast 0.75

Art B keeps a turquoise-to-blue depth read. Offshore water is
deeper blue. Lake and inlet shallows stay cyan. Specular is
softer than v08.7. Foam is quieter. The water is still a native
UE surface with readable wave highlights.

A desired change that exposed parameters did not fully deliver:
the pale shallow beach band remains. Raising turquoise helped
Art B more than Art A, and the contact still reads as a light
film over sand.

## Experiment B — Gerstner waves

Default engine assets, from the v08.6 dump:

| Parameter | Ocean | Lake |
| --- | ---: | ---: |
| NumWaves | 16 | 16 |
| Min / max wavelength | 521 / 6000 | 521 / 6000 |
| Min / max amplitude | 4 / 80 | 4 / 80 |
| Small / large steepness | 0.1 / 0.2 | 0.4 / 0.2 |
| Max wave height | 508.125 cm | 508.125 cm |

v08.8 ocean `GerstnerWaves_Ocean_Art`:

- 16 waves, seed 0, randomness 0.12
- wavelength 980–7600, amplitude 3–36
- wind 28°, spread 48°
- steepness 0.055 / 0.10
- recomputed max wave height 240.77 cm

v08.8 lake `GerstnerWaves_Lake_Art`:

- 10 waves, seed 3, randomness 0.08
- wavelength 720–3800, amplitude 1.4–12
- wind 18°, spread 26°
- steepness 0.07 / 0.055
- recomputed max wave height 54.73 cm

The first generator write left cached max height at 508.125 cm.
After `set_editor_properties` rebuilt the cache, Play captures
showed the gentler motion. Ocean water still rolls. Lake water
is calmer than the v08.7 lake chop. Queries and buoyancy still
use the native wave path.

## Visual comparison

v08.7 stills:
`MyProject/Saved/WaterLab_v087NativeWaterReview/play_capture/`

v08.8 Art B stills:
`MyProject/Saved/WaterLab_v088NativeWaterArt/play_capture/`

Art A preview:
`MyProject/Saved/WaterLab_v088NativeWaterArt/play_capture_art_a/`

v08.7 was not recaptured. The existing v08.7 stills are the
comparison baseline. Recapture would have saved the protected
v08.7 map.

### Deep offshore and gameplay

`Gameplay.png` on v08.7 shows brighter, choppier water with
harder specular streaks. v08.8 Art B shows longer, softer rolls,
a deeper blue foreground, and a quieter highlight. The island,
floating boat and pale horizon band remain.

### Gentle beach and shallows

`BeachGentle.png` and `BeachGentle_later.png` keep the same
camera and the same carved terrace. v08.8 shallows are a little
more turquoise than Art A and still pale against the sand. The
later frame shows the shallow surface moving. Sand stays visible
through the water.

### Curved coastline

`BeachCurved.png` keeps the steep stepped bank. v08.8 water is
softer and slightly greener-blue. The hard Water Info contact
is unchanged.

### Rock and steep coast

`RockShore.png` and `SteepCoast.png` still meet irregular sand.
v08.8 reduces the busy highlight on the steep-coast water.
There is still no rock material.

### Narrow inlet

`InletClose.png`, `InletClose_later.png` and `InletOcean.png`
keep the winding channel, steep walls and jagged Water Info
edges. Inlet water is calmer and more cyan. The trench shape is
unchanged.

### Lake

`LakeClose.png` and `LakeClose_later.png` are the clearest wave
result. v08.7 lake water has open-water chop and a tilted boat.
v08.8 lake water is a quieter ripple field. The lake boat stays
afloat and more level. Turquoise shallows remain around the bowl.

### Underwater

`Underwater.png`, `UnderwaterUp.png` and `SurfaceCross.png` still
switch the native underwater state. Fog is a little brighter and
more cyan than v08.7. The underwater post-process asset was not
edited, so this shift comes from the surface material seen
through the stock pass.

### Boats

`BoatOcean.png` and `BoatOcean_later.png` show the ocean boat
afloat on the gentler waves. `BoatLake.png` shows the lake boat
afloat. `BoatShallow.png` and `BoatInlet.png` still show those
hulls on the sand, matching the v08.7 captures. That grounding
is the earlier inlet and shallow placement result.

### Overhead

`Overhead.png` keeps the same island, lake bowl, inlet and
coastal notches. Depth colour around the lake and outer shelf
remains readable. Terrain and Water Info edges were not changed.

## Shoreline observations

Terrain was left unchanged.

- The gentle beach still reads as a carved terrace with steep
  inner walls.
- The pale shallow band still makes the waterline look like a
  thin film. Art B reduced the washed look of Art A. The band
  remains.
- Water Info and Water Body layout still produce jagged coastal
  notches and blocky inlet edges.
- Normal terrain sculpting and native Water Body config remain
  the available shoreline tools. This milestone did not use
  them. Custom swash, wet sand and overlays were not added.

## Functional validation

- Ocean, lake and river bodies still load on the isolated map.
- Editor queries at offshore, beach, inlet, lake and island
  points returned surface info without exceptions.
  `MyProject/Saved/WaterLab_v088NativeWaterArt/water_queries.txt`
- Ocean and lake boats float in `BoatOcean.png` and
  `LakeClose.png`.
- Underwater and surface-cross cameras still enter the native
  underwater pass.
- Island interior stays dry in the review stills.
- Play logs show Water Info meshes ready before capture.
- No material compile failure was recorded in the Play log.
- WaterBrushManager load warnings in `-game` match the v08.7
  editor-only brush actors.
- Protected map hashes and engine Water hashes match the
  pre-work baselines after capture, dump and Play.

## Performance

Machine: AMD Ryzen 7 7700X, NVIDIA GeForce RTX 4080, Windows 11.
Play: 1920x1080, DX12 SM6, offscreen, Gameplay camera, WaterLab
custom plugins disabled. The GUI editor was open during this
capture.

CSV:
`MyProject/Saved/WaterLab_v088NativeWaterArt/play/UserDir/Saved/Profiling/CSV/Profile(20261226_144103).csv`

The first 60 frames were skipped. 372 frames remained.

| Metric | Median | p95 |
| --- | ---: | ---: |
| Frame time | 5.492 ms | 6.370 ms |
| GPU time | 5.108 ms | 5.388 ms |
| Game thread | 2.198 ms | 3.163 ms |
| Render thread | 5.492 ms | 6.370 ms |
| Physical memory | 3132.4 MB | 3138.4 MB |
| GPU local memory | 2498.8 MB | 2499.0 MB |
| Single Layer Water GPU | 1.114 ms | 1.356 ms |

These numbers sit next to the v08.7 with-boats capture
(5.506 ms median frame, 5.149 ms median GPU, 1.114 ms Single
Layer Water). Instance and Gerstner retunes did not change the
native Water cost class on this map.

## Remaining limitations

- The surface is still native Single Layer Water.
- Shallow beach colour is still pale.
- Specular is softer and still present.
- Shoreline shape is still the v08.7 terrace, trench and jagged
  Water Info contact.
- Underwater colour still comes from the stock post-process.
- Horizon band and distant joins were not investigated.
- Art A and Art B are two points in a large parameter space.
  They are enough to judge direction. They are not a finished
  art pass.
- Editor query dumps confirm that queries run. They are not a
  substitute for the Play stills.

## Recommendation

Native Water can move toward the Little Boat Game direction
through normal configuration. Isolated material instances can
shift colour, roughness, specular and foam. Isolated Gerstner
assets can soften ocean rolls and calm the lake. Queries,
underwater, Water Info clipping and basic buoyancy stayed
intact.

That path produces a quieter, more readable native ocean. It
does not by itself become the v07Terrain lagoon. Shoreline
shape, the pale shallow band, and the plugin lighting model
remain.

Keep v08.8 isolated. Keep v07Terrain as the preferred visual
reference. If native Water stays in consideration, the next
useful step is a reviewed art pass on these same exposed
controls, or a separate shoreline-shape experiment. Parent
graphs and custom shaders stay out of that next step unless a
later decision asks for them.

Do not promote this map.

## Exact reproduction settings

Map: `/Game/WaterLab_v088NativeWaterArt/L_WaterLab_v088NativeWaterArt`

Builder: `MyProject/Tools/WaterLab/build_native_water_art.py`

Wave recompute: `recompute_native_art_waves.py`

Material variants: `tune_native_water_art.py` with
`WATERLAB_ART_VARIANT=A` or `B`

Dump: `run_native_water_art.ps1 -Mode Dump088`

Play captures: `capture_native_art_play.ps1`

Performance: `run_native_water_art.ps1 -Mode Play`

Queries: `probe_native_art_queries.py`

## Stopping point

This is an artistic tuning experiment. Parent water graphs were
not edited. Custom shaders were not added. Terrain was not
sculpted. Horizon artifacts were not fixed. The map was not
promoted. The protected maps were not modified.
