# Trace / path invalidation (Checkpoint 6)

## Source

No source path follows a building release with `InitUnitTrace`. The four Python
`InitUnitTrace` callers are all movement or teleport related:
- `move_system.py:435` (server drive-move: joystick direction change)
- `visual_notify.py:295`
- `move_action.py:21`
- `move_action.py:1037`

`unitReleaseForMapper` and `unitInitForMapper` never call it.

## Native (ARM64, CONFIRMED)

- `InitUnitTrace` binding `0xa17d40` → slot +0x210 `0xa28e7c`. It finds the unit by id in
  `mapper+0x10` and tail-calls `0xa6be78(unit)`. That sets `unit+0x128 = -10000.0f` and
  clears the cached trace container at `unit+0x130`.
- **`0xa6be78` has exactly one reference**: that tail call at `0xa28ec8`. Neither the
  RemoveBuilding nor the AddBuilding path can reach it.
- Removal does reach `BuildingManager::Unregister` → `0xa26080`, which loops over **all
  mapper units**:
  - a unit whose movement target (`unit+0x80`) is the removed id gets
    `0xa66fbc(unit, 0x67, 0, 1)`, which **ends that movement** with reason 103;
  - every other unit gets `unit+0x120 → vfunc[+0x20](id)`, an `OnObjectRemoved`
    notification:
    - default `0xa6d680` is an empty `ret`;
    - `MovementBindUnit` `0xa6da38` ends a bind to that id;
    - `LockTargetMovement` `0xa6dfb4` freezes the last target position.
  - Neither branch is a path or trace reset.
- Add reaches push-out `0xa6b7cc` only when `radius >= 2`. Each unit whose bounding box
  overlaps the new building is relocated by `0xa6735c`. This is an eager position
  correction, not a trace reset.

## Native differential (64 cases, 4,920 mover + 600 observer positions, tolerance 0)

Every case runs on building 27 (mechanism only), with **no `InitUnitTrace` anywhere**.
Server replay modes:
- *production*: the current `StaticMapper` resets its cached trace on the next step after
  any grid revision.
- *no_reset*: cached traces survive the mutation.

| Kind | Cases | production exact | no_reset exact | Max error, production / no_reset |
|---|---:|---:|---:|---|
| mid-run remove (f20) / restore (f45) | 24 | 6 | **24** | 9.594 / **0** |
| restore while moving (f25) | 24 | 24 | **24** | 0 / 0 |
| observer walking elsewhere during mutation | 8 | 4 | **8** | 2.692 / **0** (observer alone: 9.222 / 0) |
| restore over a stopped unit (f5), move from f15 | 8 | 0 | 0 | 22.434 / 22.434, frames 5–14 only |

Other native results:
- **Native observers are unaffected**: the mutated and control runs are identical for all
  4 pairs.
- The cure lifecycle (radius 0) leaves movement through every cure position identical
  with the cure present or absent (48 cases, 1,440 positions). The server static mapper
  matches exactly.

## Classification

| Behaviour | Native | Server today | Deviation |
|---|---|---|---|
| Trace on footprint removal/add | **Kept** (no reset) | Reset for *every* mover on the next step after a revision | **D1**: production resets traces native keeps. Mismatch in 18 mid-run and 4 observer cases. Exact once the reset is skipped. |
| Observer far away | Unaffected | Its trace is reset too | Part of D1 (observer error up to 9.22) |
| Unit stopped inside a newly added footprint (r ≥ 2) | Pushed out **at AddBuilding** | Corrected lazily at its next step, to the **same cell** | **D2**: timing only. Positions differ only while the unit stays stopped (frames 5–14), and are exact from its first step. |
| Unit moving toward the removed object | Movement ended (reason 103) | Not modelled (no target-move in server) | Not reachable: joystick movement has no object target |
| Radius 0 add/remove (cure) | No cells, no push-out, no reset | Not modelled; nothing to model | None |

## Impact and decision

In normal play, no building removal or addition in this map changes collision cells:
- the catalogued footprints persist;
- cures have radius 0;
- summon doors need hero skills.

D1 and D2 are therefore reachable **only through the 7D-1 development mutation
mechanism**, not through authentic gameplay.

The accepted 7D-1 server semantics are retained unchanged. Its tests are pinned, and its
explicit-trace-reset proof was the tested boundary.

Before any future authentic collision mutation (for example skill summon doors 68) relies
on mid-run parity, the server should:
- stop resetting traces on revision;
- apply native push-out at add for radius ≥ 2;
- end target-bound movements on removal.

The no_reset replay above is the exact reference for the first change.
