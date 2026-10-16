# Phase 7D-2 report: native removal lifecycle

2026-10-16. Started from the closed 7D-1 commit `e416173`.

## Outcome

**Bounded Phase 7D-2 is complete with Success A.** The static tower and base footprints
persist during normal play, and no hidden native gameplay removal path exists in this
ARM64 build.

The authentic runtime add/remove lifecycle was also traced end to end and proven
natively. It is the tower cure (unit 4999, `MAP_CURE` 73), and it is
**collision-neutral**.

Outcome B, a collision-*changing* runtime lifecycle, is not available without hero
skills. That boundary is documented, not faked.

## 1. Native callers (CONFIRMED)

Target and method:
- The target is the exact installed ARM64 library `63a1f6e4…4e9f`, re-hashed on the
  device.
- Analysis used the read-only headless arm64-final image `cc69ceb7…f07c`.
- The interactive Ghidra MCP session had the ARMv7 library open; it was excluded.
- Four independent methods were used: raw instruction decode, RELA/data pointers, a
  virtual-dispatch scan, and hash-gated exports. RTTI names the classes.

Results:
- **ManagerBase remove `0xa6fc20`** has 3 callers. All are mapper-vtable tail calls
  reached only from Python bindings:
  - RemoveBuilding (+0x80 → BuildingManager)
  - RemoveTree (+0x60)
  - RemoveBullet (+0x58)
- **Mapper singleton:** loaded by 201 functions, all in the binding range. Only the
  RemoveBuilding binding dispatches +0x80 on it.
- **Building deleting destructor:** reached only through that remove, or through the
  BuildingManager destructor.
- **BuildingManager destructor:** reached only from `Terminate` / BattleField cleanup
  `0xa258e0`, which is match teardown.
- **Python:** `RemoveBuilding` has exactly one caller, `unitReleaseForMapper`, for
  68/35/74/73.

See [native_remove_callgraph.md](native_remove_callgraph.md).

## 2. Static buildings (CONFIRMED)

For bases 61, towers 631/632/633, wells 64, doors 65 and pedestals 66:
- death calls `unitReleaseForMapper`, which only calls `SetDisableQuery` (a native no-op
  for buildings; see FINAL_REVIEW.md) and `SetSightRange(0,0)`;
- the client mirrors that through `NotifyUnitDie.PostNotify`;
- towers get rubble models;
- `NotifyDelUnit` only removes list entries.

Every footprint stays registered until `mapper.Terminate`. Base death ends the match;
doors are invincible; wells have radius 0.

Classification: **COLLISION PERSISTS DURING NORMAL PLAY**, removed only at match
teardown. See [static_building_lifecycle.md](static_building_lifecycle.md).

## 3. Runtime removable subtypes

All 29 unit tables were scanned.

| Subtype | Finding |
|---|---|
| 35 | Has no data |
| 74 (4998) | Mapper-ignored |
| 68 | Exists only as hero-skill OBB summons: wrf 1121301, yxy 1075403 |
| 73 (**4999**) | Spawned 20 units behind each of the six tier-1 delay-show towers at 10/13 s, without damage; removed by `RemoveBuilding` when its tower dies. Selected and traced. |

See [runtime_subtype_selection.md](runtime_subtype_selection.md),
[runtime_spawn_contract.md](runtime_spawn_contract.md) and
[runtime_remove_contract.md](runtime_remove_contract.md).

## 4. Native probe (exact client, RUN_ENV_SERVER)

One launch: `PHASE7D2_LIFECYCLE_OK 6 48 64`. The device was fully restored afterwards.

**Cures:**
- AddBuilding returned True, a duplicate returned False, RemoveBuilding returned True,
  and a repeat returned False.
- Each cure registered with `r=0.0` at the computed position.
- **0 cells changed** in factions 1/2 and layers 0/3 (layer 3 is non-discriminating: the
  radius-2 control changed no layer-3 cells), both windowed and on the full map
  with all six present.
- A radius-2 control did change cells.

**Movement across the cure positions:** 48 cases / 1,440 positions. Native results are
identical with cures present or absent, and the server static mapper matches exactly.

**Mutations without `InitUnitTrace`** (building 27, mechanism only): 64 cases. See §5.

Records: [native_lifecycle_validation.json](native_lifecycle_validation.json) and
[geometry_validation.json](geometry_validation.json).

## 5. Trace reset (CONFIRMED)

- The per-unit reset `0xa6be78` is reachable only from `InitUnitTrace`.
- Removal stops movements *targeting* the object, and notifies bind/lock movements, but
  never resets traces.
- Add pushes out overlapping units only when radius ≥ 2.

| Server replay | Result |
|---|---|
| Without trace reset | **Exact**: 56/56 mid-run, restore-moving and observer cases (52 mutated + 4 unmutated controls) |
| Current production (reset every mover on revision) | Deviates in 22 of them: **D1**, max 9.59 |
| Restore over a stopped unit | Timing-only difference, frames 5–14: **D2** (native eager push-out vs server lazy correction to the same cell) |

Native observers are unaffected. D1 and D2 are reachable only through the dev mutation,
because authentic play mutates no cells. The server is unchanged. See
[trace_invalidation.md](trace_invalidation.md).

## 6. Code

New:
- `server/combat_gateway/building_lifecycle.py`: a pure source/native release contract
  plus cure placement, with no runtime caller.
- `server/combat_gateway/tests/test_phase7d2_lifecycle.py`: 11 tests.

No existing production or test file changed. No registry extension, replication or
gateway wiring was needed (Checkpoints 7–8), and no live run was meaningful without 7E-1 gameplay, and none was staged
(Checkpoints 9–10). See [architecture.md](architecture.md) and
[replication_order.md](replication_order.md).

## 7. Tests, DB and cleanup

**Tests.** The baseline was 332 (331 pass + 1 expected failure). Final:
- **343 run: 342 pass + 1 intentional expected failure** (N1); 0 skips, failures or
  errors;
- 223 combat, 101 dev and 19 real PostgreSQL;
- all 29 accepted 7C-9 sources, all 22 historical sources and all 36 7D-1-closure test
  files are byte-identical.

**DB.** 2 accounts / 2 players. Profiles, timestamps and migrations are identical to the
accepted 7D-1 baseline (only the volatile snapshot and start times are excluded). No
reset, no runtime state persisted, and the DB was stopped with data retained.

**Device.** 113 documents restored byte-identical. `neox.xml`, APK, OBB and native hashes
are identical, the guest is unchanged and the client is stopped. The generated overlay
files were removed; the pre-existing `generated/engine.xml` is untouched.

**Secret audit** and **inventory**: [secret_audit.json](secret_audit.json),
[changed_files.json](changed_files.json).

## 8. Next

The recommended next milestone is the **bounded 7E-1 combat-entity lifecycle without
collision mutation**. It covers:
- delay-show for the 36 `delay_show_time` placements (350, per-faction 351) and the six
  tier-1 tower-cure spawns (245, collision-neutral);
- a server-side building release that obeys `building_lifecycle`: sight-only at the mapper
  (`SetDisableQuery` is called by Python but is a native no-op on buildings), footprints kept,
  wired only once a source-backed death trigger is explicitly in scope.

Before any authentic collision mutation, such as hero-skill summon doors 68 with OBB:
- align D1 (no trace reset on revision), D2 (eager push-out at r ≥ 2) and target-bound
  movement end;
- add OBB native differentials;
- bind a fresh registry per match.

The F2, F4, UDP/KCP and N1 gates carry forward unchanged. The final review adds 7E-1 source
details (spell-conditional cure clear, orientation-0 fallback): see FINAL_REVIEW.md §18.
