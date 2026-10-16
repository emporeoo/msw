# Phase 7D-2: independent final review

2026-10-16. Reviewer: fresh conversation. The 7D-2 report and review package were treated
as claims to challenge.

Every native statement here was re-derived from the installed ARM64 `libclient.so`
(`63a1f6e4…4e9f`, re-hashed: `extracted-apk/lib/arm64-v8a/` and
`runtime-alignment/snapshot/` both match). The work used capstone and raw bit decoding, in
three new hash-locked reviewer scripts: `review_scan_refs.py`, `review_disasm.py` and
`review_virtual_delete.py`. None of the 7D-2 scan scripts was reused. No ARMv7 evidence was
used.

## 1. Verdict

**SOUND WITH REQUIRED FIXES.** The required fixes are **documentation-only**.

## 2. Can bounded 7D-2 close?

**Yes**, once the one required documentation correction (C1) is in. This review applied C1
to the three evidence documents (§19); the remaining wording is listed in §20.

Success A survives:
- static footprints persist through death and release;
- no native gameplay remover exists;
- the cure is collision-neutral;
- native mutation never resets traces.

No production code needs to change.

## 3. Critical findings

**C1 (documentation, required).** "Release disables query and sight" is labelled CONFIRMED.
It is wrong natively for buildings.
- Native `SetDisableQuery` (binding `0xa15a30` → mapper slot +0x130 = `0xa27270`) searches
  only the mapper **unit** map (`mapper+0x10`). It returns 0 if the id is absent and has no
  BuildingManager fallback.
- Buildings are stored only in the BuildingManager map (`mapper+0x20`, inserted by
  `0xa37580`).
- So on every building, `SetDisableQuery` is a **native no-op**. The 7D-2 probe recorded this
  without interpreting it: `disable_return: False` for all six cures.
- By contrast, `SetSightRange` (`0xa26b00`) falls back to `BuildingManager` find (`0xa6fcfc`)
  and does apply (returned True 6/6).

Consequences:
- Collision is unaffected, and the Success A verdict stands.
- The *release semantics* for 7E-1 are **sight-only** at the mapper level. Dead-building
  untargetability must come from Python state (`is_dead`, unit lists), not a mapper query
  flag.
- `building_lifecycle.ReleaseEffect.disable_query=True` describes the Python call, not a
  native effect (see §10).

No other finding invalidates a closure claim.

## 4. Non-blocking findings

| Id | Finding | Where |
|---|---|---|
| N-a | The positive control changed 19 cells in each faction's layer 0, but **0 in layer 3**. The cures' layer-3 "0 cells" is therefore non-discriminating. This is harmless: cures are tile 0, and layer 3 is the `inquanshui` sub-tile. | REPORT §4, geometry claims |
| N-b | The "56/56 exact" no-reset count includes **4 unmutated observer controls**. 52 cases actually exercise a mutation, and all 52 are exact. | trace_invalidation.md, HANDOFF, ROADMAP |
| N-c | "No other source path kills a cure" is literally false: `BuildingSystem.ClearAllTowerCure` exists. It has **no caller** in the 11,484 recovered modules, so the practical claim holds. | runtime_remove_contract.md |
| N-d | `OnBuildingDie` returns before `ClearTowerCure` when the tower has no `building_spell_dict` entry. Tower death → cure death is conditional on the tower having its tower spell. | runtime_remove_contract.md, 7E-1 |
| N-e | `CreateTowerCure` uses `visual_env.main_unit.orientation` when the tower orientation is falsy (0.0). All six tier-1 towers here have o ≠ 0 (−5.498 / −2.356), so placement is unaffected. `tower_cure_positions` does not encode or refuse this case. | building_lifecycle.py |
| N-f | `NotifyBuildingStopDelayShow` 351 is `NotifyFaction`, not a broadcast. An early hero trigger informs only that hero's faction; the timer informs the rest. Also, `delay_show_time` is set on **36** placements (18 towers and 18 pedestals). Only the six 631s spawn cures. Delay-show is skipped when `is_autocard`. | runtime_spawn_contract.md, 7E-1 |
| N-g | The native call graph omits the generic unit deleter `0xa25f54` (RemoveUnit path `0xa25e70`, mapper vtable +0x50). It is not a building route: it looks up only the unit map, and AddBuilding never inserts into that map. It belongs in the enumeration. | native_remove_callgraph.md |
| N-h | Other runtime building creations exist but are collision-neutral or out of mode: `map_building_boom` units 4086/4099 (r 0.0, at 999,999), and tower-defend `_ResetDestroyedBuildingsCore`, which re-creates towers via `CreateBuildingImpl` in another mode. | runtime_subtype_selection.md |
| N-i | `verify_lifecycle.errors()` zips the native and server paths without a length check. The reviewer verified all 48 + 64 native traces (and the observer traces) have exactly `frames` positions. | verify_lifecycle.py |

## 5. Native remove-callgraph assessment

Independently reproduced:

| Target | Reviewer result |
|---|---|
| `0xa6fc20` ManagerBase remove | exactly 3 `b` callers: `0xa26204`, `0xa262f8`, `0xa26348`. No BL, no ADR/ADRP, no data pointer. |
| `0xa26340` (+0x80 thunk) | only vtable slot `0x276bd90` |
| Building deleting dtor `0xa36c60` | only vtable slot `0x276c418` |
| Building dtor `0xa36aac` | only bl `0xa36c70` and vtable `0x276c410` |
| BuildingManager dtor / deleting dtor | `0xa3756c` and vtable / vtable only |
| Cleanup `0xa258e0` | bl from BattleField dtor `0xa25b3c` and vtable +0x620 (`0x276c330`) only |
| Circle remove `0xa55234` | 3 callers: Building, StaticObstacles and Tree dtors |
| OBB `0xa5f7d0` | 6 callers, as claimed |
| Building ctor `0xa367bc` | only `0xa375e8`, inside AddBuilding impl `0xa37580`, which is reached only by the +0x40 thunk `0xa26330` (`b` at `0xa26338`) |
| Mapper singleton `0x2e57500` | 201 ADRP+LDR/ADD sites, all in `0xa0f6b0–0xa2488c` (binding/module range) |

**Virtual dispatch (the main open risk).** The reviewer enumerated every
`ldr Xf,[Xv,#8]; blr Xf` (slot +8 = deleting-dtor) site in `0xa00000–0xa80000`: 84 sites.
They classify as follows:
- **Teardown:** `0xa22844` deletes the singleton; `0xa25928–0xa25aac` are in cleanup
  `0xa258e0`; `0xa71860` is called only from cleanup; `0xa6fb2c` is the ManagerBase dtor.
- **Owned-container destructors** (vector-of-own-pointers loops): gadgets, grids and tiles.
- **Movement-object replacement** on `unit+0x118` and `+0x120`.
- **Create/exception cleanup:** `0xa344f0` and `0xa34864` (mapper Create failure),
  `0xa3114c`.
- **Sight-record replace:** `0xa71d40`. It is called from the sight system `0xa45ca4` and
  deletes only records it allocated itself (`0xa71988` → operator new).
- **The two known routes:** `0xa6fcb4` in `0xa6fc20`, and `0xa2604c` in the unit deleter
  (unit map only).

No site loads its object from the BuildingManager map other than `0xa6fc20` and the
BuildingManager dtor. BuildingManager's other virtuals were also read:
- `+0x10` `0xa37bb8` and `+0x18` `0xa37b88` are trivial or size;
- `+0x20` `0xa37a84` is a per-building tick that calls `0xa36f88` (no virtual or delete);
- `+0x28` `0xa37b04` clears target ids;
- none deletes.

**Python.**
- `mapper.RemoveBuilding` appears in exactly one of the 11,485 bytecode files (`61300108`,
  `unit_comp`). The one bytecode file without recovered source is stdlib `py_compile`.
- `mapper.Terminate` has three callers, all whole-mapper teardown: combat_env release,
  visual_env `PreRelease`, and AutoCard env reset.
- `SetObstacleTable` is called only at mapper init.
- System-polygon and gadget obstacles are hero or boss spell only (heimao, hongtanke,
  mojianke, shitouren, big_boss, …) or GM `opcode`.

**Assessment.**
- The direct-reference claims are CONFIRMED.
- "No virtual path deletes a Building outside the two routes" remains **INFERRED**, without
  a full points-to analysis. It is now backed by an exhaustive enumeration of slot+8
  dispatch sites in the mapper module, plus single construction and single ownership.
- That is **strong enough for bounded closure**.

`Terminate` is teardown-only: it destroys the whole mapper.

## 6. Static tower/base lifecycle assessment

Justified for all 42 placements.
- `unitReleaseForMapper` calls `RemoveBuilding` only for {68, 35, 74, 73}, and no catalog
  subtype is in that set.
- No delayed path touches the mapper. `DelayDelUnit` / `NotifyDelUnit` / `Release_Unit`
  contain no mapper building call. The only `RemoveUnit` sites are the non-building branch,
  and `move_notify`'s negative sync ids.
- Doors get `NO_SELECT_INVINCIBLE` in `CreateBuildingImpl`. Wells are r0.
- Base-death game-over is correctly left INFERRED: source-backed, not exercised.

"COLLISION PERSISTS DURING NORMAL PLAY" stands. Correction C1 applies to the "query"
wording only.

## 7. Tower cure lifecycle assessment

The following are verified:
- unit identity 4999 / sub 73;
- unit_type 6, r 0.0, model_radius 7, circle;
- six tier-1 (631) delay-show towers, 13 s ×4 and 10 s ×2;
- the 80-unit trigger;
- `position − direction·20`, with core `direction = (cos o, 0, sin o)` (`model_comp`);
- the deduplication via `tower_cure_dict`;
- the nested `KillUnit` → `RemoveBuilding` order.

**Radius gate, disassembly:** both the ctor (`0xa36938`) and the dtor (`0xa36ae4`) do
`fcmp s0,#0.0; b.le skip`, which skips circle and OBB cells. Shape `+0x88` only selects
circle or OBB *inside* that gate. So r = 0 means no cells in every branch.

**Probe movement:** the probe paths start 24 units from each cure centre and head straight
through it (12 units past). Present equals absent, and server error is 0. This also covers
the non-grid unit-vs-building avoidance.

The radius-2 control is a valid detector for layer 0 in both factions (19 cells each), and
its removal restores the baseline. It does not validate layer 3 (N-a).

Duplicate and repeat returns: verified, 6/6.

The client mirror and the 248 order are source-backed but not run live. They are
collision-irrelevant at r 0.

## 8. Runtime subtype completeness assessment

The reviewer widened the search from "removable subtypes" to **any BUILDING-type row**
across all 29 tables:
- Outside MapUnitProto, the only BUILDING rows are wrf 1121301 and yxy 1075403 (68, hero
  skill).
- The 97 non-catalog MapUnitProto buildings are other maps' towers and bases, plus the r0
  boom units (4086/4099), the cure, and default 2001.

Runtime creators reachable in this map without hero skills:
- soldiers, AI heroes and creatures (units);
- res-buff box 2149 (unit_type 12);
- boom units (r0);
- cures (r0).

**No non-skill runtime object changes collision.** The verdict holds. The add-side
completeness argument is new, and is INFERRED from the creator enumeration.

## 9. Trace-reset / D1 / D2 / D3 assessment

`0xa6be78` has exactly one reference: `b` at `0xa28ec8` (InitUnitTrace). There is no data
pointer or ADRP reference. Unregister reaches `0xa26080` (target end, reason 103, and
`OnObjectRemoved`); that is not a reset.

Recomputed from `private/client0` plus the verifier records:
- **D1** = 18 mid-run + 4 mutated-observer production mismatches = **22**.
- Max mover error is **9.594**; the observer alone is 9.222.
- **No-reset is exact on 52/52 mutated cases** (+4 controls, N-b).
- **D2:** all 8 stopped cases first mismatch at frame 5 and last at frame 14. They are
  exact from frame 15 (`move_from`), so this is eager-vs-lazy timing only.
- **D3** (target-bound end, bind/lock) is correctly not reachable: the server has no object
  targets.
- `native_trace_resets` is 0 in all 64 cases.

"Dev-only" is justified, because no authentic non-skill object changes cells (§8).

## 10. `building_lifecycle.py` assessment

The behaviour is correct, and fail-closed where it matters:
- `MAP_BOOM` is short-circuited;
- a non-building `unit_type` raises;
- a negative or NaN radius raises;
- unknown building subtypes default to persist, which matches source;
- the radius gate is `> 0`, which matches the disassembly;
- it has no runtime caller (confirmed by grep).

Things to fix before it is wired (non-blocking now):
- `disable_query=True` should be documented as "Python calls `SetDisableQuery` (native
  no-op on buildings)" (C1).
- `release()` discards `world.remove()`'s result, so a no-op remove still reports
  `collision_cells_removed=True`.
- `tower_cure_positions` relies on `zip` order and length (catalog and placements are both
  42, in matching order today), and does not refuse o == 0 (N-e).

## 11. Native probe / geometry assessment

The probe is sufficient for the bounded claims:
- exact client, RUN_ENV_SERVER;
- the cure registered at the computed `{x, z, r 0, o}`;
- 0 cells windowed and full-map;
- the movement differential;
- 64 mutation cases with exact length parity.

Its limits: layer-3 non-discrimination (N-a), and dedicated-server UNKNOWN.

## 12. Test-suite assessment

Reviewer rerun (`run_tests.py review`, PostgreSQL started normally, not reset):
**343 run, 342 pass + 1 expected failure (N1); 0 failures, errors, skips or unexpected
successes**. That is 223 combat, 101 dev and 19 PostgreSQL, with the 29/22/36 pinned
sources unchanged.

All 11 new tests were read:
- none weakens a tolerance;
- the native tests assert recorded artifacts (sha, tolerance 0, invariants), which is
  consistency rather than re-verification;
- `test_catalog_release_never_removes_collision` checks the module against the catalog, not
  against the source list. There is no hash pin on `unit_comp` or the validation JSON.

Acceptable for closure. A pin is recommended in 7E-1.

N1 remains an intentional expected failure. Nothing in the suite was left unrerun.

## 13. No-live-run decision

Justified.
- A live cure run would first need server delay-show and cure spawn, which is 7E-1 scope.
  It would then show only a radius-0 object, already proven neutral in the exact native
  client.
- No collision or order claim of the bounded 7D-2 depends on a live run.
- The 248 / PostNotify mirror order is source-backed, and should be exercised when 7E-1
  spawns and kills cures.

Wording: "no live run was **possible**" (REPORT §6) should read "no live run was
**meaningful** without 7E-1 gameplay".

## 14. Source/native fidelity deviations

D1–D4 are as recorded. Added:
- **D5:** the server must not model a mapper query-disable for dead buildings (C1).
- **D6 (7E-1):** per-faction 351, 36 delay-show placements, `is_autocard` skip,
  spell-conditional cure clear, and the o = 0 fallback (N-d, N-e, N-f).

## 15. CONFIRMED / INFERRED / UNKNOWN corrections

| Item | Package | Corrected |
|---|---|---|
| Release disables query (buildings) | CONFIRMED | **Wrong**: native no-op; release is sight-only (C1) |
| 0 cells in layers 0/3 | CONFIRMED | Layer 0 CONFIRMED with control; layer 3 non-discriminating |
| No-reset exact 56/56 | CONFIRMED | 52/52 mutated + 4 controls |
| Only cure kill path | CONFIRMED | Holds in practice; `ClearAllTowerCure` is uncalled |
| No virtual Building delete | INFERRED | Still INFERRED, now with exhaustive slot+8 site classification |
| No non-skill runtime collision **add** | (not addressed) | INFERRED, from the creator enumeration (§8) |
| Dedicated server, reconnect, door 68 OBB | UNKNOWN | Unchanged |

## 16. Integrity / cleanup assessment

**Records.** The probe-cleanup, DB-integrity and secret-audit records are consistent, and
`analysis/**/private/` is git-ignored.

**DB.** After the reviewer's suite run, a read-only snapshot equals both
`phase7d1/before-db.json` and `7d2/after-db.json`, excluding the volatile fields: 2
accounts / 2 players. PostgreSQL was stopped again, with data retained.

**Device.** No device action was taken.

## 17. Carried gates

These are unaffected by 7D-2 and carry forward unchanged:
- N1, F2, F4;
- UDP/KCP lost-stop;
- reconnect rebuild;
- the per-match registry;
- door-68 OBB parity;
- D1/D2/D3 before any authentic mutation.

## 18. 7E-1 readiness

Justified, with these amendments to scope:
- **Release:** **sight-only** at the mapper (C1). Death gating is in Python state.
- **Delay-show:** timers for all 36 placements with 350 / per-faction 351, and cures only
  for the six 631s.
- **Cure clear:** clear the cure only along the source path (spell-present tower, N-d), and
  fail closed on o = 0 (N-e).
- **Release contract:** have `release()` report the actual removal, and pin the
  `unit_comp` source hash.

Nothing from 7D-2 must be fixed in code first.

## 19. Files changed by review

- New: `FINAL_REVIEW.md`, `review_scan_refs.py`, `review_disasm.py`,
  `review_virtual_delete.py`, `tests-review.json`, and `private/tests-review.txt`
  (git-ignored).
- Edited (C1 wording only):
  - `static_building_lifecycle.md` (the `SetDisableQuery` paragraph);
  - `REPORT.md` §2 (first bullet);
  - `REVIEW_PACKAGE.md` ("Do towers or bases ever remove collision?").
- No production code, test, tolerance or accepted evidence was changed. `tests.json` was
  not overwritten.

## 20. Final recommended action

**Recommend closing bounded Phase 7D-2, committing and pushing it, then starting
Phase 7E-1.**

Before or with the commit, finish the C1 wording. It is documentation-only:
- `HANDOFF.md` lines 13 and 59;
- `ROADMAP.md` lines 8 and 20;
- `server/combat_gateway/README.md` lines 9 and 35;
- `REPORT.md` §8;
- `REVIEW_PACKAGE.md` broadcast step 3.

In each, "query/sight" becomes "sight-only (`SetDisableQuery` is a native no-op on
buildings)".

Acceptance: no remaining claim that release natively disables building queries.

*Follow-up (2026-10-17): the remaining C1 wording is complete; see [DOCS_CLOSURE.md](DOCS_CLOSURE.md).*
