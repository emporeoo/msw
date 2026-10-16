# Runtime spawn contract: tower cure 4999 (Checkpoint 4)

All of this is CONFIRMED from recovered source, installed protos and the ARM64 probe,
unless marked otherwise.

## Trigger and identity

- **Owner.** `BuildingSystem.CreateBuildings` (server core) calls `InitBuildingDelayShow`
  after creating the 42 buildings. For every building whose map placement has
  `delay_show_time`, it schedules `_DoBuildingDelayShow`, adds a unit trigger at
  `delay_show_distance × YARD_TO_METER` (800 × 0.1 = 80 units), and broadcasts
  `NotifyBuildingStartDelayShow` (350). The current server already sends 350.
- **Spawn point.** When the timer elapses, or when a hero of another faction enters the
  trigger, `NotifyBuildingStopDelayShow` (351) goes out and `_TowerCureCreate(guid)` runs.
  It returns unless the building is `BUILDING_TOWER_1` (631), and is deduplicated per
  tower by `tower_cure_dict`.
- **In this catalog**, six tier-1 towers qualify:

| Tower id | Unit | Faction | Delay | Cure position (x, z) |
|---|---|---|---|---|
| 23 | 4063 | 1 | 13 s | (-469.14, 225.56) |
| 24 | 4066 | 2 | 13 s | (-225.56, 469.14) |
| 30 | 4069 | 1 | 13 s | (225.56, -469.14) |
| 31 | 4072 | 2 | 13 s | (469.14, -225.56) |
| 37 | 4051 | 1 | 10 s | (-125.14, -95.14) |
| 38 | 4059 | 2 | 10 s | (125.14, 95.14) |

- **Creation.** `CreateTowerCure` calls `CreateServerUnit(4999, tower.faction, x, z,
  tower.orientation)`, which allocates a GUID from `core_env.guid_mgr.NewGuid()` and goes
  through `CreateBaseUnit → unitInitForMapper`. Clients receive the generic
  `NotifyCreateUnit` (245) and run the same `unitInitForMapper` locally.
- **Placement.** `position = tower.position − tower.direction × 20`, where core
  `direction = (cos o, 0, sin o)` and `o` is the tower's mapper orientation
  (`−radians(facing)`). The facing is the tower's own.

## Geometry (proto 4999)

`unit_type` 6 (BUILDING), `sub_type` 73, `radius` 0.0, `model_radius` 7.0, `sight` 70.
There is no `radius2`, so the shape is a circle. Model 23 is set invisible to the enemy
faction on the client (`unit_visual` invisible flag 32).

## Exact AddBuilding dict (from `unitInitForMapper`, server side)

```
{'id': guid, 'faction': f, 'x': x, 'z': z, 'radius': 0.0, 'sight_day': 70, 'sight_night': 70,
 'model_radius': 7.0, 'o': o, 'obstacle_class': 10 if f == 1 else 11,
 'shape': SHAPE_CIRCLE, 'unobstructed_sight': False, 'tile_id': 0}
```

## Native registration (ARM64)

The binding `0xa129b4` parses the dict keys into `info[0]=id, [1]=x, [2]=z, [3]=radius,
[4]=radius2, …`. It then calls slot +0x40 → `0xa37580`. A duplicate id logs
`"id = %d already exist"` and returns False. Otherwise it constructs a new 0xa0-byte
`game::Building` with `0xa367bc`:

- `this+0x30 = radius`.
- Circle cells via `0xa54e08`, or two OBB triangles via `0xa5f7d0`, are added **only if
  `0 < radius`**.
- Push-out `0xa6b7cc` acts **only if `radius >= 2.0`**.
- Spatial registration via `0xa376f8`; the object is inserted into the BuildingManager
  map.

**Probe result** (6/6 cures, [native_lifecycle_validation.json](native_lifecycle_validation.json)):
- `AddBuilding` returned True.
- A duplicate add returned False.
- `GetCurrentPositionInfo` shows the object registered.
- **0 cells changed** in factions 1/2 and layers 0/3, both in an 80-unit window around
  each cure and on the full map with all six present.
- A radius-2 positive control at the same position did change cells, and its removal
  restored the mask.

There is no runtime footprint mutation: no source path changes a building's radius
after creation.

## Server-side reconstruction

`server/combat_gateway/building_lifecycle.py::tower_cure_positions` reproduces the six
placements exactly, matching the probe inputs; a test pins this.

The server does **not** spawn cure entities yet. That is a gameplay-entity feature
(healing device, 245/362 notifications), not a collision feature, because the object has
no footprint. The bounded dynamic registry correctly refuses unknown placements, and is
never asked to model a cure.
