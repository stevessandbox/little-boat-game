# Island Style Prototype 08: root integration

Builds `/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration` from a copy of Prototype 07. Only the meshes of the 11 ground-standing trees change. Output goes to `Saved/IslandStyle/Prototype08/`. The tools read the Prototype 03, 06 and 07 tools and saved sources.

## Rebuild

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
python -B diagnose_roots08.py
python -B fit_roots08.py                # or pass tree labels to try a few
& $blender --background --python export_roots08.py
python -B make_views08.py
.\run_roots08.ps1 -Mode Build           # replaces /Game/IslandStyle/Prototype08
.\run_roots08.ps1 -Mode Before
.\run_roots08.ps1 -Mode After
python -B make_comparisons08.py
```

## Growing continuous roots for any tree

`root_sculpt.py` is independent of this island. Everything is baked offline.

1. Provide `ground(x, y)` in metres, Z up. `Terrain` from Prototype 07 works, as does any function that accepts arrays.
2. Describe the trunk as a spine and radii, and provide `axis(z)`, which returns the trunk centre at height `z`. `axis(None)` returns the centre at ground level.
3. Optionally edit `FAMILIES`: Buttress, Runner, Fork and Grip. Length, radius and rise are multiples of the trunk radius.
4. Call `layout(ground, axis, trunk_radius, count, rng)`. Pass `headings` to choose directions (`spread_headings` separates crowded ones), `blocked` to stop at obstacles and `top` to limit how high roots start.
5. Call `sculpt(trunk_points, trunk_radii, roots, trunk_radius, voxel, ground, seed)`. A voxel near `trunk_radius / 14` works well. Set `rmin` in `layout` to at least one voxel.
6. Relax and decimate the result, as `export_roots08.py` does, and give it UVs inside the bark cell of the foliage atlas.

Each root starts inside the trunk, swells as it leaves, curves down onto the terrain and dives below it. Solid wood fills the space beneath each root. Roots stop short of their neighbours, and branches curve gradually away from their parent. `sculpt` joins everything with a smooth union, so trunk and roots form one closed surface.

`fit_roots08.py` applies this to the island trees. It tries several seeds per tree and keeps the cleanest layout.

## Reusable meshes

`/Game/IslandStyle/Prototype08/Roots/` holds flat-ground pieces sized for a 0.8 m trunk radius, with the origin at ground level:

- `SM_Root08_Buttress`, `_Runner`, `_Fork`, `_Grip`: single roots running along +X. Bury the stub inside a trunk.
- `SM_RootBase08_A`, `_B`, `_C`: three complete root bases that can wrap the foot of a trunk.

For a fully seamless join or uneven ground, generate the trunk and roots together with `sculpt`. The meshes in `Trees/` fit one site each.

## Material

`M_Tree08` keeps the Prototype 03 foliage shading for leaves. On bark it projects the same bark texture (`T_Bark08`) continuously, with grain running up the trunk and outward along roots and limbs. `BarkWidth`, `BarkHeight` and `TrunkReach` control scale and where the grain turns.
