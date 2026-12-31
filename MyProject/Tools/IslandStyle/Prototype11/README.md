# Island Style Prototype 11: first reef inhabitants

Builds `/Game/IslandStyle/Prototype11/L_ShelteredIsle_ReefLife` from a copy of Prototype 10 and adds fish. Open the map and press **Play** or **Simulate**. Output goes to `Saved/IslandStyle/Prototype11/`.

The runtime code is the `AquaticLife` plugin in `MyProject/Plugins/AquaticLife/`. It is enabled by default and does nothing on maps without an `AquaticLifeManager`. Assets are under `/Game/IslandStyle/Prototype11/AquaticLife/`.

## Commands

```powershell
.\run_life11.ps1 -Mode Compile          # build the plugin
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --python export_fish11.py
python -B populate11.py                 # bake the bay and write the population
.\run_life11.ps1 -Mode Build            # replaces /Game/IslandStyle/Prototype11
.\run_life11.ps1 -Mode Before
.\run_life11.ps1 -Mode After            # add -Only 04,Hunt for a subset
.\run_life11.ps1 -Mode Motion
.\run_life11.ps1 -Mode Test
.\run_life11.ps1 -Mode Perf
python -B make_review11.py
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --python encode_motion11.py
```

`Build` regenerates every asset, so edits made in the editor are lost. Keep hand-made variants outside `Prototype11` or add them to `species11.py`.

## How it fits together

| Concept | Asset | Holds |
| --- | --- | --- |
| Species | `AquaticSpecies` | Mesh, colour variants, length, tags, default profiles |
| Movement | `AquaticMovementProfile` | Speed, turning, depth preference, swimming style |
| Behaviour | `AquaticBehaviourProfile` | Curiosity, fear, sheltering, hunting, schooling |
| Habitat | `AquaticHabitatDefinition` | Preferred depth and attraction to coral, weed, rock or open water |
| Population | `AquaticPopulation` | Where and how many fish appear |
| Environment | `AquaticEnvironment` | Baked floor, coral cover and features of one area |

One `AquaticLifeManager` actor simulates and draws a population. Profiles are shared freely, and each placement can override any of the three. Distances are in centimetres.

## Adding a colour variant

1. Create a child material instance of `M_Fish`, or duplicate an existing `MI_Fish_*`.
2. Set the six colours. Markings come from `BandCount`, `BandWidth`, `BandSlant`, `StripeWidth` and `SpotAmount`, limited along the body by `MarkStart` and `MarkEnd`.
3. Add the instance to the species' `Variants`.

## Adding a species

1. Make a mesh 100 cm long, centred on the origin, with the nose toward +X. The easiest route is a new function in `fish_kit.py` added to `KIT`.
2. Create or reuse movement, behaviour and habitat profiles.
3. Create an `AquaticSpecies` data asset (Miscellaneous → Data Asset) and assign them. Set `Length` and `HalfHeight`.
4. Give it tags. A hunter chases any species whose tags match its `PreyTags`.
5. For a school, enable `bSchools` on the behaviour profile.

Meshes from other tools need this vertex data:

| Channel | Meaning |
| --- | --- |
| UV0 body | X from nose (0) to tail (1), Y from belly (0) to back (1) |
| UV0 fins | X along the fin, Y from root (0) to edge (1) |
| UV1 | X lower-jaw weight, Y pectoral flap weight |
| Vertex R | Above 0.12 marks a fin |
| Vertex G | Eye, 0.5 at the rim and 1 at the centre |
| Vertex B | Inside of the mouth |

The manager drives animation through per-instance custom data 0–4: tail phase, swing, bend, gape and gulp.

## Populating another island or a swamp

1. Create an `AquaticPopulation` and add placements. `Count` is the number of fish, or the size of one school. `Variant` -1 picks colours at random.
2. Place an `AquaticLifeManager` in the level and assign the population.
3. Optionally assign an environment. Without one, the manager samples collision under the placements when play starts. That fallback knows nothing about coral or weed, so fish neither visit nor hide there. `RunFallbackTest` checks it on the current map.

To bake a full environment, use `aquatic_env.py` and follow `populate11.py`:

```python
E = EnvBaker(x0, y0, x1, y1, cell=0.5, water=0.0)   # Unreal axes, metres
E.set_ground(ground_fn, rock_fn)
E.add("coral", x, y, base, height, radius)          # blocks swimming
E.add("weed", x, y, base, height, radius)           # soft
env.set_grid(...)                                   # see build_life11.py
```

For different water, adjust `Compensation`, `UnderwaterCompensation`, `FillAmount`, `UnderwaterFill` and `WaterLevel` on a parent material instance. Use (1, 1, 1) and 0 fill for neutral water.

## Boats

Any actor with a buoyancy component or the tag `AquaticDisturbance` scares fish while moving faster than `MinBoatSpeed`. `AddDisturbance` registers others at runtime. Tern has no propulsion. The review tools move it with `DriveActor`.

## Behaviour in brief

- Each fish, and each school as a whole, decides six times a second. School members only follow slots around a few leaders.
- Frightened fish wait a moment, then flee or hide, and settle over `CalmDownTime`.
- A hunt's outcome is rolled from `CatchChance` when it starts. The population limits how many hunts overlap and how often they occur.
- Eaten prey is invalidated at once and replaced after `RespawnDelay`.
- Groups beyond `SleepDistance` from the camera pause.
