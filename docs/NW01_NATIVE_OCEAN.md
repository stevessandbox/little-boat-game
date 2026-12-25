# NW01 — Native Ocean Foundation

NW01 is an isolated Unreal Engine 5.9 native Water prototype. It asks
whether the engine Water framework can provide a convincing offshore
ocean foundation for a small sailing vessel. It does not replace
WaterLab. A later shoreline milestone used the NW02 name; see
[NW02 shoreline](NW02_SHORELINE.md).

The existing lagoon remains the visual reference. Native Water is the
architecture under test.

## Isolation

Git was clean on `master` at the start of NW01, one commit ahead of
`origin/master` (`580d637`, WaterLab v0.9). No worktree or project copy
was required.

The prototype lives in new folders only:

- `MyProject/Content/NativeWaterLab/`
- `MyProject/Tools/NativeWaterLab/`
- `docs/NW01_NATIVE_OCEAN.md`

`MyProject/MyProject.uproject` now enables the engine **Water** plugin.
WaterLab maps, materials, wave assets and the `WaterLabWaves` /
`WaterLabLagoon` plugins were not modified.

The saved map opens in UE 5.9 without Astra, Python or a particular IDE.
Python tools rebuild, capture and diagnose the prototype. They are not
required to play `L_NW01_Ocean`.

## Documentation discrepancies found before implementation

These records were already out of date relative to the repository.
NW01 did not rewrite them.

- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still hands over at
  WaterLab v0.6A. Later maps v0.6AFront, v0.7Terrain, v0.8Beach and
  v0.9Swash exist and remain waiting for review.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map, then lists the later isolated experiments.
- `docs/ENGINEERING_NOTES.md` still describes WaterLab as needing no
  Water Body plugin. That remains true of the custom lagoon. NW01
  enables the engine Water plugin for the native prototype.

## What was created

Map: `/Game/NativeWaterLab/L_NW01_Ocean`

Project-owned assets:

| Asset | Role |
| --- | --- |
| `M_NW01_Seabed` | Controlled sand material for the depth fixture |
| `MI_NW01_Ocean` | Project instance of native `Water_Material_Ocean` |
| `MI_NW01_Ocean_LOD` | Project instance of native `Water_Material_Ocean_LOD` |
| `GW_NW01_Boat` | Project derivative of native `GerstnerWaves_Ocean` |
| `GW_NW01_WaveTest` | Scratch asset used by the wave-parameter tests |

Scene contents:

- One `WaterZone`
- One `WaterBodyOcean`
- Native adaptive `WaterMeshComponent`
- Native Gerstner waves
- Deep seabed plane at z = -8 m, scale 400
- Shallow shelf at (18, 8, -1.2) m, scale 80
- `WaterTerrainComponent` on both planes so they write Water Info
- Lagoon-matched sun, sky, skylight and fixed exposure
- Cameras `Gameplay`, `Low`, `Crest`, `Overhead`
- Empty actor `NW02 Query Origin` at the world origin, reserved for later
  surface-query diagnostics

Tools: `MyProject/Tools/NativeWaterLab/`. Open and reproduce with
`README.md` in that folder.

## Native systems used

Verified against the installed UE 5.9 Water plugin and example assets:

- `AWaterZone` / `UWaterMeshComponent` adaptive water mesh
- `AWaterBodyOcean` / `UWaterBodyOceanComponent`
- Native Water Info mesh and dilated Water Info mesh
- `/Water/Waves/GerstnerWaves_Ocean` and `GerstnerWaterWaveGeneratorSimple`
- `/Water/Materials/WaterSurface/Water_Material_Ocean`
- `/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD`
- `/Water/Materials/WaterInfo/DrawWaterInfo`
- `/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume`
- `r.Water.OverrideWavesTime` for deterministic captures

Not used: Water Advanced, Niagara Fluids, custom Gerstner rendering,
custom water mesh generation, custom shoreline simulation, sailing
controls, World Partition.

Water plugin dependencies that mounted with Water: Landmass, Niagara,
GeometryProcessing, BlueprintMaterialTextureNodes. Niagara here is the
Water plugin dependency, not a Niagara Fluids ocean.

Editor logs on this machine also mount the experimental Buoyancy plugin.
That mount was already present in earlier WaterLab logs. NW01 does not
enable Buoyancy in the uproject and does not add buoyancy actors or
components.

## Native Water facts that affected the scene

`WaterBodyOcean` uses its spline as the island hole, not as the ocean
outline. The actor factory creates a 200 m rounded-square island on the
origin. That hole covered the lagoon comparison cameras, so the island
was shrunk in place to a 4 m linear square at ±200 cm.

Moving that island off-centre broke native ocean meshing in UE 5.9, so
the hole stays on the origin.

Python spline edits do not rebuild the saved Water Info mesh.
`K2_SynchronizeAndBroadcastDataChange` broadcasts an interactive change,
and `bUpdateWaterMeshDuringInteractiveChanges` defaults to false, so
that path also left the factory 200 m hole in place.
`FillWaterZoneWithOcean` rebuilds the native info mesh from the live
spline.

Default `ShapeDilation` is 4096 cm. That dilation is larger than the
4 m hole and cleared the dilated Water Info mesh. Dilation was reduced
to 256 cm before the rebuild.

Python `set_editor_property` on the Gerstner generator does not
recompute the cached wave array. Reassigning the generator on the waves
object with `PropertyAccessChangeNotifyMode.ALWAYS` does recompute.

The native spectrum generator `GenerateGerstnerWaves_Implementation` is
unimplemented in this engine build. NW01 uses the simple Gerstner
generator already stored on `GerstnerWaves_Ocean`.

## Settings changed from native defaults

Unmodified baseline, captured before artistic adjustment:

- Native `Water_Material_Ocean` and `Water_Material_Ocean_LOD`
- Native `GerstnerWaves_Ocean`: 16 waves, wavelength 521–6000 cm,
  amplitude 4–80 cm, wind 0°, spread 1325°, steepness 0.20 / 0.10,
  max wave height 508.125 cm
- Water Zone extent 51200 cm, ocean extents 51200 cm
- Water mesh tile size 2400, tessellation 6, LOD scale 1, far mesh
  extent 4000000
- `AffectsLandscape` off, because the fixture uses planes rather than
  Landscape

Required scene changes, not artistic:

- Island hole shrunk to 4 m and kept on the origin
- `ShapeDilation` 256 cm
- Water Info rebuilt with `FillWaterZoneWithOcean`
- Seabed and shelf planes with Water Terrain
- Lagoon lighting and exposure: sun yaw -109 pitch -50 intensity 8,
  SkyAtmosphere, SkyLight intensity 3.2, exposure min/max 0.55

Review adjustments, after the baseline captures:

Colour, on `MI_NW01_Ocean` and `MI_NW01_Ocean_LOD`:

| Parameter | Native default | NW01 review |
| --- | --- | --- |
| Water Albedo | (0.85, 0.85, 0.85, 0.50) | (0.12, 0.42, 0.72, 0.50) |
| Scattering | (1.00, 1.00, 1.00, 0.50) | (0.18, 0.58, 0.82, 0.45) |
| Absorption | (10, 150, 350, 8) | (18, 90, 220, 6) |

Highlights:

| Parameter | Native default | NW01 review |
| --- | --- | --- |
| Water Roughness | 0.02 | 0.04 |
| Water Specular | 0.225 | 0.16 |
| Water Fresnel Roughness | 0.10 | 0.12 |
| Water Fresnel Specular | 0.225 | 0.16 |

Boat-scale waves on `GW_NW01_Boat`, using the lagoon profile as
reference rather than a direct copy. Lagoon swell is about 19 m /
11 cm; lagoon chop is about 2.5 m. Native units are centimetres.

| Parameter | Native ocean | GW_NW01_Boat |
| --- | --- | --- |
| Wavelength | 521–6000 cm | 250–1900 cm |
| Amplitude | 4–80 cm | 2–22 cm |
| Wind angle | 0° | 14° |
| Direction spread | 1325° | 80° |
| Small / large steepness | 0.10 / 0.20 | 0.35 / 0.18 |
| Max wave height | 508.125 cm | 148.875 cm |

Crest camera: lagoon height 128 cm sat inside the native ocean wave
range. After the boat-scale waves, Crest was raised to 188.9 cm
(`max_wave_height + 40`).

## Wave parameter tests

Each variant started from native `GerstnerWaves_Ocean` and changed one
group of parameters. Captures are in
`MyProject/Saved/NativeWaterLab_NW01/wave_tests/`.

| Variant | Change | Result |
| --- | --- | --- |
| Native | none | max height 508.125 cm; large ocean swell |
| Amplitude | 2–40 cm | max height 254.0625 cm; visibly lower |
| Wavelength | 250–1900 cm | max height stayed 508.125 cm; shorter, steeper chop |
| Direction | wind 14°, spread 80° | same height; wave trains aligned |
| Steepness | 0.35 / 0.28 | same height; sharper crests |

Wavelength-only with native 80 cm amplitude was too tall and choppy for
the boat camera. The review asset therefore combines shorter
wavelengths with lower amplitude.

## What works

- `L_NW01_Ocean` opens in UE 5.9 with Water enabled.
- One Water Zone and one WaterBodyOcean render.
- Native Gerstner waves animate. Captures at t = 0.00 and t = 2.00
  show different specular and crest positions.
- The native adaptive Water Mesh is the rendered ocean surface. No
  custom ocean mesh was built.
- Review and bench logs report shader platform `PCD3D_SM6`. Current
  NW01 logs contain no `Failed to compile` material errors. The ocean
  materials rendered in DX12/SM6 captures.
- Fixed-camera stills exist for Gameplay, Low, Crest and Overhead at
  0.00, 0.50, 1.00, 1.50 and 2.00 s, using `r.Water.OverrideWavesTime`.
- Low camera, the closest boat-scale view, shows clear shallow water
  over the shelf, deeper colour beyond it, moving surface detail and
  readable wave shapes.
- Review colour is more blue-green than the unmodified native teal.
- Git status after verification showed WaterLab paths untouched.

## Visual comparison

Baseline stills, unmodified native material and waves:
`MyProject/Saved/NativeWaterLab_NW01/baseline/`

Review stills, project material instances and boat-scale waves:
`MyProject/Saved/NativeWaterLab_NW01/review/`

Observed against the lagoon targets:

- Blue-green colour: review Low and Gameplay move toward the lagoon
  blue-green. The unmodified baseline is a brighter native teal.
- Clear shallows: the 80 m shelf reads through the water from Low.
- Deeper blue: water beyond the shelf is darker than the shelf itself.
- Depth-dependent visibility: present in Low; less obvious from
  Gameplay and Overhead.
- Restrained highlights: review specular is quieter than the baseline.
- Fine moving surface detail: visible from Low and Crest.
- Wave shapes: Crest and Low show Gerstner interference. Gameplay from
  25 m height looks calmer and flatter.
- Small-boat scale: Low is the strongest match. Gameplay remains a
  high sailing camera looking down at a relatively smooth surface.

NW01 did not try to reproduce every lagoon detail.

## Diagnostics recorded

`MyProject/Saved/NativeWaterLab_NW01/diag_nw01.txt` records engine
5.9.0, Water Zone extent, mesh tile/tessellation/LOD, ocean material
`MI_NW01_Ocean`, waves `GW_NW01_Boat`, `shape_dilation` 256, island
spline ±200 cm, generator parameters, max wave height 148.875 cm,
sun rotation and intensity, exposure 0.55, and the four camera poses.

Capture stills are 1280×720 editor screenshots. The performance bench
is a separate 1920×1080 `-game` run.

`NW02 Query Origin` is in the map so later CPU/GPU surface queries can
be added without moving the ocean, cameras or fixture.

## Performance baseline

Measured on AMD Ryzen 7 7700X and NVIDIA GeForce RTX 4080, DX12/SM6,
1920×1080, screen percentage 100, VSync off, Gameplay camera, adjusted
map. CSV:
`MyProject/Saved/NativeWaterLab_NW01/bench/UserDir/Saved/Profiling/CSV/Profile(20261225_175324).csv`

Summary:
`MyProject/Saved/NativeWaterLab_NW01/bench/bench_summary.txt`

Stable window: 270 frames after skipping 30 warmup frames.

| Metric | Measurement |
| --- | --- |
| Frame time | avg 5.434 ms, p50 3.784 ms, p95 14.771 ms |
| FPS | 184.02 from average frame time; 264.25 from median frame time |
| Game thread | avg 1.546 ms, p50 1.515 ms, p95 1.927 ms |
| Render thread | avg 5.433 ms, p50 3.759 ms, p95 14.725 ms |
| GPU | avg 5.138 ms, p50 5.092 ms, p95 5.459 ms |
| Water render-thread exclusive | avg 0.046 ms, p95 0.063 ms |
| Single Layer Water GPU | avg 1.156 ms, p95 1.254 ms |
| Single Layer Water depth prepass GPU | avg 0.145 ms |
| Physical used memory | avg 3271.7 MB, p95 3379.9 MB |
| Texture streaming pool | 10.113 MB |
| Non-streaming mips | p50 45.418 MB |
| Shader memory | 8.254 MB |
| RDG textures | p50 282 |
| Draw calls | p50 60 |

These figures are CSV measurements. A dedicated Water Mesh GPU timer
was not present in the CSV, so Water Mesh cost is reported through the
Water render-thread exclusive time, Single Layer Water GPU time and
Single Layer Water draw calls. No WaterMesh-only GPU millisecond value
was estimated.

GPU time stayed near 5.1 ms. Frame-time p95 is much higher than the
median because of render-thread spikes. `DrawCall/WaterInfoTexture`
was 0 on every stable bench frame.

No optimisation was attempted.

## Known issues

- The 4 m origin hole is a native ocean requirement of this fixture.
  It is visible from all four cameras. Crest still shows jagged hole
  edges at some wave times.
- Native ocean meshing failed when the island was moved off-centre.
- Default ShapeDilation is too large for a 4 m hole.
- Python spline edits and interactive broadcasts do not rebuild the
  saved Water Info mesh.
- Python Gerstner generator edits do not recompute cached waves unless
  the generator is reassigned with ALWAYS notify.
- Unmodified native waves are ocean-scale. Lagoon Crest height clips
  those waves. Review Crest was raised.
- Overhead wave pattern is faint. A dark band appears at the Water
  Zone edge on the right of the Overhead stills.
- Gameplay at 25 m height looks calmer than Low.
- The native Gerstner spectrum generator is unimplemented.
- `diag_nw01.py` cannot read Water Zone render-target resolution or
  the ocean static-mesh material through the current Python bindings.
- Enabling Water in the shared uproject is a project-wide plugin
  change. Content isolation is by folder, not by a second `.uproject`.

## Unverified

- NW02 CPU/GPU surface-query accuracy
- Native buoyancy, sailing, wakes, shoreline, Landscape carving
- Packaged non-editor game build
- Water Advanced, Water Extras production use, Niagara Fluids
- Whether native Water can replace the custom lagoon architecture
- Long-distance LOD and far-mesh behaviour beyond this 512 m zone
- Side-by-side numerical colour match against a current lagoon capture

## How to open and reproduce

1. Open `MyProject/MyProject.uproject` in Unreal Engine 5.9.
2. Confirm the Water plugin is enabled.
3. Open **Content → NativeWaterLab → L_NW01_Ocean**.
4. Play, or pilot `Gameplay`, `Low`, `Crest` and `Overhead`.

Rebuild and capture from PowerShell:

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw01.ps1" -Mode Build
& "$tools\run_nw01.ps1" -Mode CaptureBaseline
& "$tools\run_nw01.ps1" -Mode Adjust
& "$tools\run_nw01.ps1" -Mode Capture
& "$tools\run_nw01.ps1" -Mode Diag
& "$tools\run_nw01.ps1" -Mode Bench
```

`Rebuild` deletes only `Content/NativeWaterLab`. Do not run it against
WaterLab folders. `Build` refuses a populated NativeWaterLab
destination.

NW01 stopped for review at the native ocean foundation. A later
shoreline milestone used the NW02 name for
`/Game/NativeWaterLab/L_NW02_Shoreline`. CPU/GPU surface-query accuracy
remains later work. See [NW02 shoreline](NW02_SHORELINE.md).
