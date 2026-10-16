# Runtime remove contract: tower cure 4999 (Checkpoint 5)

## Triggering event

A cure dies only when its tier-1 tower dies:
`BuildingSystem.OnBuildingDie → ClearTowerCure(tower_guid) → KillUnit(tower, cure)`,
followed by `Action_RemoveTowerCureUnit`. The map-cure passive (`map_cure_passive.py`)
only shows or hides the cure cooldown UI. No other source path kills a cure.

## Exact order (server core, one tick)

Tower `KillUnit(attacker, tower)`:

1. `unitDie`, `ForceStopMove`, then `_DeathRecord`.
2. `_DeathLogic` → `BuildingSystem.OnBuildingDie(tower)` → `ClearTowerCure`. This runs
   **nested** `KillUnit(tower, cure)`, which executes synchronously up to its `yield 1`:
   1. cure `unitDie`, `ForceStopMove`, `_DeathLogic` (no building-system effect for 73);
   2. **cure `_DeathRemove` → `unitReleaseForMapper`:**
      - `SetDisableQuery(cure, True)`
      - `SetSightRange(cure, 0, 0)`
      - **`RemoveBuilding(cure)`** → native `0xa6fc20`: Unregister (`0xa3785c`: per-unit
        notifications, spatial unlink, sight/AOI), then the deleting destructor. Because
        radius is 0, **no cells are reversed**.
   3. `NotifyAll('NotifyUnitDie' 248, tower, cure, …)`.
3. `Action_RemoveTowerCureUnit` → `NotifyAll('NotifyShowTowerCureCd' 362, [cure], False, True)`.
4. Tower `_DeathInfoRemain` (records the ruined tower), then tower `_DeathRemove`
   (`SetDisableQuery` and `SetSightRange` only, i.e. sight-only at the mapper because
   `SetDisableQuery` is a native no-op on buildings; **no RemoveBuilding**).
5. `NotifyAll('NotifyUnitDie' 248, attacker, tower, …)`.
6. On the next tick, each coroutine resumes after `yield 1` and sends `NotifyDelUnit` 249
   (cure, then tower), because `delay_del_time` is -1.

On a receiving client, `NotifyUnitDie.PostNotify` runs `unitReleaseForMapper` before
`RunNotify`:
- for the cure, it calls the local `RemoveBuilding`, then `DestroyUnitModel(cache)` and
  `Release_Unit`;
- for the tower, it zeroes sight (its `SetDisableQuery` call is a native no-op), then plays the death visual and adds
  rubble.

`NotifyDelUnit` then removes the unit from the unit lists. It never touches the mapper.

## Answers

| Question | Answer |
|---|---|
| Collision disappears before, during or after the visual? | No collision changes at all: cure radius is 0. The mapper object is removed in the same tick as death, before the 248 broadcast. |
| Immediate or delayed? | Immediate (`_DeathRemove`), not delayed-delete. `DelayDelUnit` only delays list removal and the model. |
| Server-authoritative? | Yes. Death comes from server `KillUnit`. Under `IS_SYNC` the client's own `KillUnit` logs "this should not be called". |
| Reliable notification? | `NotifyUnitDie` 248 on the reliable gate channel (TCP in this project). There is no dedicated remove-obstacle packet. |
| Implicit local mirror? | Yes. Each client runs the same `unitReleaseForMapper` from 248 `PostNotify`, so the mapper state is mirrored without extra data. |
| Duplicate remove? | Native returns False on a repeated `RemoveBuilding` (probe 6/6). Python `is_dead` and `KillUnit` guards prevent re-entry. |
| `InitUnitTrace` follows? | **No.** No source caller follows a release with `InitUnitTrace`, and native removal never reaches the per-unit reset. See [trace_invalidation.md](trace_invalidation.md). |

## Probe evidence

For each cure:
- before removal, native `GetCurrentPositionInfo(cure)` reported `{x, z, r: 0.0, o}` at
  the computed position;
- `SetDisableQuery` returned False and `SetSightRange` returned True (0 cells);
- `RemoveBuilding` returned True with 0 cells changed;
- `GetCurrentPositionInfo` afterwards returned None;
- a repeated `RemoveBuilding` returned False.

The same query on each parent tower returned its `r` 6.0 and the `o` used for placement.
The nested `KillUnit` coroutine runs its first segment synchronously: `yield_mgr.Yield`
→ `YieldFunction` → `RunGenerator`.

With all six added and then removed, there were 0 changed cells on the full map in
every faction and layer.
