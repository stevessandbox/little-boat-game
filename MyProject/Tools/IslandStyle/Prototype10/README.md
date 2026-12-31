# Island Style Prototype 10: reef composition

Builds `/Game/IslandStyle/Prototype10/L_ShelteredIsle_ReefComposition` from a copy of Prototype 09 and replaces only the underwater foliage. Meshes, materials and bubble effects are used directly from `/Game/IslandStyle/Prototype09/`. Output goes to `Saved/IslandStyle/Prototype10/`, and the tools read the saved Prototype 09 sources.

## Rebuild

```powershell
python -B layout_reef10.py
python -B measure_reef10.py
.\run_reef10.ps1 -Mode Build            # replaces /Game/IslandStyle/Prototype10
.\run_reef10.ps1 -Mode Before
.\run_reef10.ps1 -Mode After            # add -Views 04_CoralGardenAbove,12_TidePool for a subset
python -B make_comparisons10.py
```

Review cameras are in the outliner under `Underwater/CompositionCameras`.

## Organic growth on other terrain

`reef_growth.py` extends `Seabed` from Prototype 09 and works with any terrain.

```python
B = Reef(terrain, kit, samples, seed=1)
B.add_rock(world_triangles, owner=0)
B.close()
B.prepare()                              # call once after adding rocks
P = Patch(B, x, y, length=14, width=4)   # wandering, branching region
for px, py, density in P.sample(20):
    B.knot("SM_Coral_Tubes", px, py, 5, 0.6, (0.7, 1.8), "Rose", space=(0.4, 0.8), lean=0.15)
sites = B.rock_sites(0)                  # points at the base, in hollows and on top
```

- `Patch.sample(n, lo, hi)` picks points by density. Use low values for stragglers at the edge.
- `knot` grows a colony outward from earlier members. `space` below about 0.7 lets crowns overlap while bases stay apart.
- `place` adds `stretch` for separate height scaling and `lean` for tilt. Output rows carry a separate Z scale in the eleventh column.
- `block` reserves space that overlap settings cannot enter.

`layout_reef10.py` holds the recipes for this island: `bommie` (large formations with smaller coral), `carpet` (dense small coral), `thicket` (one or two branching species), `grove`, `meadow` and `anchor` (growth on one flank of a rock). `ROCK_PLAN` sets each rock to bare, light, medium or rich, and `OPEN` lists areas kept clear.
