# Phase 7D-2 review package

## Exact outcome

**Success A: static persistence.** Every catalogued tower, base, door, flag and well
footprint persists through death or release. Only `mapper.Terminate` (match teardown)
removes it.

The one authentic runtime add/remove lifecycle in this map, the tower cure 4999
(`MAP_CURE` 73), is fully traced and **collision-neutral**.

There is no collision-changing runtime lifecycle without hero skills, so Outcome B is a
documented boundary, not a claim.

## ARM64 provenance

- Installed arm64-v8a `libclient.so`
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f` (3.23.0 / 164),
  freshly re-hashed on the device in the probe backup.
- Read-only headless `arm64-final:/arm64-mapped.bin`, AARCH64:LE:64:v8A, image
  `cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`.
- Every export script refuses any other program.
- The interactive Ghidra MCP had the **ARMv7** library open (`08cbbe40…`). It was not
  used.

[arm64_remove_target.json](arm64_remove_target.json)

## All remove-path callers

| Callee | Callers |
|---|---|
| `0xa6fc20` ManagerBase remove | `0xa26348` (RemoveBuilding / BuildingManager), `0xa262f8` (RemoveTree), `0xa26204` (RemoveBullet). All are vtable tail calls reached only from bindings. |
| slot +0x80 on mapper | `0xa145e0` (RemoveBuilding binding) only. 201 functions load the singleton, all bindings. The only other +0x80 blr in range (`0xa01338`) is a render loop. |
| Building deleting dtor `0xa36c60` | via `0xa6fc20` obj->vfunc[+8] or BuildingManager dtor `0xa374d4` |
| BuildingManager deleting dtor `0xa3755c` | Terminate cleanup `0xa258e0` only (binding `0xa21ee8`, BattleField dtor `0xa25b1c`) |
| circle remove `0xa55234` | Building dtor `0xa36be8`; StaticObstacles dtor `0xa4df38`; Tree dtor `0xa65208` |
| Python `RemoveBuilding` | `unitReleaseForMapper` only (68/35/74/73) |

[native_remove_callgraph.md](native_remove_callgraph.md),
[native_callers.json](native_callers.json)

## Do towers or bases ever remove collision?

**No** (CONFIRMED). Release calls `SetDisableQuery` and `SetSightRange(0,0)` only, on the
server and in the client's 248 PostNotify mirror. Natively, `SetDisableQuery` is a no-op on
buildings (unit-map lookup only), so only sight changes (FINAL_REVIEW.md). Rubble is added. List removal never
touches the mapper. Base death triggers game over.

[static_building_lifecycle.md](static_building_lifecycle.md)

## Chosen removable subtype

`MAP_CURE` 73 / unit 4999: radius 0.0, model_radius 7, sight 70, circle, class 10/11.

| Subtype | Reason not chosen |
|---|---|
| 68 | Hero-skill summons only |
| 35 | Absent from data |
| 74 | Mapper-ignored |

[runtime_subtype_selection.md](runtime_subtype_selection.md)

## Spawn / add / remove order

1. **Delay-show.** `CreateBuildings` → `InitBuildingDelayShow` → (10/13 s, or an
   80-unit enemy-hero trigger) → 351 → `_TowerCureCreate` (tier-1 only, deduplicated)
   → `CreateServerUnit(4999, f, tower − (cos o, sin o)·20, o)` → `unitInitForMapper` →
   `AddBuilding`. Clients receive 245 and run the same.
2. **Tower death.** `KillUnit(tower)` → `OnBuildingDie` → `ClearTowerCure` → nested
   `KillUnit(cure)` → `_DeathRemove` → SetDisableQuery, SetSightRange,
   **RemoveBuilding**.
3. **Broadcasts.** 248(cure) → 362 → tower release (sight-only; `SetDisableQuery` is a native no-op on buildings) → 248(tower) → next
   tick 249 ×2. Clients mirror via 248 PostNotify. There is no dedicated packet, and no
   `InitUnitTrace`.

[runtime_spawn_contract.md](runtime_spawn_contract.md),
[runtime_remove_contract.md](runtime_remove_contract.md),
[replication_order.md](replication_order.md)

## Geometry, radius and OBB findings

- The binding maps `info[3]` = `radius` to the constructor gate `this+0x30`.
- Cells (circle `0xa54e08`, or two OBB triangles `0xa5f7d0`) are added and reversed
  **only if radius > 0**.
- Push-out `0xa6b7cc` applies **only if radius ≥ 2**.
- Cure: 0 cells (probe, 6/6 cures, both factions and layers, full map). A radius-2
  control changed cells.
- Summon doors 68 are OBB (r5/r2 19.5 and r4/r2 35). Not differentially tested.

[geometry_validation.json](geometry_validation.json)

## Path-reset findings

- Native removal and add never reach the per-unit reset `0xa6be78`; its only reference
  is `InitUnitTrace`.
- Removal ends target-bound movement (reason 103) and notifies bind/lock movement
  objects.
- New native cases without trace reset: 64 cases / 4,920 + 600 positions.
  - The server **without** reset is exact on all 56 moving and observer cases.
  - The current server (resets all movers on revision) mismatches 22 of them.
  - Stopped-unit restore differs only in frames 5–14 (eager vs lazy push-out, same cell).
- Native observers are unaffected.

[trace_invalidation.md](trace_invalidation.md)

## Server/native deviations

| Id | Deviation | Reachable in authentic play? | Status |
|---|---|---|---|
| D1 | Server resets every mover's trace on any revision; native keeps traces | No (dev mutation only) | Recorded; server unchanged |
| D2 | Server corrects a stopped unit lazily; native pushes out at add (r ≥ 2) | No | Recorded |
| D3 | Target-bound movement end and bind/lock notification on removal | No server target movement | Recorded |
| D4 | Server does not spawn tower cures (no delay-show timers) | Yes (entity, not collision) | Next milestone |

## One / two-client evidence

**None by design.** No authentic collision-changing object can be exercised without
broad combat. 0 online attempts, 1 native probe launch. See
[attempts.json](attempts.json) and [checkpoints/08-live-proof.md](checkpoints/08-live-proof.md).

## CONFIRMED / INFERRED / UNKNOWN

**CONFIRMED**
- The native caller set and both deletion routes.
- Static persistence for the catalog.
- The release semantics, server and client.
- The cure data and placement.
- The cure is native collision-neutral, with duplicate/repeat returns.
- No native trace reset on mutation.
- The radius gates.
- The D1/D2 measurements.

**INFERRED**
- That no *virtual* call outside the two analysed managers ever invokes a Building's
  `[vt+8]`. Buildings are created only in `0xa37580`, stored only in the BuildingManager
  map, and the singleton is binding-only. An exhaustive points-to analysis was not
  performed.
- That base death ends the match before any further building lifecycle matters. This is
  source-backed, but not exercised.

**UNKNOWN**
- Original dedicated-server behaviour (RUN_ENV_SERVER client native only).
- Reconnect re-registration of dead-tower footprints.
- The spawn flow and OBB parity of hero-skill summon doors 68.

## Tests

343 run: 342 pass + 1 intentional expected failure. 223 combat, 101 dev, 19 PostgreSQL.
11 new tests. All pinned 7C-9 (29), 7C-8 (22) and 7D-1 closure (36) sources are
unchanged. [tests.json](tests.json)

## Unresolved risks

See [unresolved.md](unresolved.md):
- summon doors 68;
- D1–D3 before any authentic mutation;
- cure entity spawn;
- reconnect rebuild;
- process-scoped registry;
- N1.

## Gates

| Gate | Status |
|---|---|
| F1 | Connected-peer fix holds; N1 early-disconnect expected failure kept (not on the 7D-2 path) |
| F2 | Coordinator send-lock gate unchanged; no new lock introduced |
| F4 | Duplicate hero pick gate unchanged |
| UDP/KCP | Unchanged; movement stays TCP |

## Questions a reviewer should challenge

1. Can any C++ path free a `game::Building` through a generic `IObject*` container other
   than BuildingManager (for example a tile, AOI or sight structure)? This package relies
   on single construction site `0xa375e8`, single ownership, and the deleters found.
2. The cure placement uses the core `direction = (cos o, sin o)`. Is the visual-side
   `rotation_matrix.forward` ever used for the cure on the server? (`CreateTowerCure` runs
   in core, and native `GetCurrentPositionInfo` confirmed the tower `o`.)
3. Is `practice1` / newbie behaviour (base death does not end the game for F2) relevant
   to any mode that would then expose base removal? (It still calls no RemoveBuilding.)
4. Should D1 be aligned now, even though only dev mutation reaches it? Doing so would
   change accepted 7D-1 server semantics and pinned tests.
5. Is the RUN_ENV_SERVER client native a faithful stand-in for dedicated-server mapper
   lifecycle? Unchanged from 7C-9 and 7D-1.
