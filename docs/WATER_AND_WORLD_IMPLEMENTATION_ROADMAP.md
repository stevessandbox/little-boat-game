# Little Boat Game — water and world implementation roadmap

**Consolidation 2026-12-26.** This roadmap now matches the current
working tree. Historical experiment reports stay in their own
notes. This file records current status, remaining water issues,
world direction and future milestones.

The preferred visual water reference is
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.

- [Operational README](../MyProject/Tools/WaterLab/README.md)
- [Engineering notes](ENGINEERING_NOTES.md)
- [Water experiment history](WATER_EXPERIMENT_HISTORY.md)
- [NW03 nearshore architecture](NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md)
- [Water study](WATER_RENDERING_STUDY.md) and
  [environment research](ENVIRONMENT_RESEARCH_FINDINGS.md)

**Status language:** *implemented* means present in source or
assets. *Verified* means a specified test passed. *Experimental*
means usable for comparison and not a production contract.
*Proposed* means design only. *Deferred* means outside the next
iteration.

## A. What exists

### Preferred visual reference

`WaterLab_v07Terrain` is the preferred visual water reference.
It keeps the custom Gerstner lagoon, terrain clipping and
contact shading on a test island with beach, cliff, rocks,
inlet and lake.

That map is experimental WaterLab content. It is the visual
comparison for later work. It is not a finished production
ocean.

v07Terrain still needs `WaterLabLagoon` and `WaterLabWaves`.
The original boat on that map is `SM_Boat`, generated from
`coast.boat()` as one combined Static Mesh.

### Isolated custom-lagoon experiments

These maps exist and remain isolated:

- `WaterLab_v08LivingCoast`
- `WaterLab_v081SimpleBeach`
- `WaterLab_v083ShallowWaves`
- `WaterLab_v084TerrainBoundary`
- `WaterLab_v085HybridWater`

v08.2 is a diagnostic report on v08.1. It has no separate map.

None of these maps replace v07Terrain.

### Native Water investigation

Native Water is a leading architectural candidate. It is not
an unconditional final production decision.

| Map | Status |
| --- | --- |
| `WaterLab_v086VanillaWater` | Untouched UE 5.9 Water baseline |
| `WaterLab_v087NativeWaterReview` | Shoreline configuration and native pontoon buoyancy |
| `WaterLab_v088NativeWaterArt` | Artistic tuning of duplicated instances and Gerstner assets |

v08.7 established that native Water supports Water Bodies,
Water Info, underwater rendering, queries and basic native
pontoon buoyancy.

v08.8 Art B is the current promising native-water visual
configuration. v08.8 remains isolated and has not been
promoted. v07Terrain remains the preferred visual reference.

### Current unresolved water issues

- Beach terrain shape: native brushes still carve steep
  terraces on the review island.
- Pale shallow-water band at the beach contact.
- Jagged Water Info shoreline edges.
- Underwater visual development beyond the stock native
  post-process. Prototype 12 is an isolated colour and
  visibility look on the native water instances. Prototype
  12.1 is an isolated refraction and surface-clarity look
  on those instances. Prototype 12.2 is an isolated
  surface-pattern and coral-colour look on ClearRead.
  Prototype 12.3 is an isolated interactive viewer for
  those looks, with a third Organic coral palette.
  Prototype 12.4 is an isolated investigation of the
  remaining diagonal surface pattern.
  Prototype 13 is an isolated ground and shore
  investigation on a copy of Prototype 12.4.
  Prototype 13.1 is an isolated Combined-ground
  refinement and foreground-rock review on a copy
  of Prototype 13.
  Prototype 13.2 is an isolated hybrid ground and
  rock-composition review that starts from
  Prototype 13 Combined.
  Prototype 14 is an isolated beach-crab and
  land-wildlife foundation on a copy of
  Prototype 13.2.
  Prototype 14.1 is an isolated crab-visibility
  investigation on that lab map.
  Prototype 14.2 is an isolated crab-presentation
  and footprint investigation on a copy of that lab.
  Prototype 14.3 is an isolated footprint-pairing
  and crab-separation investigation on a copy of
  the Prototype 14.2 lab.
  Prototype 14.4 is an isolated anatomical-track
  and crab-separation investigation on a copy of
  the Prototype 14.3 lab.
  None of these is promoted.
- The approved reef visual baseline is NearBalanced water
  plus Organic coral. ClearRead, NearBalanced, LayerAlt,
  Original, Refined and Organic all remain available.
  Prototype 12.3 stays the comparison viewer.
  Prototype 12.4 does not replace that viewer.
  Prototype 13 does not replace that viewer.
  Prototype 13.1 does not replace that viewer.
  Prototype 13.2 does not replace that viewer.
  Prototype 14 does not replace that viewer.
  Prototype 14.1 does not replace that viewer.
  Prototype 14.2 does not replace that viewer.
  Prototype 14.3 does not replace that viewer.
  Prototype 14.4 does not replace that viewer.
- Horizon artifacts: known and deferred.

### Retired maps

v0.1 through v0.6A, v0.8Beach, v0.9Swash, NativeWaterLab and
SW01 were retired from the working tree on 2026-12-26. Recover
them from git history at `e1695b7` in a separate checkout.
Do not regenerate them over v07Terrain.

### Original boat generator

The original WaterLab boat is historical generator output:

- `coast.py` `boat()` defines the geometry.
- `build_lab.py` `bake()` writes one combined Static Mesh
  through Geometry Script.
- That workflow is not a modular boat factory.

Native reviews used `BP_NativeTestBoat` as a buoyancy probe.

## B. Water foundations — current work

Water and buoyancy foundations come before the production boat factory
and before extensive character work.

Keep v07Terrain as the visual reference until a reviewed
decision says otherwise.

Native Water remains under evaluation. Useful remaining
questions:

- Whether native Water should become the foundation, a query
  backend, or a reference.
- Whether Art B is close enough for the sailing-game look.
- Whether shoreline shape should be solved with gentler
  authored terrain and native Water Body config.
- When to reopen horizon repair.

Do not promote v08.8 from this roadmap.

Custom shoreline shaders, parent-graph edits and a hybrid
adapter remain later decisions. v08.5 recorded that native
queries can follow the custom lagoon. That adapter is
experimental.

The older custom-lagoon proposals for weather, crest foam,
swash atlases and wash history stay historical. They are not
the current production plan.

## C. World and archipelago — proposed

The approved next environment is a swampy river archipelago:
a navigable maze of winding rivers, channels, islands and
sheltered waterways.

Keep the intended direction:

- Gentle flowing rivers as the dominant water.
- Softer undulation than exposed ocean water.
- Calm stretches that keep fish, underwater vegetation,
  rocks and shallow riverbeds readable from the boat.
- Stronger directional flow in narrow channels.
- Local ripples at bends, roots, rocks and other obstacles.
- Especially calm sheltered pools.
- Stronger waves on exposed coast or open water.
- Distinctive island and bank silhouettes.
- Lush vegetation and small landmarks.
- A coherent, charming sailing-game environment.

Water should support regional personalities. Keep native
Unreal Water, waves, queries and buoyancy wherever possible.
Beautiful, readable and atmospheric beats physically perfect.

Archipelago and environment foundations come after water and
buoyancy foundations, and before extensive character and crew
development.

No production archipelago exists yet. WaterLab islands are
review test beds. Island Style maps remain isolated reef and
island studies.

### Preferred reef visual baseline

NearBalanced + Organic is the preferred starting look for
naturally occurring reefs. It is a visual baseline for later
placement. It is not a production promotion.

Preserve the alternatives:

| Kind | Options | Role |
| --- | --- | --- |
| Water | ClearRead | Control |
| Water | NearBalanced | Preferred reef surface |
| Water | LayerAlt | Calmer distant-pattern alternative |
| Coral | Original | Prototype 09 palette |
| Coral | Refined | Prototype 12.2 palette |
| Coral | Organic | Preferred natural palette |

Do not overwrite original coral materials, production water,
Prototype 12.2 or Prototype 12.3. Keep
`/Game/IslandStyle/Prototype12_3/L_WaterLookViewer` as the
interactive comparison viewer.

### Proposed River Archipelago Prototype 01

This is the next implementation milestone. It is proposed
and not started.

Goal: sail one small river reach and judge appearance,
readability and boat feel.

Suggested isolated root:
`/Game/RiverArchipelago/Prototype01/`.

Include:

- One navigable winding river with a fork or side channel.
- Two or three small islands, bars or landforms.
- Riverbanks, shallow margins and a deeper centre.
- One sheltered pool.
- Native Water, queries and Tern buoyancy.
- Sparse reused vegetation, underwater dressing and fish.
- Review cameras at sailing height, a bank close view and
  an overhead of the reach.

Leave out of this first prototype:

- The full archipelago.
- Exposed-coast ocean weather.
- Custom regional wave blending.
- A complete swamp vegetation kit.
- Production boat handling, propulsion or wakes.

Reuse Island Style Landscape and sculpted bank workflow,
Prototype 09 underwater dressing, AquaticLife, and Tern
`BP_Rowboat`. Duplicate any new water or vegetation
instances into the prototype root.

Recommended sequence:

1. Block out Landscape, the river route, cameras and Tern.
2. Place native Water and prove the boat can sail the
   channel without grounding or leaving the water.
3. Dress banks, shallows and the deeper centre so the route
   reads from the boat.
4. Tune an isolated gentle-river water look for readability.
5. Add sparse underwater plants, rocks and fish.
6. Stop for a sailing review.

Important risks from earlier isolated work:

- v08.7 native river flow carried the inlet boat out of the
  channel and onto sand.
- The river landscape brush carved a rectangular slot unless
  `AffectsLandscape` was off.
- Two native lakes with different waves made a height step
  and a buoyancy mismatch. The first sailing route should
  stay on one continuous surface if native joins cannot
  hold.
- Native Water Info shoreline edges remain jagged.
- AquaticLife habitats are reef-oriented and will need river
  population data.
- Ocean NearBalanced instances are ocean materials. A river
  look needs isolated river or lake instances, judged from
  the boat.

Existing and still needed:

| Already exists | Still needed |
| --- | --- |
| Isolated island, reef, fish and boat studies | A playable river reach |
| Native Water ocean, lake and river bodies | A verified gentle-river sailing setup |
| Island Style bank and vegetation workflow | Riverbank and swamp dressing for this reach |
| AquaticLife plugin | A river population and habitat |
| Tern rowboat flotation | Channel containment under river flow |
| Prototype 12.3 look viewer | Later regional water personalities |

An isolated 2026-12-29 prototype under
`/Game/Archipelago/Prototype01/` built one main island and
two smaller islands on a shared shallow shelf, using the
existing native water foundation. It is a scale and
composition study. It is not a production world, not a
procedural generator, and not a promotion of native Water.
See
[the prototype report](../MyProject/Saved/Archipelago/Prototype01/REPORT.md).

An isolated 2026-12-29 Prototype 02 under
`/Game/Archipelago/Prototype02/` keeps that geography and
native water foundation, and revises island shape, cliffs,
vegetation, lighting, shoreline composition and ocean
colour. It is not a production world and not a promotion of
native Water. See
[the Prototype 02 report](../MyProject/Saved/Archipelago/Prototype02/REPORT.md).

An isolated 2026-12-29 Island Style Prototype 01 under
`/Game/IslandStyle/Prototype01/` studies one island as a
visual language for later riverbank and swamp terrain. It
uses Landscape plus sculpted rock and vegetation meshes. It
is not a swamp world, not a production kit, and not a
promotion of native Water. See
[the Island Style report](../MyProject/Saved/IslandStyle/Prototype01/REPORT.md).

An isolated 2026-12-30 Island Style Prototype 02 under
`/Game/IslandStyle/Prototype02/` studies The Sheltered Isle:
a lush interior, a dark volcanic perimeter with arches and
tide pools, and one golden beach entrance. It keeps the
hybrid Landscape and sculpted-mesh approach. It is not a
swamp world, not a production kit, and not a promotion of
native Water. See
[the Sheltered Isle report](../MyProject/Saved/IslandStyle/Prototype02/REPORT.md).

An isolated 2026-12-30 Island Style Prototype 03 under
`/Game/IslandStyle/Prototype03/` revisits The Sheltered Isle
with carved volcanic formations, textured vegetation and a
hand-composed layout. It records a recommended workflow for
future island and swamp assets. It is not a swamp world, not
a production kit, and not a promotion of native Water. See
[the Prototype 03 report](../MyProject/Saved/IslandStyle/Prototype03/REPORT.md).

Island Style Prototype 04, also from 2026-12-30, refines only
the rock surfaces, fractures and basalt material of that
island in `/Game/IslandStyle/Prototype04/`. It is not
promoted. See
[the Prototype 04 report](../MyProject/Saved/IslandStyle/Prototype04/REPORT.md).

Island Style Prototype 05 reworks the fractures on the large
formations of Prototype 04 in `/Game/IslandStyle/Prototype05/`.
It is not promoted. See
[the Prototype 05 report](../MyProject/Saved/IslandStyle/Prototype05/REPORT.md).

Island Style Prototype 06 adds modelled 3D grass, instanced
ground cover and a forest-floor material to a copy of
Prototype 05 in `/Game/IslandStyle/Prototype06/`. It is not
promoted. See
[the Prototype 06 report](../MyProject/Saved/IslandStyle/Prototype06/REPORT.md).

Island Style Prototype 07 refines grass-to-soil transitions
and fits tree roots to the terrain in a copy of Prototype 06
under `/Game/IslandStyle/Prototype07/`. It is not promoted. See
[the Prototype 07 report](../MyProject/Saved/IslandStyle/Prototype07/REPORT.md).

Island Style Prototype 08 joins tree trunks and roots into
continuous geometry in a copy of Prototype 07 under
`/Game/IslandStyle/Prototype08/`. It is not promoted. See
[the Prototype 08 report](../MyProject/Saved/IslandStyle/Prototype08/REPORT.md).

Island Style Prototype 09 adds a reusable kit of coral,
seaweed, seabed dressing and bubbles to a copy of
Prototype 08 under `/Game/IslandStyle/Prototype09/`. It is
not promoted. See
[the Prototype 09 report](../MyProject/Saved/IslandStyle/Prototype09/REPORT.md).

Island Style Prototype 10 rearranges that kit into irregular
reef gardens and open seabed in a copy of Prototype 09 under
`/Game/IslandStyle/Prototype10/`. It is not promoted. See
[the Prototype 10 report](../MyProject/Saved/IslandStyle/Prototype10/REPORT.md).

Island Style Prototype 11 adds reusable, data-driven fish
with schooling, boat avoidance and occasional hunting to a
copy of Prototype 10 under `/Game/IslandStyle/Prototype11/`.
A biome system and other island populations remain future
work. It is not promoted. See
[the Prototype 11 report](../MyProject/Saved/IslandStyle/Prototype11/REPORT.md).

Island Style Prototype 12 improves underwater colour and
visibility through the native water surface in a copy of
Prototype 11 under `/Game/IslandStyle/Prototype12/`.
Isolated material instances raise red absorption distance.
Waves, queries and buoyancy stay native. It is not promoted.
See
[the Prototype 12 report](../MyProject/Saved/IslandStyle/Prototype12/REPORT.md).

Island Style Prototype 12.1 reduces underwater refraction
distortion on a copy of Prototype 12 under
`/Game/IslandStyle/Prototype12_1/`. Isolated material
instances keep Readable absorption and lower Pixel Normal
Offset refraction. Waves, queries and buoyancy stay native.
It is not promoted. See
[the Prototype 12.1 report](../MyProject/Saved/IslandStyle/Prototype12_1/REPORT.md).

Island Style Prototype 12.2 investigates the sailing-camera
surface pattern and coral palette on a copy of Prototype 12.1
under `/Game/IslandStyle/Prototype12_2/`. Isolated water
instances keep ClearRead absorption and refraction. Isolated
coral instances soften pink and orange without changing water
absorption. Waves, queries and buoyancy stay native. It is
not promoted. See
[the Prototype 12.2 report](../MyProject/Saved/IslandStyle/Prototype12_2/REPORT.md).

Island Style Prototype 12.3 adds an interactive viewer on a
copy of Prototype 12.2 under
`/Game/IslandStyle/Prototype12_3/`. Play switches ClearRead,
NearBalanced and LayerAlt, Original / Refined / Organic
coral, and the existing review cameras without saving those
assignments. Organic is an isolated quieter coral palette.
It is not promoted. See
[the Prototype 12.3 report](../MyProject/Saved/IslandStyle/Prototype12_3/REPORT.md).

The approved reef baseline after that review is NearBalanced
+ Organic. The alternatives stay available on the 12.3 viewer.

Island Style Prototype 12.4 investigates the remaining
diagonal surface pattern on a copy of Prototype 12.3 under
`/Game/IslandStyle/Prototype12_4/`. Isolated graph and
instance variants start from NearBalanced + Organic. The
native four-way `WaterTextureWaves` lattice remains the
source. No look is promoted. See
[the Prototype 12.4 report](../MyProject/Saved/IslandStyle/Prototype12_4/REPORT.md).

Island Style Prototype 13 investigates ground and shore
coherence on a copy of Prototype 12.4 under
`/Game/IslandStyle/Prototype13/`. Isolated ground materials
test tiling, colour variation, blending and seabed sediment.
NearBalanced water, Organic coral, fish, Tern and vegetation
stay unchanged. No look is promoted. See
[the Prototype 13 report](../MyProject/Saved/IslandStyle/Prototype13/REPORT.md).

Island Style Prototype 13.1 refines the Prototype 13 Combined
ground look and compares a restrained foreground-rock
arrangement on a copy of Prototype 13 under
`/Game/IslandStyle/Prototype13_1/`. Isolated scalars recover
close grain. Three existing mid-water rocks are hidden only
on the comparison map. NearBalanced water, Organic coral,
fish, Tern and vegetation stay unchanged. No look is
promoted. See
[the Prototype 13.1 report](../MyProject/Saved/IslandStyle/Prototype13_1/REPORT.md).

Island Style Prototype 13.2 selects a hybrid of Prototype 13
Combined and Prototype 13.1 Refined on a copy of Prototype 13
under `/Game/IslandStyle/Prototype13_2/`. The investigation
starts from verified `MI_Ground13_Combined`. Hybrid keeps
Combined seabed values and applies Refined grain per surface.
Rock comparisons keep the original arrangement available.
NearBalanced water, Organic coral, fish, Tern and vegetation
stay unchanged. No look is promoted. See
[the Prototype 13.2 report](../MyProject/Saved/IslandStyle/Prototype13_2/REPORT.md).

Island Style Prototype 14 adds the first land-wildlife
foundation on a copy of Prototype 13.2 under
`/Game/IslandStyle/Prototype14/`. Seventeen beach crabs
wander, forage, retreat and shelter on Hybrid ground.
The runtime reuses the AquaticLife population pattern and
adds a land walk grid, rock shelters and a development
disturbance source. NearBalanced water, Organic coral,
fish, Tern and vegetation stay unchanged. Nothing is
promoted. See
[the Prototype 14 report](../MyProject/Saved/IslandStyle/Prototype14/REPORT.md).

Island Style Prototype 14.1 investigates why editor Play
showed an empty beach. The open editor had started before
`LandWildlife` existed, so the manager class did not load
and a later map save stripped the manager. After restoring
that actor and retargeting the close review camera, crabs
are visible on the beach. Restart the editor before
reviewing `L_WildlifeLab`. Nothing is promoted. See
[the Prototype 14.1 report](../MyProject/Saved/IslandStyle/Prototype14_1/REPORT.md).

Island Style Prototype 14.2 copies that lab to
`/Game/IslandStyle/Prototype14_2/` and adds subtle recycled
crab footprints plus a quieter gameplay presentation.
NearBalanced water, Organic coral, fish, Tern and vegetation
stay unchanged. Nothing is promoted. See
[the Prototype 14.2 report](../MyProject/Saved/IslandStyle/Prototype14_2/REPORT.md).

Island Style Prototype 14.3 copies the 14.2 lab to
`/Game/IslandStyle/Prototype14_3/`. Footprint pairs are
validated together, and nearby crabs gently steer apart.
NearBalanced water, Organic coral, fish, Tern and vegetation
stay unchanged. Nothing is promoted. See
[the Prototype 14.3 report](../MyProject/Saved/IslandStyle/Prototype14_3/REPORT.md).

Island Style Prototype 14.4 copies the 14.3 lab to
`/Game/IslandStyle/Prototype14_4/`. Footprints follow the
walking-leg gait, and nearby crabs keep a short personal
space without losing shelter gathering.
NearBalanced water, Organic coral, fish, Tern and vegetation
stay unchanged. Nothing is promoted. See
[the Prototype 14.4 report](../MyProject/Saved/IslandStyle/Prototype14_4/REPORT.md).

A visual clarity investigation then compared Sheltered Isle
rendering on that same lab. Native 100% screen percentage
recovered foliage clarity while keeping TSR. A follow-up
experiment now sets project `r.ScreenPercentage=100`. Runtime
Play and `-game` both rendered at native resolution with TSR.
This is not yet a final production-wide visual decision. See
[the visual clarity report](../MyProject/Saved/IslandStyle/VisualClarity/REPORT.md)
and
[the Native 100% experiment](../MyProject/Saved/IslandStyle/VisualClarity/Native100/REPORT.md).

Environment kit, destination recipes, placement rules and
cost notes from the earlier roadmap remain proposals. They
are not implemented systems.

## D. Boat factory — prototype and future milestone

[Tern](../MyProject/Tools/BoatFactory/README.md) is a first editor-time
prototype, separate from WaterLab. It bakes one hull family with
adjustable length, beam and depth, a fixed interior, separate oars
and simple collision. A native lake drop test demonstrated flotation.
The oars are not animated and do not propel the boat.

Intended capabilities of the future production factory:

- Configurable hulls and decks.
- Reusable structural components.
- Masts, sails, rigging and rudders.
- Oars and other propulsion configurations.
- Component-specific visual damage states.
- Modular weapons and attachments.
- Boat-specific wake behaviour based on vessel size,
  propulsion, speed and manoeuvres.

Prefer an editor-time production pipeline that generates
reusable Unreal assets. Runtime systems remain responsible
for actual boat behaviour.

Tern demonstrates Python and Geometry Script for baking assets,
not a final production architecture. Decide how to combine authored
parts, vary layouts, support boarding and tune loaded hulls before
generalising. Neither `coast.boat()` nor `BP_NativeTestBoat` is
the factory.

An isolated 2026-12-28 dry-interior prototype under
`/Game/BoatFactory/TernDryInterior/` kept the Tern cockpit
visually dry with a hull-shaped custom-stencil mask and
duplicated lake materials. An opaque liner was not sufficient.
Native buoyancy stayed on the Depth500 baseline. The clip
needs `r.CustomDepth 3` so Custom Stencil is cleared and
written. A 2026-12-29 map-local setup actor now enables that
mode on `L_DryInterior_Stencil` and `L_WaterLook_DryTuned`
without changing `DefaultEngine.ini`. The prototype was not
promoted. See
[the dry-interior report](../MyProject/Saved/BoatFactory/TernDryInterior/REPORT.md)
and
[the stencil setup report](../MyProject/Saved/BoatFactory/TernWaterLook/StencilSetup01/REPORT.md).

Expanded vessel types, propulsion, damage and wakes follow
the factory. Crew and character systems come later.

## E. Working method

1. Read this file, the engineering notes and the WaterLab
   README. Inspect actual package paths before editing.
2. Give experiments a fresh `/Game/` root. Do not resave
   protected maps.
3. Keep v07Terrain as the preferred visual reference unless
   a reviewed decision changes that.
4. Treat native Water maps as isolated experiments until a
   promotion decision.
5. Update notes for facts, the README for commands, and this
   roadmap for decisions and status.
6. Report failures and untested targets explicitly.

## F. Delivery sequence

1. **Water and buoyancy foundations.** Current. v07Terrain
   remains the visual reference. Native Water v08.6–v08.8
   remain isolated investigations.
   An isolated 2026-12-28 prototype showed that one native lake
   can vary Gerstner amplitude smoothly across space for both
   rendering and game-thread buoyancy. It is not a production
   decision. See
   [the ramp report](../MyProject/Saved/RegionalWaterRamp/REPORT.md).
2. **Archipelago and environment foundations.** Proposed.
   Isolated Archipelago Prototypes 01–02 and Island Style
   Prototypes 01–14 exist for visual review. They are not a
   production decision. The preferred reef baseline is
   NearBalanced + Organic. Prototype 12.4 is an isolated
   surface-pattern investigation. Prototype 13 is an isolated
   ground and shore investigation. Prototype 13.1 is an
   isolated Combined-ground refinement. Prototype 13.2 is an
   isolated hybrid ground and rock-composition review.
   Prototype 14 is an isolated beach-crab and land-wildlife
   foundation. Prototype 14.1 is an isolated crab-visibility
   investigation on that lab map. Prototype 14.2 is an
   isolated crab-presentation and footprint investigation.
   Prototype 14.3 is an isolated footprint-pairing and
   crab-separation investigation. Prototype 14.4 is an
   isolated anatomical-track and crab-separation
   investigation.
   The next proposed playable environment is River
   Archipelago Prototype 01: one small navigable river
   reach. Review that scope before building.
3. **Reusable boat factory.** Tern prototyped; production milestone still ahead.
4. **Expanded vessel types, propulsion, damage and wake
   systems.** Proposed, after the factory.
5. **Crew and character systems.** Later.

Stop at each gate for review. Do not mark proposed features
as implemented.
