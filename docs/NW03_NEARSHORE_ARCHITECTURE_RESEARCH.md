# NW03 — Native Water and Nearshore Simulation Architecture

NW03 is an architecture investigation of Unreal Engine 5.9 water and
fluid systems. It asks which native capabilities can support the
shoreline behaviour Little Boat Game needs, and which gap still
requires a small custom component. It does not implement a solver,
enable plugins, create maps, or start NW04.

The purpose is to choose a sustainable architecture before committing
implementation time.

## Isolation

This milestone wrote only this document. NW01, NW02, WaterLab maps,
WaterLab plugins, project configuration and engine plugins were left
unchanged.

The project still enables only:

- `ModelingToolsEditorMode` (editor)
- `Water`

from `MyProject/MyProject.uproject`. Water Advanced, Niagara Fluids,
Buoyancy and Water Extras are installed with UE 5.9 and are not
enabled in the project.

Engine inspection used the installed UE 5.9.0 tree at
`D:\UnrealEngine\UE_5.9`. Niagara graphs were inspected through
exported asset strings, compiled HLSL fragments and module names.
They were not opened as live editor graphs, and none of these systems
were simulated in a map during NW03.

## Documentation discrepancies

These records were already out of date relative to the repository.
NW03 did not rewrite them.

- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still hands over at
  WaterLab v0.6A. Later WaterLab maps exist and remain waiting for
  review. The NW02 pointer said NW03 had not started.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map.
- `docs/ENGINEERING_NOTES.md` still says NW02 does not start NW03.
- `docs/NW01_NATIVE_OCEAN.md` still lists Water Advanced and Niagara
  Fluids as unverified. That remains true as in-engine experiments.
  NW03 inspected source and assets only.
- `docs/NW02_SHORELINE.md` listed "Water Advanced local shallow water
  on one beach or inlet" as later isolated testing. NW03 answers that
  question from source and asset evidence, and records what still
  needs a live map.

WaterLab history remains historical research. v0.9Swash is a
representation, not a fluid solver, and is not automatically reused.

## 1. Executive summary

Native `WaterBodyOcean` remains the right connected offshore ocean.
NW01 and NW02 already showed that it can render, animate, clip
against an island, keep an inlet visually continuous, and colour
shallow water. It does not transport water onto sand, leave wet sand,
overtop a ridge, or splash around rocks.

UE 5.9 Water Advanced is not a beach solver. It contains two distinct
systems:

1. A pawn-following local interaction grid
   (`UShallowWaterSubsystem` / `Grid2D_SW_WaterBody`) that perturbs an
   existing Water Body surface around the player.
2. A river source-and-sink shallow-water actor
   (`AShallowWaterRiver` / `Grid2D_SW_River`) that can live-simulate or
   bake a spline river, then blend toward an ocean or lake.

Neither system is implemented as persistent beach swash driven by the
native Gerstner ocean. The interaction grid is off by default, follows
the pawn, covers 20 m by default, and fades after the pawn leaves the
water. The river system requires source river Water Bodies.

Niagara Fluids Grid2D shallow water can transport a local water sheet
over a bottom contour, including dry cells. That is genuine local
transport. The installed templates are pool, drop and particle
collision fixtures. They have no native ocean boundary, no Gerstner
forcing, and no world-scale shoreline coverage.

The simplest sustainable architecture is therefore:

1. Native Water for the connected offshore ocean, waves, colour,
   queries and later buoyancy.
2. A small custom nearshore representation for beach wash, retreat,
   wet sand and scripted overtopping, driven by the native ocean
   phase and terrain height.
3. Terrain wetness from that nearshore state.
4. Localised foam and splash as visual effects around rocks and steep
   banks.

Water Advanced interaction, Niagara splash, and the older Water
plugin FluidSimulation content can remain optional quality
enhancements. They should not become gameplay dependencies.

This recommendation prefers a representation over a custom fluid
solver because the game needs charming, readable shoreline motion,
and WaterLab already showed that a moving-front sheet can do that
without replacing Unreal's ocean.

## 2. UE 5.9 source and plugin findings

### 2.1 Installed plugins

| Plugin | Location | Status in engine | Enabled in project |
| --- | --- | --- | --- |
| Water | `Engine/Plugins/Experimental/Water/Water.uplugin` | Experimental, `EnabledByDefault: false` | Yes |
| Water Advanced | `Engine/Plugins/Experimental/WaterAdvanced/WaterAdvanced.uplugin` | Experimental, depends on Niagara, NiagaraFluids, Water, Buoyancy | No |
| Niagara Fluids | `Engine/Plugins/FX/NiagaraFluids/NiagaraFluids.uplugin` | Beta | No |
| Buoyancy | `Engine/Plugins/Experimental/Buoyancy/Buoyancy.uplugin` | Experimental, depends on Water and ChaosUserDataPT | No |
| Water Extras | `Engine/Plugins/Experimental/WaterExtras/WaterExtras.uplugin` | Samples and test maps, "Not intended to be used directly in a shipping product" | No |

Water itself depends on Landmass, Niagara, GeometryProcessing and
BlueprintMaterialTextureNodes. Enabling Water therefore already
brings Niagara into the project. Niagara Fluids is a separate plugin.

### 2.2 Native Water ocean

Relevant source:

- `UWaterBodyOceanComponent::GenerateWaterBodyMesh` in
  `Engine/Plugins/Experimental/Water/Source/Runtime/Private/WaterBodyOceanComponent.cpp`
  builds the ocean as a triangulated XY surface with a spline island
  hole.
- `UWaterBodyComponent::IsFlatSurface` in
  `WaterBodyComponent.cpp` returns true for lakes and oceans.
- `UWaterBodyComponent::TryQueryWaterInfoClosestToWorldLocation` in
  the same file is the native query path.
- `UWaterTerrainComponent` in `WaterTerrainComponent.h` lets
  non-landscape primitives write into Water Info.

Verified NW01 and NW02 behaviour still stands:

- The ocean renders and animates.
- Gerstner waves work.
- Water Mesh and depth colour work.
- The ocean can be clipped against an island.
- Inlets can remain visually connected.
- Terrain clipping produces a hard shoreline.
- A submerged basin inside the ocean spline can look wet from
  heightfield depth without water crossing a ridge.

Ocean queries treat the water plane as the ocean component Z, plus
optional height offset. Wave height is added only when
`EWaterBodyQueryFlags::IncludeWaves` is set. Ocean and lake depth
prefer `ALandscapeProxy::GetHeightAtLocation`. If no landscape height
is found, ocean depth falls back to `r.Water.OceanFallbackDepth`,
default `3000` cm. NW02 used a static-mesh island with
`UWaterTerrainComponent`. That path writes Water Info for rendering.
It is not the query-depth source in `WaterBodyComponent.cpp`.

`UBuoyancySubsystem` in
`Engine/Plugins/Experimental/Buoyancy/Source/Runtime/Private/BuoyancySubsystem.cpp`
queries `TryQueryWaterInfoClosestToWorldLocation` with location,
normal, velocity and depth. Native buoyancy therefore inherits the
ocean query rules above. The Buoyancy plugin is not enabled in this
project.

### 2.3 Water Advanced

Plugin description: "Collection of easy to use water simulation
systems built on the Niagara Fluids and Water plugins."

Source and assets show two products, not one shoreline system.

**Interaction subsystem**

- `UShallowWaterSettings` defaults:
  - Niagara system `/WaterAdvanced/Niagara/Systems/Grid2D_SW_WaterBody`
  - collision channel `/WaterAdvanced/Niagara/DataChannels/NDC_ShallowWater`
  - ocean patch `/WaterAdvanced/Niagara/Systems/Grid2D_OceanPatch`
  - MPC `/Water/Materials/MPC/MPC_Water`
  - `UseDefaultShallowWaterSubsystem = false`
  - `OutputVelocity = false`
- `FShallowWaterSimParameters`: `WorldGridSize = 2000` cm,
  `ResolutionMaxAxis = 512`
- `UShallowWaterSubsystem::IsShallowWaterAllowedToInitialize` returns
  `false`
- `UBasicShallowWaterSubsystem` creates only when
  `UseDefaultShallowWaterSubsystem` is true
- Subsystem creation also requires rendering and refuses dedicated
  servers and split screen
- `r.ShallowWater.FadeOutWait` defaults to 15 seconds

Runtime behaviour in `ShallowWaterSubsystem.cpp`:

- The sim activates while a pawn or tracker overlaps a Water Body,
  then remains for the fade-out wait.
- The grid snaps to the most relevant pawn XY.
- `WaterHeightAtParent` is taken from a native water query.
- Water Info texture sampling is enabled by default through
  `r.ShallowWater.UseWaterInfoTexture`.
- Output is `NormalRT` (`RGBA16f`) and optional `VelocityRT`
  (`RG16f`).
- Materials receive MPC values `SimLocation`, `FluidSimSize` and
  `FluidSimResolution`.

The compiled `Grid2D_SW_WaterBody` graph contains actual shallow-water
modules: advection, velocity update with friction and dissipation,
bottom contour, collision force, depth-grid fade, dry/wet
extrapolation, and a moving window that shifts the grids as the pawn
moves. It also contains `SecondsUntilDestroyed`, which fades water
height as the interaction sim times out. It contains no `Gerstner`,
`Ocean`, `Beach` or `Shore` strings. Water Info is used as the
parent water-body state. That is coupling to an existing Water Body,
not a beach boundary that pushes water onto dry sand.

**River actor**

- `UShallowWaterRiverComponent::Rebuild` returns immediately if no
  source river Water Bodies are specified.
- Default `ResolutionMaxAxis = 512`, `SourceSize = 1000`,
  `NumSteps = 10`, `SimSpeed = 10`.
- Landscape bottom contour is captured separately from other actors.
- The Niagara system is `/WaterAdvanced/Niagara/Systems/Grid2D_SW_River`.
- The graph has a `Source and Sink` stage, spline matching, bottom
  capture, foam advection, and Water Info decode helpers.
- `UFFTOceanPatchSubsystem` produces `OceanNormalRT` from
  `Grid2D_OceanPatch`. That patch is a Phillips/FFT detail-normal
  source. It is not a Gerstner ocean boundary.
- A baked result can be stored on
  `UBakedShallowWaterSimulationComponent`.
- River-to-ocean and river-to-lake transition materials exist under
  `/WaterAdvanced`.

Baked shallow-water queries can affect a Water Body only when
`UseBakedSimulationForQueriesAndPhysics()` is true. Even then,
`TryQueryWaterInfoClosestToWorldLocation` uses baked height and
normal only for non-flat surfaces. Oceans keep the flat plane height.
Baked depth and velocity can still be substituted when a valid bake
is attached.

### 2.4 Niagara Fluids

`NiagaraFluids.ush` contains volume helpers. The shallow-water solver
lives in Niagara assets, not in that shader file.

Installed 2D liquid templates:

- `/NiagaraFluids/Templates/Liquid/2D/Systems/ShallowWater/Grid2D_SW_Pool`
- `Grid2D_SW_Drop`
- `Grid2D_SW_ParticleCollisions`
- emitters `ShallowWater_Emitter`, `ShallowWaterEmitter`,
  `ShallowWater_Secondary_Emitter`, `ShallowWaterCollisionParticles`
- FLIP systems `Grid2D_FLIP_Pool`, `Grid2D_FLIP_Hose`,
  `Grid2D_FLIP_Splash`
- `FoamGridEmitter`
- `OceanSurface_Emitter`

`Grid2D_SW_Pool` and `Grid2D_SW_Drop` share the same shallow-water
module family as Water Advanced: init with an optional water drop,
bottom contour from landscape or capture, advection, velocity
friction, depth-grid fade, and dry/wet extrapolation. They contain no
`WaterInfo`, `Gerstner` or `Ocean` strings. They are local-domain
templates.

3D FLIP templates and `SandSystem` exist. They are volumetric or
granular effects, not a persistent ocean shoreline.

### 2.5 Other native Water content

The Water plugin still ships older FluidSimulation content under
`Engine/Plugins/Experimental/Water/Content/FluidSimulation/`:

- `BP_FluidSim_01`
- `ShallowWaterSimComponent`
- `WaveFoamSimComponent`
- maps `WaterFluidSimtestShallow` and `Fluidsim_Terrain`
- materials including `M_Fluid_Sim_01` and
  `M_Advect_Height_ShoreSim`

`UWaterSubsystem` still exposes `r.Water.EnableShallowWaterSimulation`
and `r.Water.ShallowWaterRenderTargetSize` (default 1024).
`SampleFluidSimulation` maps a local `NormalAndHeight` / `Velocity`
sim into water materials and can fade Gerstner waves where the sim is
deep enough. `BeachFoam` is a material layer driven by depth, foam
textures and optional `FoamRT`. `Wetness` is a material function that
wets a surface from water Z versus terrain Z.

These are native artistic and local-sim hooks. They are not a
persistent shoreline solver. `M_Advect_Height_ShoreSim` comments
mention "Wave Shore Interactions", but that is still the older
render-target ripple path, not a verified beach transport system.

Water runtime source has no Runtime Virtual Texture integration.
Water Advanced river bakes can optionally use virtual textures for
baked sim and normal maps (`bUseVirtualTextures`).

## 3. Verified capabilities versus assumptions

### Verified by NW01, NW02, or engine source

| Claim | Evidence |
| --- | --- |
| Native ocean renders and animates | NW01 |
| Native Gerstner waves work | NW01 |
| Ocean clips against an island | NW02 |
| Inlet can stay visually connected | NW02 |
| Shallow/deep colour works | NW01, NW02 |
| Terrain clipping is a hard shoreline | NW02 |
| Native ocean does not wash sand, wet sand, overtop, or splash | NW02 |
| Basin wetness can be a heightfield artefact | NW02 |
| Water Advanced interaction sim is pawn-following and off by default | `ShallowWaterSettings`, `BasicShallowWaterSubsystem`, `ShallowWaterSubsystem.cpp` |
| Water Advanced river sim requires source river Water Bodies | `UShallowWaterRiverComponent::Rebuild` |
| FFT ocean patch supplies normals, not Gerstner coupling | `FFTOceanPatchSubsystem`, `Grid2D_OceanPatch` strings |
| Niagara Grid2D SW templates have dry/wet cells and local transport modules | `Grid2D_SW_Pool`, `ShallowWater_Emitter` strings |
| Niagara pool/drop templates have no Water Info or Gerstner inputs | asset string search |
| Ocean queries use a flat plane; depth prefers Landscape | `WaterBodyComponent.cpp` |
| Project does not currently enable Water Advanced, Niagara Fluids or Buoyancy | `MyProject.uproject` |

### Assumptions that remain unverified in a live map

- Exact visual quality of Water Advanced interaction on the NW02
  ocean.
- Whether a river actor can be forced to behave like a beach if
  sources, sinks and spline matching are abused.
- Whether Niagara Fluids Grid2D can be given a custom ocean boundary
  with acceptable seams.
- Cost of one 512² Grid2D sim on the project's DX12/SM6 target, and
  on a lower-end desktop GPU.
- DX11/SM5 behaviour of Niagara Fluids and Water Advanced.
- Native query accuracy beside the NW02 mesh island, banks and
  waterline.
- Landscape as the terrain source. NW01 Python Landscape creation
  remained unreliable.
- Packaged non-editor behaviour of any of these systems.

### Visual effects that are not water transport

- Depth colour, foam textures, `BeachFoam`, and `Wetness` change
  appearance.
- Water Advanced interaction normals change the parent water surface
  appearance inside a moving 20 m window.
- FFT ocean-patch normals add detail.
- NW02 basin wetness is rendered height, not flow across the ridge.
- WaterLab v0.9Swash is a moving-front representation.

A convincing picture of wash is not evidence that water volume moved.

## 4. Water Advanced assessment

### How the shallow-water simulation works

Both Water Advanced products run Niagara Grid2D shallow-water
systems. The graphs advect a water-height field, update velocity from
gravity, friction and dissipation, collide with scene geometry, and
treat near-zero depth as dry. That is a real 2D height-field solver
inside a bounded grid.

The C++ wrappers decide where that grid lives and what it is for.

The interaction subsystem places one moving window on the player and
writes normals, and optionally velocity, back onto Water Body
materials. The river actor places a domain around source and sink
rivers, captures the bottom, optionally bakes the result, and can
replace river rendering and queries.

### Transport versus visual interaction

The Niagara graphs do transport water inside their grids. The
interaction product is still primarily a local visual interaction
layer:

- it exists only near an overlapping pawn
- it follows that pawn
- it fades out after 15 seconds
- default output is normals, with velocity off
- it samples the parent Water Body rather than owning the shoreline

The river product is a local transport solver for rivers. It is not
wired as an ocean beach.

### Initially dry terrain, wet/dry, overtopping

The Grid2D modules distinguish wet and dry cells and can extrapolate
velocity into dry areas. A drop template can start from a local
water volume. That is wet/dry capability inside the grid.

Water Advanced does not expose a beach workflow that starts with dry
sand, receives Gerstner run-up, and leaves a retreating sheet. The
interaction sim is centred on a pawn already overlapping water. The
river sim fills from source boxes along a spline.

Overtopping would require water to leave the parent Water Body
surface and occupy previously dry terrain. The interaction grid
perturbs an existing water body. The river grid is bounded by river
bodies and spline matching (`RemoveOutsideSplineAmount` defaults to
50). Neither path is implemented as ridge overtopping into a basin.

### Boundary forcing from the native Gerstner ocean

`Grid2D_SW_WaterBody` samples Water Info and parent water height. It
does not contain Gerstner evaluation. `Grid2D_SW_River` can read
Water Info height, ground height and flow velocity, and can blend
FFT ocean-patch normals. `Grid2D_OceanPatch` is a separate spectral
ocean used for detail normals.

There is no source or asset evidence of a beach boundary that injects
native Gerstner phase, direction and height as incoming swash.

### Curved beaches, inlets, arbitrary terrain

A Grid2D bottom contour can follow landscape or captured meshes, so
the solver itself is not limited to a straight beach. The shipped
wrappers are limited by domain:

- interaction: one 20 m pawn-centred square
- river: one domain around source/sink river bodies

Multiple islands and several simultaneous beaches are outside that
design. Curved coasts would need either many domains or a custom
wrapper.

### Interaction with WaterBodyOcean and Water Mesh

The interaction subsystem updates Water Body MIDs with sim textures
and MPC placement. That can composite ripples onto the native ocean
material. It does not replace Water Mesh, ocean clipping, or ocean
queries.

The river actor can assign river and river-to-ocean transition
materials, and can bake data onto a Water Body. Ocean query height
remains the flat plane even if a bake is attached.

### Resolution, coverage, persistence, performance

| Item | Interaction sim | River sim |
| --- | --- | --- |
| Default coverage | 20 m × 20 m | Bounds of source/sink rivers |
| Default resolution | 512 | 512 on the long axis |
| Update | While pawn overlaps water, plus 15 s | Live tick or baked |
| Persistence | Local and temporary | Can bake for a river reach |
| World shoreline | No | No |
| Dedicated server | Not created | Render path refused |
| Split screen | Disabled | Not the interaction path |

A 512² `RGBA16f` normal target is about 2 MB, plus optional velocity
and Niagara Grid2D working buffers. Cost is dominated by GPU sim
stages, scene captures and material sampling, not by that one
texture. Live river sim also runs `NumSteps = 10` substeps by
default.

Water Advanced is suitable as a local interaction or river feature.
It is not suitable as the persistent world shoreline.

### Suitability for Little Boat Game

Water Advanced should not be the nearshore architecture. Enabling it
would add four plugins, an experimental solver, and a local effect
that still would not meet wash, retreat, wet sand or overtopping.

A later optional interaction pass could add boat and character
ripples on the native ocean. That is a quality enhancement.

## 5. Niagara Fluids assessment

### Can it simulate shallow water over terrain?

Yes, as a local Grid2D height field. `ShallowWater_Emitter` and
`Grid2D_SW_Pool` compute a bottom contour from landscape or scene
capture, initialise water, advect it, apply gravity and friction,
and fade shallow cells.

### Can it represent a continuous water sheet?

Yes, inside the grid. Water height is a continuous 2D field, and
render height can be extrapolated and smoothed. Continuity with the
native ocean is a separate problem the templates do not solve.

### Transport, wet/dry, overtopping

The modules transport water and distinguish dry cells. If the bottom
contour includes a ridge and a basin, a live Grid2D sim could in
principle send water over that ridge. That capability is inferred
from the solver modules and still needs an in-engine experiment. The
shipped templates do not demonstrate beach overtopping.

### Native ocean boundary

`Grid2D_SW_Pool` and `Grid2D_SW_Drop` have no Water Info or Gerstner
inputs. `OceanSurface_Emitter` is an FFT ocean surface, not a
shoreline coupler. A native-ocean boundary would have to be authored.

### Curved coasts, inlets, multiple shorelines

A rectangular grid can cover a curved beach or inlet if the domain
is large enough and the bottom contour is captured. Cost then grows
with area and resolution. Several islands would need several grids
or one very large grid. The templates provide neither streaming nor
a world manager.

### Cost and scaling

Grid2D shallow water is cheaper than 3D FLIP and still expensive
relative to a representation. A 512² grid with several sim stages,
captures and collisions is a local GPU effect. Scaling it to every
visible beach, at sailing-camera distances, is a different product.

FLIP pool, hose and splash templates are local cinematic or gameplay
splashes. They are not world water.

### Local effect versus authoritative simulation

Niagara Fluids can be a visually convincing local effect, and Grid2D
SW can be a local authoritative height field inside its domain. It
does not currently provide:

- a persistent world ocean
- native Water Mesh continuity
- boat queries and buoyancy
- Gerstner phase matching
- multi-island coverage

Using Niagara Fluids as the shoreline authority would still require a
custom coupling, query and streaming layer. That is a larger custom
architecture than the game needs.

## 6. Terrain compatibility

Future islands may mix Landscape, procedural static meshes and
authored modular meshes. The water architecture must not silently
require one of those.

### Native Water

| Terrain | Rendering / Water Info | Ocean queries |
| --- | --- | --- |
| Landscape | Native landscape path | Depth from landscape height |
| Static mesh with `UWaterTerrainComponent` | Can write Water Info, as NW02 did | Depth still looks for Landscape; otherwise ocean fallback 3000 cm |
| Modular meshes | Same as static mesh if registered as water terrain | Same query limitation |

NW02 proved mesh terrain can clip and colour the ocean. It did not
prove mesh-terrain query depth. Boat buoyancy near a mesh island
needs a later query test, and may need a project query helper that
uses the same terrain the renderer uses.

### Water Advanced

The interaction sim can sample landscape or capture a bottom
contour. `Use Landscape` defaults false in the inspected
`Grid2D_SW_WaterBody` pins, with capture available. The river actor
auto-collects Landscape and Landscape streaming proxies, and
separately captures other bottom-contour actors. Mesh terrain is
possible for the river path, with extra setup. Neither path removes
the domain limits above.

### Niagara Fluids

Grid2D SW can use `NiagaraDataInterfaceLandscape` or a captured
bottom. Mesh and modular terrain can be captured if they render into
the capture. Landscape is the convenient path, not the only possible
path. Capture quality on thin modular pieces needs an experiment.

### Custom nearshore representation

A representation can sample whatever height source the island
pipeline publishes: landscape height, mesh traces, or a baked island
height field. That is the most terrain-agnostic option, provided the
project owns one nearshore height query.

### Recommendation for terrain

Keep native Water for the ocean. Publish one island height source
for rendering, queries and nearshore wash. Do not adopt a shoreline
system that only works cleanly on Landscape.

## 7. Proposed hybrid architecture

### Recommended split

1. **Native Water ocean.** Connected offshore water, Gerstner waves,
   Water Mesh, depth colour, and the query authority for boats.
2. **Nearshore representation.** A thin beach sheet driven by native
   wave phase, direction and height, plus terrain height. It advances
   up sand, thins, loses momentum, retreats, and can cross a low
   ridge when the incoming wave is high enough.
3. **Terrain wetness.** Residual wet sand from the nearshore state,
   drying over time. `Wetness` can help the material response; the
   wetness state itself has to be owned by the nearshore layer.
4. **Local foam and splash.** Depth foam, rock contact foam, and
   short Niagara or particle splashes. These are visual.

Water Advanced and Niagara Fluids stay optional.

### Communication and continuity

**Surface height and velocity.** Offshore, height and velocity come
from native Water queries, with Gerstner included when requested.
Nearshore, the representation should start from the same ocean plane
and Gerstner phase so the sheet leaves the waterline in time with
the visible waves. The representation does not need to become a
second ocean.

**Water volume.** The nearshore sheet is a visual and wetness volume
on the beach. It is not a second conserved ocean. Boats continue to
float on native queries until they ground on terrain.

**Wave phase and direction.** Drive the wash from the same Gerstner
evaluation the ocean uses, or from a published ocean time and wave
set. Do not invent a second wave clock.

**Queries and buoyancy.** Keep `TryQueryWaterInfoClosestToWorldLocation`
as the offshore authority. Add a project nearshore query only if
boats must sample the wash film. Until then, grounding on terrain is
enough. Mesh-island depth queries need a fix or helper regardless of
the wash layer.

**Simulated versus non-simulated areas.** The ocean remains
everywhere the Water Mesh draws it. The nearshore layer exists only
on beaches, inlets and shallow shelves that need wash. Far islands
can show the clipped native shoreline until the player is close.

**Boats approaching shore.** Offshore: native waves and queries.
Near the beach: native queries plus terrain collision. The wash
sheet should pass under or around the hull visually without becoming
the buoyancy surface, unless a later boat test proves that is
needed. Leaving shore reverses the same split.

### Why this is the smallest bridge

NW02 showed the missing behaviours. Native Water already supplies
the connected ocean. Water Advanced and Niagara Fluids do not supply
a persistent Gerstner-driven beach. WaterLab already showed that a
moving-front sheet can read as wash without a fluid solver. The
smallest custom component is therefore a nearshore representation
and wetness layer, not a replacement ocean and not a world fluid
solver.

## 8. Performance and hardware considerations

NW01 and NW02 were measured on DX12/SM6 with an RTX 4080. Those
numbers describe the native ocean fixture, not a nearshore solver.

Project configuration currently targets:

- Windows default RHI DX12
- D3D12 SM6, with D3D11 SM5 still listed
- Desktop / Maximum hardware
- ray tracing and Substrate enabled

That is a high editor/desktop target. The game should not require
that class of GPU.

| System | Likely cost | Role |
| --- | --- | --- |
| Native Water ocean | Already acceptable on the NW01/NW02 fixture at 1080p on the test machine | Essential |
| Nearshore representation | Material, a beach mesh or sheet, and a small CPU/GPU state update | Essential for shoreline goals |
| Wetness | Texture or vertex history on nearby beaches | Essential for residual wet sand |
| Foam / splash | Local particles or material foam | Visual; can scale down |
| Water Advanced interaction | 512² Niagara Grid2D around the pawn | Optional quality |
| Water Advanced river live sim | 512², 10 substeps, captures | Not needed for ocean beaches |
| Niagara Fluids Grid2D | Local GPU sim per domain | Optional experiment, not baseline |
| 3D FLIP | High local cost | Unsuitable as world water |

Lower-end desktop GPUs should keep native Water and a cheap
nearshore sheet. Grid2D fluid sims should be optional, and should be
measured on DX12/SM6 and, if DX11 remains a target, on SM5 before
anyone depends on them.

Memory for a representation is a beach sheet, wetness history and
foam. Memory for Water Advanced is render targets, Niagara grids and
optional baked river textures. Multiple live Grid2D domains scale
poorly.

Packaging requires only the plugins the chosen architecture enables.
The recommended baseline stays on the Water plugin already enabled.
Water Advanced would also pull Niagara Fluids and Buoyancy.

## 9. Risks and unknowns

- Water Advanced and Niagara Fluids were not run in a map during
  NW03. Visual quality and cost remain unmeasured.
- Niagara graphs were inspected from asset strings and compiled
  fragments, not from a live debugger.
- A determined river-actor setup might produce unexpected beach-like
  flow. Source still shows it is a river source/sink system.
- Mesh-island query depth is a known source gap and an unmeasured
  gameplay risk.
- Landscape remains unproven in this project's Python workflow.
- A representation can look wrong at inlets, ridges and rock
  contacts if continuity with the native ocean is weak.
- Wetness that never dries, or wash that floods inland, would fail
  the shoreline goals even if the ocean is correct.
- Enabling experimental plugins later can change packaging and
  platform support.
- Documentation drift will continue unless later milestones update
  the roadmap and engineering notes. NW03 did not edit those files.

In-engine experiments still required before any later implementation
is treated as proven:

1. Native water queries and buoyancy beside the NW02 mesh island,
   banks and waterline.
2. Optional one-beach Water Advanced interaction capture, only to
   confirm it remains a local ripple overlay.
3. Optional Niagara Grid2D pool-on-slope capture, only if a later
   quality pass wants local transport.
4. DX11/SM5 and a lower-end GPU, if those remain shipping targets.
5. Landscape versus mesh terrain for Water Info and queries.

## 10. Recommended next prototype milestone

**NW04 — Native ocean nearshore wash representation.**

NW04 should stay isolated from NW01, NW02 and WaterLab. It should
use the native ocean as the connected water, add one sandy beach
sheet driven by the native Gerstner phase, and show:

- waves arriving at sand
- a thinning sheet washing inland
- retreat
- residual wet sand that dries
- a readable join with the native ocean

It should not enable Water Advanced or Niagara Fluids unless a
separate optional probe is explicitly requested. It should not
replace native queries. It should not begin boats.

Acceptance should be visual and diagnostic: the sheet follows the
ocean phase, dry sand above the run-up stays dry, retreat leaves
fading wetness, and the ocean remains the query authority.

## 11. Prioritised implementation roadmap

1. **Keep native Water as the ocean.** Preserve NW01 and NW02
   findings. Fix or wrap mesh-terrain query depth before boats.
2. **NW04 nearshore wash representation** on one native-ocean beach.
3. **Wetness and drying** driven by that wash state.
4. **Inlet and curved-beach continuity** on a second isolated map.
5. **Ridge overtopping and basin wetting by the wash layer**, with
   captures that distinguish flow from heightfield wetness.
6. **Rock and steep-bank foam/splash** as local visual effects.
7. **Boat approach and grounding** against native queries and
   terrain.
8. **Optional Water Advanced interaction** only after the shoreline
   baseline works, and only as a quality toggle.
9. **Optional Niagara splash** for local impacts, not as world water.
10. **Hardware scaling**: lower resolution, fewer beaches updated per
    frame, and a packaged-build measurement on the intended minimum
    GPU.

Do not start a custom shallow-water solver unless NW04 and the later
inlet/ridge tests show that a representation cannot meet the
shoreline goals.

## Architectural options compared

### 1. Native Water alone, with artistic shoreline enhancements

- **Advantages:** already verified offshore and at clipped coasts;
  cheapest; no new plugins; queries already exist.
- **Limitations:** hard shoreline; no wash, wet sand, overtopping or
  rock splash.
- **Complexity:** low.
- **Performance:** already measured on the NW01/NW02 fixture.
- **Maintenance:** low.
- **Boats and islands:** good ocean queries, with the mesh-terrain
  depth caveat.
- **Shoreline goals:** fails wash, retreat, wet sand and overtopping.

### 2. Native Water plus Water Advanced

- **Advantages:** real Grid2D solver; river bake path; local
  interaction ripples; some Water Body material integration.
- **Limitations:** experimental; extra plugins; interaction sim is
  pawn-local and off by default; river sim needs source rivers; no
  Gerstner beach boundary; ocean query height ignores baked sim
  height.
- **Complexity:** high for a result that still misses the beach
  workflow.
- **Performance:** one or more 512² Niagara grids, captures and
  substeps.
- **Maintenance:** high, because the plugin is experimental and
  split across Niagara assets.
- **Boats and islands:** interaction follows one pawn; rivers are
  local reaches.
- **Shoreline goals:** does not provide persistent beach swash.

### 3. Native Water plus Niagara Fluids

- **Advantages:** Grid2D SW can transport a local sheet and handle
  dry cells; templates exist.
- **Limitations:** beta; local domains; no native ocean boundary;
  no world coverage; coupling and queries would be custom.
- **Complexity:** high once ocean continuity is required.
- **Performance:** acceptable for one local effect; poor as many
  persistent beaches.
- **Maintenance:** high.
- **Boats and islands:** would need a custom query bridge.
- **Shoreline goals:** possible inside a lab domain; not a
  sustainable world shoreline.

### 4. Native Water plus a custom lightweight nearshore solver

Here "solver" means a small nearshore system. The recommended form
is a representation, not a new fluid PDE.

- **Advantages:** can be driven by native Gerstner phase; can follow
  arbitrary terrain height; can wet and dry sand; can stay cheap;
  keeps native Water as the ocean.
- **Limitations:** not physically conserved water; overtopping is
  authored; must be art-directed to stay continuous with the ocean.
- **Complexity:** moderate, and smaller than adopting a fluid plugin
  plus custom coupling.
- **Performance:** suitable for lower-end desktop GPUs if limited to
  nearby beaches.
- **Maintenance:** owned by the project, but small if it stays a
  representation.
- **Boats and islands:** ocean queries stay native; nearshore can
  remain visual until boats need it.
- **Shoreline goals:** can meet the visual and wetness goals NW02
  showed missing.

### 5. A more extensive custom water architecture

- **Advantages:** full control of transport, queries and terrain.
- **Limitations:** replaces work Unreal already does well; high
  cost; against the guiding principle of this investigation.
- **Complexity:** very high.
- **Performance:** unknown and easy to get wrong.
- **Maintenance:** very high.
- **Boats and islands:** would have to rebuild queries and buoyancy.
- **Shoreline goals:** possible, and unnecessary unless later tests
  prove the representation insufficient.

## Recommendation

Adopt option 4 in its smallest form:

**Native Water ocean + a custom nearshore wash and wetness
representation + local foam and splash.**

Keep Water Advanced and Niagara Fluids as optional later
enhancements. Do not make them shoreline dependencies. Do not build
a replacement ocean.

The demonstrated gap is beach motion, wet sand, overtopping and
contact effects. The smallest custom component that bridges that gap
is a Gerstner-driven nearshore sheet with wetness, not a world fluid
solver.

## Stop

NW03 stops here. No plugin was enabled. No map was created. No
solver was implemented. NW04 has not started.
