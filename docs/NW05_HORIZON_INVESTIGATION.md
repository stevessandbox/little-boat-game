# NW05 — Native ocean horizon investigation

NW05 is an isolated investigation of the distant-ocean horizon
artifacts seen on NW01, NW02, NW04 and NW04.1. It asks whether the
native UE 5.9 Water system can keep a clean, continuous ocean at
distant viewing angles without changing the near-field appearance or
replacing the native renderer.

The isolated review map is `/Game/NativeWaterLab/L_NW05_Horizon`.
NW01, NW02, NW04 and NW04.1 maps were left unchanged. The selected
settings stay on NW05 until review. They are not promoted.

NW05.1 later replaced the saved review map with the lighter 2 km /
4096 configuration so the map can be opened without the 4 km / 8192
memory cost. The original 4 km experiment remains documented and
reproducible below.

## Isolation

Git was on `master` at `f760c91` (`NW04.1 STABILITY FIX`) when NW05
began. The working tree was clean.

The investigation lives beside the earlier native maps:

- `MyProject/Content/NativeWaterLab/L_NW05_Horizon`
- `MyProject/Tools/NativeWaterLab/` NW05 scripts
- `docs/NW05_HORIZON_INVESTIGATION.md`

`L_NW05_Horizon` was duplicated from `L_NW01_Ocean`. Shared Water
plugin assets, project rendering settings, anti-aliasing, WaterLab
maps and the nearshore wash were not changed.

## Documentation discrepancies found before changes

These records did not match the live project. NW05 investigated the
live maps. The older documents were left as historical records.

- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still hands over at
  WaterLab v0.6A. Later WaterLab maps and NW01–NW04.1 exist.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map.
- `MyProject/Tools/NativeWaterLab/README.md` listed NW01, NW02, NW04
  and NW04.1 only.
- `docs/NW041_REVIEW_DIAGNOSTICS.md` recorded the shared native mesh
  values correctly, then named `Water_Material_Ocean` and
  `Water_Material_Ocean_LOD`. Live NW01 uses project instances
  `MI_NW01_Ocean` and `MI_NW01_Ocean_LOD`. The far mesh uses
  `/Water/Materials/WaterSurface/Water_FarMesh`.
- The Water Zone constructor default Water Info resolution is 512.
  NW01 uses 1024.

Live NW01 values that did match the NW04.1 diagnostic:

- Water mesh tile size 2400
- tessellation factor 6
- LOD scale 1
- far mesh extent 4 000 000
- Water Zone extent 51200 cm

## Baseline configuration

Probes of `L_NW01_Ocean` and the unsaved NW05 duplicate:

| Setting | Live NW01 / NW05 baseline |
| --- | --- |
| Water Zone extent | 51200 × 51200 cm |
| Ocean extents | 51200 × 51200 cm |
| Water Info resolution | 1024 × 1024 |
| Local-only tessellation | off |
| Tile size | 2400 cm |
| Tessellation factor | 6 |
| LOD scale | 1 |
| Force collapse density | -1 |
| Far mesh extent | 4 000 000 cm |
| Far mesh material | `Water_FarMesh` |
| Ocean material | `MI_NW01_Ocean` |
| Ocean LOD / static mesh material | `MI_NW01_Ocean_LOD` |
| Shape dilation | 256 cm |
| Waves | `GW_NW01_Boat`, max wave height 148.875 cm |

The Water Zone extent is the full size, so the baseline tessellated
ocean ends at ±256 m. Native far-mesh construction stitches eight
undisplaced quads to that zone edge and extends them by
`FarDistanceMeshExtent`. The far mesh height is
`SurfaceBaseHeight - MaxWaveHeight`, about −148.875 cm on this
fixture.

## Reproduction cameras

Horizon cameras were added only on NW05. Existing NW01 `Low` and
`Crest` cameras were kept for near-field comparison. Positions are
metres. Yaw 180 looks toward −X so the 4 m origin hole stays out of
the dedicated horizon frames. `HorizonReview` keeps the NW04.1
seaward pose and still includes the hole.

| Camera | Location | Pitch | Yaw | FOV | Purpose |
| --- | --- | --- | --- | --- | --- |
| HorizonClose | (−18, 0, 0.80) | −4° | 180° | 60 | Low camera close to the surface |
| HorizonDown | (−18, 0, 1.80) | −12° | 180° | 60 | Low camera with a slight downward pitch |
| HorizonFlat | (−18, 0, 1.80) | −2° | 180° | 60 | Low camera almost horizontal |
| HorizonElevated | (−18, 0, 25.0) | −8° | 180° | 60 | Elevated distant-ocean view |
| NearField | (−18, 0, 12.0) | −55° | 180° | 60 | Near-field looking down |
| HorizonReview | (0, −18, 1.80) | −2° | 90° | 60 | NW04.1-style seaward review |
| Low | (−6, −13, 6.30) | −23.2° | 65° | 54 | NW01 near-field |
| Crest | (−11, −9, 1.889) | −9° | 38° | 48 | NW01 origin-hole view |

Capture stills are 1280×720 editor screenshots with
`r.Water.OverrideWavesTime 0.000`. Original appearance:

- `MyProject/Saved/NativeWaterLab_NW05/baseline/lit/`
- wireframe: `.../baseline/wire/`
- LOD overlay: `.../baseline/lod/`

## Original symptoms

On the baseline low cameras the reported defects are present:

- a jagged dark horizontal band near the horizon
- horizontal striping and broken specular on the far surface
- a hard join between the near tessellated ocean and the distant
  sheet
- a visible change as the camera approaches a nearly horizontal
  pitch

`HorizonFlat`, `HorizonClose`, `HorizonDown` and `HorizonReview`
all show the dark band. `NearField` looking down does not. `Low`
and `Crest` keep the attractive near-field water, with the known
4 m origin hole.

Baseline stills:

- `baseline/lit/HorizonFlat_t0.00.png`
- `baseline/lit/HorizonClose_t0.00.png`
- `baseline/lit/HorizonDown_t0.00.png`
- `baseline/lit/HorizonElevated_t0.00.png`
- `baseline/lit/NearField_t0.00.png`
- `baseline/wire/HorizonFlat_t0.00.png`
- `baseline/wire/HorizonElevated_t0.00.png`

## Root cause

**Confirmed.** The jagged dark horizon band is the join between the
tessellated Gerstner ocean and the native far mesh.

Evidence:

1. Baseline wireframe shows the tessellated water mesh ending at the
   512 m Water Zone, then a flat far plane continuing to the horizon.
2. Baseline LOD overlay shows the same zone-edge cutoff.
3. Setting far-mesh extent to 0 turns the dark band into a black
   cutoff. The far skirt is what fills the view beyond the zone; the
   dark band is the seam, not an empty sky gap.
4. Native Water places that far mesh at
   `SurfaceBaseHeight - MaxWaveHeight`. On this fixture the skirt
   sits about 1.5 m below the wave crests, so the join is a height
   and shading discontinuity.
5. With a 512 m zone, that join sits in the mid-ground of the low
   horizon cameras. A nearly horizontal pitch compresses it into a
   thin screen band, which is where the jagged line and broken
   specular are most obvious.

**Confirmed contributing geometry, not the cause of the band.**
Raising LOD scale, tessellation or tile density changed local
vertex spacing and did not move the zone-edge join.

**Not confirmed as the cause.** Anti-aliasing, precision at 40 km
far-mesh extent, and a wash-sheet overlap. NW05 did not change AA
or global rendering. The far-mesh extent experiment that removed
the skirt also removed the filled horizon, which isolates the
near/far seam. Distant precision remains an unconfirmed hypothesis.

## Experiments

Each capture changed one setting, or one required companion setting,
and did not save the map. Metrics are in
`MyProject/Saved/NativeWaterLab_NW05/analysis/metrics.csv`. The
horizon-row detector is imperfect, especially on elevated views, so
visual inspection is the acceptance check.

### 1. Water mesh LOD and tessellation

| Experiment | Change | HorizonFlat result | Near-field |
| --- | --- | --- | --- |
| `lod_scale_2` | LOD scale 2 | Dark band remains | Low/Crest almost unchanged |
| `tess_8` | Tessellation 8 | Dark band remains | Small Crest/Low diffs |
| `tile_1200` | Tile size 1200 | Dark band remains | Small diffs |
| `local_tess` | Local-only tessellation on the 512 m zone | Dark band remains | Unchanged |

These settings did not remove the artifact. They were not selected.

### 2. Far-mesh configuration

| Experiment | Change | Result |
| --- | --- | --- |
| `far_extent_0` | Far mesh extent 0 | Dark band becomes a black cutoff at the zone edge |
| `far_mat_ocean` | Far material `MI_NW01_Ocean` | Black band; worse than baseline |
| `far_mat_ocean_lod` | Far material `MI_NW01_Ocean_LOD` | Dark band remains |
| `zone_409600_far0` | 4 km zone and far extent 0 | Low cameras stay clean; elevated view shows a cutoff at the 2 km half-extent |

Far-mesh material swaps did not repair the geometry seam. Keeping
`Water_FarMesh` is the native configuration. Far extent 4 000 000
was kept so the ocean still fills the view beyond the zone.

### 3. Water Zone size

| Experiment | Zone | HorizonFlat | Low / Crest vs baseline |
| --- | --- | --- | --- |
| `zone_102400` | 1 km, RT 1024 | Band reduced | Hole starts to soften |
| `zone_204800` | 2 km, RT 1024 | Low cameras clean | Low mean diff 2.632 |
| `zone_409600` | 4 km, RT 1024 | Low cameras clean | Low mean diff 9.736, 28% pixels changed |
| `zone_102400_rt2048` | 1 km, RT 2048 | Same horizon as 1 km | Low 0.472, Crest 0.718 |
| `zone_204800_rt4096` | 2 km, RT 4096 | Low cameras clean | Low 0.388, Crest 0.705 |
| `zone_409600_rt4096` | 4 km, RT 4096 | Low cameras clean | Low 1.533, Crest 1.556 |
| `zone_409600_rt8192` | 4 km, RT 8192 | Low cameras clean | Low 0.461, Crest 0.636 |
| `zone_819200_rt8192` | 8 km, RT 8192 | Low cameras clean | Low 1.372, Crest 1.402 |
| `zone_819200_rt16384` | 8 km, RT 16384 | Capture crashed | D3D12 `E_OUTOFMEMORY` creating 16384² resources |

Expanding the zone moves the near/far join outward and cleans the
low-camera horizons. Expanding the zone without raising Water Info
resolution coarsens the 4 m origin hole. Matching 50 cm/texel
restores the near field: 1 km → 2048, 2 km → 4096, 4 km → 8192.

`r.Water.WaterMesh.MaxDimensionInTiles` defaults to 256. A 4 km zone
at tile size 2400 stays under that cap. An 8 km zone exceeds it and
would bias tile size. The 8 km capture also left the origin hole
coarser than baseline.

### 4. Combined and rejected options

| Experiment | Result |
| --- | --- |
| `zone_409600_lod2` | Horizon already cleaned by the larger zone; LOD 2 did not improve it and the uncompensated RT still damaged the hole |
| `zone_409600_tess8` | Same: tessellation 8 was unnecessary |
| `local_tess_zone_409600` | Black gap. Tessellated water stopped at the 512 m local window while the far mesh still stitched to the 4 km zone edge |

Local-only tessellation is not a horizon fix on this fixture.

## Original 4 km / 8192 experimental result

The first saved NW05 review map used a 4 km zone and Water Info
8192. That configuration cleaned the low-horizon cameras and kept
the near-field hole at 50 cm/texel. It was later replaced on the
saved map because opening it caused severe system memory pressure.

| Setting | NW01 baseline | Original 4 km experiment |
| --- | --- | --- |
| Water Zone extent | 51200 cm | **409600 cm** |
| Ocean extents | 51200 cm | **409600 cm** |
| Water Info resolution | 1024 | **8192** |
| Tile size | 2400 | 2400 |
| Tessellation | 6 | 6 |
| LOD scale | 1 | 1 |
| Far mesh extent | 4 000 000 | 4 000 000 |
| Far mesh material | `Water_FarMesh` | `Water_FarMesh` |
| Ocean materials | `MI_NW01_Ocean` / `MI_NW01_Ocean_LOD` | unchanged |
| Local-only tessellation | off | off |

4 km was originally selected over 2 km because the required elevated
25 m view still looks toward a nearer join at 2 km. 2 km + RT 4096
was already recorded as the cheaper alternative: it also cleans the
low cameras and preserves the near field, with less Water Info
memory. 8 km was rejected because the hole coarsens, the tile-count
cap is exceeded, and the elevated pale band remains.

The original 4 km stills, wireframe and LOD captures remain at:

- `MyProject/Saved/NativeWaterLab_NW05/saved_4km_8192/lit/`
- `.../saved_4km_8192/wire/`
- `.../saved_4km_8192/lod/`
- in-memory experiment stills: `.../zone_409600_rt8192/`

The original 4 km map, probe and apply log are archived at
`MyProject/Saved/NativeWaterLab_NW05/archive_4km_8192/`. Do not copy
that archived map back into `Content` for ordinary review.

The 4 km configuration remains reproducible without opening the
archived map: `capture_nw05.py` experiment `zone_409600_rt8192`
applies those values in memory and does not save. That capture
creates an 8192 Water Info target and should be run only when the
original high-memory result must be regenerated.

## NW05.1 lightweight review map

NW05.1 changed only the saved review map so it can be inspected
without the 8192 memory cost. The saved map now uses the previously
tested 2 km / 4096 configuration.

| Setting | Current saved review value |
| --- | --- |
| Water Zone extent | 204800 cm |
| Ocean extents | 204800 cm |
| Water Info resolution | 4096 × 4096 |
| Tile size | 2400 cm |
| Tessellation | 6 |
| LOD scale | 1 |
| Far mesh extent | 4 000 000 cm |
| Far mesh material | `Water_FarMesh` |

Ocean materials, Gerstner waves, lighting and cameras are unchanged.
Water Info density remains 50 cm/texel: 204800 / 4096 = 50.

The lighter configuration was selected because:

- `zone_204800_rt4096` already cleaned the low-horizon cameras
- Low and Crest diffs versus baseline stayed small: 0.388 and 0.705
- 4 km / 8192 increased process memory by about 1.1 GB and GPU-local
  memory by about 544 MB versus NW01
- opening the 8192 map caused system-wide slowdown
- 16384 caused a D3D12 out-of-memory failure and was not retried

NW05.1 rebuilt `L_NW05_Horizon` from NW01 and applied 2 km / 4096.
It did not load or recreate an 8192 or 16384 Water Info target.

Post-apply probe of the saved map confirmed zone 204800, ocean
extents 204800, RT 4096, tile 2400, tessellation 6, LOD 1, far
extent 4 000 000 and `Water_FarMesh`. A fresh NW01 probe still
shows zone 51200 and RT 1024.

## Before / after

Current lightweight saved stills:

- `MyProject/Saved/NativeWaterLab_NW05/saved/lit/`

Original 4 km saved stills remain in `saved_4km_8192/`. The earlier
in-memory 2 km test remains in `zone_204800_rt4096/`.

Low-camera comparison for the current 2 km review map:

| View | Baseline | NW05.1 saved 2 km / 4096 |
| --- | --- | --- |
| HorizonFlat | jagged dark band, broken far specular | continuous far water, no dark band |
| HorizonClose | same band closer to the camera | continuous far water |
| HorizonDown | band still visible above the near waves | continuous far water |
| HorizonReview | band plus origin hole | band gone; hole remains |
| NearField | near-field looking down | visually unchanged |
| Low | origin hole and near waves | hole preserved |
| Crest | origin hole | hole preserved |

The original 4 km saved stills showed the same low-horizon cleanup.
Wireframe and LOD overlays for that 4 km result remain in
`saved_4km_8192/wire/` and `saved_4km_8192/lod/`.

Wireframe comparison from the original 4 km experiment:

- Baseline `HorizonFlat` / `HorizonElevated`: tessellated mesh ends
  at ±256 m, then a flat far plane.
- 4 km `HorizonFlat`: tessellation continues through the visible
  horizon band.
- 4 km `HorizonElevated`: tessellation continues much farther; a
  remaining far join is still visible near the skyline.

Horizon crops:

- `analysis/baseline_HorizonFlat_horizon.png`
- `analysis/zone_204800_rt4096_HorizonFlat_horizon.png`
- `analysis/saved_HorizonFlat_horizon.png` from the original 4 km
  save is superseded by the current `saved/lit/` stills
- `analysis/baseline_HorizonElevated_horizon.png`

## Performance

These benches measured the original 4 km / 8192 saved map against
NW01. NW05.1 did not rerun the 4 km bench and did not create an
8192 Water Info target. The original numbers are preserved.

Measured on AMD Ryzen 7 7700X and NVIDIA GeForce RTX 4080, DX12/SM6,
1920×1080, screen percentage 100, VSync off, Gameplay camera.
CSV capture 300 frames, first 30 skipped. Both benches ran in the
same session with the Unreal Editor also open.

NW01 CSV:
`MyProject/Saved/NativeWaterLab_NW05/bench_nw01/UserDir/Saved/Profiling/CSV/Profile(20261225_235728).csv`

NW05 CSV:
`MyProject/Saved/NativeWaterLab_NW05/bench/UserDir/Saved/Profiling/CSV/Profile(20261225_235742).csv`

Summaries:
`MyProject/Saved/NativeWaterLab_NW05/bench_nw01/bench_summary.txt`
`MyProject/Saved/NativeWaterLab_NW05/bench/bench_summary.txt`

| Metric | NW01 | Original 4 km / 8192 NW05 |
| --- | --- | --- |
| Frame time | avg 5.429 ms, p50 3.864 ms, p95 14.117 ms | avg 5.758 ms, p50 4.846 ms, p95 11.229 ms |
| GPU | avg 5.137 ms, p50 5.088 ms, p95 5.404 ms | avg 5.292 ms, p50 5.126 ms, p95 5.743 ms |
| Single Layer Water GPU | p50 1.148 ms | p50 1.148 ms |
| Water render-thread exclusive | p50 0.047 ms | p50 0.051 ms |
| Draw calls | p50 60 | p50 60 |
| Physical used memory | p50 3434.5 MB | p50 4530.8 MB |
| GPU local used memory | p50 2442.9 MB | p50 2986.9 MB |

These figures are CSV measurements. Median GPU time rose by about
0.04 ms. Single Layer Water GPU time and draw-call counts stayed
the same. The clear cost is memory: about 1.1 GB more process
memory and about 0.54 GB more local GPU memory, consistent with
the 8192 Water Info target.

A first NW05 bench in this session still contained Water Info
startup hitches after the 30-frame skip. The reported numbers are
from the immediate rerun, which had no stable frame above 50 ms.

An earlier 8 km / RT 16384 capture failed with D3D12
`E_OUTOFMEMORY` while creating 16384×16384 resources. That
configuration is not viable on this machine.

## Remaining limitations

- The elevated 25 m view still shows a pale horizon band on both the
  original 4 km result and the current 2 km review map. Expanding
  the zone to 4 km or 8 km did not remove it. Wireframe and the
  `zone_409600_far0` cutoff show that a far join can still sit near
  the skyline from that height. This remaining band is a confirmed
  leftover, not a fully solved elevated-horizon case. NW05.1 did
  not investigate that elevated band.
- The 4 m origin hole remains a fixture requirement.
- The Water Zone is world-fixed at the origin. A camera or boat that
  travels toward the zone edge would bring the near/far join back
  into view. NW05 did not add zone following.
- Distant water still uses coarser native LODs. NW05 moved the
  far-mesh seam; it did not add a custom far-ocean shader.
- Horizon pixel metrics are a secondary check. Elevated horizon-row
  detection jumped between experiments.
- Packaged builds, other GPUs, and sailing-range cameras were not
  tested.
- Settings were not promoted to NW01, NW02, NW04 or NW04.1.
- The current review map uses 2 km, so the near/far join is closer
  than on the original 4 km experiment. Low cameras remain clean.
  A camera that travels toward the 1 km half-extent would meet the
  join sooner than on the 4 km map.
- 8192 and 16384 Water Info targets remain rejected for ordinary
  review. 16384 must not be retried on this machine.

## How to open and reproduce

1. Open `MyProject/MyProject.uproject` in Unreal Engine 5.9.
2. Open **Content → NativeWaterLab → L_NW05_Horizon**.
3. Pilot `HorizonClose`, `HorizonDown`, `HorizonFlat`,
   `HorizonElevated`, `NearField`, `HorizonReview`, `Low` and
   `Crest`.
4. Compare with **L_NW01_Ocean**, which still uses the 512 m zone.
5. Do not open the archived 4 km map for ordinary review.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw05.ps1" -Mode Probe
& "$tools\run_nw05.ps1" -Mode Capture -Experiment saved
```

The original 4 km / 8192 result can be regenerated in memory with
`-Mode Capture -Experiment zone_409600_rt8192`. That path creates an
8192 Water Info target and is not required to inspect the review map.

Stop for review. Do not copy the NW05 zone or Water Info settings
onto NW01 or later maps until that review is approved. NW04.2
remains unstarted. NW05.2 and the elevated-horizon investigation
remain unstarted.
