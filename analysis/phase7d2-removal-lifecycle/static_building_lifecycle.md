# Static building lifecycle (Checkpoint 2)

Sources:
- recovered and normalized Python: `unit_comp.py`, `unit_system.py`, `building_system.py`,
  `unit_notify.py` (active archive), `unit_visual.py`
- installed `MapUnitProto`
- the 42-placement catalog: `phase7c9-collision-replication/mapper_buildings.json`
- ARM64 native: see [native_remove_callgraph.md](native_remove_callgraph.md)

## Common lifecycle for every catalogued building

| Stage | Server (core, `IS_SERVER`) | Receiving client | Mapper effect |
|---|---|---|---|
| Construction | `BuildingSystem.CreateBuildings` → `CreateServerUnit` → `unitInitForMapper` | `NotifyCreateUnit` (245) → same `unitInitForMapper` | `AddBuilding`: circle cells iff radius > 0, class 10/11, or 12/13 for doors |
| Death | `KillUnit` → `unitDie`, `ForceStopMove`, `_DeathLogic` (`BuildingSystem.OnBuildingDie`) → `_DeathRemove` | — | — |
| Release | `_DeathRemove` → `unitReleaseForMapper` (same tick as death) | `NotifyUnitDie.PostNotify` → `unitReleaseForMapper` | `SetDisableQuery(True)` (native no-op on buildings) and `SetSightRange(0,0)`: sight-only |
| Notification | `NotifyAll('NotifyUnitDie', …)`, then after `yield 1` `NotifyDelUnit` (or `NotifyDelayDelUnit`) | `RunNotify`: death display, rubble, UI | none |
| Deletion | `UnitManager.DelUnit` → `Release_Unit` (components only) | `DelUnit` + `clogic.unit_mgr.del_unit` | none: the native Building object stays |
| Match end | env release → `mapper.Terminate()` | `PreRelease_VisualEnv` → `mapper.Terminate()` | BuildingManager deleted: **every** footprint is removed at once |

`SetDisableQuery` sets unit-tree query flag `0x200` (`0xa15a30 → 0xa27270 → 0xa6afa4`)
only for ids in the mapper *unit* map. Final-review correction: `0xa27270` has no
BuildingManager fallback, so on a building it is a native no-op and returns False (the
probe recorded `disable_return: false` for all six cures). `SetSightRange(0,0)` (`0xa26b00`)
does fall back to the BuildingManager and removes vision only. Neither is collision removal.

## Per subtype

| Subtype | Catalog units | Shape | Death and release behaviour | Rubble / visual | Collision |
|---|---|---|---|---|---|
| 61 base | 4054, 4062 | circle r32, class 10/11 | Killable. Release is sight-only. Base death ends the match (`combat_system.OnKillUnit`). | `PlayUnitDeathVisual` returns early for the base | **PERSISTS DURING NORMAL PLAY**; removed only at teardown |
| 631/632/633 towers | 4051–4053, 4059–4061, 4063–4074 | circles r2/4/6 | Killable. `OnBuildingDie` drops the tower spell and triggers; tier 1 also clears its tower cure (below). Release is sight-only. | Pedestal die animation, colour change, `tower_damage_model` 46 rubble added at the model transform | **PERSISTS DURING NORMAL PLAY**; removed only at teardown |
| 64 well | 4075, 4076 | r0 | No cells are ever constructed. | — | No footprint (r0); sight object until teardown |
| 65 door | 4077 ×2 (fountain doors) | circle r60, door class 12/13 | `CreateBuildingImpl` gives `NO_SELECT_INVINCIBLE` and returns early; not killed in normal play | — | **PERSISTS**; removed only at teardown |
| 66 flag (tower pedestal) | 4301–4320 | circle r3 (proto default) | Not killed; only plays a die animation when its tower dies | Pedestal die animation | **PERSISTS**; removed only at teardown |

**Classification:** every catalogued footprint is *COLLISION PERSISTS DURING NORMAL PLAY*.
Removal happens only at match teardown, as part of global cleanup.

No catalogued building ever reaches `RemoveBuilding`. Its subtype is not in
`{68, 35, 74, 73}`, and no native-only gameplay caller exists.

The native destructor does reverse a footprint's cells, but it runs for catalogued
buildings only when `Terminate` or the BattleField destructor deletes the BuildingManager.

## The one real runtime add/remove in this map: tower cures

`BuildingSystem.InitBuildingDelayShow` is called from `CreateBuildings`. Six tier-1 towers
in this catalog have `delay_show_time`:
- 23, 24, 30 and 31 have 13 s;
- 37 and 38 have 10 s.

When each timer elapses, or earlier if an enemy hero enters `delay_show_distance` 800 yd
× 0.1 = 80 units, `_TowerCureCreate` spawns unit **4999** (`MAP_CURE` 73, radius 0.0,
model_radius 7.0, sight 70). It is placed 20 units behind the tower and registered with
`AddBuilding`.

When that tier-1 tower dies, `ClearTowerCure` kills the cure. That reaches
`unitReleaseForMapper → RemoveBuilding`, a genuine gameplay RemoveBuilding. Native radius
gating makes it **collision-neutral**: zero cells and no push-out. The native probe proved
this in both factions and both layers; see
[runtime_spawn_contract.md](runtime_spawn_contract.md) and
[runtime_remove_contract.md](runtime_remove_contract.md).

## Implication for the next phase

Tower destruction is **not** a collision-removal problem. A future tower-death
implementation must leave the 42 footprints in place. It zeroes sight (no mapper query state; dead-building targetability is
Python/unit state), shows rubble, and removes the unit from the unit lists. The dev remove/restore of
building 27 in 7D-1 remains a mechanism proof only. `server/combat_gateway/building_lifecycle.py`
encodes this contract, and `test_phase7d2_lifecycle.py` pins it.
