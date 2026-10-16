# Checkpoint 4: cure spawn and geometry traced

Spawn path: `InitBuildingDelayShow` → `_DoBuildingDelayShow` (or the 80-unit enemy-hero trigger) → `_TowerCureCreate` → `CreateServerUnit(4999, faction, tower - (cos o, sin o)*20, o)`, which calls `unitInitForMapper`.

The AddBuilding dict is: radius 0.0, model_radius 7.0, sight 70, class 10/11, circle, tile 0.

On the native side, the binding maps the dict keys to info[0..]; `info[3]` (radius) becomes the constructor gate `this+0x30`:
- cells are added only if radius > 0;
- push-out runs only if radius ≥ 2.

Probe results for all six cures:
- add True, duplicate add False;
- registered with r=0.0 at the computed position;
- 0 cells changed in factions 1/2 and layers 0/3, both windowed and full-map.

A radius-2 positive control changed cells. `building_lifecycle.tower_cure_positions` reproduces the placements exactly. See runtime_spawn_contract.md and geometry_validation.json.
