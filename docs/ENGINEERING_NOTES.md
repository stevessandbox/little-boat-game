# Little Boat Game — engineering notes

Keep this document current with significant implementation changes. Update the
relevant sections, including verification and remaining limits. The
[research findings](ENVIRONMENT_RESEARCH_FINDINGS.md) describe goals, not a
list of shipped features. See the [water and world roadmap](WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md)
for proposed work and acceptance criteria. The architecture investigation is [NW03 nearshore architecture](NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md).
Retired WaterLab, NativeWaterLab and SW01 findings are consolidated in
[water experiment history](WATER_EXPERIMENT_HISTORY.md).

## Current project state

This section is the current baseline. Later sections keep measured
history from earlier WaterLab, NativeWaterLab and SW01 work. Those
later sections describe experiments. They are not a production
contract.

### Water architecture

The preferred visual water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
That map is the custom Gerstner lagoon with terrain-contact
shading. It is the visual comparison for later isolated maps.

Unreal Engine 5.9 native Water is a leading architectural
candidate. It is not an unconditional final production decision.

- v08.6 recorded the untouched native Water system on an isolated
  island.
- v08.7 established that native Water supports Water Bodies,
  Water Info, underwater rendering, queries and basic native
  pontoon buoyancy on a simple hull.
- v08.8 explored artistic tuning with duplicated native water
  material instances and Gerstner wave assets.
- v08.8 Art B is the current promising native-water visual
  configuration.
- v08.8 remains an isolated experiment. It has not been promoted.

Horizon artifacts remain a known, consciously deferred issue.
They include the Water Zone / far-mesh join and the pale distant
band recorded on native Water maps.

Current unresolved native-water issues include beach terrain
shape, the pale shallow-water band, jagged Water Info shoreline
edges, and underwater visual development.

Native Water findings and limits are in
[WaterLab v08.6 vanilla water](WATERLAB_V086_VANILLA_WATER.md),
[WaterLab v08.7 native water review](WATERLAB_V087_NATIVE_WATER_REVIEW.md)
and
[WaterLab v08.8 native water art](WATERLAB_V088_NATIVE_WATER_ART.md).

### Preferred reef visual baseline

The preferred starting point for naturally occurring reefs is
**NearBalanced water + Organic coral**.

This is an approved visual direction. It is not a promotion of
Prototype 12.2 or 12.3, and it does not replace the other looks.

Keep every alternative available:

- Water: ClearRead, NearBalanced, LayerAlt.
- Coral: Original, Refined, Organic.

ClearRead remains the water control. Original coral remains the
Prototype 09 palette. Refined coral remains the Prototype 12.2
palette. Organic coral remains the Prototype 12.3 palette.
Prototype 12.3 `L_WaterLookViewer` remains the interactive
comparison viewer. Original coral materials, production water
materials, and Prototypes 12.2 and 12.3 stay unchanged.
Prototype 12.4 is an isolated investigation of the remaining
diagonal surface pattern. It does not change this baseline.
Prototype 13 is an isolated ground and shore investigation on
a copy of Prototype 12.4. It does not change this baseline.
Prototype 13.1 is an isolated Combined-ground refinement and
foreground-rock review on a copy of Prototype 13. It does not
change this baseline.
Prototype 13.2 is an isolated hybrid ground and rock-composition
review. It starts from Prototype 13 Combined. It does not
change this baseline.
Prototype 14 is an isolated beach-crab and land-wildlife
foundation on a copy of Prototype 13.2. It does not change
this baseline.
Prototype 14.1 is an isolated crab-visibility investigation
on that same lab map. It does not change this baseline.
Prototype 14.2 is an isolated crab-presentation and footprint
investigation on a copy of that lab map. It does not change
this baseline.
Prototype 14.3 is an isolated footprint-pairing and crab-
separation investigation on a copy of the Prototype 14.2 lab.
It does not change this baseline.
Prototype 14.4 is an isolated anatomical-track and crab-
separation investigation on a copy of the Prototype 14.3 lab.
It does not change this baseline.
A 2027-01-01 visual clarity investigation measured Sheltered
Isle rendering on the Prototype 14.4 lab. The project then
used TSR and automatic desktop screen percentage. At 1600×900
that curve rendered below native resolution. Native 100%
screen percentage recovered foliage clarity while keeping the
painterly materials. A follow-up experiment now sets project
`r.ScreenPercentage=100` in `DefaultEngine.ini`. Runtime
`-game` and Play both kept TSR and rendered at native
resolution. This is not yet a final production-wide visual
decision. Nothing is promoted. See
`MyProject/Tools/IslandStyle/VisualClarity/README.md`,
`MyProject/Saved/IslandStyle/VisualClarity/REPORT.md`
and `MyProject/Saved/IslandStyle/VisualClarity/Native100/REPORT.md`.

NearBalanced keeps ClearRead absorption and refraction and
softens near normals to 0.14. Organic is the quieter natural
palette. Together they are the starting look for later reef
placement. Other regions or narrative needs may still use the
preserved alternatives.

### Next environment direction

The next playable environment is a swampy river archipelago:
a navigable maze of winding rivers, channels, islands and
sheltered waterways.

Gentle flowing rivers are the dominant water. Soft undulation
should replace exposed-ocean chop on ordinary reaches. Calm
stretches should keep fish, underwater vegetation, rocks and
shallow riverbeds readable from the boat. Narrow channels may
show more directional flow. Bends, roots and rocks may add
local ripples. Sheltered pools can be especially calm. Exposed
coast or open water can keep stronger waves.

Water should support regional personalities. One universal
water configuration is not the goal.

Keep native Unreal Water, waves, queries and buoyancy wherever
possible. Prefer native capabilities unless a verified
limitation requires otherwise. The guiding principle remains:
beautiful, readable and atmospheric beats physically perfect.

This direction is approved for planning. No river archipelago
map exists yet.

### Boat generation history

The original WaterLab boat was generated with Python and Unreal
Geometry Script.

- [coast.py](../MyProject/Tools/WaterLab/coast.py), particularly
  `boat()`, defines the original boat geometry: hull lofts, deck,
  thwarts, mast, sail and pennant, in metres.
- [build_lab.py](../MyProject/Tools/WaterLab/build_lab.py)
  `bake()` converts that mesh into a Unreal Static Mesh through
  Geometry Script. `build_terrain.py` and later custom-lagoon
  builders call `coast.boat()` and `lab.bake("Boat", ...)`.
- The original output is one combined Static Mesh, `SM_Boat`.
  Hull, deck, mast and sail are one asset.

That generator is historical WaterLab content. It is not a
modular boat factory. Native Water reviews used a separate
lab probe, `BP_NativeTestBoat`, which is also not a production
boat.

### Tern rowboat prototype

[BoatFactory](../MyProject/Tools/BoatFactory/README.md) is a separate
editor-time experiment. It bakes a configurable wooden rowboat to
`/Game/BoatFactory/Tern/BP_Rowboat`. The hull, interior and fittings
share one Static Mesh. Two independent oar components use a second mesh.
Neither the generator nor a Construction Script runs during play.

The isolated `L_FloatTest` uses a native lake and eight pontoons.
The first 250 cm drop capsized the boat. Lowering the centre of mass
and increasing damping kept it upright in the repeat test. This is
an unloaded flotation check, not a production handling model or a
decision to adopt native Water. The single convex collision hull
does not model a walkable interior.

A 2026-12-28 investigation recorded the current lake setup. The
map assigns stock `/Water/Waves/GerstnerWaves_Lake` and
`Water_Material_Lake`, not v08.8 Art B. Default lake waves are
16 Gerstner components, amplitude 4 to 80 cm, max height
508.125 cm, steepness 0.20 to 0.40. Physics queries on this
Landscape-free lake use the default spline depth of 150 cm, while
the Water Info lakebed is 500 cm deep. After settling, the hull
heave follows the sampled water closely; pitch and roll stay
small. Dark crest patches on Play captures are pinched Gerstner
shading on a continuous mesh, not missing water tiles. No wave,
material, or buoyancy fix was applied in that investigation.

A later 2026-12-28 isolated experiment duplicated the lake as
`/Game/BoatFactory/Tern/L_FloatTest_Depth500` and changed only
spline depth from 150 cm to 500 cm. Query depth and pontoon
depths then reported 500 cm. Sampled wave span rose from 45 cm
to 129 cm and matched the estimated 500 cm render attenuation.
Heave still followed the sampled surface, with about 0.11 s lag.
Pitch and roll increased, and immersion varied more. Calm
flotation was unchanged. The experiment map was not promoted.

A later 2026-12-28 isolated experiment duplicated Depth500 and
stock lake waves into `/Game/BoatFactory/TernScale/`. Amplitude
was scaled to 25%, 40% and 55% while wavelength, count, wind,
spread, seed, steepness, material, 500 cm depth and Tern
buoyancy stayed unchanged. Sampled water span scaled with
amplitude. Heave still followed the sampled surface with about
0.11 s lag. The 40% map is the most promising isolated
small-rowboat candidate; nothing was promoted. Play stills also
showed rendered water inside the open Tern on the stock Depth500
lake. Smaller waves can hide that interior water from the
gameplay camera without solving it. A Water Body Exclusion
Volume invalidated pontoon samples in Simulate and crashed Play.
A rectangular interior plate did not keep the hull dry. Those
interior probes were not promoted.

A later 2026-12-28 isolated prototype under
`/Game/BoatFactory/TernDryInterior/` tested hull-aware visual
occlusion. An opaque liner generated from the Tern stations
still showed water through the floorboards and cockpit when
waves rose above the liner. A hull-shaped custom-stencil mask
and duplicated lake materials kept the interior dry on the
Depth500 lake, including troughs that flooded the baseline.
Water remained visible outside the hull. Native buoyancy
matched the Depth500 baseline. The prototype needs
`r.CustomDepth 3` and was not promoted. Findings are in
`MyProject/Saved/BoatFactory/TernDryInterior/REPORT.md`.

The dry-interior clip reads Custom Stencil. Engine default
`r.CustomDepth=1` produces Custom Depth without clearing or
writing stencil, so Single Layer Water can discard water in a
screen-space dither and draw lake water inside the boat. Mode
`3` is the only setting that enables stencil clears and writes.
World Settings has no Custom Depth field, and a Level Blueprint
`BeginPlay` command would not run in editor free-look.
`DefaultEngine.ini` still leaves the project default unchanged.

A 2026-12-29 isolated setup places `DryInteriorStencilSetup`
from the `TernDryInterior` plugin on the stencil maps that
need it: `/Game/BoatFactory/TernDryInterior/L_DryInterior_Stencil`
and `/Game/BoatFactory/TernWaterLook/L_WaterLook_DryTuned`.
The actor sets `r.CustomDepth=3` on construction and editor
tick, including free-look, and again on Play. When the last
loaded world that contains that actor is cleaned up, the
previous value is restored. Opening those maps no longer
needs a manual console command. Unrelated maps such as
`L_DryInterior_Opaque`, `L_WaterLook_Tuned`, and
`L_FloatTest_Depth500` stay at the restored default.
`/Game/BoatFactory/StylisedWater/L_Stylised_Tern` and
`/Game/BoatFactory/PainterlyWater/L_Painterly_Tern` also use
the dry-interior mask and still need a later approved placement
if those maps should enable stencil automatically. Findings
are in
`MyProject/Saved/BoatFactory/TernWaterLook/StencilSetup01/REPORT.md`.

### Two-lake regional water boundary prototype

A 2026-12-28 isolated prototype under `/Game/RegionalWater/`
placed two native lakes in one Water Zone with separate wave
assets matching the Amp A and Amp B scales. The maps are
`L_RegionalWater_TwoLakes` for an abutting boundary and
`L_RegionalWater_TwoLakes_Overlap`, `_OverlapA` and `_OverlapB`
for a 2400 cm overlap at different priorities. Measurements and
captures are in `MyProject/Saved/RegionalWater/TwoLakes_REPORT.md`.

- The Water Mesh tiles meet on one grid, but each tile is
  displaced by its owning lake's waves. Different wave assets
  produced an abrupt height step and a crack that exposed the
  lakebed. With the same waves on both lakes, the join was
  continuous.
- `OverlapMaterialPriority` chooses the rendered owner of a
  contested tile. Ties go to the body added later. The seam
  follows tile edges, which can lie outside the overlap.
- Buoyancy ignores that priority. Each pontoon uses the
  overlapped body with the highest surface, and every pontoon
  can use a body as soon as the hull touches it.
- While crossing, the Tern sampled a different surface from the
  one drawn beneath it. Sampled height and buoyancy force jumped
  in one frame when the set of overlapped lakes changed.
- `GetWaterSurfaceInfoAtLocation` returned the rest plane on
  both lakes and does not show wave agreement.
- Axis-aligned lake edges lying exactly on Water Mesh quadtree
  split lines can drop the lake's tiles.

Native Water is not sufficient for regional wave transitions.
The prototype assets were not promoted.

### Spatial Gerstner amplitude ramp prototype

A 2026-12-28 isolated prototype under `/Game/RegionalWaterRamp/`
and the `RegionalWaterRamp` plugin tested one native lake whose
wave amplitude follows a smooth world-space ramp from 0.25 to
1.0. A lake component subclass scales the native wave
attenuation, and project copies of the water materials apply the
same ramp. Measurements are in
`MyProject/Saved/RegionalWaterRamp/REPORT.md`.

- The rendered surface stayed continuous. Rendered and CPU
  heights both followed the ramp, and the CPU/GPU difference was
  no larger than on a constant-amplitude control.
- The unchanged Tern crossed the ramp both ways without a
  height or force jump at the transition.
- This covers game-thread buoyancy only. Async buoyancy does not
  use the component's attenuation hook. The prototype was not
  promoted.

### Current development direction

The intended sequence is:

1. Water and buoyancy foundations.
2. Archipelago and environment foundations. The next proposed
   playable environment is River Archipelago Prototype 01.
3. Reusable production boat factory (one rowboat prototyped).
4. Expanded vessel types, propulsion, damage and wake systems.
5. Crew and character systems at a later stage.

These later stages are future work. They are not current
implementation. Island Style Prototypes 01–14 remain isolated
visual studies.

### Archipelago Prototype 01

A 2026-12-29 isolated environment prototype lives under
`/Game/Archipelago/Prototype01/`. The review map is
`L_Archipelago_01`. It uses the existing native Landscape,
Water Zone and Water Body Ocean setup, stock ocean material
and stock ocean waves. Landscape brushes are off so the
authored underwater shelf is preserved.

The map places one main island and two smaller islands on a
shared shallow shelf, with a gradual slope into deeper outer
water. Placeholder vegetation and landmarks are organised by
island folder so later sailing and exploration representations
could share identity. Tern is present only as a scale
reference. Native queries and Tern buoyancy remained intact
on the isolated map. The prototype was not promoted. Findings
are in
`MyProject/Saved/Archipelago/Prototype01/REPORT.md`.

The native ocean spline is a Water Info hole. A coast-sized
spline around the whole group left the inner archipelago dry.
This map uses a tiny off-map hole and lets landscape Water
Info clipping define the shores.

### Archipelago Prototype 02

A 2026-12-29 isolated visual iteration lives under
`/Game/Archipelago/Prototype02/`. The review map is
`L_Archipelago_02`. Prototype 01 was left unchanged. The
underwater shelf, three-island arrangement, native Water
Zone, Water Body Ocean, Gerstner ocean waves, queries and
Tern buoyancy were preserved. Ocean colour uses duplicated
Prototype 02 material instances. Stock Water plugin
materials were not modified. The prototype was not
promoted. Findings are in
`MyProject/Saved/Archipelago/Prototype02/REPORT.md`.

### Island Style Prototype 01

A 2026-12-29 isolated island art-style study lives under
`/Game/IslandStyle/Prototype01/`. The review map is
`L_IslandStyle_01`. Archipelago Prototype 01 and Prototype 02
were left unchanged. The study uses Landscape for island mass
and water queries, plus unique sculpted rock, cliff and
vegetation meshes. Ocean colour uses duplicated Island Style
material instances in the Prototype 02 bluer direction. Stock
Water plugin materials were not modified. The prototype was
not promoted. Findings are in
`MyProject/Saved/IslandStyle/Prototype01/REPORT.md`.

### Island Style Prototype 02

A 2026-12-30 isolated island art-style study lives under
`/Game/IslandStyle/Prototype02/`. The review map is
`L_ShelteredIsle`. Island Style Prototype 01 and Archipelago
Prototype 01 and Prototype 02 were left unchanged. The study
keeps the hybrid Landscape plus sculpted-mesh approach, and
revises the island into a lush interior, a dark volcanic
perimeter with arches and tide pools, and a single golden
beach entrance. Rock and foliage meshes use shared vertices,
welding, PN tessellation and smoothing. Ocean colour uses
duplicated Prototype 02 material instances. Stock Water
plugin materials were not modified. The prototype was not
promoted. Findings are in
`MyProject/Saved/IslandStyle/Prototype02/REPORT.md`.

### Island Style Prototype 03

A 2026-12-30 isolated art-direction study of The Sheltered
Isle lives under `/Game/IslandStyle/Prototype03/`. The review
map is `L_ShelteredIsle_Art03`. Earlier prototypes were left
unchanged. Rock formations are carved from individually
placed, plane-cut masses in a signed distance field and
finished in Blender. Vegetation uses a shared masked texture
atlas. Terrain, placement and cameras are authored in
`layout_art03.py`. Ocean colour uses duplicated Prototype 03
material instances. The prototype was not promoted. Findings
and the recommended asset workflow are in
`MyProject/Saved/IslandStyle/Prototype03/REPORT.md`.

### Island Style Prototype 04

A 2026-12-30 rock polish pass lives under
`/Game/IslandStyle/Prototype04/`. `L_ShelteredIsle_RockPolish`
is a copy of `L_ShelteredIsle_Art03` in which only the rock
meshes and basalt material are replaced. The meshes keep the
Prototype 03 forms and add individually carved fractures.
`M_Basalt04` reads cavity depth from UV0, so it pairs only
with the Prototype 04 meshes. Water, terrain and foliage in
the copy still reference Prototype 03 assets. The prototype
was not promoted. See
`MyProject/Saved/IslandStyle/Prototype04/REPORT.md`.

### Island Style Prototype 05

A 2026-12-30 fracture refinement lives under
`/Game/IslandStyle/Prototype05/`. `L_ShelteredIsle_Fractures`
is a copy of the Prototype 04 map with the eight large
formations replaced. Fractures are pressed into the mesh in
major and secondary scales, and `M_Basalt05` adds sparse
hairline detail. The prototype was not promoted. See
`MyProject/Saved/IslandStyle/Prototype05/REPORT.md`.

### Island Style Prototype 06

A 2026-12-30 ground and vegetation polish lives under
`/Game/IslandStyle/Prototype06/`.
`L_ShelteredIsle_GroundPolish` is a copy of the Prototype 05
map. It replaces the card-based grass and ground cover with
modelled 3D blades and small plants placed as native Nanite
foliage instances, and gives the landscape a new forest-floor
material. The prototype was not promoted. See
`MyProject/Saved/IslandStyle/Prototype06/REPORT.md`.

### Island Style Prototype 07

A 2026-12-30 ground integration pass lives under
`/Game/IslandStyle/Prototype07/`.
`L_ShelteredIsle_GroundIntegration` is a copy of the
Prototype 06 map. Grass transitions are wider and clustered,
and the ground mask is measured from the placed grass. The
eleven ground-standing trees use site-fitted meshes whose
roots follow the sampled landscape. Grass and ground cover
still use the Prototype 06 foliage types. The prototype was
not promoted. See
`MyProject/Saved/IslandStyle/Prototype07/REPORT.md`.

### Island Style Prototype 08

A 2026-12-31 tree root integration pass lives under
`/Game/IslandStyle/Prototype08/`.
`L_ShelteredIsle_RootIntegration` is a copy of the
Prototype 07 map. Each of the eleven ground-standing trees
has a new mesh in which the trunk and its terrain-fitted
roots form one continuous surface. A derived tree material
projects the existing bark texture across those junctions.
Nothing else in the map changed. The prototype was not
promoted. See
`MyProject/Saved/IslandStyle/Prototype08/REPORT.md`.

### Island Style Prototype 09

A 2026-12-31 underwater life pass lives under
`/Game/IslandStyle/Prototype09/`.
`L_ShelteredIsle_UnderwaterLife` is a copy of the
Prototype 08 map with instanced coral, seaweed and seabed
dressing, plus lightweight Niagara bubble emitters. The kit
is recoloured through material instances. Existing actors,
water and buoyancy are unchanged. The translucent shapes
seen on the water from the sailing camera were traced to
surface reflections. The prototype was not promoted. See
`MyProject/Saved/IslandStyle/Prototype09/REPORT.md`.

### Island Style Prototype 10

A 2026-12-31 underwater composition pass lives under
`/Game/IslandStyle/Prototype10/`.
`L_ShelteredIsle_ReefComposition` is a copy of the
Prototype 09 map in which the same underwater kit is
rearranged into irregular, denser gardens and groves with
wider open seabed between them. The bubble emitters and all
other actors are unchanged. The prototype was not promoted.
See `MyProject/Saved/IslandStyle/Prototype10/REPORT.md`.

### Island Style Prototype 11

A 2026-12-31 underwater wildlife pass lives under
`/Game/IslandStyle/Prototype11/`.
`L_ShelteredIsle_ReefLife` is a copy of the Prototype 10
map with three individual fish species and one schooling
species. The runtime is the `AquaticLife` plugin, which is
enabled by default and idle on maps without an
`AquaticLifeManager`. Species, movement, behaviour, habitat
and population are separate data assets. Fish use custom
steering over a baked height grid, are drawn as instanced
static meshes and are animated in the vertex shader. They
avoid moving boats, and hunters occasionally catch smaller
fish. Existing actors are unchanged. The prototype was not
promoted. See `MyProject/Tools/IslandStyle/Prototype11/README.md`
and `MyProject/Saved/IslandStyle/Prototype11/REPORT.md`.

### Island Style Prototype 12

A 2026-12-31 underwater visibility pass lives under
`/Game/IslandStyle/Prototype12/`.
`L_ShelteredIsle_ReefLook` is a copy of the Prototype 11
map with isolated native Water material instances. Raising
the red absorption distance on those instances preserves
coral, fish and seaweed colour through the surface from the
sailing camera. Scattering, waves, queries and buoyancy are
unchanged. Reflections stay on. The prototype was not
promoted. See `MyProject/Tools/IslandStyle/Prototype12/README.md`
and `MyProject/Saved/IslandStyle/Prototype12/REPORT.md`.

### Island Style Prototype 12.1

A 2026-12-31 underwater distortion pass lives under
`/Game/IslandStyle/Prototype12_1/`.
`L_ShelteredIsle_ReefClear` is a copy of the Prototype 12
map with isolated native Water material instances. Readable
absorption `(34, 92, 380)` stays the colour baseline. Lowering
Pixel Normal Offset refraction from 1.10 toward 1.02 keeps
wave motion and surface sheen, and makes coral, fish and
seaweed easier to read from the sailing camera. The sailing
camera criss-cross comes from the native four-way diagonal
water normals, amplified by reflections. The prototype was
not promoted. See `MyProject/Tools/IslandStyle/Prototype12_1/README.md`
and `MyProject/Saved/IslandStyle/Prototype12_1/REPORT.md`.

### Island Style Prototype 12.2

A 2026-12-31 surface-pattern and coral-colour pass lives under
`/Game/IslandStyle/Prototype12_2/`.
`L_ShelteredIsle_ReefTune` is a copy of the Prototype 12.1
map with isolated native Water material instances and isolated
coral material instances. ClearRead stays the water control.
Near-normal 0.14, near tiling and distant-layer mixes soften
the sailing-camera surface without removing waves or
reflections. Isolated coral instances ease the fluorescent
pink and orange left by Prototype 09 compensation after the
Prototype 12 absorption change. The prototype was not
promoted. See `MyProject/Tools/IslandStyle/Prototype12_2/README.md`
and `MyProject/Saved/IslandStyle/Prototype12_2/REPORT.md`.

### Island Style Prototype 12.3

A 2026-12-31 interactive viewer lives under
`/Game/IslandStyle/Prototype12_3/`.
`L_WaterLookViewer` is a copy of the Prototype 12.2 map.
Play shows a top-left panel that switches ClearRead,
NearBalanced and LayerAlt, Original / Refined / Organic
coral, and the existing review cameras. Water switching
assigns the ocean, LOD and far-mesh instances together.
Organic coral is an isolated quieter palette. The saved
map stays ClearRead with original coral. The prototype
was not promoted. See
`MyProject/Tools/IslandStyle/Prototype12_3/README.md`
and `MyProject/Saved/IslandStyle/Prototype12_3/REPORT.md`.

The later approved reef baseline is NearBalanced + Organic.
That decision does not change the saved 12.3 map, which still
opens on ClearRead and original coral.

### Island Style Prototype 12.4

A 2026-12-31 water-surface pattern investigation lives under
`/Game/IslandStyle/Prototype12_4/`.
`L_WaterPatternLab` is a copy of the Prototype 12.3 map.
The saved look is isolated NearBalanced water with Organic
coral. Isolated graph and instance variants test normal-layer
scale, rotation, UV distortion and near-normal strength.
Anti-aliasing and lighting probes stay runtime-only.
The four-way diagonal `WaterTextureWaves` lattice remains the
source of the criss-cross. Reflections amplify it. No look is
selected or promoted. See
`MyProject/Tools/IslandStyle/Prototype12_4/README.md`
and `MyProject/Saved/IslandStyle/Prototype12_4/REPORT.md`.

### Island Style Prototype 13

A 2026-12-31 ground and shore coherence investigation lives
under `/Game/IslandStyle/Prototype13/`.
`L_GroundLab` is a copy of the Prototype 12.4 map.
The saved look is isolated Ground07-equivalent Control, with
NearBalanced water and Organic coral. Isolated material
variants test larger tiles, macro colour, UV warp, softer
edges, seabed sediment and a third texture sample.
Original `M_Ground07`, `MI_Ground07_Island`, Prototype 03
sand and Prototype 06/07 floor textures stay unchanged.
No look is selected or promoted. See
`MyProject/Tools/IslandStyle/Prototype13/README.md`
and `MyProject/Saved/IslandStyle/Prototype13/REPORT.md`.

### Island Style Prototype 13.1

A 2026-12-31 Combined ground refinement and foreground rock
review lives under `/Game/IslandStyle/Prototype13_1/`.
`L_GroundLab` is a copy of the Prototype 13 map.
The saved look is isolated Combined ground, with NearBalanced
water and Organic coral. Isolated scalars recover close grain
and slightly more irregular blends. A second map hides three
existing mid-water rocks for comparison. Those rocks were
already present in Prototype 12.4. Original Prototype 13
assets, `M_Ground07`, `MI_Ground07_Island`, Prototype 03 sand
and Prototype 06/07 floor textures stay unchanged.
No look is selected or promoted. See
`MyProject/Tools/IslandStyle/Prototype13_1/README.md`
and `MyProject/Saved/IslandStyle/Prototype13_1/REPORT.md`.

### Island Style Prototype 13.2

A 2026-12-31 hybrid ground and rock-composition review lives
under `/Game/IslandStyle/Prototype13_2/`.
`L_GroundLab` is a copy of the Prototype 13 map.
The saved look is isolated Combined ground rebuilt from
Prototype 13 `MI_Ground13_Combined`, with NearBalanced water
and Organic coral. Hybrid keeps Combined seabed values and
applies Refined grain per surface. Extra maps compare the
original rocks, three hidden mid-water rocks, and the same
rocks with the associated bubble actor hidden. Original
Prototype 13 and 13.1 assets stay unchanged.
No look is selected or promoted. See
`MyProject/Tools/IslandStyle/Prototype13_2/README.md`
and `MyProject/Saved/IslandStyle/Prototype13_2/REPORT.md`.

### Island Style Prototype 14

A 2026-12-31 beach-crab and land-wildlife foundation lives
under `/Game/IslandStyle/Prototype14/`.
`L_WildlifeLab` is a copy of the Prototype 13.2 map with
Hybrid ground, NearBalanced water, Organic coral, existing
aquatic life and Tern. The runtime is the `LandWildlife`
plugin, which is enabled by default and idle on maps without
a `LandWildlifeManager`. Species, movement, behaviour,
habitat and population are separate data assets. Crabs walk
a baked beach grid, pause, forage, and retreat toward rocks
when a moving disturbance approaches. Runtime GroundZ
bilinearly interpolates the four neighbouring baked cell
heights so Z stays continuous across the 50 cm cells.
A development sphere stands in for boat movement because Tern
still has no propulsion. Existing actors are unchanged. The prototype
was not promoted. See
`MyProject/Tools/IslandStyle/Prototype14/README.md`
and `MyProject/Saved/IslandStyle/Prototype14/REPORT.md`.

### Island Style Prototype 14.1

A 2026-12-31 crab-visibility investigation found that editor
Play showed an empty beach because the open editor session
had started before `LandWildlife` existed. The manager class
did not load, and a later map save stripped
`LandWildlife_ShelteredIsle` and the disturbance actor.
The manager and disturbance actor were restored, and
`Life_05_CloseCrab` was retargeted to the runtime MidSand
cluster. Restart the editor before reviewing the map.
The prototype was not promoted. See
`MyProject/Tools/IslandStyle/Prototype14_1/README.md`
and `MyProject/Saved/IslandStyle/Prototype14_1/REPORT.md`.

### Island Style Prototype 14.2

A 2026-12-31 presentation pass copies the Prototype 14 lab to
`/Game/IslandStyle/Prototype14_2/`. Ordinary Play hides the
14.1 debug markers. Moving crabs leave short-lived paired
footprints on walkable beach sand through one recycled
instanced batch. Pause, forage and shelter do not add prints.
The prototype was not promoted. See
`MyProject/Tools/IslandStyle/Prototype14_2/README.md`
and `MyProject/Saved/IslandStyle/Prototype14_2/REPORT.md`.

### Island Style Prototype 14.3

A 2027-01-01 investigation copies the Prototype 14.2 lab to
`/Game/IslandStyle/Prototype14_3/`. Walking and retreating
crabs stamp left/right footprint pairs from the travel
heading. Both impressions are validated together, so a failed
surface test no longer leaves a single-line trail. Optional
local separation gently steers nearby crabs apart and is
enabled on this map only. Pause, forage and shelter still add
no prints. The prototype was not promoted. See
`MyProject/Tools/IslandStyle/Prototype14_3/README.md`
and `MyProject/Saved/IslandStyle/Prototype14_3/REPORT.md`.

### Island Style Prototype 14.4

A 2027-01-01 investigation copies the Prototype 14.3 lab to
`/Game/IslandStyle/Prototype14_4/`. Walking and retreating
crabs stamp small impressions from the eight walking-leg
plant phases and the sideways body facing. Optional personal-
space correction keeps bodies from occupying the same sand,
while weaker social steering still allows gathering near
shelter. Pause, forage and shelter still add no prints. The
prototype was not promoted. See
`MyProject/Tools/IslandStyle/Prototype14_4/README.md`
and `MyProject/Saved/IslandStyle/Prototype14_4/REPORT.md`.

### Island Style Prototype 15

A 2027-01-01 visual prototype copies the Prototype 14.4 lab to
`/Game/IslandStyle/Prototype15/` and replaces the beach-crab
mesh, materials, size and population. The crabs follow the
Direction C whimsical reference: about 64 cm, chunkier legs,
larger claws, taller eye stalks and coral-orange shells.
Population drops from 17 to 9. LandWildlife AI, shelter and
footprints are unchanged. Prototype 14.4 stays in place for
comparison. The prototype was not promoted. See
`MyProject/Tools/IslandStyle/Prototype15/README.md`
and `MyProject/Saved/IslandStyle/Prototype15/REPORT.md`.

### Visual clarity investigation

A 2027-01-01 investigation compares Sheltered Isle rendering
on `/Game/IslandStyle/Prototype14_4/L_WildlifeLab`. Runtime
CVars showed TSR, Epic quality and automatic desktop screen
percentage. Motion blur is already off on that map. Depth of
field is inactive. Native 100% screen percentage is the
recommended clarity recovery. TAA, 16× anisotropy and sharpen
0.35 were compared and not selected. See
`MyProject/Tools/IslandStyle/VisualClarity/README.md`
and `MyProject/Saved/IslandStyle/VisualClarity/REPORT.md`.

### Native 100% TSR experiment

A 2027-01-01 experiment sets project `r.ScreenPercentage=100`
in `DefaultEngine.ini` `[ConsoleVariables]`. `-game` reported
the CVar as 100 from SystemSettingsIni, TSR method 4, and
SceneColor 1600×904 at a 1600×900 viewport. Play kept the
same CVars. Foliage stills match the earlier Native100
captures more closely than the earlier automatic-percentage
stills. GPU times from this session are not comparable with
the earlier quiet-session baseline. This is not a final
production-wide visual decision. See
`MyProject/Saved/IslandStyle/VisualClarity/Native100/REPORT.md`.

### Memory Pressure Warning and 4K check

A 2027-01-01 investigation found the Memory Pressure Warning
comes from Unreal Editor diagnostics. With `L_WildlifeLab`
open, free physical RAM was about 1–2.5 GB of 31 GB and
commit charge was near the system limit. Unreal logs showed
no allocation failure. A 3840×2160 comparison was not run
because memory headroom was insufficient. See
`MyProject/Saved/IslandStyle/VisualClarity/MemoryPressure/REPORT.md`.

### Crab outline experiment

A 2027-01-01 isolated experiment outlines Prototype 14.4 beach
crabs with Custom Depth and Custom Stencil. Visible crabs get a
thin dark outline. Occluded crabs can show a white outline
without drawing the hidden body. The `CrabOutline` plugin is
disabled by default. Runtime mode `3` enables stencil writes
and is restored when the effect is off. Stationary outline
flicker came from TSR sampling a jittered Custom Depth
silhouette after scene colour was resolved. While outlines are
active the plugin keeps Custom Depth unjittered and restores
the previous CVar when the mode is off. Thickness stays `1.5`.
Crab materials, LandWildlife, footprints, water and the 14.4
map were not changed. The prototype was not promoted. See
`MyProject/Tools/IslandStyle/CrabOutline/README.md`
and `MyProject/Saved/IslandStyle/CrabOutline/REPORT.md`.

### Island Style Prototype 16

A 2027-01-01 visual prototype copies the Prototype 15 lab to
`/Game/IslandStyle/Prototype16/` and draws complete pose
sprites from the hostile beach-crab character sheet.
LandWildlife still simulates nine 64 cm crabs. The `CrabCutout`
plugin hides the 3D crab instances at runtime and switches
idle, scuttle, alert, threat and retreat sprites on
camera-facing cards. A later isolated refinement keeps that
complete-pose approach. Pose crabs on the 1024×682 sheet are
about 100–140 px; they are cropped, upscaled 8× for keying,
and imported as uncompressed 1024×768 BGRA8 cards. Presentation
scale defaults to 1.5 while simulation stays 64 cm. Cards now
trace rendered sand, sink slightly, and keep a world-aligned
contact shadow so the blob no longer clips under the beach as
the camera moves. Prototypes 14.4 and 15 stay in place for
comparison. The prototype was not promoted. See
`MyProject/Tools/IslandStyle/Prototype16/README.md`
and `MyProject/Saved/IslandStyle/Prototype16/REPORT.md`.

### Island Style Prototype 17

A 2027-01-01 visual prototype copies the Prototype 15 lab to
`/Game/IslandStyle/Prototype17/` and replaces the crab with a
3D model based on the hostile beach-crab character sheet.
Blender 4.5 built a jagged red-orange shell, cream-tipped
claws, dark eye stalks, angular legs and a layered underside.
The mesh is authored about 32 cm wide; species size 64 draws
it at about 64 cm. UVs and 2048 painted albedo and roughness
maps keep the illustrated palette. The approved mesh was kept.

A later isolated refinement investigated moving-crab grain and
temporal trails, then added a simple skeletal walk. Stationary
stills stay painterly. Moving static crabs smear because
LandWildlife instanced meshes never write per-instance previous
transforms, so TSR reconstructs them from missing motion
vectors. Temporary TAA, FXAA and AA-off captures confirmed the
trails come from temporal history. Production AA stayed on TSR.

The `CrabStride` plugin hides the Prototype 17 instanced crabs
and follows LandWildlife with nine skeletal walkers. A looping
sideways scuttle keeps the legs cycling while the body turns.
A later isolated polish brought the Unreal idle closer to the
approved static rest pose, blended idle and walk without clip
restarts, scaled walk play rate with speed, and caught the
displayed yaw up to LandWildlife Face without changing AI,
terrain following or collision. LandWildlife movement, terrain
following, collision and AI stay in place. Animated moving
frames stay free of the static trails. A later isolated
investigation found that crabs snapped vertically when they
crossed the 50 cm LandWildlife habitat cells, because runtime
GroundZ returned one baked height per cell. The approved fix
bilinearly interpolates the four neighbouring baked cell
heights. The 50 cm bake, walkability, slope rejection,
rock-top rejection, XY movement and AI stay in place. Z is
evaluated from the current XY each frame, with no temporal
smoothing. CrabStride still copies that Z exactly.
A later isolated investigation found that crabs could climb
ferns and bushes after that interpolation. Habitat bake traces
were hitting collidable Prototype 03 plants and storing those
elevated hits as walkable ground. Interpolation then blended
the vegetation heights with neighbouring sand. Grass instances
have no collision and were not the climbing surface. The bake
now ignores soft vegetation and samples the ground underneath.
Trees, palms, rocks, collision, walkability and GroundZ
interpolation stay in place. The isolated `CrabFoliage` plugin
swaps Prototype 17 reaction materials at runtime and pushes
crab positions into a material collection so grass, plants and
bushes react and then settle. Grass keeps the original 16 cm
bend. Ground plants lean a few centimetres while a crab is
moving. Ferns, bushes and hibiscus keep their silhouette and
only shift outer leaves. A later isolated seating pass raised
Prototype 17 grass origins that sat below the live landscape.
The shared meshes still keep blade bases below the pivot, so
the crowns stay in contact with the sand. A later isolated
forest check found that forest tufts use the same seated
origins. Small tufts around roots and among leaves keep that
authored contact depth; their short look comes from instance
scale and litter cover. The map was not raised again.
Prototypes 14.4, 15
and 16 stay in place for comparison. The prototype was not
promoted. See
`MyProject/Tools/IslandStyle/Prototype17/README.md`,
`MyProject/Saved/IslandStyle/Prototype17/REPORT.md`,
`MyProject/Saved/IslandStyle/Prototype17/GROUND_REPORT.md`,
`MyProject/Saved/IslandStyle/Prototype17/FOLIAGE_REPORT.md`,
`MyProject/Saved/IslandStyle/Prototype17/GRASS_BURY_REPORT.md`
and `MyProject/Saved/IslandStyle/Prototype17/FOREST_GRASS_REPORT.md`.

### Proposed River Archipelago Prototype 01

This milestone is proposed. It is not implemented.

Build one small playable river reach under a fresh root such
as `/Game/RiverArchipelago/Prototype01/`. The first map should
let the player sail a winding channel, pass two or three small
islands or bars, read shallow banks and a deeper centre, and
enter one sheltered pool. Keep the reach small enough to judge
appearance and feel. Do not build the full archipelago.

Reuse Landscape and the Island Style bank, rock, root and
vegetation workflow. Reuse Tern `BP_Rowboat` for flotation and
scale. Reuse the Prototype 09 underwater kit and the AquaticLife
plugin where they fit a river. Keep Prototype 12.3 as the reef
look viewer.

Start with native Water. Prefer one continuous native surface
for the first sailing route. Water Body River is the native
tool for a flowing channel. Water Body Lake or Ocean remain
fallbacks if river flow, joins or containment fail the first
sail. Duplicate isolated water instances. Do not edit
production water, original coral, or earlier prototypes.

Leave stronger coastal waves, multi-region wave joins, custom
flow, and a full swamp vegetation kit for later prototypes.

## Current maps

These folders exist under `MyProject/Content/` as of this
consolidation:

| Folder | Role |
| --- | --- |
| `WaterLab_v07Terrain` | Preferred visual water reference |
| `WaterLab_v08LivingCoast` | Isolated v08 shoreline refinement |
| `WaterLab_v081SimpleBeach` | Isolated simple-beach comparison |
| `WaterLab_v083ShallowWaves` | Isolated shallow-wave investigation |
| `WaterLab_v084TerrainBoundary` | Isolated terrain-boundary investigation |
| `WaterLab_v085HybridWater` | Isolated hybrid query/buoyancy experiment |
| `WaterLab_v086VanillaWater` | Isolated native Water baseline |
| `WaterLab_v087NativeWaterReview` | Isolated native shoreline and buoyancy review |
| `WaterLab_v088NativeWaterArt` | Isolated native artistic tuning; Art B is current |
| `SailorPrototype` | Isolated sailor visual prototype |
| `RegionalWater` | Isolated two-lake water boundary prototype |
| `RegionalWaterRamp` | Isolated spatial wave amplitude ramp prototype |
| `BoatFactory/Tern` | Isolated rowboat prototype |
| `BoatFactory/TernDryInterior` | Isolated dry-interior stencil prototype |
| `BoatFactory/TernWaterLook` | Isolated Tern water-look maps |
| `BoatFactory/StylisedWater` | Isolated stylised water and foam prototype |
| `BoatFactory/PainterlyWater` | Isolated painterly water prototype |
| `Archipelago/Prototype01` | Isolated archipelago environment prototype |
| `Archipelago/Prototype02` | Isolated archipelago visual iteration |
| `IslandStyle/Prototype01` | Isolated island art-style study |
| `IslandStyle/Prototype02` | Isolated sheltered-isle art-style study |
| `IslandStyle/Prototype03` | Isolated sheltered-isle art-direction study |
| `IslandStyle/Prototype04` | Isolated volcanic rock polish of Prototype 03 |
| `IslandStyle/Prototype05` | Isolated rock fracture refinement of Prototype 04 |
| `IslandStyle/Prototype06` | Isolated ground and grass polish of Prototype 05 |
| `IslandStyle/Prototype07` | Isolated ground and root integration of Prototype 06 |
| `IslandStyle/Prototype08` | Isolated tree root integration of Prototype 07 |
| `IslandStyle/Prototype09` | Isolated underwater life kit on Prototype 08 |
| `IslandStyle/Prototype10` | Isolated underwater composition pass on Prototype 09 |
| `IslandStyle/Prototype11` | Isolated fish and schooling prototype on Prototype 10 |
| `IslandStyle/Prototype12` | Isolated underwater visibility and colour pass on Prototype 11 |
| `IslandStyle/Prototype12_1` | Isolated underwater distortion and surface-clarity pass on Prototype 12 |
| `IslandStyle/Prototype12_2` | Isolated surface-pattern and coral-colour pass on Prototype 12.1 |
| `IslandStyle/Prototype12_3` | Isolated interactive water and coral look viewer on Prototype 12.2 |
| `IslandStyle/Prototype12_4` | Isolated water-surface pattern investigation on Prototype 12.3 |
| `IslandStyle/Prototype13` | Isolated ground and shore coherence investigation on Prototype 12.4 |

v08.2 is a diagnostic report on v08.1. It has no separate map.

None of the isolated maps replace v07Terrain.

## WaterLab: ownership and recovery

On 2026-12-26 the working tree was cleaned back to the preferred
reference `/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`. Earlier
WaterLab maps, NativeWaterLab and SW01 were removed from the active
project. They remain recoverable from git history at `e1695b7`.
Later isolated maps listed above were added after that cleanup.
The historical ownership list below is kept as a record of those
retired packages. Those Content folders are not in the current
working tree.

- **Approved v0.1:** `MyProject/Content/WaterLab/L_WaterLab.umap` and its
  nine sibling assets. Commit `8127033` contains the original packages and
  generator. Use a separate checkout of that revision for the old source.
  `MyProject/Saved/WaterLab/` holds the original local captures, not tracked
  by Git. The reference map, not those PNGs, is the portable baseline.
- **Approved v0.2:** `MyProject/Content/WaterLab_v02/L_WaterLab_v02.umap`
  and generation source at `423f898`. Do not regenerate over either baseline.
- **Reference v0.3 Stage A:** `MyProject/Content/WaterLab_v03/L_WaterLab_v03.umap`
  and original `WaterLabWaves` plugin at `8b23237`.
- **Reference v0.3.1:** `MyProject/Content/WaterLab_v031/L_WaterLab_v031.umap`
  and original lagoon plugin at `fc1d733`.
- **Reference v0.3.2:** `MyProject/Content/WaterLab_v032/L_WaterLab_v032.umap`
  at `2f4495e`, the last fixed-boat map.
- **Reference v0.4:** `MyProject/Content/WaterLab_v04/L_WaterLab_v04.umap`
  at `00cc366`, the last baked-shore boat map.
- **Working v0.5:** `MyProject/Content/WaterLab_v05/L_WaterLab_v05.umap`.
  All versions have their own `M_Water`, `MI_Lagoon`, `M_Coast`, `SM_Shelf`,
  `SM_Rock`, `SM_Grass`, `SM_Pine`, `SM_Pier` and `SM_Boat`. v0.5 also owns
  `M_Shore`, `MI_Shore`, `M_ShoreRock` and `MI_ShoreRock`. The duplication
  prevents a material or mesh edit from silently changing both sides of a
  comparison. Check the package path, not just the asset name.
- **Experimental v0.6A:** `MyProject/Content/WaterLab_v06A/L_WaterLab_v06A.umap`,
  with its own `M_Wash`, `MI_Wash` and `SM_Wash`. v0.6A uses `M_Coast` on
  sand and rocks and does not load `M_Shore` or `ALivingShore`. The current
  join correction lives on that official folder. Temporary
  `WaterLab_v06ADbg` still holds the first prototype material (`LagAge`,
  painted `WashColour`) and is not a baseline.
- **Experimental wave-front wash:** `MyProject/Content/WaterLab_v06AFront/L_WaterLab_v06AFront.umap`,
  with its own `M_FrontWash`, `MI_FrontWash` and `SM_Wash`. This isolated
  map keeps the v0.6A lagoon, shelf and wash mesh, turns the connectivity
  mask off, and is not a replacement for v0.6A. The current saved
  revision on that folder is `front_v4`.
- **Experimental wave-front wash v5:** `MyProject/Content/WaterLab_v06AFrontV5/L_WaterLab_v06AFrontV5.umap`.
  This is a separate visibility and retreat tuning pass. It does not
  replace `front_v4`, v0.6A or v0.5.
- **Experimental moving shoreline wash:** `MyProject/Content/WaterLab_v06AShore/L_WaterLab_v06AShore.umap`,
  with its own `M_ShoreWash`, `MI_ShoreWash` and `SM_Wash`. This isolated
  map keeps the v0.6A lagoon, shelf and wash mesh, turns the connectivity
  mask off, and is not a replacement for v0.6A, `front_v4` or v5.
- **Experimental original-waterline prototype:** `MyProject/Content/WaterLab_v06ALine/L_WaterLab_v06ALine.umap`,
  with its own `M_LineWash`, `MI_LineWash` and `SM_Wash`. This isolated
  map keeps the original lagoon water unchanged, turns the connectivity
  mask off, and is not a replacement for v0.6A, `front_v4`, v5 or Shore.
- **Experimental terrain-contact prototype:** `MyProject/Content/WaterLab_v07Terrain/L_WaterLab_v07Terrain.umap`,
  with its own `M_ContactSand`, `MI_ContactSand`, `M_ContactRock`,
  `MI_ContactRock` and `SM_Shelf`. This isolated map keeps the original
  lagoon Gerstner water unchanged and is not a replacement for v0.5,
  v0.6A, Shore or Line.
- **Experimental beach-sheet and overtopping prototype:** `MyProject/Content/WaterLab_v08Beach/L_WaterLab_v08Beach.umap`,
  with its own `M_BeachSheet`, `MI_BeachSheet`, `SM_BeachSheet`,
  `M_ContactSand`, `MI_ContactSand`, `M_ContactRock` and
  `MI_ContactRock`. This isolated map keeps a copied lagoon solve,
  adds a raised-threshold inlet, and is not a replacement for
  v0.7Terrain or any earlier map.
- **Experimental coherent beach-swash prototype:** `MyProject/Content/WaterLab_v09Swash/L_WaterLab_v09Swash.umap`,
  with its own `M_SwashSheet`, `MI_SwashSheet`, `SM_SwashSheet`,
  `M_SwashSand`, `MI_SwashSand` and `SM_Shelf`. This isolated map
  uses a straight uniformly sloping beach and a moving-front
  representation. It is not a replacement for v0.8Beach or any
  earlier map.
- **Source of truth, current tree:**
  [coast.py](../MyProject/Tools/WaterLab/coast.py) for geometry,
  placement and the original `boat()` mesh;
  [build_lab.py](../MyProject/Tools/WaterLab/build_lab.py) for shared
  factories, `bake()` and lighting;
  [build_lagoon.py](../MyProject/Tools/WaterLab/build_lagoon.py) and
  [build_blue.py](../MyProject/Tools/WaterLab/build_blue.py) for the
  retained lagoon graph used by v07Terrain;
  [build_terrain.py](../MyProject/Tools/WaterLab/build_terrain.py) and
  `terrain_lab.py` for the preferred visual reference.
  Later isolated builders that still exist are
  `build_living_coast.py`, `build_simple_beach.py`,
  `build_shallow_waves.py`, `build_terrain_boundary.py`,
  `build_hybrid_water.py`, `build_vanilla_water.py`,
  `build_native_water_review.py` and `build_native_water_art.py`.
  Retired builders such as `build_float.py`, `build_shore.py`,
  `build_wash.py`, `build_beach.py` and `build_swash.py` are not in
  the current Tools folder. Recover them with the matching historical
  commit. The saved packages are generated deliverables; in-editor
  edits do not flow back to Python.
- `build()` creates a blank map in a dedicated editor process, refuses a
  populated destination and saves dirty content packages. It cannot merge
  edits or roll back partial builds. Rebuild in an isolated project copy;
  never clear the baseline. No lab replaces the project startup map.

## Engine and material contract

Tested on UE 5.9.0, Windows DX12/SM6, Substrate, Lumen and ray tracing enabled
in `MyProject/Config/DefaultEngine.ini`. Generation uses the engine's
**PythonScriptPlugin, GeometryScripting and EditorScriptingUtilities** plus
`-AllowCommandletRendering`; `-nullrhi` cannot compile these materials.
The saved scene does not run the generator. No external art, third-party
Python packages or engine patches are required.
`MyProject.uproject` enables the engine `Water` plugin and
`ModelingToolsEditorMode`. v0.3 adds `MyProject/Plugins/WaterLabWaves`.
v0.3.1 adds `WaterLabLagoon`, which imports `FLabWaveProfile`,
`FLabWave` and `FLabSurfaceSample` from that plugin but does not load
any reference map or use its water actor. Both WaterLab plugins are
enabled by default. `WaterLabHybrid` and `SailorPrototype` are also
present. Build the Editor target before opening on a fresh checkout.
v07Terrain still needs `WaterLabLagoon` and `WaterLabWaves`. Native
Water maps use the engine Water plugin. Use VS 2022 C++ tools, Windows SDK and .NET Framework SDK. The
test host used MSVC 14.44, Windows SDK 10.0.26100.0 and a locally staged
Microsoft .NET Framework 4.6.2 SDK via `UE_SDKS_ROOT` (ignored
`MyProject/Saved/LabSDK`). This is a build prerequisite, not a game dependency.

`build_lab.py::water_graph()` connects `MaterialExpressionSubstrateSingleLayerWaterBSDF`
to Front Material. Keep the parallel `MaterialExpressionSingleLayerWaterMaterialOutput`:
UE 5.9's `RayTracingMaterialHitShaders.usf` still calls the legacy getters.
Removing it previously caused SM6 compilation errors. Scattering is albedo ×
extinction, absorption is extinction minus scattering. Phase and the transmitted
light multiplier are shared between both paths. Check legacy pin order and
recompile on engine upgrades.

v0.1–v0.2 used `/Engine/BasicShapes/Plane` at Z = 0. The replacement v0.3 grids
still use `MI_Lagoon`, a `MaterialInstanceConstant` inheriting `M_Water`.
One UV tile spans 100 m; both detail expressions multiply UV by 100. Rescaling without
adjusting this changes the apparent wavelength. The renderer uses actual
scene depth and exponential RGB attenuation, not a painted depth ramp.

### Visual controls retained from v0.2 (v0.1 values where changed)

- `WaterExtinction` (1/cm): `(0.0062, 0.0026, 0.0018)` → `(0.0058, 0.00235, 0.0018)`.
  Red and green attenuate more slowly to preserve colour in shallow objects.
- `WaterAlbedo`: `(0.035, 0.37, 0.78)` → `(0.045, 0.405, 0.78)`. Controls
  the fraction scattered, not a surface paint colour.
- `RippleStrength`: `0.063` → `0.068`. Scales tangent-space slopes. Four
  broad travelling components bend four finer ones. Crosswind and local
  strength variation break up parallel highlights. `fwidth` fades unresolved
  fine detail, not the whole surface. These visual waves never displace vertices.
  v0.3.1 replaces the ripple function, not these optical defaults (see below).
- `RippleSpeed`: `0.7` unchanged. Multiplies material time for both surface
  and underwater variation. Zero fixes the phase; it does not pause at the
  current frame. `RippleStrength = 0` removes only the visual ripple slopes;
  the four physical wave slopes remain.
- `ShallowLight`: new, `0.16`. A warped three-wave pattern modulates
  `ColorScaleBehindWater` on the transmitted scene. Set to zero for a neutral
  multiplier. It fades visually as bottom visibility falls, not via an explicit
  depth mask. It is not projected caustics or a physical lighting simulation.
- `Specular = 0.26`, `Roughness = 0.09`, `PhaseG = 0` unchanged. Lumen's
  mirror water reflections make normal variation important for highlight shape.

## v0.3 Stage A: displaced surface

`MyProject/Plugins/WaterLabWaves/Source/WaterLabWaves/` owns the runtime implementation.
It uses Core, CoreUObject and Engine, plus RHI and RenderCore for diagnostics.
`ALabWaveSurface` (`Public/LabWaveSurface.h`, `Private/LabWaveSurface.cpp`)
owns one movable `UStaticMeshComponent` and an editable, Blueprint-copyable
`FLabWaveProfile`. A future preset can supply that struct; there is no weather
system. The four default slots below list **amplitude cm, wavelength m, period
s, direction degrees, initial phase degrees**:

- `Swell`: 11, 18, 3.4, 12, 0
- `Secondary`: 6, 11, 2.65, −32, 73
- `CrossWave`: 3.5, 6.5, 2.04, 68, 157
- `Chop`: 1.8, 3.8, 1.56, −58, 241

`Tick` advances `SimulationSeconds` once in `TG_PrePhysics`. `Publish()` packs
each vector as `(kx, ky, A, phase)` with `k = 2π/(100 × wavelength)` times
`(cos direction, sin direction)` from local +X toward +Y, `ω = 2π/period`,
`phase = (initial radians − ωt) mod 2π`. Minimum period 0.2 s and wavelength
1 m. `AmplitudeScale` scales nonnegative amplitudes together. Sum capped at
55 cm (default 22.3 cm). `bFreeze` holds simulation time, including detail.

Use an actor-local dynamic instance of `MI_Lagoon` instead of a global
collection: separate surfaces cannot overwrite each other's phase or profile.
CPU queries use exactly the float vectors sent to that instance. `SurfaceSeconds`
also drives the unchanged v0.2 ripples and transmitted light. No second GPU clock.
For local XY in cm, `θ = dot(k, XY) + phase`, `height = actorZ + Σ A sin θ`,
`gradient = Σ A cos θ × k`, `vertical speed = −Σ Aω cos θ` (cm per simulation
second). `SampleWaterSurface(worldLocation, sample)` returns world Z, the rotated
unit normal `normalize(−gradient.x, −gradient.y, 1)` and vertical speed. It
rejects locations outside the patch, not land within it. Schedule consumers
after this actor's tick. The contract is a horizontal unit-scale patch.

`coast.water_grid()` generates a 100 m square. `build_lab.bake_grid()` stores
`SM_WaterGrid_25` (401² vertices / 320,000 triangles) and `SM_WaterGrid_50`
(201² / 80,000). Both are loaded, one drawn. `wave_graph()` uses undeformed
local vertex positions, not half-precision UVs, for Z-only World Position
Offset. A vertex interpolator passes slopes to the ripple normal, preserving
small highlights without repeating physical wave evaluation per pixel.
Both meshes extend Z bounds by ±60 cm, material WPO limit 60 cm; ray-tracing
WPO evaluation is enabled on the component. No collision or CPU mesh updates.

## v0.3.1: selectable lagoon shapes

`MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/` contains
`Public/LagoonSurface.h` and `Private/LagoonSurface.cpp`. `ALagoonSurface`
owns the MID, clock and query implementation. No second actor drives this
patch. `ELagoonShape` changes shape without resetting time or changing the
profile. `bUseOriginalProfile` selects the original v0.3 defaults; use it
with Sinusoidal for the old geometry. The new defaults (cm, m, s, °, °)
are `Swell` (16, 14, 3, 12, 0), `Secondary` (9, 9, 2.4, −32, 73),
`CrossWave` (5, 5.6, 1.9, 68, 157), `Chop` (2.5, 3.7, 1.54, −58, 241).
The shorter, higher waves make the crest visible without a breaking lip.

`Publish()` uses the Stage A phase, coordinates and four packed vectors.
`WaveShape.rg` carries the **effective** horizontal ratio Q and harmonic h.
At rest point `u`, for each unit direction `d`, let `s = sin θ(u)` and
`c = cos θ(u)`. In local cm:

- `X = u + Σ Q A d c`, `Z = Σ A [s + h (2s² − 1)]`.
- Sinusoidal: Q = h = 0. Sharpened: Q = 0, `CrestHarmonic` h = 0.18
  (0–0.24); a second harmonic narrows peaks and broadens troughs.
  Gerstner (default): h = 0, `HorizontalRatio` Q = 1.65 before limits.
  Horizontal compression does not itself create an asymmetric breaking face.
- With `k` the wave vector and `B = Q A d`, `J = I − Σ s B kᵀ`.
  `g = J⁻ᵀ Σ k A c (1 + 4 h s)`. This is the slope in displaced XY;
  both CPU and vertex shader use it for `normalize(−g.x, −g.y, 1)`.
  `SampleWaterSurface()` solves `X(u) = target` by Newton iteration from
  target, up to six evaluations, residual ≤0.0001 cm. Reject failed solves
  and rest points outside the grid. Fixed-XY speed is
  `−Σ ω A c (1 + 4 h s) − g·Σ ω B s`, not the vertical particle speed.
- `AmplitudeScale` and `EffectiveRatio` enforce `Σ A(1+h) ≤ 55 cm`,
  `Q Σ A ≤ 55 cm` and `Σ Q A |k| ≤ 0.4`. The latter keeps J invertible.
  Horizontal and vertical Gerstner offsets are in quadrature, so the
  conservative vector bound is `Σ A max(1,Q)`. Both grids have 60 cm padding
  on **all axes** and a 60 cm material WPO limit. No dynamic collision.

`build_lagoon.py::water_graph()` composes `PHASE` into `DISPLACEMENT` and
`GRADIENT` at vertices. Interpolate slope and displaced XY in metres
(+50 m offset) so the same detail field crosses each shape. `RIPPLES`
uses two complementary groups of four bent travelling components and four
fine components, with independent phase bends, varying weights and per-wave
`fwidth` filtering. Keep `RippleStrength = 0.068`, `RippleSpeed = 0.7`,
`Roughness = 0.09`, `Specular = 0.26` and the v0.3 transmission settings.
Do not use the pixel ripple normal as a physical query.

## v0.3.2: blue lagoon

**Geometry first.** `build_blue.py::build()` serializes `PROFILE` on the new
`ALagoonSurface` only. The existing solver, three shapes, `SampleWaterSurface`,
packed vectors, grids, lighting and camera transforms are unchanged. Default
Gerstner Q = 1.30, scale = 1. Shorter wavelengths and two more closely aligned
primary directions steepen faces without a large increase in height. Different
periods and two oblique components produce intermittent reinforcement.
Values in cm, m, s, degrees, degrees:

- Swell (19, 10.8, 2.75, 14, 0); Secondary (10.5, 7.4, 2.23, −18, 73).
- CrossWave (5.5, 5.4, 1.86, 64, 157); Chop (2.5, 3.6, 1.51, −54, 241).

Sum of amplitudes 37.5 cm vs 32.5; maximum summed horizontal excursion
48.75 cm. `Σ Q A |k| ≈ 0.3995` is close to the no-fold budget. Raising Q
alone will mostly hit the clamp. Do not override the packed vectors via MI.

**Material.** `build_blue.py::water_graph()` uses v0.3.1's `DISPLACEMENT`,
`GRADIENT`, `TRANSMISSION` and travelling ripple packets. `ripple_code()`
replaces only the final normal blend, checking its source boundary. Recheck
after editing the reference shader. `WaterLab_v032/MI_Lagoon` exposes:

- `BaseWaterColour` linear (.031, .30, .75), `WaterExtinction` per cm
  (.006, .0026, .00175), `ShallowLight` .14. `FaceTone` .19 varies scattering
  by signed height and the physical slope along local (.88, .47).
- `RippleStrength` .055 scales both ripple bands; `FineRippleStrength` .62
  multiplies just the fine band. With `v = abs(cameraVectorWS.z)`, broad
  and fine multipliers rise from .28 and .11 to 1 over `smoothstep(.08,.80,v)`.
  Never scale down the physical slope. `RippleSpeed` .7 is unchanged.
- `Specular` .19 times a .64–1 grazing-to-overhead multiplier. `Roughness`
  remains .09 on clear water. Reflection brightness never drives foam.

**Crest vs foam.** `ACTIVITY` interpolates physical elevation Z (cm),
`C = Σ A |k| sin θ` and compression `D = 1 − det J` from the same phases.
`MASKS` computes `E = saturate(.65 C/.29 + .35 D/.36)` and
`lift = smoothstep(3,25,Z)`. The blue crest weight is
`lift × smoothstep(.08,.82,E)`. `CrestHighlight` .27 scales its blue-green
scattering contribution, not emission or white specular.

The separate foam gate is `lift × smoothstep(T,T+.13,E)` with
`CrestFoamThreshold` T = .78. A travelling fleck pattern breaks up only
that gate. `CrestFoamIntensity` defaults to **0**. When enabled it drives
Substrate `TopMaterialOpacity` for a pale layer, raises local roughness
toward .52 and reduces specular. This instantaneous mask estimates activity,
not a physical breaking threshold. It has no persistence, obstacle distance,
shoreline, wakes or buoyancy. Future contact foam needs a separate spatial
signal; ordinary highlights are not evidence of breaking.

## v0.4: moored boat

The level uses the v0.3.2 water profile, graph, geometry, lighting and
cameras without changes. Classes live in the existing `WaterLabLagoon`
module. `Public/FloatingBoat.h` and `Private/FloatingBoat.cpp` assemble
`AFloatingBoat`: a movable `Waterline` root, a non-colliding `BoatVisual`
child using this map's `SM_Boat` and a `UMooredBuoyancyComponent`. The
actor's own tick is only for diagnostics. The boat starts at XY (0,0),
yaw 150°, scale 1. The hull outline in `coast.boat()` spans X −2…2.45 m,
maximum beam 1.74 m. The origin represents the design waterline.

[MooredBuoyancyComponent.h](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Public/MooredBuoyancyComponent.h)
exposes `FHullStation`, `FFloatResponse` and the Blueprint-spawnable
component. [MooredBuoyancyComponent.cpp](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Private/MooredBuoyancyComponent.cpp)
does not inspect hull art, shader parameters or a particular level.
`BeginPlay` registers the assigned `Water` actor as a tick prerequisite.
`TickComponent` runs in `TG_PostPhysics` after the `TG_PrePhysics` publication.
No editor-only viewport motion, independent oscillators or mesh traces.

1. `FitWaterplane` projects local XY stations through owner scale and yaw
   only. Ignoring the previous tilt avoids pose feedback. X forward, Y
   starboard. Defaults `(x cm, ±y cm, weight per point)`:
   `(155, ±18, .50)`, `(75, ±58, .90)`, `(−48, ±68, 1)`, `(−145, ±44, .70)`.
   The narrower ends carry less weight. Nonpositive weights are skipped.
2. Query `ALagoonSurface::SampleWaterSurface` at each world XY. Fit the
   plane minimizing `Σ w (z − c − sx x − sy y)²` with weighted centred
   moments in hull axes. `c = meanZ − sx meanX − sy meanY` is evaluated
   at the pivot, not the station centroid. Missing water, failed queries
   or a degenerate fit set `bValidContact=false`, stop velocity and hold
   the last transform. At least three non-collinear supports are necessary.
3. Targets: `c + WaterlineOffsetCm` (default 0), `p = atan(sx)` and
   `r = −atan(sy cos p)` (positive UE roll lowers +Y). Convert to degrees,
   apply `PitchGain=.96`, `RollGain=.8` and limit each **target** to
   `±MaxTiltDegrees` (12°). `TargetHeightCm` and `TargetRotation` are not
   the lagged pose. Check `bValidContact` before reading them.
4. Each axis follows `x″ = ω²(target − x) − 2ζω x′`, `ω = 2π f`.
   Defaults `(FrequencyHz, DampingRatio)`: Heave `(1.55,.86)`, Pitch
   `(1.2,.92)`, Roll `(1.05,.93)`. Frequency controls responsiveness;
   more damping suppresses overshoot. Runtime limits: 0.1–4 Hz, ζ 0.2–1.5.
   Velocity is integrated before position. Interpolate targets over
   approximately 1/120 s or smaller steps, at most 12 per tick, using
   **wave clock differences**, capped at 0.1 s. First valid contact
   initializes directly, freeze holds pose, rewind clears velocity.
   A large seek is not a replay of the intervening history.
5. Set owner Z, pitch and roll while preserving current XY and yaw. This
   kinematic approximation deliberately has a single pose writer. Do not
   enable rigid-body simulation on that root. No physical mooring line,
   collision, grounding, displaced-volume model, wind, propulsion or wake.
   A valid fit is not proof of keel clearance or a dry deck.

## v0.5: living shoreline

The level keeps the v0.4 water profile, water graph, lighting, boat and
comparison cameras. `build_shore.py` writes a new `/Game/WaterLab_v05`
package set, calls `coast.scene(living=True)` and adds `M_Shore` /
`MI_Shore` on the sand shelf plus `M_ShoreRock` / `MI_ShoreRock` on rocks.
Grass, pines and the pier still use `M_Coast`. The generator does not load
or resave v0.4. Package independence still does not isolate later edits to
shared C++.

`ALagoonSurface::Publish()` now packs the four waves and then calls
`ApplyPublishedParameters()`. That helper copies `Swell`/`Secondary`/
`CrossWave`/`Chop` as `(kx, ky, A, wrappedPhase)`, `WaveShape.rg` as
effective Q and harmonic, `WaveOmega` as the four angular frequencies in
rad/s, `WaterOrigin` as actor XYZ plus yaw degrees, and `SurfaceSeconds`.
The water MID still consumes the same packed waves. Shore materials need
omega and origin so they can rewind phase and transform world XY without a
second clock.

[LivingShore.h](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Public/LivingShore.h)
and [LivingShore.cpp](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Private/LivingShore.cpp)
add `ALivingShore` (`Shore | Living shoreline`). It ticks in
`TG_PostPhysics` after the lagoon publication, including editor viewports.
`BeginPlay` registers the assigned `Water` actor as a tick prerequisite.
`BindMaterials()` finds static meshes whose slot 0 is `MI_Shore` or
`MI_ShoreRock` (or a MID of those parents) and creates per-component
dynamic instances. Each tick copies the published lagoon parameters onto
those MIDs. The actor does not own time, sample a private wave field or
write a wetness render target. `bShowWaterline` draws a cyan debug
polyline from CPU samples against a duplicated analytic shelf; that debug
path is not the material.

The shoreline Custom node in `build_shore.py` evaluates the same inverse
Gerstner mapping as `SampleWaterSurface`. World XY is transformed into
lagoon local space with `WaterOrigin`. For each history age the shader
iterates `u ← u − J⁻¹(X(u) − target)` up to six times, residual 1e-8 cm²,
then reconstructs height and fixed-XY vertical speed. Local depth is
`WaterOrigin.z + height − worldZ`, in centimetres. Pixels more than
`ShoreBandCm` (default 100 cm) above or below the water origin skip the
wave solve and return a dry or fully wet constant. That early-out keeps
the four inverse solves on the coastal band.

History ages default to 0, `HistoryAge1=0.5`, `HistoryAge2=1.5` and
`HistoryAge3=3.0` seconds. Rewinding uses `phase + ω × age` on the
already published wrapped phase. Wetness is
`max(cover(depth_now), cover(depth_age) × exp(−age / HistoryTau))` with
`cover = smoothstep(−2.5, 2.0, depth)` and `HistoryTau=2.4` s. A point
that was underwater 3 s ago retains `exp(−3/2.4) ≈ 0.29` of that past
cover. This is recent wave-history sampling, not a persistent buffer.
The 6 s films showed wet sand remaining after retreat, so a render-target
history was not added.

Foam uses current depth, vertical speed and a spatial breakup, not water
brightness. `Advancing = saturate(speed / 18 cm/s)`. A lip sits on the
exposed waterline (`smoothstep(−2.2, 0.3, depth)` fading by 5.2 cm). A
shallow wash occupies `FoamMinCm=3` to `FoamMaxCm=8`, with 1–2.5 cm
feathers. `Edge = max(lip, band)` is multiplied by a two-scale sine
breakup, `lerp(0.28, 1, Advancing)` and `FoamIntensity=0.58`. Sand lerps
from vertex colour toward `Dry × WetTint` `(0.46, 0.42, 0.36)` and then
toward `FoamColour` `(0.88, 0.91, 0.89)`. Rock uses a cooler wet tint
`(0.42, 0.46, 0.48)` and 0.72× foam. Roughness falls from `DryRoughness
0.83` to `WetRoughness 0.42` on sand and `0.38` on rock. Crest foam on
`M_Water` remains off. Ordinary sun glints are not treated as foam.

`coast.shelf(..., living=True)` keeps the dry sand/meadow vertex colours
and contact shade, and omits the v0.2–v0.4 baked damp band and pale
patches. The default `living=False` path is unchanged for earlier
generators. v0.5 adds a Shore camera at `(−1.8, −10.6, 2.9)` m, pitch
−17°, yaw 46°, FOV 46°. Gameplay, Overhead, Low and Crest stay at the
v0.4 poses.

Python remains an authoring tool. Runtime shoreline response is the
material plus `ALivingShore` publication. The generator refuses a
populated `WaterLab_v05` destination and does not overwrite authored
runtime assets in earlier folders.

## Geometry and lighting

`coast.scene()` returns `Mesh` buffers and placements in metres. `bake()`
converts to centimetres, reverses winding, builds a `DynamicMesh`, recomputes
normals/tangents and saves static meshes without collision. `M_Coast` reads
linear vertex colours, two-sided, roughness `0.83`. Seeds 4 (blades) and 29
(layout) preserve the original clusters. New shingle is sampled last.

- `height()` fades the winding coastline offshore over X = −17 to +1 m to
  reduce steep shadowed folds on the drop. `samples()` uses 20 cm spacing
  on X = −8…18 and, by default, Y = −10…20 m, 1 m elsewhere on each axis.
  The default 100 m shelf has 45,305 vertices and 89,760 triangles, up
  from 40,401 and 80,000. v0.5 keeps that density. v0.6A passes
  `shoreline_detail=True`, which uses 20 cm Y samples from −50 to +50 m
  so the wash can drape the whole exposed beach. That shelf has 102,705
  vertices and 204,000 triangles.
- `shelf()` bakes damp sand from −24 to +23 cm relative to sea level and
  broken pale patches centred 5 cm below it. No foam mesh or simulation.
  v0.5 passes `living=True` so the new shelf keeps dry vertex colours and
  lets `M_Shore` wet the sand from the shared wave field.
  `contact_shade()` takes the strongest nearby plant/rock footprint, not a
  sum that blackens clusters. This is static colour, not a dynamic shadow:
  moving props or sea level requires regenerating the shelf.
- `rock()` shades bases darker; `grass()` spreads blades, buries roots and
  brightens tips. Four groups of seven small stones reuse `SM_Rock`. Total:
  214 placed generated meshes plus the water surface. Individual actors, no instancing.
- `lighting()` changes sun yaw/pitch from −112°/−48° to −109°/−50° and
  source angle from 1° to 2.2° for softer shadows and shifted sparkles.
  Sun intensity 8, sky fill 3.2, exposure min/max 0.55, bias 0 and motion
  blur 0 are unchanged.

## Verification and limits

See the [operational README](../MyProject/Tools/WaterLab/README.md) for
current map paths and commands. Historical v0.1/v0.2 capture scripts
are not in the current Tools folder.
Capture v0.2 and `-WaterLabBaseline` separately with `-WaterLabMotion`.
The script resolves `CameraActor` labels, waits for loading and 60 frames,
then requests 1600 × 900 PNGs with a two-second delay per shot. Check fresh
files and editor logs; a logged callback error may not change the process
exit code. The two extra frames are motion spot checks, not phase-locked tests.

Unchanged camera positions in metres, pitch/yaw and horizontal FOV:

- `Gameplay`: `(0, −21, 25)`, −46°/90°, 60°. Check boat contrast and glints.
- `Overhead`: `(0, 4, 43)`, −90°/90°, 68°. Check shore and depth markers.
- `Low`: `(−6, −13, 6.3)`, −23.2°/65°, 54°. Check pier reflections and banding.
- v0.3.1 adds `Crest`: `(−11, −9, 1.28)`, −9°/38°, 48°. Compare the moving
  waterline against the hull (fixed through v0.3.2). The original three views are unchanged.

The generator's vertex attributes, indices, grid bounds and repeatability
passed local checks. The five rock pivots match the analytic shelf within
1 mm at 0.5, 2, 4, 8 and 13 m. These are not top-of-rock depths. Grass
partners are offset one metre in Y and sample their own terrain height.

**v0.2 verification, 2026-12-23:** the UE 5.9 commandlet generated ten
packages with zero errors/warnings. A fresh editor loaded the map; all three
views and both later samples rendered for both versions. Git comparison
against `8127033` found no baseline package, `.uproject` or config changes.
The Low view showed less parallel striping; the overhead view still reveals
some repeating underwater light shapes. Ripple bands remain at grazing angles.

As a sparkle check, in the Gameplay crop `(470,505)` to `(920,850)` (pixel
coordinates, right/bottom exclusive), 0.60% of v0.1 pixels and 1.03% of
v0.2 pixels exceeded 240/255 grayscale, averaged over the two samples.
This is a local observation, not a speed metric or acceptance threshold.
It includes changes in sun position, bottom shading and unsynchronized phase.

### Stage A checks (UE 5.9.0, 2026-12-23)

Win64 Development Editor built successfully; the commandlet generated 12
packages with zero errors/warnings. Git comparison against `423f898` showed
no changes to prior content, startup configuration or `.uproject`.

`Private/LabRun.cpp` is opt-in via `-LabRun` in non-shipping builds. `Check`
uses an isolated square 513 px, 90° downward depth capture 50 m above the
water. Only the real water component is drawn. Pixel-centre rays and linear
GPU depth reconstruct world XYZ. Compare GPU Z to `SampleWaterSurface` at
that XY; never use collision or a second mesh formula as the reference.
An initial cold launch produced no water pixels. All modes now wait for a
complete depth grid (120 s timeout). The wrapper checks the explicit PASS
marker because the editor can return zero even on failed validation.

Both grids passed 3,969 points at each of 0, 0.83, 1.97, 3.61, 8.24 and
15.32 s, or 23,814 points each. Peak absolute errors: **0.0676 cm (25)**,
**0.2628 cm (50)**, below 2 cm. Runtime Z extents were ±60 cm. This measures
frozen-phase spatial agreement, not end-to-end latency or every custom
profile. Short steep waves can exceed this tolerance. Recheck after edits.
Enable `Show Probes` for cyan CPU surface centres and yellow normals.

`Saved/WaterLab_v03/{25,50}/` contains local Gameplay, Low, Overhead and
Probes PNGs (1600 × 900, t = 1.97 s). Both grids kept the bright glints,
visible vegetation and rock silhouettes. Differences were subtle, mainly
highlight shapes and reflections at low angles. No obvious holes, premature
culling or broken reflections in those views; not a full camera sweep.
Grazing reflections still reveal bands. `25/Gameplay.mp4` and `25/Low.mp4`
were verified as 150 frames each (720p, 30 fps, 5 s). These captures advance
the shared clock in fixed steps; they are not real-time benchmarks.

### Grid timing and choice

Windows 11, Ryzen 7 7700X, 31.14 GiB usable RAM, RTX 4080 16 GB (621.47).
UE `-game -RenderOffscreen`, DX12 SM6, Epic quality, Lumen and ray tracing,
Gameplay view, 1920 × 1080, 100% screen percentage, VSync and frame cap off.
Each fresh process used live waves, 300 warm-up and 900 measured frames,
no recording. Whole-frame wall interval (`FPlatformTime`) and GPU frame time
(`RHIGetGPUFrameCycles`), **mean / median / p95 in ms**, in run order:

- 25 cm: wall 4.713 / 4.687 / 5.199; GPU 4.440 / 4.436 / 4.496.
- 50 cm: wall 4.641 / 4.610 / 5.108; GPU 4.370 / 4.366 / 4.431.
- 50 cm: wall 5.000 / 4.862 / 6.309; GPU 4.469 / 4.415 / 4.702.
- 25 cm: wall 4.705 / 4.686 / 5.209; GPU 4.442 / 4.437 / 4.500.

Keep **25 cm** as the reference: roughly fourfold lower peak height error.
50 cm uses a quarter of the triangles, but its mean GPU advantage across
both runs (~0.02 ms) was smaller than run-to-run variation. These are scene
times, not isolated water costs. Retest on the intended hardware before
choosing a production resolution.

The stationary hull and baked wet sand deliberately do not track waves.
No buoyancy, boat movement, dynamic swash, sailing, wakes, tide, infinite
horizon or underwater camera. No packaged build or alternate GPU validation.

### Offshore diamond pattern — verified on `8b23237`

The repeated diagonal highlights come primarily from the **visual ripple
normals**, made conspicuous by water reflections. They are not evidence of
cracks in the displaced grid. This finding concerns the offshore Gameplay
pattern, not the pale `ShallowLight` loops visible on sand.

- `coast.water_grid()` shares vertices, uses continuous UVs in the source
  and splits every cell along the same diagonal. Wireframe confirms the
  regular grid. Doubling spacing did not double the visible pattern spacing.
  Similar diagonals were already visible on the v0.2 plane.
- Ran `-LabRun=Check` with isolated `-UserDir` paths, 1600 × 900, t = 1.97 s.
  Local diagnostics: `MyProject/Saved/StitchTests/<case>/Saved/WaterLab_v03/25/`.
  Compared Gameplay pixels `[1100:1570, 20:300]` (X, Y, end exclusive).
  Subtract mean grayscale, apply a 2D Hann window, retain spatial periods
  14–34 px by FFT, then compare filtered images. This band covers the
  observed repeats; it is not a general water quality metric.
- Against the 25 cm reference, correlation was 0.9988 on 50 cm, 0.9996
  with `r.AntiAliasingMethod 0` and 0.9998 with sky/captures only
  (`r.Water.SingleLayer.Reflection 2`). The pattern survived `AmplitudeScale = 0`
  with all six depth checks flat. Window-normalized RMS contrast in grayscale
  levels was 2.905 normally, 2.970 flat, 0.188 with only `RippleStrength = 0`
  on the transient MID and 0.211 with water reflections disabled (mode 0).
  Disabling ripples left the t = 1.97 s peak height error at 0.0676 cm.
- `WorldNormal` with ripples off: normal X/Y correlated 0.9955/0.9940
  with the analytical model over 8,400 Overhead pixels (X 1200–1499,
  Y 100–799, step 5). Reconstruct rays using the camera above, iterate
  Z against the wave equation, approximate the display decode as
  `2 × (RGB/255)^2.2 − 1`. With ripples on, the eight terms in `water_graph()`
  predicted the residual XY slopes with correlations 0.9905/0.9830
  (X 1100–1549, Y 60–839, step 2). This checks orientation and pattern,
  not float-buffer precision. Interpolated analytical normals are smooth
  by design, not the exact face normals of the rasterized triangles.

**Interpretation:** the four broad and four fine ripple directions share
warped coordinates, so intersecting wave trains can stay coherent over a
large area. Their nominal wavelengths are 0.92–2.20 m and 0.25–0.56 m
before warping. The fixed-phase tests do not isolate a single offending
pair or exclude shimmer in motion. Disabling reflections or reducing
ripple strength removes desired sparkles and is not a proposed fix.

### v0.3.1 verification (UE 5.9.0, 2026-12-23)

Win64 Development Editor compiled. The fresh generator produced 12 packages.
An in-place iteration temporarily removed the legacy output and emitted
shader warnings while rebuilding the graph. The finished material loaded
and passed both standalone checks. The retained builder only targets an
empty folder. Git comparison to `8b23237` found no earlier package, plugin,
generator, project or startup configuration changes.

`Private/LagoonRun.cpp` is opt-in, non-shipping (`-LagoonRun`).
`run_lagoon.ps1 -Mode Check` repeats the Stage A six-phase depth test
per mode and grid, 142,884 default samples. Peak absolute errors in cm,
**25 / 50 cm**: Sinusoidal **0.1310 / 0.5014**, Sharpened **0.2183 /
0.8604**, Gerstner **0.1310 / 0.5112**. At t = 1.97 s the original
fallback gave **0.0676 / 0.2628**; requesting scale 4 and Q 3 clamped
to Q 1 and gave **0.2144 / 0.8686**. Both runtime extents were
`(5060,5060,60)` cm. All below 2 cm; no guarantee for arbitrary profiles.

Central differences at nine points including X ±49.4 m checked fixed-XY
normals and speed, plus a rejection outside the patch. `inspect_lagoon.py`
uses desktop NumPy/Pillow, independent rest-point iteration and tangent
cross products. Across the six ripple-free WorldNormal views, the worst
95th-percentile angular difference was 0.574° (display approximation).
The 3,969-point depth comparison loop, excluding readback but including
unprojection and statistics, took ~1.0–1.4 ms for Gerstner versus
~0.35–0.48 ms for the vertical modes. It does not run in regular play.

For a ripple-only comparison, run Check with `set LagoonSurface
bUseOriginalProfile 1` appended to `-ExecCmds` and a separate `-UserDir`.
Compare Sinusoidal Gameplay to v0.3 at 1.97 s, 25 cm. In the offshore band
above, the ten strongest FFT bins held 11.69% of band power before and
5.66% after; RMS contrast 2.905 → 2.503. The bright-pixel fraction in
the earlier sparkle crop was 2.140% → 2.143%. With the **new** Gerstner
profile those values are 7.72%, 4.254 and 1.921%. The revised field
concentrates less power in a few frequencies; this single-phase comparison
does not prove that all diagonal repetition or temporal shimmer is gone.

`Film` produced synchronized Low and Crest clips for each mode (150 PNG
frames per view, 720p, 30 fps, five seconds) and two labelled comparisons.
Local artifacts live under `MyProject/Saved/WaterLab_v031/`. Grazing
reflections can still shimmer, and the hull and wet sand remain fixed.
No breaking, foam, buoyancy or swash. No packaged-build or alternate-hardware test.

**Timing:** same RTX 4080 / Ryzen 7 7700X and 1080p DX12 Gameplay settings
as Stage A, 300 warm-up + 900 measured frames per mode. Two passes per
grid, reversing grid order. Mean whole-frame GPU ms, first / second:

- 25 cm: Sinusoidal 7.915 / 8.856, Sharpened 7.383 / 9.411, Gerstner 8.191 / 8.211.
- 50 cm: Sinusoidal 7.609 / 9.402, Sharpened 7.621 / 9.693, Gerstner 10.303 / 9.531.

The v0.3 control rerun was 9.789 ms versus 4.441 ms historically. The
25 cm Gerstner GPU p95 was 17.042 / 15.103 ms. High variability prevents
a reliable cost ranking; all modes share a shader. Keep the 25 cm grid
for accuracy, not a claimed speed advantage.

### v0.3.2 verification (UE 5.9.0, 2026-12-23)

Fresh generation produced 12 packages, zero errors/warnings. `run_blue.ps1`
redirects `-UserDir` because `FLagoonRun` hardcodes the old output folder.
Both 25 and 50 cm runs passed the six-phase depth and derivative checks.
Peak absolute errors (25 / 50 cm), 23,814 points per grid per shape:
Sinusoidal 0.2005 / 0.8059 cm, Sharpened 0.3258 / 1.3217 cm, Gerstner
0.2006 / 0.8102 cm. The capped Gerstner stress case passed at 0.2824 /
1.1150 cm. These are held phases, not live latency or performance measurements.

`inspect_blue.py` compares 1600 × 900 Gerstner captures at t = 1.97 s,
25 cm, Windows DX12. v0.3.1 → v0.3.2:

- Offshore ripple-free WorldNormal tilt p98: 8.58° → 11.49° (8,400 pixels,
  approximate display decode). The change is present without detail normals.
- RMS grayscale residual after subtracting a 4 px Gaussian blur: Low
  20.67 → 10.20 and Crest 18.13 → 9.50 in fixed water crops. Overhead
  offshore mean RGB (0,102,140) → (0,87,138). Shallow rocks and plants
  remained visible. Gameplay bright-pixel fraction 1.921% → 1.733%.
- `Foam` forced intensity 1 in a disposable process. 0.428% of overhead
  pixels brightened by more than 15 grayscale levels. This is a diagnostic
  image difference, not a physical foam coverage measurement.
- `Film` and `inspect_blue.py --movies` produced matched Low and Crest
  movies (5 s, 150 frames each, 30 fps). A separate check across all raw
  720p frames used the same proportional crops and a 3.2 px blur. Mean
  per-frame detail RMS fell from 13.16 to 6.39 in Low and 13.12 to 4.30
  in Crest. The clips step simulation time; they are not timing tests.

These local comparisons do not prove absence of motion shimmer. Dark
reflected silhouettes and occasional strong glints remain near grazing
angles. The preview can form isolated fleck clusters; leave it off for
normal review. No new runtime dependency, packaged build or GPU cost test.

### v0.4 verification (UE 5.9.0, 2026-12-23)

Win64 Development Editor compiled. Commandlet generation produced 12 packages,
zero errors/warnings. No existing tracked content, plugin source, generation
script, `.uproject` or config changed relative to `2f4495e`. Same Windows
DX12 test host as above. `run_float.ps1` passed all four modes:

- **Depth:** `-LagoonRun=Check`, isolated `-UserDir`, 25 cm. Six held phases
  × 3,969 points per shape. Peak absolute cm: Sinusoidal 0.2005, Sharpened
  0.3258, Gerstner 0.2006; capped stress 0.2824. Below 2 cm. This checks
  water geometry, not spring lag or live presentation latency.
- **Check:** `Private/BoatRun.cpp` samples the actual actor and visual after
  the component in `TG_PostUpdateWork`, re-queries the stations and logs
  CSV. It changes wave inputs, not boat transforms. 4,717 rows across
  seven 10 s runs, each followed by 30 frozen ticks. Flat stayed level.
  At 60 Hz the default spanned −27.53…22.94 cm Z. Sheltered (0.4× amplitude,
  +35°, 0.5× frequency) spanned −11.36…11.22 cm. Beam (+90°) reached
  6.96° roll. Fast (1.3×, −50°, 1.5× frequency) reached 10.41° pitch.
  Frequency tests divide wave periods by the requested rate, not global
  time dilation. Comparing default 30 vs 120 Hz at matched times from 3–10 s
  gave peak deltas 0.01216 cm / 0.00377° / 0.00380° (Z/pitch/roll);
  60 vs 120 gave 0.00243 cm / 0.00076° / 0.00076°.
- **Live:** unmodified game clock, 1,368 rows over 10.001 s. Z
  −27.559…22.980 cm, pitch −7.491…7.394°, roll −5.390…5.409°.
  After 3 s peak per-frame changes were 1.005 cm / 0.202° / 0.137°
  or less. No recorded XY/yaw drift, detached visual or failed contact.
- **Film:** 3 s pre-roll per camera. Matched Crest, Low and Gameplay movies
  (180 frames each, 1280 × 720, 30 fps); four stills including Overhead
  at t=5 s. Crest frames 014 and 051 show the hull low and high against
  the pier. The close camera crops the sail; use Gameplay for the full rig.

[verify_float.py](../MyProject/Tools/WaterLab/verify_float.py) independently
fits logged heights with NumPy least squares (targets within 0.001 cm or
degrees). It checks transform bounds, speed, frozen frames, tracking versus
a static pose, acceleration from consecutive interval velocities after
settling, cross-rate agreement and matched movie poses. These are regression
limits for this fixture, not a general guarantee against jitter. The fit
uses the same surface API; the separate depth test checks that API against
rendered water. No endurance, multi-boat, severe hitch, collision, packaged
build or isolated buoyancy cost test.

### v0.5 verification (UE 5.9.0, 2026-12-23)

Win64 Development Editor compiled. Commandlet generation produced 16
packages. No existing tracked content, `.uproject` or config changed
relative to `00cc366`. Shared `LagoonSurface` now publishes omega and
origin; `BoatRun` accepts `-BoatRunDir` and still defaults to
`WaterLab_v04`. Same Windows DX12 host as the earlier benches: Ryzen 7
7700X, RTX 4080, Epic quality, Lumen and ray tracing.

`run_shore.ps1` passed Depth, Check, Cases, Film, Boat and Bench.
The open editor held MCP port 8000; the wrapper ignores those two bind
errors. `run_float.ps1` still treats them as failure, so the v0.4 Depth
and Check regressions were run with the same ignore filter.

- **Depth:** `-LagoonRun=Check` on v0.5, isolated `-UserDir`. 25 cm grid.
  Peak absolute cm matched the v0.4 control: Sinusoidal 0.2005, Sharpened
  0.3258, Gerstner 0.2006; original-profile Sinusoidal 0.0676; capped
  Gerstner 0.2824. v0.4 Depth on the shared C++ reproduced the same peaks.
- **Check:** `Private/ShoreRun.cpp` freezes the lagoon clock, steps 1/30 s
  and samples five Y transects from X=4.0 to 18.0 m. `verify_shore.py`
  finds the `waterZ − 100×coast.height` zero crossing. Mean waterline
  travel over 8 s: Flat 0.000 m, Reduced 1.349 m, Lagoon 3.562 m,
  Increased 4.744 m, Rotated 3.810 m, Fast 4.003 m. Amplitude widened the
  swash. Flat water did not move the shoreline.
- **Cases:** Shore and Overhead stills at t=0, 1.5 and 3.0 s for Flat,
  Lagoon, Reduced, Increased, Rotated (+35°) and Fast (1.5× frequency,
  −20°). Mean travel over those 3 s: Flat 0.000, Reduced 1.035, Lagoon
  3.005, Increased 3.577, Rotated 3.083, Fast 2.985 m. Flat stills keep a
  stationary wet contact. Reduced swash stays narrow. Increased water
  covers more of the near rocks. Rotated and Fast change the contact
  shape rather than sliding a uniform strip.
- **Film:** 120 warmup frames, then 180 frames / 6.000 s at 1280×720 and
  30 fps for Overhead, Low, Gameplay and Shore. Captures run from
  t=4.000 s to t=9.967 s so every camera shares the same clock. Mean film
  waterline travel 3.683 m; the four cameras shared the same logged
  crossings. Overhead_000 mean luminance 101.8 after the longer warmup.
  Shore_000 vs Shore_045 shows water leaving then covering the beach,
  with darker wet sand after retreat. Shore beach-crop frame deltas stayed small (mean 2.06, p95
  3.19). v0.4 Overhead still has the baked pale shelf (beach-crop pale
  fraction 0.0325); v0.5 Overhead_060 is 0.0120, from broken foam rather
  than a stationary stripe. Gameplay and Low keep the v0.4 water look,
  boat silhouette and sunlight glints.
- **Boat:** `-BoatRun=Check -BoatRunDir=WaterLab_v05`. `verify_float.py`
  passed. Default 60 Hz Z spanned −27.53…22.94 cm, matching the v0.4
  fixture. v0.4 Check on the shared module reproduced the same extrema
  and 30/60/120 Hz deltas.
- **Bench:** 1920×1080 Gameplay, live waves, 300 warmup + 900 measured
  frames, no recording. Mean / median / p95 ms, run order v0.5, v0.4
  Gerstner, v0.5: v0.5 wall 7.085/6.590/11.021 then 7.724/7.264/11.637;
  GPU 5.509/5.086/7.766 then 5.406/5.090/7.525. Same-session v0.4
  Gerstner wall 6.496/6.077/10.041; GPU 5.292/4.747/8.156. Whole-frame
  GPU median rose by about 0.34 ms. These are scene times, not an
  isolated shore-shader cost. Wall p95 remains noisy.

History sampling was sufficient for the reviewed drying interval, so no
wetness render target was introduced. Remaining limits: coverage older
than 3 s is forgotten; foam is a depth/speed mask, not a fluid solver;
rocks use the same intersection without obstacle-aware foam or
diffraction; the water mesh still occupies the terrain intersection as
before; grass, pines and the pier stay on `M_Coast`; the debug polyline
duplicates `coast.height()`; early-out uses origin Z ± `ShoreBandCm`
rather than a baked shore mask. No packaged build, Insights trace or
second GPU. Stop for review before the next milestone.

## v0.6A: shallow wash

This stage adds a shallow extension of the lagoon over the beach. It is a
visual and architectural prototype, not a fluid solver. Persistent
wetness, a wetness render target and the final foam system are out of
scope. v0.5 wetness and foam stay on the v0.5 map.

The first prototype read as a second body of water ahead of the lagoon.
The later join correction keeps the same isolated v0.6A map and treats
the wash as the lagoon's shallow film, not as an independent wave.

`build_wash.py` writes a new package set from the v0.4/v0.5 sources,
calls `coast.scene(living=True, shoreline_detail=True)` and keeps
`M_Coast` on the shelf, rocks, grass, pines and pier. It does not load
or resave v0.5. The generator refuses a populated destination. When
`M_Wash` is locked, rebuild that material in place; do not delete
packages the editor may be using. A populated v0.6A folder can also
replace `SM_Shelf` and `SM_Wash` in place without rewriting materials.
Package independence still does not isolate later edits to shared C++.

[wash.py](../MyProject/Tools/WaterLab/wash.py) copies living-shelf
triangles that meet the swash height band `Z=-0.95…0.68` m and a
waterline corridor of 11 m seaward and 7 m inland, then lifts those
vertices 1.5 cm. The corridor follows `coast.height()` along the
winding beach. Every wash vertex is a lifted copy of a generated shelf
sample. `matches_shelf()` checks that identity. The wash does **not**
rebuild `coast.height()`. Future beaches should extract the same band
from their own rendered shelf. The current full-shore extraction uses
27,444 vertices and 53,364 triangles, against 102,705 / 204,000 on the
v0.6A shelf. The earlier cove-only clip used 9,142 / 17,691 on the
45,305 / 89,760 shelf.

The 1.5 cm lift is only a dry-sand z-fight offset. At and seaward of the
waterline the material drapes the mesh onto the published lagoon height,
so the lift must not appear as a floating sheet at the connection.

[ShallowWash.h](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Public/ShallowWash.h)
and [ShallowWash.cpp](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Private/ShallowWash.cpp)
add `AShallowWash` (`Wash | Shallow shoreline`). It ticks in
`TG_PostPhysics` after lagoon publication, including editor viewports.
`BeginPlay` registers the assigned `Water` actor as a tick prerequisite.
Each tick copies the published lagoon parameters onto a dynamic instance
of `MI_Wash`. The actor does not own time or invent a second wave clock.
There is no `LagAge` rewind.

The wash Custom node inverse-maps the same Gerstner field as
`SampleWaterSurface`, using the current published wrapped phase.
The residual test stays `dot(Residual, Residual) <= 1e-8` after at
most six Newton iterations. If that test still fails, the wash keeps
the last Height, Speed and Grad. It no longer replaces them with
zero. `SampleWaterSurface` still rejects a miss. Terrain Z is the
wash mesh Z minus `LiftCm`. Current depth is
`WaterOrigin.z + height − terrainZ`. Vertex height and the wash normal
lerp from the lifted beach to the lagoon over `DrapeCm=5.5`. Coverage
uses a wider `ShoreFilmCm=16.0` so the optical film can follow the beach
without pulling the vertex drape inland. Advance adds `RunupCm=4.0`
times rising speed. Two sine terms break the leading edge.
Coverage uses `DepthNow + ShoreFilmCm + Runup` with `EdgeSoftCm=7.0`
and `EdgeNoiseCm=1.6`. Where current depth exceeds `JoinStartCm=0` and
reaches `JoinEndCm=4.4`, the wash fades out so the existing lagoon
remains the offshore body. Opacity falls from 0.90 to 0.08 toward the
inland edge. A separate `InlandFeatherCm=16` then reduces opacity and
optical path only inland of the waterline, reaching zero at the same
Cover limit. The join, `ShoreFilmCm`, `RunupCm` and `PathScale` stay
unchanged. There is no foam paint and no wetness history.

The first prototype separated for several independent reasons, not
`LagAge` alone:

- The wash mesh sat 1.5 cm above the beach and was not draped onto the
  lagoon surface, so the join could float or gap.
- `LagAge=0.22` s rewound the whole wash phase, so the sheet moved on a
  delayed copy of the lagoon wave.
- `InlandBiasCm` plus a larger `RunupCm` pushed a second waterline inland
  of the lagoon intersection.
- Join fade from 6.5 cm to 20 cm left a visible wash band over water that
  the lagoon already occupied.
- Lit cyan paint, then unlit cyan emission, drew a pale sheet with its
  own colour and highlight.
- Sand or lagoon CustomDepth could discard the join.

Single Layer Water writes the lagoon mesh into scene depth before the
translucency pass. A normal translucent sheet on the sand is discarded
under that water. `M_Wash` therefore disables the hardware depth test.
Sand and the lagoon do not write CustomDepth. The generator enables
CustomDepth on every other placed coast mesh, including rocks, grass,
pines, the pier and the boat. `AShallowWash::EnableOccluders()` requests
`r.CustomDepth`, clears CustomDepth on the lagoon and shelf, and enables
it on the remaining primitives. The wash discards a pixel when CustomDepth
is closer than the sheet by `DepthBiasCm=0.6`. That centre-pixel test
stays hard, so the wash cannot show through the pier deck. Nearby
CustomDepth samples then measure screen-space distance to the same
silhouette and fade wash opacity over `OcclusionFadeCm=14`. The fade
radius is converted from world centimetres with `ddx`/`ddy` of the wash
position and clamped to 1.5–6 pixels. `OcclusionFadeCm=0` restores the
hard clip. The fade is local to CustomDepth contacts; it does not change
`ShoreFilmCm`, join, run-up or open-beach coverage.
`run_wash.ps1` passes `-dpcvars=r.CustomDepth=2`.

`M_Water` is unchanged. `M_Wash` is unlit and composites the already
rendered scene with the lagoon extinction and base colour:

```
Film = saturate((DepthNow + ShoreFilmCm + RunupCm) / (ShoreFilmCm + RunupCm))
PathCm = Film^FilmPower * ShoreFilmCm * PathScale * saturate(InlandFeather)
ShoreWeight = Film^ShoreColourPower
if DepthNow > 0: ShoreWeight *= 1 - saturate(DepthNow / JoinEndCm)
PathCm *= 1 + ShoreColourAmount * ShoreWeight * saturate(InlandFeather)
T = exp(-WaterExtinction * PathCm)
Watery = Behind * T + BaseWaterColour * (1 - T)
```

`PathScale=13.5`. `FilmPower=0.75`. `ShoreColourAmount=0.90`.
`ShoreColourPower=1.35`. `WashMultiply` and `DeepMultiply` default to
white. The near-waterline boost uses the same lagoon extinction and
base colour; it does not change Cover, opacity or the join fade.
`ShoreColourAmount=0` restores the previous path. `Film` is 1 at and
seaward of the waterline, so `FilmPower` changes only the inland
optical path. Dry sand stays at `Film=0`. v0.5 `M_Shore` foam and
wetness are not used.

Adaptive unity builds can merge `ShoreRun.cpp` with `BoatRun.cpp`.
Anonymous `FSea` / `Cases` / `Views` names then collide. v0.6A renames
those ShoreRun internals only. ShoreRun behaviour and the v0.5 map are
unchanged.

### v0.6A verification (UE 5.9.0, 2026-12-24)

The join correction was reviewed on `/Game/WaterLab_v06A/L_WaterLab_v06A`.
`M_Wash` and `MI_Wash` were rebuilt in place from current `build_wash.py`.
Live defaults: `DrapeCm=5.5`, `ShoreFilmCm=16.0`, `RunupCm=4.0`,
`PathScale=13.5`, `DebugForce=0`. Previous prototype captures are in
`Saved/WaterLab_v06A_before/`. Hidden-wash controls are in
`Saved/WaterLab_v06A_hide_now/`. Join-correction Cases and Film captures
were later copied to `Saved/WaterLab_v06A_prefade/` before the occlusion
fade. Current Cases and Film captures are in `Saved/WaterLab_v06A/`.

`python -B Tools/WaterLab/verify_wash.py --mesh` passed: wash vertices
match the living shelf, the band reaches offshore and inland of the mean
waterline, and the mesh stays shoreline-local. Extraction remained
9,142 vertices and 17,691 triangles.

`WashRun` freezes the lagoon clock and samples the same five Y transects
as v0.5. `verify_wash.py` finds the `waterZ − 100×coast.height` crossing.
That offline check measures the published waterline, not wash opacity.
Mean travel over 8 s matched the v0.5 control: Flat 0.000 m, Reduced
1.349 m, Lagoon 3.562 m, Increased 4.744 m, Rotated 3.810 m, Fast
4.003 m.

Cases stills at t=0, 1.5 and 3.0 s: Flat 0.000, Reduced 1.035, Lagoon
3.005, Increased 3.577, Rotated 3.083, Fast 2.985 m. Flat Shore stills
keep a stationary connection. Hidden-wash stills stop at the lagoon
intersection. Current stills continue that lagoon onto the sand as a
cyan film with the sand still visible. Compared with the hidden control,
Lagoon Shore_045 changed 13,367 pixels by more than 12/255; those pixels
moved from sand RGB ≈180/174/155 toward ≈148/166/159. The earlier
prototype painted a pale band ahead of the darker lagoon edge.

Film used 120 warmup frames, then 180 frames / 6.000 s at 1280×720 for
Overhead, Low, Gameplay and Shore. Mean film waterline travel 3.683 m.
Shore_000, Shore_045, Shore_075, Shore_105 and Shore_150 show water
leaving the sand, covering it, reaching an inland extent, starting to
retreat and returning toward the lagoon. The leading edge stays attached
to the lagoon. Gameplay and Low keep the lagoon colour, boat silhouette
and sunlight glints.

Depth on the official map, isolated `-UserDir`, 25 cm grid: peak absolute
cm matched the v0.4/v0.5 control. Sinusoidal 0.2005, Sharpened 0.3258,
Gerstner 0.2006; original-profile Sinusoidal 0.0676; capped Gerstner
0.2824.

Boat `-BoatRun=Check -BoatRunDir=WaterLab_v06A` passed. Default 60 Hz Z
spanned −27.529…22.944 cm, matching the v0.4/v0.5 fixture.

Same-session 1920×1080 Gameplay benches, 300 warmup + 900 measured
frames, interactive editor open. GPU mean / median / p95 ms: visible
wash 5.963/5.092/11.052 then 6.060/5.195/10.678; hidden wash
5.886/4.874/11.113 then 5.876/5.026/10.497. Hide/show GPU median
difference was 0.22 ms then 0.17 ms. A same-session v0.5 bench measured
GPU 5.395/4.964/10.423. GPU p95 was noisy on both maps while the editor
was open. These are scene times, not isolated wash cost.

### v0.6A occlusion fade (UE 5.9.0, 2026-12-24)

The pale pier-side band was the wash film clipped by the pier's
CustomDepth. `M_Wash` was rebuilt in place with the local fade.
Prefade packages are in `Saved/WaterLab_v06A_prefade_packages/`.
Matching before stills are in `Saved/WaterLab_v06A_prefade/`.
Live defaults otherwise stayed `DrapeCm=5.5`, `ShoreFilmCm=16.0`,
`RunupCm=4.0`, `JoinStartCm=0`, `JoinEndCm=4.4`, `PathScale=13.5`,
`DebugForce=0`. `OcclusionFadeCm=14`.

Mesh identity still passed: 9,142 vertices and 17,691 triangles.
Check, Cases and Film waterline travel matched the join-correction
control: Check Lagoon 3.562 m, Cases Lagoon 3.005 m, Film 3.683 m.
Flat travel remained 0.000 m.

Lagoon Overhead_045, Shore_045 and Film Low/Overhead/Shore were
compared with the prefade stills. Open-beach Overhead pixels away from
CustomDepth contacts changed by at most 5/255. The wash still reached
the pier, then thinned over a few pixels at the deck edge. The same
local fade appeared at rock and post silhouettes, because those meshes
also write CustomDepth. No new detached wash patch or shoreline-wide
opacity drop was measured. Small CustomDepth misses on the pier deck
remained, similar to the prefade stills: 26 interior pier pixels above
12/255 before, 28 after, on Lagoon Overhead_045.

Same-session 1920×1080 Gameplay benches, editor closed, 300 warmup +
900 measured frames. GPU mean / median / p95 ms: fade visible
6.439/5.747/10.204; wash hidden 6.277/5.704/10.169; prefade visible
6.543/6.053/10.238. The fade cost sits inside run-to-run variation.
These are scene times, not isolated wash cost.

### v0.6A inland leading-edge feather (UE 5.9.0, 2026-12-24)

The remaining shoreline cut-off after the occlusion fade was the
open-beach inland Cover edge. `M_Wash` was rebuilt in place with a
separate inland feather. Pref feather packages are in
`Saved/WaterLab_v06A_prefeather_packages/`. Matching before stills are
in `Saved/WaterLab_v06A_prefeather/`.
Live defaults otherwise stayed `DrapeCm=5.5`, `ShoreFilmCm=16.0`,
`RunupCm=4.0`, `JoinStartCm=0`, `JoinEndCm=4.4`, `PathScale=13.5`,
`EdgeSoftCm=7.0`, `OcclusionFadeCm=14`, `DebugForce=0`.
`InlandFeatherCm=16`. A 10 cm trial left the open-beach contour
unchanged. `InlandFeatherCm=0` restores the previous inland edge.

The feather multiplies wash opacity and colour path only where
`DepthNow < 0`. It starts `InlandFeatherCm` seaward of the existing
Cover inland limit and reaches zero at that same limit, so coverage
width and run-up stay put. The lagoon join is unchanged.

Mesh identity still passed: 9,142 vertices and 17,691 triangles.
Check, Cases and Film waterline travel matched the occlusion-fade
control: Check Lagoon 3.562 m, Cases Lagoon 3.005 m, Film 3.683 m.
Flat travel remained 0.000 m.

Lagoon Overhead_045 open-beach transect at image row 360: dry sand
stayed within 1/255. The inland leading-edge pixels moved 3–6/255
back toward sand. Waterline pixels changed by at most 2/255. The wash
still reads as a defined film near the water, and the pier CustomDepth
fade remains. A thin lighter leading edge is still visible on Overhead
and Shore.

### v0.6A open shoreline wash readability (UE 5.9.0, 2026-12-24)

Pre-work review found two documentation/code mismatches. The notes
listed `PathCm = Film^1.35 * ShoreFilmCm * PathScale`, while
`build_wash.py` already multiplied that path by `saturate(InlandFeather)`.
`WashRun` Cases captured Shore and Overhead only. This review needed
matching Low stills, so Cases now also writes Low at t=0, 1.5 and 3.0 s.

The inland wash was already generated along the eligible shoreline.
Uneven visibility came from wave placement, local slope, shadow and
low contrast against warm sand. The previous hardcoded `Film^1.35`
thinned the optical path faster than the coverage feather, so thin
inland water lost lagoon extinction before the Cover limit.

The smallest change is a new scalar `FilmPower`, default `0.75`.
Coverage, `ShoreFilmCm`, `RunupCm`, `EdgeSoftCm`, `InlandFeatherCm`,
`JoinStartCm`/`JoinEndCm`, `PathScale`, CustomDepth occlusion and
`OcclusionFadeCm=14` stayed put. `M_Wash` and `MI_Wash` were rebuilt
in place. `SM_Wash` hash matched the prereadability copy. Pref
readability packages are in `Saved/WaterLab_v06A_prereadability_packages/`.
Matching before stills, including Low, are in
`Saved/WaterLab_v06A_prereadability/`. Live defaults otherwise stayed
`DrapeCm=5.5`, `ShoreFilmCm=16.0`, `RunupCm=4.0`, `JoinStartCm=0`,
`JoinEndCm=4.4`, `PathScale=13.5`, `EdgeSoftCm=7.0`,
`InlandFeatherCm=16`, `OcclusionFadeCm=14`, `DebugForce=0`.
`FilmPower=1.35` restores the previous inland path.

`Film` is 1 wherever `DepthNow >= 0`, so the lagoon join colour is
unchanged. Dry sand remains at `Film=0` and does not acquire a wash
tint. Lowering `FilmPower` below 1 keeps more optical path in thin
inland water, which increases red extinction against the sand without
widening Cover or raising opacity.

Lagoon Overhead_045 beach pixels changed by more than 3/255:
`FilmPower=1.10` moved 1,161 pixels, mean `|dR|` 1.67;
`FilmPower=0.90` moved 6,085 pixels, mean `|dR|` 4.40;
`FilmPower=0.75` moved 7,428 pixels, mean `|dR|` 5.72 and mean
channel delta 6.48/255. 1.10 and 0.90 left open sand close to the
baseline. 0.75 was kept. Trial stills are in
`Saved/WaterLab_v06A_filmpower110/` and
`Saved/WaterLab_v06A_filmpower090/`. Side-by-side crops are in
`Saved/WaterLab_v06A_diff/readability075/`.

Mesh identity still passed: 9,142 vertices and 17,691 triangles.
Check, Cases and Film waterline travel matched the inland-feather
control: Check Lagoon 3.562 m, Cases Lagoon 3.005 m, Film 3.683 m.
Flat travel remained 0.000 m. v0.5 packages were not rewritten.
`M_Water` and `M_Coast` on the v0.6A map kept their previous timestamps.

Matching Cases stills compared Lagoon `000`/`045`/`090` and Flat
`045` on Overhead, Shore and Low. On Lagoon Overhead_045, changed
beach pixels moved from mean RGB ≈173/178/163 to ≈167/176/164.
Mean `B−R` rose from −9.7 to −3.6. Open-sand row 250, x=400–415:
red fell 5–8/255 while blue stayed within 1/255. Dry sand inland of
that band, x=380–390, stayed within 1/255. Far-left inland pixels
`x<220` changed by at most 4/255. Open water `x>900` changed by at
most 3/255. The same red-loss pattern appeared on Lagoon Overhead
`000` and `090`, Flat Overhead_045, and the matching Shore and Low
stills. Delta images show a shoreline-local film, not a new outline
or a haze over dry sand. Wave placement, slope and shadow still
break the wash. Rock and pier CustomDepth contacts remain faded.
A thin lighter leading edge is still visible on Overhead and Shore.

Known limits: the wash is a coverage film on a beach band, not a
conserved volume; run-up is a depth threshold on the current published
phase, with no delayed retreat hold; Overhead still shows a thin lighter
leading edge on the sand; open-sand wash readability still depends on
wave placement, slope, shadow and contrast against the sand; the unlit
scene composite does not reproduce Single Layer Water reflections or
refraction; the lagoon mesh still occupies the terrain intersection;
CustomDepth and disabled depth testing are required for this
translucency path; the occlusion fade is a screen-space CustomDepth
neighbourhood, not fluid contact or diffraction; grass and pines also
write CustomDepth; small pier-deck CustomDepth misses can still leave
isolated wash pixels; there is no persistent wetness, final foam,
packaged build or second GPU. Stop for review before v0.6B. Do not
add persistent wetness in this stage.

### v0.6A near-waterline wash colour (UE 5.9.0, 2026-12-24)

The wash film was already present along the eligible shoreline. On
open sand it still read as pale mint because the unlit composite over
bright sand kept too much red. Coverage, mesh draping, `ShoreFilmCm`,
`RunupCm`, `EdgeSoftCm`, `InlandFeatherCm`, `JoinStartCm`/`JoinEndCm`,
CustomDepth occlusion and `OcclusionFadeCm=14` stayed put.

The colour-only change lengthens the existing Beer-Lambert path near
the instantaneous waterline. `ShoreColourAmount=0.90` and
`ShoreColourPower=1.35` peak at `DepthNow=0`, thin with `Film` inland,
and fall through the existing join so the lagoon handoff does not pick
up a second stripe. `M_Wash` and `MI_Wash` were rebuilt in place.
`SM_Wash` hash matched the preband copy. Pref colour packages are in
`Saved/WaterLab_v06A_preband_packages/`. Matching before stills are in
`Saved/WaterLab_v06A_preband/`. A weaker `ShoreColourAmount=0.55` trial
is in `Saved/WaterLab_v06A_shorecolour055/`. Live defaults otherwise
stayed `DrapeCm=5.5`, `ShoreFilmCm=16.0`, `RunupCm=4.0`,
`JoinStartCm=0`, `JoinEndCm=4.4`, `PathScale=13.5`, `FilmPower=0.75`,
`EdgeSoftCm=7.0`, `InlandFeatherCm=16`, `OcclusionFadeCm=14`,
`DebugForce=0`.

Mesh identity still passed: 9,142 vertices and 17,691 triangles.
Check, Cases and Film waterline travel matched the readability
control: Check Lagoon 3.562 m, Cases Lagoon 3.005 m, Film 3.683 m.
Flat travel remained 0.000 m. v0.5 packages were not rewritten.

Lagoon Overhead_045 open-beach transect at `y=2`: waterline wash moved
from RGB ≈176/194/183 to ≈143/181/182. Inland of that film, `x=14.57`
stayed within 1/255 of the baseline. Dry sand inland of Cover stayed
within 3/255 of the baseline and within 6/255 of the hide control.
Open-water pixels stayed within 4/255. The same red-loss pattern
appeared above the pier at `y=10`, on Lagoon Overhead `000` and `090`,
and on the matching Shore and Low stills. Shore_045 changed pixels
moved from mean RGB ≈138/158/153 to ≈123/154/155. Side-by-side crops
are in `Saved/WaterLab_v06A_diff/shore_colour/`. The wash remains a
thin film over sand, lighter than nearby Single Layer Water shallows
(Overhead ≈84–114 / 154–169 / 154–169), and still fades toward the
inland edge. Wave placement, slope and shadow still break the wash.
Rock and pier CustomDepth contacts remain faded.

Known limits after this colour pass: the unlit wash still cannot match
Single Layer Water reflections, refraction or scattering; open-sand
wash remains lighter than the lagoon shallows; Overhead still shows a
thin lighter leading edge; wave placement, slope and shadow still vary
the band. Stop for review before v0.6B. Do not add persistent wetness
in this stage.

### v0.6A full shoreline coverage (UE 5.9.0, 2026-12-24)

Pre-work review found a documentation/code mismatch. The notes and the
readability/colour reviews treated the wash as already generated along
the eligible shoreline. `wash.py` actually kept the extracted band
inside the 20 cm cove samples and clipped it to about Y = −12…22 m.
The rendered beach continues to the shelf edges at Y = ±50 m. Every
Y on that shelf has one mean-water crossing. Waterline X ranges from
6.98 to 15.02 m. There are no headlands; the geometric endpoints are
the shelf edges. The winding waterline is 127.5 m long. The previous
Y clip covered 44.0 m.

The coverage change is geometric only. Wash colour, `FilmPower=0.75`,
`ShoreColourAmount=0.90`, `ShoreColourPower=1.35`, `ShoreFilmCm=16`,
`PathScale=13.5`, `RunupCm=4`, `InlandFeatherCm=16`, the lagoon join
and CustomDepth occlusion/fade stayed put. `M_Wash` and `MI_Wash`
hashes matched the precoverage copies. Gameplay remains at
`(0, −21, 25)` m, pitch −46, yaw 90, FOV 60.

`wash_band()` now keeps Z-band triangles whose X overlaps the local
waterline corridor. It no longer uses a Y rectangle. v0.6A
`shoreline_detail=True` densifies Y to 20 cm along the whole beach so
the 16 cm film is not extracted from 1 m outer samples. v0.5
`scene(living=True)` still generates the original 45,305 / 89,760
shelf. `SM_Shelf` and `SM_Wash` were replaced in place on the official
v0.6A map. Precoverage packages are in
`Saved/WaterLab_v06A_precoverage_packages/`. Matching before stills
are in `Saved/WaterLab_v06A_precoverage/`.

The rebuilt wash reaches Y = −50…50 m and X = 0.80…20.00 m. Vertices
sit 9.94 m seaward to 6.12 m inland of the local waterline. Mesh
identity passed: every wash vertex is a lifted shelf sample, and a
waterline sample exists every 0.5 m from −50 to 50. Check waterline
travel matched the colour-pass control: Flat 0.000 m, Lagoon 3.562 m,
Reduced 1.349 m, Increased 4.744 m, Rotated 3.810 m, Fast 4.003 m.
Boat Check passed. Default 60 Hz Z spanned −27.529…22.944 cm. v0.5
`SM_Shelf` and map timestamps remained 23-12-2026.

Full-shelf overhead stills at 160 m, pitch −90, yaw 90, FOV 68, are in
`Saved/WaterLab_v06A_coverage/`. The wash-visible still shows a thin
turquoise film following the winding beach from the south shelf edge
to the north shelf edge. The hide still has no film. The delta is a
shoreline-local line, including the previously missing south
Y = −50…−13 and north Y = 23…50 sections, open beach away from the
pier, and beach beside rock clusters. The film still reads as a narrow
band because appearance scalars were not changed.

Visible gaps remain where CustomDepth hides the wash under rocks, the
pier, the boat, grass and pines. Waterline samples with little or no
wash/hide difference sit beside outcrops at about Y = −7.5, −1.5,
12.5…13.5 and 19.5…21.5. Those interruptions are occlusion, not
missing mesh. The mesh is still generated along the waterline beside
those objects. Obstacle continuity is later work.

Same-session 1920×1080 Gameplay benches, 300 warmup + 900 measured
frames, interactive editor open. GPU mean / median / p95 ms: visible
wash 5.029/4.864/5.585; hidden wash 4.920/4.808/5.445. Hide/show GPU
median difference was 0.056 ms. These are scene times, not isolated
wash cost.

Known limits after this coverage pass: the wash is still a thin
optical film, not a wider shallow-water transition; CustomDepth still
breaks the visible film at obstacles; 1 m X samples remain outside
X = −8…18; the unlit composite still cannot match Single Layer Water
reflections or refraction. Stop for review before obstacle continuity
or wider shallow-water appearance. Do not add persistent wetness in
this stage.

### v0.6A inverse-solve keep-last (UE 5.9.0, 2026-12-24)

After the coverage rebuild, outer shoreline wash speckled while the
central cove stayed smooth. Matching 43 m overheads and 12 m close-ups
showed the grain on south, north, steep and flat outer beaches at
Lagoon t=0, 1.5 and 3.0. Central close-ups stayed smooth. The wash
pixel shader used the same six-iteration inverse Gerstner solve as
`SampleWaterSurface`, residual `1e-8`. On a miss it set Height, Speed
and Grad to zero. Float residual stayed at or below `1e-8` through
about |Y| = 20 m and crossed that test from about |Y| = 22 m, so the
zero fallback punched one-pixel holes in drape, normals and coverage.

The correction is limited to that failure path in `build_wash.py`.
A residual miss now keeps the last calculated Height and the
corresponding Speed and Grad. The iteration structure and residual
tolerance are unchanged. `M_Wash` and `MI_Wash` were rebuilt in place.
Pre-correction packages are in
`Saved/WaterLab_v06A_preiterate_packages/`. Matching before stills
are in `Saved/WaterLab_v06A_iterate_before/`. After stills are in
`Saved/WaterLab_v06A_iterate_after/`. `SM_Wash`, `SM_Shelf`, the
v0.6A map, lagoon materials and every v0.5 package kept their
previous hashes and timestamps.

Outer close-up wash/hide high-frequency energy divided by delta fell
from 0.123–0.160 before to 0.007–0.008 after, matching the unchanged
central close-up value of 0.008. Overhead south and north grain fell
the same way. Hide stills stayed within 0.22 mean absolute difference
of the before hide stills. The wash remains a continuous film along
the captured central, south and north beaches at all three phases.
Increased-amplitude outer close-ups are also smooth. No new height
seam appeared at the central-to-outer transition.

Keep-last safety was checked on Flat, Lagoon, Reduced, Increased,
Rotated and Fast at t=0, 1.5 and 3.0 along Y = −50…50. Residual
misses still occur, up to 6.82% of the sampled corridor on Increased
t=0. After six float iterations the residual squared stayed at most
2.53e-7. Keep-last height differed from a 24-iteration float64 solve
by at most 0.00008 cm. Zeroing those misses differed by up to 46.7 cm.
Keep-last waterline X matched the float64 crossing to 0.0000 m on the
sampled outer and central Y values; the old zero fallback moved one
Lagoon t=0 crossing at Y = −35 by 0.705 m.

Check waterline travel matched the coverage control: Flat 0.000 m,
Lagoon 3.562 m, Reduced 1.349 m, Increased 4.744 m, Rotated 3.810 m,
Fast 4.003 m. Cases Lagoon travel remained 3.005 m. Mesh identity
passed at 27,444 vertices and 53,364 triangles. Boat Check passed.
Default 60 Hz Z spanned −27.529…22.944 cm. Same-session 1920×1080
Gameplay benches, 300 warmup + 900 measured frames, editor closed.
GPU mean / median / p95 ms: visible wash 4.975/4.861/5.436; hidden
wash 4.811/4.711/5.279. Hide/show GPU median difference was 0.150 ms.
These are scene times, not isolated wash cost.

Remaining limits: the residual tolerance is still `1e-8`, so float
misses continue on the outer beach; the wash now uses the last
uncorrected Grad and Speed on those misses, while the CPU query still
returns false. v0.5 `M_Shore` still zeros on a miss and was not
changed. The wash is still a thin optical film. CustomDepth still
breaks the visible film at obstacles. 1 m X samples remain outside
X = −8…18. Stop for review before obstacle continuity or wider
shallow-water appearance. Do not add persistent wetness in this
stage.

### v0.6A connected wash and directional drain-back (UE 5.9.0, 2026-12-24)

Candidate wash coverage is still the instantaneous film test on the
published Gerstner surface. Visible wash now also needs a world-space
path back to the lagoon. `FWashConnect` solves a 10 cm CPU grid from
X = 0…2200 cm and Y = −5200…5200 cm, flood-fills lagoon cells from the
seaward edge, then keeps candidate-wet cells that remain 8-connected
to that lagoon. Detached loops and isolated patches are dropped. The
shader samples that mask, so inland film stays only while a connected
path exists. Seaward is the local lagoon side of each shore cell, not
a fixed −X axis.

The drain is a practical mask approximation, not a fluid solver. After
the candidate flood it peels pale and sided pockets, hides lagoon
hooks beside hidden water, shortens wash runs longer than 16 cells
back to 10 cells, then reconstructs shoreline candidate cells that
remain reachable from the surviving wash within eight geodesic cells
of the lagoon. Sand behind the retreating sheet stays dry. Baseline
`ShoreFilmCm`, `FilmPower`, `ShoreColourAmount`, `ShoreColourPower`,
`PathScale`, `RunupCm`, inland feather, lagoon join and CustomDepth
occlusion are unchanged. `SeawardBlendCm=36`, `WashLighten=0.42` and
`WashSat=0.55` keep the join closed and the sheet lighter than the
earlier painted outline.

The mask updates at 30 Hz, with a separable blur of radius 2 and
temporal blend `τ=0.12 s`. Editor Play and Simulate run the drain on
the thread pool so a slow update does not stall the game thread.
`-WashRun` modes stay synchronous so Check, Bench and Retreat stills
see the mask for that frame. Retreat dump timings after the drain
speed-up were solve 2.9–3.4 ms, flood 6–74 ms and drain 115–121 ms.
Connect update cost was 127–201 ms. That is still above a 30 Hz
budget, so Play updates the mask as fast as the worker finishes.

Retreat stills for CloseSouth, OverheadSouth, CloseSteepNorth and
CloseNorth from t=0.00 to t=5.50 are in
`Saved/WaterLab_v06A_connect/`. Close views at t=0.25, 0.50, 1.25,
3.25, 3.50 and 5.50 keep a continuous shoreline ribbon. CloseNorth
and CloseSteepNorth t=3.75 stay continuous. Overhead t=1.25 and
t=4.00 follow the shore. Remaining review items: Overhead C-hooks
and ribbon gaps at t=0.00, 0.75, 3.25, 3.50 and 3.75; CloseSouth
t=0.00 fragmented C; CloseSouth t=3.75 gap around the sand tongue.
t=0.50 and t=3.50 sand ovals are terrain. Check waterline travel
matched the keep-last control: Flat 0.000 m, Lagoon 3.562 m,
Reduced 1.349 m, Increased 4.744 m, Rotated 3.810 m, Fast 4.003 m.
Boat Check passed. Default 60 Hz Z spanned −27.529…22.944 cm.
Same-session 1920×1080 Gameplay benches, 300 warmup + 900 measured
frames, editor closed. GPU mean / median / p95 ms: visible wash
30.599/29.167/76.330; hidden wash 29.115/28.242/76.017. Hide/show
GPU median difference was 0.925 ms. Wall median was 142 ms because
Bench keeps the drain on the game thread. These GPU times are
scene times from this session, not the earlier 4.861 ms keep-last
sample. v0.5 `M_Shore` hash stayed
`DC2328CC481F173E10EF60658061B8D00A8BC760ED7C010288D4DD3C4DA4165F`.
The v0.6A map hash stayed
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`.

Diagnostic Python that still uses harmonic 0.18 does not match the
v0.6A Gerstner lagoon, whose published harmonic is 0. Stop for
visual review. Do not add persistent wetness in this stage.

### Wave-front wash experiment (UE 5.9.0, 2026-12-25)

This isolated prototype tests localised wash around advancing and
retreating Gerstner fronts. It does not replace v0.6A connected wash.
`/Game/WaterLab_v06A/L_WaterLab_v06A`, `M_Wash` and the connectivity
algorithm are unchanged. v0.5 is unchanged. Persistent wetness, foam
and a fluid solver are out of scope.

`AShallowWash` keeps `bEnableConnect=true` by default, so the official
v0.6A actor still builds and updates `FWashConnect`. The experiment
actor `Wash | Wave-front shoreline` sets `enable_connect=False`. That
path skips mask allocation and texture upload, forces `ConnectAmount=0`
and leaves `ConnectUpdateMs=0`. `M_FrontWash` does not sample
`ConnectMask`.

Coverage still uses the inverse Gerstner solve and the current
waterline film. Visible wash is then multiplied by a rest-space front
envelope. Each published wave contributes `U.x*Kx + U.y*Ky + PhaseNow`.
`FrontVariation` warps that phase. Swell and secondary lobes set the
travelling front; cross-wave, chop and noise break a shore-parallel
ribbon into local patches. `FrontWidth` and `FrontFalloff` control
lobe sharpness and the opacity ramp. `FrontOpacity` and `FrontColour`
scale the sheet. An analytic shore corridor
`100*(11+2.6*sin(0.0029 y)+1.2*sin(0.0062 y))` fades wash more than
`InlandAllowCm=110` inland of that curve, because `DepthNow` alone
still lights shallow inland pockets on this winding shelf. Retreat
keeps the lobe on the receding phase. Colour reuses the lagoon
composite, with lower `WashLighten=0.10` and `WashSat=0.22` so the
join stays close to the existing water.

Defaults on `MI_FrontWash`: `FrontWidth=0.90`, `FrontFalloff=0.82`,
`FrontOpacity=1.0`, `FrontVariation=0.42`, `FrontColour` white,
`InlandAllowCm=110`, `ShoreFilmCm=14`, `PathScale=20`,
`MaxOpacity=1.0`. The wash mesh remains 27,444 vertices and 53,364
triangles, lifted 1.5 cm.

Check waterline travel on the experiment map matched the v0.6A
control: Flat 0.000 m, Lagoon 3.562 m, Reduced 1.349 m, Increased
4.744 m, Rotated 3.810 m, Fast 4.003 m.

Retreat stills for CloseSouth, OverheadSouth, CloseSteepNorth and
CloseNorth from t=0.00 to t=5.50 are in
`Saved/WaterLab_v06AFront_review/front_v4/`. Matching connected-wash
stills from the same cameras are in
`Saved/WaterLab_v06AFront_review/connected/`. Close and overhead
views show localised, lagoon-coloured fronts rather than a continuous
cyan shoreline ribbon. The sheet stays near the waterline. Remaining
visual limits: close cameras often read the wash as faint; some
phases leave a close view almost dry; OverheadSouth t=0.50 still
wraps a sand tongue; the analytic corridor is specific to this coast.

Same-session 1920×1080 Gameplay benches, 300 warmup + 900 measured
frames, editor closed. Connected wash, with `-WashRun` keeping the
drain synchronous: wall mean / median / p95 180.296 / 161.787 /
263.202 ms; GPU 25.295 / 25.100 / 34.314 ms; `ConnectUpdateMs`
253.248. Wave-front wash: wall 9.023 / 5.519 / 10.799 ms; GPU
7.452 / 5.101 / 12.153 ms; `ConnectUpdateMs` 0. Retreat capture
wall time from the first CloseSouth still to the last OverheadSouth
still was 659 s connected and 38 s for the experiment.

Warmed Play CSV, 1920×1080 Gameplay, 720 frames, skip first 60.
Connected wash Frame median / p95 6.278 / 96.307 ms, then a repeat
6.288 / 53.532 ms; GameThread max 154.743 ms and 143.357 ms; warm
GameThread >8 ms on 23 and 25 frames, hitch gap median about 29
frames. Wave-front wash Frame median / p95 6.039 / 11.073 ms and
6.028 / 11.123 ms; GameThread max 4.292 ms and 4.032 ms; warm
GameThread >8 ms on 0 frames. Play `GPU/Translucency` median was
0.150–0.156 ms connected and 0.124–0.125 ms on the experiment.
Connected Play `GPUTime` medians of 13–15 ms sat above FrameTime on
most frames and are not used as scene GPU cost. Experiment Play
`GPUTime` median was 5.701 ms and 5.758 ms.

Documentation and code still disagree on these connected-wash facts.
Play and Simulate move only the drain onto the thread pool; solve,
flood and `PublishDisplay` remain on the game thread. README drain
115–121 ms, notes Connect 127–201 ms and Bench `ConnectUpdateMs`
are different metrics and paths. The wash shader join uses
`SeawardBlendCm`, body softness and a scene-water keep, not only
`JoinStartCm` / `JoinEndCm`. `FWashConnect::TerrainCm` is the
analytic coast height, while the wash mesh is a lifted shelf copy.
C++ `HorizontalRatio` defaults to 1.65; the saved lagoon uses
`Q=1.30`. Earlier roadmap text listed connected inland rejection as
remaining work; that mask is already on v0.6A.

The experiment removes the full-shore connectivity mask for this
look. It does not yet match connected-wash readability. Stop for
review before promoting it into the main water implementation. Do
not add persistent wetness in this stage.

### Wave-front wash v5 visibility and retreat (UE 5.9.0, 2026-12-25)

This revision keeps `front_v4` available for comparison. Protected
hashes stayed `M_FrontWash`
`4CAAAA3B5EE60DD3E5532BD1FF1661CFAF27B3EE68932A997F13CD15248FA531`,
`MI_FrontWash`
`4603F97781E7E1B5D775D455DCDF592F9404A946CD734AB822428E73983C050C`,
`L_WaterLab_v06AFront`
`9C1239DA748FC413FE1355100DE3A449C48D7B3A54A9C49DC862B26C1FC23F19`,
v0.6A map
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`,
`M_Wash`
`9AC622A25B72D04D53777270EF57C31C9757F4522376537B76E5622FCC0CBE57`
and v0.5 `M_Shore`
`DC2328CC481F173E10EF60658061B8D00A8BC760ED7C010288D4DD3C4DA4165F`.
`front_v4` defaults remain `FrontWidth=0.90`, `FrontFalloff=0.82`,
`FrontOpacity=1.0`, `FrontVariation=0.42`, `InlandAllowCm=110`,
`ShoreFilmCm=14`, `WashLighten=0.10`, `WashSat=0.22`,
`MaxOpacity=1.0` and `PathScale=20`. Recorded copies live in
`Saved/WaterLab_v06AFront_v4_packages/`.

v5 adds `FrontCentre=1.25` and `FrontTrail=0.70`. `FrontFalloff`
stays 0.82, so the lateral ramp is unchanged. `FrontCentre` lifts
only the lobe core, and more strongly while the published Gerstner
speed is advancing or near the crest. Colour scalars stay at the
`front_v4` lagoon values. The actor still sets `enable_connect=False`.

Advance and retreat are distinguished from published `Speed`, not by
reversing the travelling lobe. `Advancing = saturate(Speed / 18)`,
`Retreating = saturate(-Speed / 18)` and
`Phase = saturate(0.5 + Speed / 36)`. Retreat thins the inland film
with `FrontTrail`, weights the existing lobe toward the current
`DepthNow = 0` contour, and gates the centre floor onto that
waterline. The Gerstner envelope is not reversed, and retreat does
not fill gaps between fronts.

Check waterline travel on the v5 map matched `front_v4` and the
v0.6A control: Flat 0.000 m, Lagoon 3.562 m, Reduced 1.349 m,
Increased 4.744 m, Rotated 3.810 m, Fast 4.003 m.

Retreat stills for CloseSouth, CloseNorth, CloseSteepNorth and
OverheadSouth are in `Saved/WaterLab_v06AFront_review/front_v5/`.
Matching `front_v4` stills remain in
`Saved/WaterLab_v06AFront_review/front_v4/`. Hide stills are in
`Saved/WaterLab_v06AFront_review/front_v5_hide/`. Across the
requested t=0.00 to t=1.50 samples, wash-region mean abs RGB delta
against hide rose by a median 15.5% versus `front_v4`. CloseNorth
and CloseSteepNorth are more readable at close range. CloseSouth
remains faint around t=0.75 to t=1.00. OverheadSouth t=0.50 still
wraps the sand tongue. Remaining limits: some close phases stay
subtle; retreat is easier to read on the north cameras than on
CloseSouth; the analytic corridor is still specific to this coast.

Same-session 1920×1080 Gameplay Bench, 300 warmup + 900 measured
frames: `front_v4` wall median / GPU median 5.387 / 5.085 ms,
`ConnectUpdateMs` 0.000; v5 5.931 / 5.123 ms, `ConnectUpdateMs`
0.000. Warmed Play CSV, 720 frames, skip first 60: `front_v4` Frame
median / p95 5.551 / 14.008 ms, GameThread median / max 2.131 /
4.846 ms, GPU median / p95 5.849 / 10.876 ms; v5 Frame 5.409 /
11.584 ms, GameThread 2.166 / 4.642 ms, GPU 5.916 / 10.639 ms.
Warm GameThread stayed below 8 ms on both maps. Play FrameTime p95
includes render-thread hitches and is not wash connectivity cost.

Stop for visual review. Do not promote this revision into v0.6A or
overwrite `front_v4`.

### Moving shoreline wash experiment (UE 5.9.0, 2026-12-25)

This isolated map tests a soft wash driven by the moving
water-terrain intersection, not by travelling Gerstner lobes.
Protected hashes stayed v0.5 `M_Shore`
`DC2328CC481F173E10EF60658061B8D00A8BC760ED7C010288D4DD3C4DA4165F`,
`L_WaterLab_v05`
`D84D0AA934C71B47F807B3C4E7DA1A340CC901FB40B933E379D412BA483D2559`,
v0.6A map
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`,
`M_Wash`
`9AC622A25B72D04D53777270EF57C31C9757F4522376537B76E5622FCC0CBE57`,
`front_v4` `M_FrontWash`
`4CAAAA3B5EE60DD3E5532BD1FF1661CFAF27B3EE68932A997F13CD15248FA531`,
`MI_FrontWash`
`4603F97781E7E1B5D775D455DCDF592F9404A946CD734AB822428E73983C050C`,
`L_WaterLab_v06AFront`
`9C1239DA748FC413FE1355100DE3A449C48D7B3A54A9C49DC862B26C1FC23F19`,
v5 `M_FrontWash`
`2BFBF55D3B8C76135DA44AE861D7539B5FB6A5DFAFD0C81B8C959F481DC18C7D`,
`MI_FrontWash`
`011D94535E702F89A6A09E4FCD44F13430335FBD37C633402EA18FCC65DCF038`
and `L_WaterLab_v06AFrontV5`
`83E057B60CCA9C1A3BC382EA58A16088922FB9560D2607C7D296994B37AB2C17`.

The wash reuses the existing inverse Gerstner solve. `DepthNow =
WaterZ - TerrainZ` is the signed shoreline field, and `DepthNow = 0`
is the moving waterline. Coverage is a depth envelope around that
contour: `ShoreWidthCm` sets the inland reach, `ShoreAdvanceCm`
extends it while published `Speed` is rising, and `ShoreRetreat`
narrows it while `Speed` is falling. `ShoreInnerFalloffCm` and
`ShoreOuterFalloffCm` soften the inland edge and the lagoon join.
`ShoreIrregularity` warps the inland reach with world-space noise.
Because the envelope is a function of `DepthNow`, it follows the
waterline on any shoreline heading. The actor sets
`enable_connect=False`.

A first coverage pass drew a hard cyan contour and inland rings.
The saved material keeps a translucent sheet through the shallows
and applies a GPU seaward march only on rest-wet shallows, so a
noisy terrain estimate does not punch holes in wave run-up. Defaults
on `MI_ShoreWash`: `ShoreWidthCm=24`, `ShoreOpacity=0.82`,
`ShoreInnerFalloffCm=14`, `ShoreOuterFalloffCm=18`,
`ShoreIrregularity=0.42`, `ShoreAdvanceCm=8`, `ShoreRetreat=0.58`,
`ShoreColour` white, `ShoreFilmCm=16`, `WashLighten=0.34`,
`WashSat=0.36`, `MaxOpacity=0.86`, `MinOpacity=0.38`,
`PathScale=15` and `ShoreColourAmount=0.38`. The wash mesh remains
27,444 vertices and 53,364 triangles, lifted 1.5 cm.

Check waterline travel matched v5 and the v0.6A control: Flat
0.000 m, Lagoon 3.562 m, Reduced 1.349 m, Increased 4.744 m,
Rotated 3.810 m, Fast 4.003 m.

Retreat stills for CloseSouth, CloseNorth, CloseSteepNorth and
OverheadSouth are in `Saved/WaterLab_v06AShore_review/shore/`. Hide
stills are in `Saved/WaterLab_v06AShore_review/shore_hide/`. Matching
v5 stills remain in `Saved/WaterLab_v06AFront_review/front_v5/`.
CloseSouth t=0.50 to t=1.50 shows the wash band moving seaward with
the waterline rather than fading in place. CloseNorth t=0.00 to
t=1.50 is the local advance; t=2.00 to t=2.50 then moves seaward.
Across t=0.00 to t=1.50, wash-region mean abs RGB delta against hide
had a median 3.90 versus 0.54 on v5. The sheet is more readable than
v5 and stays lagoon-coloured, with sand visible through the film.
Remaining limits: OverheadSouth still shows a faint inland ring on
the sand tongue around t=0.75 to t=1.25; the GPU pocket gate is not
a connectivity test; overhead edges are softer than the connected
wash but still follow the wash-mesh band.

Same-session Bench, 1920×1080 Gameplay, recorded
`ConnectUpdateMs` 0.000. Warmed Play CSV, 720 frames, skip first 60,
interactive editor still open: shoreline Frame median / p95 4.791 /
6.957 ms, GameThread median / max 1.747 / 6.077 ms, GPU median /
p95 5.031 / 5.465 ms; same-session v5 Frame 4.898 / 6.987 ms,
GameThread 1.781 / 4.358 ms, GPU 5.010 / 5.504 ms. Warm GameThread
stayed below 8 ms on both maps. No extra connectivity texture or
CPU mask update ran. The plugin DLL was not relinked while the
editor held it; `run_shorewash.ps1` always passes `-WashRunDir` so
captures do not fall through to the v0.6A folders.

Stop for visual review. Do not promote this experiment into v0.6A
or overwrite `front_v4` or v5.

### Original waterline and terrain interaction (UE 5.9.0, 2026-12-25)

The original lagoon water does not recognise land. `ALagoonSurface`
and `M_Water` evaluate the four Gerstner waves from rest-space grid
XY, then displace the 100 m water mesh. Terrain height, shoreline
shape, rocks and the pier never enter that solve.
`SampleWaterSurface` rejects points outside the patch, not land
inside it. The water mesh is drawn across the whole patch, including
under the beach. Opaque terrain then clips fragments whose displaced
water Z is below the land. That clip is occlusion, not a shoreline
query.

Single Layer Water uses the remaining optical path to the terrain
for colour. Shallow water therefore looks paler and shows sand, but
that shading does not change wave height, heading or speed. There is
no shoaling, refraction, reflection, diffraction or obstacle-aware
damping. Steep beaches shorten the horizontal swash for the same
wave height. Sand tongues and local dips can create more than one
water-terrain crossing. Rocks and the pier occlude the water mesh;
the waves continue through them.

The rendered water boundary is the depth-tested intersection of the
displaced 25 cm water mesh with terrain, softened by Single Layer
Water transparency. Rest-space Gerstner height at world XY is not
that surface: horizontal displacement means the height at a world
point comes from the inverse solve. Across sampled shore transects,
rest-space and inverse-mapped waterlines differed by up to about
0.27 m, and heights by up to 9.36 cm. The inverse-mapped
`DepthNow = WaterZ - TerrainZ` field can drive a wash, but
`DepthNow = 0` is the analytical continuous intersection, not a
pixel-perfect copy of the tessellated rendered edge. Waves plus
terrain can also make `DepthNow = 0` a set of contours rather than
one shoreline.

This isolated prototype keeps the original lagoon as the authority.
`M_LineWash` reuses the existing inverse Gerstner solve and draws a
soft contact film around `DepthNow = 0`. Seaward of the join the
lagoon remains visible. The actor sets `enable_connect=False`.
Protected hashes stayed v0.5 `M_Shore`
`DC2328CC481F173E10EF60658061B8D00A8BC760ED7C010288D4DD3C4DA4165F`,
`L_WaterLab_v05`
`D84D0AA934C71B47F807B3C4E7DA1A340CC901FB40B933E379D412BA483D2559`,
v0.6A map
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`,
`M_Wash`
`9AC622A25B72D04D53777270EF57C31C9757F4522376537B76E5622FCC0CBE57`,
`front_v4` `M_FrontWash`
`4CAAAA3B5EE60DD3E5532BD1FF1661CFAF27B3EE68932A997F13CD15248FA531`,
`MI_FrontWash`
`4603F97781E7E1B5D775D455DCDF592F9404A946CD734AB822428E73983C050C`,
`L_WaterLab_v06AFront`
`9C1239DA748FC413FE1355100DE3A449C48D7B3A54A9C49DC862B26C1FC23F19`,
v5 `M_FrontWash`
`2BFBF55D3B8C76135DA44AE861D7539B5FB6A5DFAFD0C81B8C959F481DC18C7D`,
`MI_FrontWash`
`011D94535E702F89A6A09E4FCD44F13430335FBD37C633402EA18FCC65DCF038`,
`L_WaterLab_v06AFrontV5`
`83E057B60CCA9C1A3BC382EA58A16088922FB9560D2607C7D296994B37AB2C17`,
Shore `M_ShoreWash`
`497CC5B115BAEA7527FDEDF4F4C0B0AE7E711BF0689414BA175887E2078D3A30`,
`MI_ShoreWash`
`7BD0514DFFB3572D01177EF5056A4B8158EADDB50F880CE59269D15FC70EA2CD`
and `L_WaterLab_v06AShore`
`6BF392799BFCF0EA511351646BA2B4B578F614AEC6B6E499D3A8C14F83CE611F`.

Defaults on `MI_LineWash`: `LineWidthCm=18`, `LineOpacity=0.46`,
`LineInnerFalloffCm=14`, `LineOuterFalloffCm=12`,
`LineIrregularity=0.44`, `LineWaveVar=0.28`, `LineColour` white,
`ShoreFilmCm=14`, `WashLighten=0.28`, `WashSat=0.18`,
`MaxOpacity=0.55`, `MinOpacity=0.10`, `PathScale=16` and
`ShoreColourAmount=0.42`. The wash mesh remains 27,444 vertices and
53,364 triangles, lifted 1.5 cm.

Check waterline travel matched the original lagoon: Flat 0.000 m,
Lagoon 3.562 m, Reduced 1.349 m, Increased 4.744 m, Rotated 3.810 m,
Fast 4.003 m.

Hide stills of the original lagoon are in
`Saved/WaterLab_v06ALine_review/hide/`. Wash stills are in
`Saved/WaterLab_v06ALine_review/wash/`. CloseSouth t=0.50 to t=1.50
shows the contact band moving seaward with the waterline. Across
t=0.00 to t=1.50, wash-region mean abs RGB delta against hide had a
median 0.80. Difference images showed a continuous shoreline band on
the close cameras, not triangular mesh fragments. OverheadSouth still
draws extra `DepthNow = 0` loops on the sand tongue; those loops are
shader coverage of secondary water-terrain contours, not wash-mesh
topology. A GPU seaward march punched holes on CloseSteepNorth and
was removed. The saved film still reads greyer than the lagoon body
and can look like a contact ribbon rather than a seamless continuation
of the original water.

Same-session Bench recorded `ConnectUpdateMs` 0.000. Warmed Play CSV,
720 frames, skip first 60, interactive editor still open: wash Frame
median / p95 5.466 / 7.129 ms, GameThread median / max 2.038 / 3.901 ms,
GPU median / p95 5.027 / 5.731 ms; hide Frame 4.974 / 6.326 ms,
GameThread 1.740 / 3.794 ms, GPU 4.792 / 5.174 ms. Warm GameThread
stayed below 8 ms on both runs. No extra connectivity texture or CPU
mask update ran. The plugin DLL was not relinked while the editor
held it; `run_linewash.ps1` always passes `-WashRunDir`.

The current water can support a visual shoreline treatment around
this cove. It is not terrain-aware water. An archipelago with coves,
rocks and narrow passages would still clip a propagating Gerstner
patch unless later work adds actual land response. Stop for visual
review. Do not promote this prototype into v0.6A or overwrite the
protected maps.

### Terrain-aware contact prototype (UE 5.9.0, 2026-12-25)

The original lagoon still does not recognise land. `ALagoonSurface`
and `M_Water` evaluate the four Gerstner waves from rest-space grid
XY and displace the 100 m water mesh. Terrain height, slope, rocks,
the inlet and the lake never enter that solve. The water mesh is
drawn across the whole patch, including under land. Opaque terrain
then clips fragments whose displaced water Z sits below the land.
That clip is occlusion. Single Layer Water colours the remaining
optical path; it does not change wave height, heading or speed.

Contact can still be detected without changing the waves. At a
terrain or rock pixel the material inverse-maps the published
Gerstner field, matching `SampleWaterSurface`, and computes
`DepthNow = WaterZ - TerrainZ`. Terrain height is the mesh Z.
Slope comes from the vertex normal. `SampleWaterSurface` still
rejects only points outside the patch, not land. Rest-space height
at world XY is not the rendered surface.

This isolated prototype keeps the original lagoon as the authority.
`terrain_lab.py` builds a readable test bed: a gentle southern
beach of slope about 0.09, a northern cliff face of slope about
4.6, a narrow inlet, an enclosed lake joined by that inlet, and
separate rock meshes. `M_ContactSand` classifies gentle versus
steep from slope. Gentle contact draws a wet wash that follows
`DepthNow`. Steep contact draws a narrower impact band gated by
rising water and a coarse toward-face term. `M_ContactRock` draws
obstacle wetting and foam. `ALivingShore` copies the published
lagoon state onto those materials. No connectivity mask, second
wave clock, tide or spatial amplitude field is used.

What is genuinely terrain-aware here is contact detection and
classification: location, depth, slope, vertical water speed and a
coarse toward-terrain term. What remains visual is the wash, wet
sand, impact foam and rock foam. The rendered Gerstner surface is
unchanged. Wave attenuation, refraction, obstacle deflection,
inlet constriction and lake shelter are not implemented. Spatial
amplitude would need matching CPU/GPU derivatives, inversion and
boat queries, so the original waves were retained.

Hide stills of the original lagoon on this map are in
`Saved/WaterLab_v07Terrain_hide/`. Contact stills are in
`Saved/WaterLab_v07Terrain_review/`. BeachClose t=0.50 versus hide
shows a wet wash on the sand that is absent when `ContactAmount=0`.
BeachClose t=2.00 shows that band farther up the beach with the
water. Difference images follow the shoreline rather than a
detached sheet. SteepClose scene captures leave the cliff water
almost black, and hide/contact deltas there stayed near 0.15, so
the steep impact response is not yet readable. Inlet and lake
stills show the same Gerstner water continuing through the passage
and basin. Commandlet scene captures were used because the
interactive editor held the plugin DLL; `TerrainRun` is in source
but was not linked.

Protected hashes stayed v0.5 `M_Shore`
`DC2328CC481F173E10EF60658061B8D00A8BC760ED7C010288D4DD3C4DA4165F`,
`L_WaterLab_v05`
`D84D0AA934C71B47F807B3C4E7DA1A340CC901FB40B933E379D412BA483D2559`,
v0.6A map
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`,
`M_Wash`
`9AC622A25B72D04D53777270EF57C31C9757F4522376537B76E5622FCC0CBE57`,
`front_v4` `M_FrontWash`
`4CAAAA3B5EE60DD3E5532BD1FF1661CFAF27B3EE68932A997F13CD15248FA531`,
`MI_FrontWash`
`4603F97781E7E1B5D775D455DCDF592F9404A946CD734AB822428E73983C050C`,
`L_WaterLab_v06AFront`
`9C1239DA748FC413FE1355100DE3A449C48D7B3A54A9C49DC862B26C1FC23F19`,
v5 `M_FrontWash`
`2BFBF55D3B8C76135DA44AE861D7539B5FB6A5DFAFD0C81B8C959F481DC18C7D`,
`MI_FrontWash`
`011D94535E702F89A6A09E4FCD44F13430335FBD37C633402EA18FCC65DCF038`,
`L_WaterLab_v06AFrontV5`
`83E057B60CCA9C1A3BC382EA58A16088922FB9560D2607C7D296994B37AB2C17`,
Shore `M_ShoreWash`
`497CC5B115BAEA7527FDEDF4F4C0B0AE7E711BF0689414BA175887E2078D3A30`,
`MI_ShoreWash`
`7BD0514DFFB3572D01177EF5056A4B8158EADDB50F880CE59269D15FC70EA2CD`,
`L_WaterLab_v06AShore`
`6BF392799BFCF0EA511351646BA2B4B578F614AEC6B6E499D3A8C14F83CE611F`,
Line `M_LineWash`
`9B3EAEE330E0469C369C69C0D9C2883659C7421AB2E568BC34CDE66B47DD4385`,
`MI_LineWash`
`F13F1E27AA12990901088C18C2239B589D5469B39813E483F67EC0548BCD0DF3`
and `L_WaterLab_v06ALine`
`9A6C20B17CC02EDD8774613B529F4D354A490379C56F8ED098CD71DD4B9EA498`.

Defaults: `ContactAmount=1`, `WashReachCm=28`, `Irregularity=0.46`,
`GentleSlope=0.22`, `SteepSlope=0.70`. `ObstacleMode` is 0 on sand
and 1 on rocks.

Warmed Play CSV, 1920×1080, 720 frames, skip first 60, interactive
editor still open: contact Frame median / p95 4.975 / 6.138 ms,
GameThread median / max 1.574 / 3.429 ms, GPU median / p95 4.569 /
5.436 ms; hide Frame 4.874 / 5.711 ms, GameThread 1.535 / 3.207 ms,
GPU 4.486 / 4.868 ms. Warm GameThread stayed below 8 ms on both
runs. Synchronous `-game -Benchmark` CSV, 300 frames, skip first 60:
contact Frame median / p95 4.938 / 5.867 ms, GameThread 1.614 /
2.026 ms, GPU 4.554 / 4.974 ms; hide Frame 4.904 / 6.151 ms,
GameThread 1.595 / 2.367 ms, GPU 4.511 / 4.905 ms. These Bench
numbers are not Play pacing. No connectivity texture or CPU mask
update ran. Contact detection is GPU material work on the existing
LivingShore publication.

The next useful step after v0.7 was a beach, inlet and overtopping
investigation, recorded below. Spatial wave modification remains a
later, separate experiment. Do not promote v0.7Terrain or start the
archipelago.

### Beach wash, inlet flow and overtopping investigation (UE 5.9.0, 2026-12-25)

v0.7Terrain contact is a shading mask on the existing Gerstner
intersection. It is not a shallow-water body. The gentle-beach wash
uses inverse-mapped `DepthNow` in centimetres:

```
Reach = max(WashReachCm, 4) * (1 + 0.22 * Advancing) + 5.5 * Jagged
Inland = smoothstep(-(Reach + 8), -(0.18 * Reach), DepthNow)
Seaward = 1 - smoothstep(2, 10 + 4 * Jagged, DepthNow)
Wash = Inland * Seaward * Gentle * Amount
```

`WashReachCm=28` is a depth envelope, not a distance. On the 0.09
beach that envelope is about 3.1 m inland before the jagged and
advancing terms. Measured wash on the y=-28 transect reached 6.24 m
inland at t=0.00, 7.20 m at t=0.50 and 6.76 m at t=1.00. The
seaward fade starts at 2 cm and ends near 10–14 cm, so the wash is
strongest inland of the visible water. At t=0.00, 1,167 of 1,494
wash cells were dry. The grey sand paint then reads as a broad
contact patch that can sit well beyond the water.

The same `DepthNow` field produces more than one zero contour on
some beach transects: three crossings on three of five sampled
transects at t=0.00, and on one transect at t=2.00. Wet
`DepthNow>0` stayed one connected component. The wash mask split
into 2 components at t=0.50 and t=1.00 and 4 components at t=1.50.
Those secondary contours, painted through a thick dry envelope,
are the large rounded lobes that expand, merge and collapse as the
waves move. The contact region can therefore detach from the
visible water. Inverse mapping did not fail on the sampled beach.
Rest-space and inverse waterlines differed by 1–18 cm, not metres.
Visible water and contact already share the inverse-mapped
coordinate space. Tightening opacity or smoothing would not create
a water sheet.

The desired beach behaviour needs a separate terrain-conforming
shallow sheet. Contact shading cannot supply a continuous film that
advances, stays attached to the lagoon, thins toward the leading
edge and withdraws with the wave.

v0.7 has one inlet, not two physical configurations. The open
channel floor is about -1.16 m. Centreline depth stayed 81–153 cm
through the capture window, and the banks stayed wet. The highest
inlet or lake-mouth centreline is z=-1.110 m. The passage is
already filled with continuous Gerstner water. The disconnected
blob appearance is the same height field clipped by the rim and
the dark SceneCapture water, not a dry gap in the channel. The
lake-mouth spill look is that clipped Gerstner surface. A raised
dry threshold does not exist on v0.7. Gerstner is a height field
and cannot climb a dry crest. Behind a raised sill it would still
appear wherever `WaterZ` exceeds terrain unless that leak is
suppressed.

Documentation and code still disagree on the earlier connected-wash
facts. Play and Simulate move only the drain onto the thread pool;
solve, flood and `PublishDisplay` remain on the game thread. README
drain 115–121 ms, notes Connect 127–201 ms and Bench
`ConnectUpdateMs` are different metrics and paths. The wash shader
join uses `SeawardBlendCm`, body softness and a scene-water keep,
not only `JoinStartCm` / `JoinEndCm`. `FWashConnect::TerrainCm` is
the analytic coast height, while the wash mesh is a lifted shelf
copy. C++ `HorizontalRatio` defaults to 1.65; the saved lagoon uses
`Q=1.30`.

The isolated v0.8 prototype keeps three systems separate. The
copied lagoon remains the main Gerstner surface. `SM_BeachSheet` is
a lifted terrain copy used as the beach swash and the
raised-threshold spill. Steep and rock contact stay on
`M_ContactRock` and the steep branch of `M_ContactSand`. The
gentle-beach grey wash is forced off on this map only. Original
lagoon, v0.5, v0.6A, Line and v0.7 packages were not overwritten.

Beach coverage uses `FilmCm=8`, a leading-edge fade, and a seaward
march that rejects a pixel if any sample on that path is dry. An
early accept on local depth treated a detached `DepthNow>8` cm
pocket as lagoon water and left an inland puddle at t=0.00. The
current march keeps the sheet only when the seaward path stays
wet. That removed the detached puddle. Remaining rounded tongues
at t=2.00 and t=2.40 are connected `DepthNow` run-up on the curved
beach, not a second mask. The sheet still reads as a blue band
more than a thin turquoise film. Residual wet sand is not
implemented. SceneCapture still draws the hidden Gerstner beach
water almost as sand, so hide stills are a poor waterline
reference.

The open inlet on this map is the original submerged channel. The
Gerstner surface remains continuous through it. The second inlet
is new geometry at y=8: approach floor -1.18 m, crest z=0.08 m,
basin floor -0.52 m. Approach head against the 8 cm crest was
-12.6 cm at t=0.00, +1.6 cm at t=1.60, +7.7 cm at t=2.00 and
-4.3 cm at t=2.40. Hide stills show a dry crest and an empty
basin. The sheet then draws a scripted spill when the approach
head is positive: climb, crest crossing and a pale film into the
basin. That is a representation, not physical Gerstner
overtopping. The copied water graph sinks Gerstner displacement
by 5 m behind the crest so the height field cannot leak into the
basin. The basin does not fill, drain or retain a volume.

Steep-contact SceneCapture views remain dark against the cliff.
The steep branch was kept separate from the beach sheet. A more
readable steep treatment is still later work, and it should not
reuse the beach film.

Warmed Play CSV, 1920×1080, 720 frames, skip first 60, interactive
editor still open: sheet Frame median / p95 4.589 / 7.847 ms,
GameThread median / max 1.613 / 3.989 ms, GPU median / p95 4.807 /
5.046 ms; hide Frame 4.335 / 6.499 ms, GameThread 1.472 / 4.100 ms,
GPU 4.528 / 4.818 ms. Synchronous `-game -Benchmark` CSV, 300
frames, skip first 60: sheet Frame 4.831 / 6.165 ms, GameThread
1.740 / 4.385 ms, GPU 4.881 / 5.187 ms; hide Frame 4.511 / 6.063 ms,
GameThread 1.590 / 4.538 ms, GPU 4.591 / 4.890 ms. These Bench
numbers are not Play pacing. The sheet adds about 0.28 ms GPU
median. No connectivity texture or per-frame CPU mask ran. Beach
connectivity is GPU material work on the sheet.

Protected hashes stayed v0.7 map
`227ED950DCBE8EF3743AA2C26A41479EDE27B5F98389ABB8AF8F5659078F9B62`,
v0.7 `M_ContactSand`
`E9D8924DDD5EDD8D9540C3FC6A6766386004ECAF1E6699E09DB337C604E2DC70`,
v0.7 `MI_ContactSand`
`BFBC5E51E70D04B6AF647C3D57D09E093888E035BB18E6E0D64A5A37546601D6`,
Line map `9A6C20B17CC02EDD8774613B529F4D354A490379C56F8ED098CD71DD4B9EA498`,
Line `M_LineWash`
`9B3EAEE330E0469C369C69C0D9C2883659C7421AB2E568BC34CDE66B47DD4385`,
v0.5 map `D84D0AA934C71B47F807B3C4E7DA1A340CC901FB40B933E379D412BA483D2559`
and v0.6A map
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`.

Sheet stills are in `Saved/WaterLab_v08Beach_review/`. Hide stills
are in `Saved/WaterLab_v08Beach_hide/`. v0.7 comparison stills
remain in `Saved/WaterLab_v07Terrain_review/` and
`Saved/WaterLab_v07Terrain_hide/`.

The next useful step is visual review of this sheet and the
scripted sill. A later milestone can improve the beach join,
turquoise film and residual wetness, or replace the scripted spill
with a local shallow-water solve if review finds the representation
too thin. Do not promote this experiment, overwrite v0.7Terrain or
start the archipelago.

### Coherent beach swash and wet-sand investigation (UE 5.9.0, 2026-12-25)

Isolated map: `/Game/WaterLab_v09Swash/L_WaterLab_v09Swash`.
Generator: `Tools/WaterLab/build_swash.py`. Runtime actor:
`ABeachSwash` in `WaterLabLagoon`. Original lagoon, v0.5, v0.6A,
Line, v0.7Terrain and v0.8Beach packages were not overwritten.
v0.8 steep-contact and raised-threshold experiments remain
references and were not redesigned.

v0.8Beach coverage is an instantaneous `DepthNow` film mask. The
leading edge is the `DepthNow ≈ -FilmCm` contour, not a transported
front. On the curved beach the inland edge spans 8.5–12.25 m and
follows coastal indentations plus the Gerstner intersection.
Straightening the beach does not fix that mask. A straight-beach
diagnostic still split cover into 3 components at t=0.00, 2 at
t=1.60 and 4 at t=2.40, with an inland-edge span of 2.5–6.75 m.
Many transects had more than one `DepthNow=0` crossing. The 12-step
seaward march only rejects detached pockets. It does not create
run-up inertia, drain lag or a coherent leading edge. History
sampling of `DepthNow` would still union those lobed contours.
Smoothing the same mask would not create swash.

The chosen prototype is a 1D alongshore moving-front
representation, not a fluid solver and not a second wave clock.
`ABeachSwash` samples the published Gerstner state at
`SimulationSeconds`. Each 10 cm transect finds the first
seaward-to-inland water-terrain crossing. Nearshore height and
vertical speed at the toe drive a run-up target. A single leading
front advances at 2.8 m/s and drains at 1.35 m/s toward the 70th
percentile of those targets. The sheet covers from the local
waterline to that front on a lifted terrain copy. Opacity falls
toward the leading edge. Wetness is a separate sand response: wet
where the front reached, then exponential drying with
`DryTauSeconds=3.2`. `SheetAmount` and `WetAmount` hide the two
effects independently.

The Gerstner surface remains the incoming water. The sheet and
wetness are visual representations of run-up and residual moisture.
They are not physically simulated shallow water.

The straight beach uses shore `x=-5.2` and slope `0.090`. Inland is
`+X`. The swash domain is `x=-16..4 m`, `y=-36.5..-20.8 m`, kept on
the fully weighted beach so edge rows cannot report a flooded
crossing at the inland bound. A per-transect front still followed
the 2–5 m alongshore Gerstner waterline variation and left a
scalloped wet edge. The current leading front is therefore one
alongshore value. The local waterline remains the seaward join.

Capture stills are in `Saved/WaterLab_v09Swash_review/`. Overhead
and close views show a continuous sheet that advances, thins and
retreats, with darker wet sand remaining after withdrawal. Hide
stills separate the sheet from wetness. The sheet still reads as a
grey-brown band more than a thin turquoise film. SceneCapture still
draws grazing beach water dark. Small scallops remain at the
overhead view edges. The existing curved beach was not tested:
this front assumes a straight shore and `+X` inland.

Documentation and code still disagree on the earlier connected-wash
facts. Play and Simulate move only the drain onto the thread pool;
solve, flood and `PublishDisplay` remain on the game thread. README
says Play and Simulate run the drain off the game thread. README
drain 115–121 ms, notes Connect 127–201 ms and Bench
`ConnectUpdateMs` are different metrics. The wash shader join uses
`SeawardBlendCm`, body softness and a scene-water keep, not only
`JoinStartCm` / `JoinEndCm`. `FWashConnect::TerrainCm` is the
analytic coast height, while the wash mesh is a lifted shelf copy.
C++ `HorizontalRatio` defaults to 1.65; the saved lagoon uses
`Q=1.30`. README still opens with v0.6A as the review map.

Warmed Play CSV, 1920×1080, 720 frames, skip first 60, interactive
editor closed: both Frame median / p95 4.494 / 6.352 ms,
GameThread median / max 3.251 / 8.539 ms, GPU median / p95 4.354 /
4.625 ms; hide Frame 4.226 / 6.014 ms, GameThread 3.078 / 7.323 ms,
GPU 4.362 / 4.638 ms. Synchronous `-game -Benchmark` CSV, 300
frames, skip first 60: both Frame 4.368 / 5.678 ms, GameThread
3.160 / 6.225 ms, GPU 4.402 / 4.648 ms; hide Frame 4.373 / 6.227 ms,
GameThread 3.286 / 7.716 ms, GPU 4.415 / 4.687 ms. These Bench
numbers are not Play pacing. Game-thread cost is higher than v0.8
because the front solve runs on the CPU each tick. GPU median is
almost unchanged with the sheet hidden.

Protected hashes stayed v0.7 map
`227ED950DCBE8EF3743AA2C26A41479EDE27B5F98389ABB8AF8F5659078F9B62`,
v0.7 `M_ContactSand`
`E9D8924DDD5EDD8D9540C3FC6A6766386004ECAF1E6699E09DB337C604E2DC70`,
v0.7 `MI_ContactSand`
`BFBC5E51E70D04B6AF647C3D57D09E093888E035BB18E6E0D64A5A37546601D6`,
Line map `9A6C20B17CC02EDD8774613B529F4D354A490379C56F8ED098CD71DD4B9EA498`,
Line `M_LineWash`
`9B3EAEE330E0469C369C69C0D9C2883659C7421AB2E568BC34CDE66B47DD4385`,
v0.5 map `D84D0AA934C71B47F807B3C4E7DA1A340CC901FB40B933E379D412BA483D2559`,
v0.6A map
`C690DF4B1EEDD0718E2273D05C14FAB36CB4B9FD788C6E6F623195E5347B014B`,
v0.8 map `48890BE32A10F82F1FA7C6987D7629C104BA988B012EBF174F438625CA3DAA0B`,
v0.8 `M_BeachSheet`
`AAC768C75A4A45C5D34732C28E2B514C8CED63E7779E297AF420817901537671`
and v0.8 `MI_BeachSheet`
`AF896ED6E5EC1F2651BE294D03CB05CD21361EA07BAF0F026D62281E57D94445`.

Stop for visual and technical review. Do not promote this
experiment, overwrite v0.8Beach or start the archipelago. A later
step can test a shore-normal front on the curved beach, improve
the film appearance, or replace the representation with a local
shallow-water solve if review finds the straight front too rigid.

## NW01 native ocean foundation

NW01 is a separate native Water prototype, not a WaterLab revision.
The map is `/Game/NativeWaterLab/L_NW01_Ocean`. Findings, measurements
and known issues are in [water experiment history](WATER_EXPERIMENT_HISTORY.md).
WaterLab maps, materials and wave plugins remain the records above.
NW01 does not promote native Water over the custom lagoon.

## NW02 native shoreline test environment

NW02 is a separate shoreline experiment on
`/Game/NativeWaterLab/L_NW02_Shoreline`. Findings, captures and
limitations are in [water experiment history](WATER_EXPERIMENT_HISTORY.md).
The island is a compact test fixture with a sandy beach, inlet, raised
ridge and rocky shore. Native Water clips the ocean against that
terrain. It does not simulate swash, wet sand or water crossing the
ridge. NW01 and WaterLab maps remain the records above.
NW02 does not start NW03.

## NW03 native water and nearshore architecture

NW03 is a research investigation, not a map milestone. It inspected
UE 5.9 Water, Water Advanced, Niagara Fluids and related systems, and
recommended keeping the native ocean while adding a small custom
nearshore wash and wetness layer. Findings are in
[NW03 nearshore architecture](NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md).
NW03 did not enable plugins, create maps or implement a solver.

## NW04 native ocean nearshore wash

NW04 is a separate nearshore experiment on
`/Game/NativeWaterLab/L_NW04_NearshoreWash`. Findings, captures and
limitations are in [water experiment history](WATER_EXPERIMENT_HISTORY.md).
The native `WaterBodyOcean` remains the offshore water. Native Gerstner
waves time a one-dimensional beach wash that advances, thins, retreats
and leaves drying wet sand on one straight beach. The wash is painted
on the sand so it stays joined to the ocean. NW01, NW02 and WaterLab
maps remain the records above. NW04 does not start NW05.
Live `ANearshoreWash` updates no longer reconstruct wash history from
`t = 0` when editor water time jumps. Recovery keeps the last front,
takes one clamped integrate at the current wave phase, and decays
uncovered wetness for skipped time. Capture tools can still call
`ResimulateToTime`.

## NW04.1 nearshore water optics

NW04.1 is a separate optics experiment on
`/Game/NativeWaterLab/L_NW041_WaterOptics`. Findings, captures and
limitations are in [water experiment history](WATER_EXPERIMENT_HISTORY.md).
NW04 remains the wash baseline. The NW04.1 sand material ignores the
binary cover mask, keeps sand grain visible under a depth-tinted film,
and adds moving beach normals from the published wave direction. The
ocean join is closer than NW04, but ShoreClose still shows a seam.
NW04.1 does not change the wash movement model and does not start
NW04.2. The shared wash actor now uses the bounded time recovery
recorded in [water experiment history](WATER_EXPERIMENT_HISTORY.md). After
unfocus, a frozen editor water clock can jump by tens of seconds;
the wash recovered in 2.4–2.8 ms instead of rebuilding history.

## NW05 native ocean horizon investigation

NW05 is a separate horizon investigation on
`/Game/NativeWaterLab/L_NW05_Horizon`. Findings, captures and
limitations are in [water experiment history](WATER_EXPERIMENT_HISTORY.md).
The jagged dark horizon band on NW01–NW04.1 is the join between the
tessellated ocean and the native far mesh at the Water Zone edge.
The original experiment saved a 4 km zone and Water Info resolution
8192. NW05.1 replaced the saved review map with a 2 km zone and
Water Info 4096 so the map can be opened without that memory cost.
The NW01 tile size, tessellation, LOD scale, far mesh and materials
remain unchanged. Low horizon cameras are continuous. The elevated
25 m view still shows a pale horizon band. NW01 and later maps keep
their original 512 m zone. NW05 does not start NW04.2 or NW05.2 and
does not promote the review settings.

## SW01 stylised water prototype

SW01 is a separate stylised-water prototype on
`/Game/StylisedWaterLab/L_SW01_StylisedWater`. Findings, captures and
limitations are in [water experiment history](WATER_EXPERIMENT_HISTORY.md).
The map uses a custom Single Layer Water ocean, four analytical
waves, a 1 km near mesh and an undisplaced far plane. It does not
use native Water bodies or Water Info textures. NativeWaterLab and
WaterLab maps were left unchanged. SW01 does not start a production
water migration.

## 2026-12-26 cleanup

The working tree then kept
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain` as the preferred
water reference. Retired maps, captures and experiment plugins were
removed. The cleanup inventory is
[WaterLab cleanup manifest](WATERLAB_CLEANUP_MANIFEST.md).
v07Terrain packages were not regenerated or restyled.
Later isolated maps from v08 through v08.8 were added after that
cleanup. They do not replace v07Terrain.

## WaterLab v08 living coast (UE 5.9.0, 2026-12-26)

This isolated map refines v07Terrain shoreline shading. It does not
replace `/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`. Details,
parameters, captures and remaining limits are in
[WaterLab v08 living coast](WATERLAB_V08_LIVING_COAST.md).

v08 keeps the v07 Gerstner lagoon, inlet clipping and contact
classification. Sand wash no longer mixes toward the blue water
colour. `WashReachCm` is 16. Beach wash is kept on the active
waterline. Rock and steep contact draw a pale pulse that follows
incoming and receding water. `WaveVariation` is 0.55 on the v08
lagoon and 0 on v07, and the varied packed waves are what both
rendering and `SampleWaterSurface` use.

Same-session Play CSV, 720 frames, skip first 60, editor open:
v07 GPU median / p95 4.612 / 5.275 ms; v08 4.629 / 5.251 ms.
v07Terrain hashes stayed unchanged. Stop for visual review.

## WaterLab v08.1 simple beach (UE 5.9.0, 2026-12-26)

This isolated map removes the v08 sand wash so the water meets the
beach through the existing surface and terrain. It does not replace
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain` or
`/Game/WaterLab_v08LivingCoast/L_WaterLab_v08LivingCoast`. Details,
captures and remaining limits are in
[WaterLab v08.1 simple beach](WATERLAB_V081_SIMPLE_BEACH.md).

v08.1 keeps the v08 Gerstner lagoon, `WaveVariation = 0.55`, inlet
clipping, water colour and rock contact. The shelf uses vertex-colour
`M_Coast`. There is no sand inverse-Gerstner wash, wetness, leading
edge or wash patch. No static sand transition was added.

Same-session Play CSV, 720 frames, skip first 60:
v08 GPU median / p95 4.634 / 5.308 ms; v08.1 4.418 / 5.163 ms.
v07Terrain and v08LivingCoast hashes stayed unchanged. Stop for
visual comparison against v08.

## WaterLab v08.5 hybrid water (UE 5.9.0, 2026-12-26)

This isolated map keeps the custom Gerstner lagoon as the visible
surface and tests native Water queries and buoyancy against that
surface. It does not replace
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`. Details,
captures and remaining limits are in
[WaterLab v08.5 hybrid water](WATERLAB_V085_HYBRID_WATER.md).

Play recorded native query height equal to `SampleWaterSurface`.
Crates and a simple eight-pontoon boat floated on that surface
with native `UBuoyancyComponent` on the game thread. Async
buoyancy, hidden Custom mesh overlap, and land rejection remain
unproven or unsupported. v07Terrain, v08.1 and v08.4 hashes
stayed unchanged. Stop for review.

## WaterLab v08.2 beach diagnostics (UE 5.9.0, 2026-12-26)

v08.2 is a diagnostic report on
`/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach`.
It has no separate map. Remaining beach motion is unattenuated
Gerstner coverage of the gentle shelf. Details are in
[WaterLab v08.2 beach diagnostics](WATERLAB_V082_BEACH_DIAGNOSTICS.md).

## WaterLab v08.3 shallow waves (UE 5.9.0, 2026-12-26)

This isolated map tests depth fades on the v08.1 Gerstner model.
It does not replace v07Terrain. Details are in
[WaterLab v08.3 shallow waves](WATERLAB_V083_SHALLOW_WAVES.md).

## WaterLab v08.4 terrain boundary (UE 5.9.0, 2026-12-26)

This isolated map tests a terrain-aware water clip on the same
custom wave model. It does not replace v07Terrain. Details are in
[WaterLab v08.4 terrain boundary](WATERLAB_V084_TERRAIN_BOUNDARY.md).

## WaterLab v08.6 vanilla water (UE 5.9.0, 2026-12-26)

This isolated map records the untouched UE 5.9 Water system on a
compact island. Native Water Bodies, Water Info clipping,
underwater rendering and default Gerstner waves work as a
foundation. The default look is a bright plugin ocean. Default
crate buoyancy sank. Horizon artifacts reappeared. The map is
not promoted. Details are in
[WaterLab v08.6 vanilla water](WATERLAB_V086_VANILLA_WATER.md).

## WaterLab v08.7 native water review (UE 5.9.0, 2026-12-26)

This isolated map reviews native shoreline configuration and
native `UBuoyancyComponent` on a simple hull. Water Bodies,
Water Info, underwater rendering, queries and basic pontoon
buoyancy work after overlap, pontoon scale, force and spawn
height are set. Gentle beaches remain carved terraces. Water
Info edges remain jagged. Inlet boats can leave the channel.
The map is not promoted. Details are in
[WaterLab v08.7 native water review](WATERLAB_V087_NATIVE_WATER_REVIEW.md).

## WaterLab v08.8 native water art (UE 5.9.0, 2026-12-26)

This isolated map retunes duplicated native material instances
and Gerstner assets on a copy of the v08.7 island. Art B is the
current promising native-water visual configuration: richer
turquoise-to-blue colour, softer specular, quieter foam, gentler
ocean rolls and a calmer lake. Queries, underwater, clipping and
basic buoyancy stayed intact. The pale shallow band, terrace
beach, jagged Water Info edges and stock underwater look remain.
Horizon artifacts remain deferred. The map is not promoted.
v07Terrain remains the preferred visual reference. Details are in
[WaterLab v08.8 native water art](WATERLAB_V088_NATIVE_WATER_ART.md).
