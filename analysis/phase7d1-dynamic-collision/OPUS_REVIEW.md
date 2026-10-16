# Phase 7D-1 — independent review

Reviewer: Claude Opus 5.5, 2026-10-16. Scope: targeted challenge of the Phase 7D-1
claims, using the working tree (uncommitted 7D-1 diff on top of `7d5cca1`) as the
source of truth. This review did not redo the milestone and did not touch 7D-2.

## 1. Verdict

**SOUND WITH REQUIRED FIXES.** The fixes are to documentation and scope. No code
rework is needed.

The production code is correct for the bounded claim. That covers the F1 owner fanout,
the counted-footprint registry, the shared lock with revision-based trace reset, and the
three precision fixes. The live evidence is stronger than the package presents. I
re-derived it from the private packet logs (§10).

There are two material problems:

1. **The obstacle is the faction-1 base, and the 7D-2 framing assumes a removal that
   the source shows does not happen.** Building 27 is `sub_type 61` = `BUILDING_BASE`,
   not a tower. The only `RemoveBuilding` call site in the recovered source is gated to
   subtypes that none of the 42 catalogued placements use. "Trace a tower to its
   eventual RemoveBuilding" may therefore have no answer (§13).
2. **"Match-local" overstates the registry's lifetime.** The registry is scoped to the
   process, not to the match (§7).

Two smaller items:

- The 168-case mutation headline contains 48 natively identical duplicates (§6).
- F1 introduced a small regression when a peer disconnects before the intro deadlines.
  It is demonstrated and covered by a new expected-failure test (§5).

## 2. Can bounded Phase 7D-1 be closed?

**YES**, after a short documentation-only correction pass (§19). None of the findings
invalidate the accepted 7D-1 evidence: the mapper mechanics, the shared registry, F1 for
connected peers, and the one/two-client before/after coherence. The corrections change
what 7D-2 should do. They do not change what 7D-1 proved.

## 3. Critical findings (must be corrected before 7D-2 starts)

**C1 — Building 27 is the base, and no catalogued placement is removable in source.**
- `analysis/phase7c9-collision-replication/mapper_buildings.json`: id 27 has
  `unit_id 4054, sub_type 61`.
- `recovered-client/original/py/d52f40e4.py:1057`: `BUILDING_BASE = 61`.
- The map's 42 placements use subtypes 61 (base), 631/632/633 (towers 1–3), 64 (well),
  65 (door) and 66 (flag).
- `recovered-client/original/py/61300108.py:415-427` (`UnitComponent.unitReleaseForMapper`):
  for buildings, `SetDisableQuery` and `SetSightRange(0,0)` always run.
  `RemoveBuilding(self.guid)` runs only for `BUILDING_SUMMON_DOOR` (68),
  `SUMMON_BUILDING` (35), `MAP_BOOM` (74) and `MAP_CURE` (73).
- This is the only `RemoveBuilding` call in the recovered Python source (grep of
  `recovered-client/original/py`).
- `MAP_BOOM` never registers at all (`61300108.py:355`, `ignore_mapper`).
- `source_evidence.json` records `unit_comp` (stem 61300108) as identical to the
  original OBB blob, so the active source carries the same rule.

What follows:
- The live proof removed and restored the **base's** footprint. That state does not arise
  in ordinary play: base death ends the match, and its release path does not call
  `RemoveBuilding`.
- For every tower subtype in this map, the source path leaves the footprint in place.
- The docs never name 27's subtype:
  - REPORT, `building_obstacle_contract.md` and `movement_after_mutation.md` call it
    "actual building27/unit4054".
  - HANDOFF, ROADMAP, REPORT and `phase7d2_readiness.md` direct 7D-2 to "trace one
    actual tower subtype … to its eventual RemoveBuilding boundary".
- The real removal targets (summon doors, summon buildings, map-cure objects) are
  spawned at runtime. They are not in the 42-placement catalog, may be OBB, and may use
  other radii. The current registry rejects all of them (`unverified obstacle placement`).

What remains unknown: callers of the native remove path that are internal C++ rather
than Python. Callers of `0xa26340`/`0xa6fc20` beyond the binding were not
cross-referenced in the evidence, and I did not re-disassemble them. The original
dedicated server is also unavailable.

Required correction:
- State that 27 is `BUILDING_BASE`.
- State that the dev transition is a mechanism proof on a state ordinary play does not
  produce.
- Re-scope 7D-2 (§19).

**C2 — The registry is process-scoped; "match-local" and "new matches reconstruct the
startup state" are not guaranteed by the code.**
- `DynamicMapperAssets` owns the one `DynamicObstacles` instance
  (`server/combat_gateway/dynamic_obstacles.py:112`).
- `run_dynamic.py:26` builds it once per process and passes the same object to every
  gateway that the hall server creates during its 1800 s lifetime.
- `DynamicObstacles` has no reset or ownership hook.
- A second match served by the same process would inherit mutated state. For example,
  27 would still be removed after an aborted run.
- Today this is harmless only because each analysis process runs exactly one match.
  `dynamic_collision_model.md` ("Runtime state is match-local … New matches reconstruct
  the verified complete startup state") and HANDOFF ("match-local dynamic registry")
  overclaim this.

Required correction:
- Reword the docs now.
- Before any non-analysis entrypoint uses dynamic assets, bind the registry's lifetime to
  `PairedMatch` or the session. One approach is a verified immutable catalog plus a fresh
  `DynamicObstacles` per match.

## 4. Non-blocking findings

| # | Finding | Evidence | Disposition |
|---|---|---|---|
| N1 | F1 regression: a peer that disconnects before 1000/7000 ms never gets a layer-3/layer-0 `NotifySetParentTile` on the survivor's client. Before 7D-1 the survivor emitted it, with spawn coordinates. | Demonstrated. New test `test_phase7d1_review.py` is `expectedFailure`. | Fix before reconnect or early-disconnect claims. Not trivially contained: it needs the departed owner's last position and dedupe against an already-queued owner tile. |
| N2 | The mutation oracle's `present` and `restored` static cases are natively identical setups. Both run `RemoveBuilding(27)` then `AddBuilding` (`make_mutation_oracle.py`). All 48 final positions match pairwise. The 168 cases are therefore 120 distinct setups (48 re-added, 48 removed, 24 mid-run). One more `present` case equals its `removed` twin, so it never reached the obstacle. | `native_mutation_movement_validation.json` (checked: 48/48 present==restored, 47/48 present≠removed) | Disclose in REPORT and `native_oracle_expansion.md`. |
| N3 | Mid-run native coverage is narrow: 24 cases, fixed frames 20/45, building 27 only, layer 0 only, always with explicit `InitUnitTrace`. There is no case for mutation without `InitUnitTrace`, none for restore around a stopped unit, and none for a non-moving observer unit. | `mutation_oracle_inputs.json` | Required 7D-2 coverage (§9). |
| N4 | The live restore check is a single point (`IsObstacle2` at the center; `client_control.py`). Footprint equality after a live `AddBuilding` rests on the native oracle, not on the live client. | `client_control.py` | Acceptable. Record it in the docs. |
| N5 | `summarize_dynamic.py` accepts present/restored on "no formerly blocked samples". It does not assert deflection. Swipe durations also differ: 1.8 s for present/restored, 4.1 s for removed. The data does show deflection (§10), but the verifier would not catch a run that never reached the obstacle. | `drive_dynamic.py:steer` | Strengthen the verifier in 7D-2 with equal durations and a deflection or final-x assertion. |
| N6 | Server and native mutations are not transactional. The device file is pushed first and the server control second. A client `AddBuilding` rejection (one03) leaves the server restored and the client open. | `drive_dynamic.py:command`, `live_control.py` | Fine for dev plumbing. An authoritative 7D-2 notification needs defined client-failure handling. |
| N7 | `native_sincos` requires `math.fma` (Python ≥ 3.13). The venv runs 3.13.0. | `collision.py:13` | Record it as a runtime requirement. |
| N8 | The `LiveControl` `position` command hardcodes `grid(1, 0)`. | `live_control.py` | Dev-only. Valid only for the allied faction-1 proof. |

## 5. F1 peer-layer-fix assessment

| Item | Status | Basis |
|---|---|---|
| Peer-human tile uses the owner's current authoritative position | CONFIRMED | `gameplay_start.py:101-108` skips non-AI peer humans when `shared_match` is set. The owner's own tile carries `previous_position`, the pre-reparent point, which matches the native receiver (apply x/z, then correct). Test `test_moved_peer_layer_uses_own_authoritative_position_on_both_deadlines`. |
| Correct owner supplies it | CONFIRMED | `paired_match.py:144-149` fans out only when `values[0] == ExtType(43, own unit_guid)`. |
| Fanout ordering | CONFIRMED | The own tile is appended before that update's `NotifyPosToAllList`. The per-peer FIFO `deque` keeps the order. Crossed deadlines keep 3 then 0 (`test_crossed_deadlines…`). |
| AI stays local, no duplicates | CONFIRMED | AI tiles fail the owner filter. 9 local + 1 peer per deadline. Live: 20 unique per client. |
| Single-client unchanged | CONFIRMED | Guarded by `shared_match`. The 7C-9 accepted test hashes are unchanged (I re-verified 29/22 files). |
| Early movement before 1 s / 7 s | CONFIRMED | Live `f1-pair-02`: the 7000 ms packet used the moved point (-438,-486). |
| Idle opcode-12 suppression | CONFIRMED | The tile does not depend on movement snapshots (`test_stopped_peer…`). |
| Peer disconnect around a transition | **INCORRECT** for a disconnect before a deadline (N1). CONFIRMED after both deadlines (pair08 survivor). | Scratch reproduction and the expected-failure test. |

The `sent()` filter reads `gateway.sessions.current.gameplay.movement` outside the
coordinator lock. That is safe: it runs on the owning gateway's thread, and
`NotifySetParentTile` is produced only when movement exists.

## 6. Expanded ARM64 oracle assessment

**Provenance: CONFIRMED as recorded.**
- `arm64_dynamic_obstacle_target.json` pins SHA256 `63a1f6e4…914e9f`, ELF class 64,
  machine 183, a read-only AARCH64 program and a fresh device hash. ARM32 is excluded.
- The live `events.jsonl` `listeners_bound` row carries the same binary SHA256.
- I did not re-run the device oracle or re-disassemble any addresses.

**Float/trig: CONFIRMED by independent structural check.**
- `native_sincos` (`collision.py:13-26`) matches ARM optimized-routines `sincosf` in four
  respects:
  - Coefficients: s1 = −0.166666549…, s2 = 0.0083321781…, s3 = −1.9517e-4; c1…c4 likewise.
  - Polynomial split: `x + x3·s1 + x5·(s2 + x2·s3)` and `c0 + x2·c1 + x4·c2 + x6·(c3 + x2·c4)`, with FMA contraction.
  - Reduction: `n = round(x·2/π)`, `x − n·π/2` with `hpi = 1.5707963267948966`.
  - Quadrant swap and signs.
- The two remaining differences are immaterial:
  - Python's banker's `round` differs from the native tie rule only at exact .5 products, which cannot occur for f32 angles in this range.
  - The tiny-angle fast path (|x| < 2⁻¹²) gives identical f32 results.
- A `libm` hash is recorded.

**No tolerance weakening: CONFIRMED.**
- Verifiers compare at error 0.
- The 22 initial failures are attributed to three code-level causes. Each cause has a
  focused test (`test_collision_precision.py`).
- `_correct_position` now returns `False` instead of raising. `set_grid` ignores that
  result, and `_step` raises at radius 1000. This is the native "keep the clamped point,
  correct on movement" behavior (12 cases). It is still fail-closed
  (`test_no_walkable_movement_point_still_fails_closed`).

**Coverage hidden behind the headline:**
- The counts in `native_oracle_expansion.md` show several narrow branches:
  - Three-waypoint paths: **6**.
  - Movement correction at bound 1000: 72.
  - Parent correction at bound 16: 30.
  - Two-waypoint paths: 1,096 (against 10,896 one-waypoint paths).
- The 26,640 positions are dominated by direct and one-waypoint movement.
- Factions 1/2, speeds 34.5/36/56.6, turns, release/re-press, blocked starts and the
  intro layer each have dedicated cases.
- See N2/N3 for the mutation oracle.
- The claim that the old 47/2670 output is unchanged is accepted as recorded. I did not
  re-run the native oracle.

## 7. Dynamic obstacle model assessment

| Property | Status |
|---|---|
| Immutable terrain preserved | CONFIRMED. `cells = base \| (128 if count)` (`dynamic_obstacles.py:36`), and base = terrain OR native base mask (`:106`). |
| Overlap counts | CONFIRMED. A per-cell `Counter` drops a key at zero. Tests cover overlap and terrain retention. |
| Remove one cannot clear terrain or another obstacle | CONFIRMED. |
| Atomic add/remove/replace | CONFIRMED against movement readers: the shared `RLock` is held for each whole operation and for each whole `StaticMapper.step`. `update` validates the placement and presence before any write. `_apply` could only fail part-way on a footprint key missing from `grids`. Startup adds all 42 placements, so that would fail at construction, never at runtime. |
| Unknown placements fail closed | CONFIRMED (`_footprint`). |
| Faction doors and classes | CONFIRMED by native cell oracle only. Per-faction footprints encode class 12/13. |
| Supported bounds stated | CONFIRMED: radius 2, factions 1/2, layers 0/3, 42 circles. |
| Match-local, no SQL, no cross-match leakage | No SQL: CONFIRMED (test patches `psycopg.connect`). Match-local: **NOT TRUE BY CONSTRUCTION** (C2). |

## 8. Native add/remove/update contract assessment

- **AddBuilding/RemoveBuilding:** these are real native entry points acting on a real
  startup-registered identity. In the live client, `client_control.py` calls the
  original `mapper.RemoveBuilding(27)`. Id 27 is the unit guid registered by
  `unitInitForMapper` (`61300108.py:370`, `'id': self.guid`).
  - The mapper effect on that identity is real.
  - The trigger is harness-only.
  - Restore re-adds from the catalogued `mapper` dict with `SHAPE_CIRCLE`. Startup also
    used a circle, because there is no `radius2` in the proto.
- **Key question answered:** the evidence proves real native obstacle mutation on the
  real registered shape. It does **not** prove that ordinary gameplay ever performs this
  mutation on this identity. Per C1, the source indicates it does not.
- **SetDisableQuery classified as not removing collision:** CONFIRMED.
  - For building 21, zero cells changed and the call returned `False`
    (`native_dynamic_validation.json`).
  - The `False` return suggests buildings are not in that query tree at all, which makes
    the call likely a no-op for static footprints. That reading strengthens the
    classification.
- **Constructor/destructor, `InitUnitTrace` addresses:** accepted as recorded, not
  independently re-disassembled.

## 9. Trace/path invalidation assessment

- **CONFIRMED:**
  - Every `_apply` bumps the revision of each affected (faction, layer) grid.
  - `StaticMapper._advance` checks the revision under the grid lock before any substep
    (`collision.py:305-308`).
  - The whole step holds the lock, so no mutation can land mid-step. No invalid frame can
    pass through newly blocked cells.
  - Both add and remove invalidate. Peers share the same `bytearray` and revision.
  - No per-frame rebuild.
- **Fidelity risk (carry to 7D-2):**
  - The server clears traces on **any** revision change for **every** mover on that grid.
  - Native clears only the unit passed to `InitUnitTrace`.
  - The two agree in 7D-1 only because `client_control.py` calls
    `InitUnitTrace(main_unit)` on every mutation. All mid-run oracle cases do the same.
  - If a real lifecycle mutation does not call `InitUnitTrace`, a client with a cached
    trace near an unrelated mutation will path differently from the server. One example
    is a summon-door spawn or despawn that the client mirrors.
  - This is untested (N3).
- **Stopped units:** never step, so neither side corrects a unit standing inside a
  restored footprint until it moves. That is consistent on both sides, but a stopped
  server position can sit in a blocked cell.

## 10. One-human live proof assessment

**CONFIRMED.** I re-derived it independently from the private
`events.jsonl` `NotifyPosToAllList` stream for `dynamic-one-05`. I decoded every
position packet between each phase's `position` command and its `sample` command:

| Phase | Packets | Westward steps | Max step | In fp27 cells | Final |
|---|---:|---:|---:|---:|---|
| present | 22 | 0 | 2.48 | 0 | (-408.9, -350.1) deflected north |
| removed | 50 | 0 | 2.50 | 33 | (-319.2, -386.0), past east edge -344 |
| restored | 22 | 0 | 2.48 | 0 | (-408.9, -350.1) identical to present |

- The footprint is 318 cells spanning x/z ∈ [-422, -346] (cell centers, size 4).
- The maximum step of about 2.5 per packet is speed/15. There is no hidden snap-back in
  the server stream at full 15 Hz resolution. That is far denser than the 5–10
  `gameplay_frame_progress` samples the summary cites.
- Inputs are genuine applied 489s for the owned unit (asserted in `summarize_dynamic.py`).
- Relocation is excluded by the time window after the `position` command.
- This is a collision mutation, not a visual one: the server registry, server movement
  and native `IsObstacle2` all change. `set_invisible_flag` is a separate call.
- Limits:
  - Client-side positions are compared only at stopped samples (0.035–0.055).
  - Live mutation happened only while players were stopped. Mid-run mutation is
    oracle-only.

## 11. Two-client shared-world proof assessment

**CONFIRMED.**
- `run_dynamic.py` passes one `assets` object to both factories.
- `LiveControl.world_sequence` applies each world mutation once, and both owners record
  revisions 42/43/44.
- `dynamic-pair-08`: both clients received identical per-unit streams for units 11 and 12
  in every phase (22/50/22 packets).
  - Removed phase: 33 and 35 positions inside the footprint.
  - Zero westward steps.
  - Identical deflected endpoints when present or restored.
- A private copy is impossible in this wiring: there is one object, and identity is
  checked in `test_two_owners_share_world…`.
- Cross-owner input isolation is asserted (applied 489 `unit_guid` set equals {own}).
- After force-stopping client 1, the survivor continues and revision 44 holds.
- Caveat: the peer was disconnected after both intro deadlines. See N1 for the earlier
  window.

## 12. Faction/door/layer/overlap assessment

- **CONFIRMED by native cell oracle:**
  - Door 43/class 12 passes faction 1; door 44/class 13 passes faction 2.
  - Layer 3 has no building contribution.
  - 424 overlap cells, maximum overlap 2.
  - Six replacement/overlap states, 1,905,204 cells, 0 mismatches.
- **Live proof:** faction 1, layer 0 and allies only.
- The docs label door and faction-2 behavior as native-proven rather than live-proven
  (`two_client_dynamic_collision.md`, `unresolved.md`), which is correct.
- Unit tests use synthetic 30×30 grids. They prove the counting semantics, not the real
  door cells.

## 13. Dev-controlled vs real-destruction boundary assessment

- **No overclaim found.** No document or code claims HP, natural death, rubble lifecycle,
  that visual death implies removal, or any destruction timing.
  - `client_control.py` writes `damage_applied=False`.
  - `summarize_dynamic.py` writes `damage_or_destruction_gameplay=False`.
- **Is 7D-2 correctly framed? NO** (C1).
  - The plan assumes towers have an "eventual RemoveBuilding boundary".
  - The only Python release path never removes tower, base, well, door or flag
    footprints. A tower's footprint probably persists after death.
  - The obstacles that are actually dynamic are runtime-spawned objects outside the
    catalog.

## 14. F2 / F4 / UDP-KCP carry-forward assessment

- **F2: not materially worsened.**
  - 7D-1 adds no network mutation fanout; mutations travel by dev file.
  - The only new frame under the coordinator lock is one `NotifySetParentTile` per
    deadline.
  - The new world lock is never held across a socket send:
    - `step` returns before frames are sent.
    - `LiveControl` releases `world.lock` before `gateway.send`.
    - No path takes the coordinator lock while holding `world.lock`, so there is no
      lock-order inversion.
  - New coupling: `world.lock` serialises both gateways' steering searches. That is CPU
    contention, not I/O.
  - Acceptable for the healthy-LAN bounded proof. It can wait for WAN/backpressure work,
    with one requirement: 7D-2 must send any mutation notification after releasing
    `world.lock`.
- **F4: isolated.** No selection code changed, and no claim widened.
- **TCP is acceptable.** Two new one-shot states should be gated on reliable delivery
  before any transport change:
  1. The peer-human layer tile now has a single source. If lost, no gateway regenerates
     it.
  2. Any future obstacle mutation notification is persistent world state. Identity-based
     idempotence (`add`/`remove` return `False`) helps a resync design.

  Keep lost-stop/redundancy as an explicit gate.

## 15. Timing/race/teardown risks

| Risk | Status |
|---|---|
| Removal mid-frame / revision change while a path is consumed | Safe: the whole step holds the lock, and the revision is checked before substeps. |
| Restore while a player stands inside | A moving unit is corrected by blocked-start correction (radius 1000), which is native-matched mid-run. A stopped unit stays inside until it moves (§9). |
| Multiple mutations in one poll | Safe: the revision comparison is `!=`, not `+1`. |
| Overlapping mutation races | Serialised by the shared `RLock`. |
| Peer disconnect during fanout | No mutation fanout exists. Coordinator `disconnect_gateway` pops the queue under its lock. |
| Send failure during mutation notification | N/A in 7D-1. Define it in 7D-2 (N6). |
| Stale revision after teardown / leakage into another match | **Open** (C2). |
| Dev control mutating one session only | Prevented by `world_sequence`, and both acknowledgements are required. |
| Rejected restore → partial state | The server side is all-or-nothing. Server/native divergence is possible (N6). Live acceptance fails closed on native assertion (one03). |
| Peer disconnect before an intro deadline | **Stale peer layer** on the survivor (N1). |

## 16. Source/native fidelity deviations

| Area | Original/native | Replacement | Risk | Blocks 7D-1? | Where |
|---|---|---|---|---|---|
| Authority | Client native in RUN_ENV_SERVER (dedicated server unavailable) | Python port matched exactly | Server-only callbacks unknown | No | Later |
| Footprints | Native circle/OBB rasterization at runtime | Precomputed 42-placement catalog | Cannot represent the runtime-spawned objects that actually get removed (C1) | No | **7D-2** |
| Trace reset | Per-unit explicit `InitUnitTrace`; automatic reset unknown | Every mover on the grid resets on any revision | Divergence if the lifecycle omits `InitUnitTrace` | No | **7D-2** |
| Mutation trigger | `unitReleaseForMapper`, subtype-gated | Dev file command on the base | Exercises a state that ordinary play does not produce | No, if disclosed | **7D-2** |
| Registry lifetime | Per battle mapper instance | Per process | Cross-match leakage | No, for analysis | Before CLI wiring |
| Scheduler | Original host timer | Declared 15 Hz | Timing phase inferred | No | Later |
| Transport | UDP/KCP with redundancy | Compressed TCP | Lost-stop semantics | No | Before transport change |
| AOI | Server fog | All-visible allies | Enemy visibility | No | Later |
| SendGameLoaded | External callback | Not implemented | Host effects | No | Before results/reconnect |
| Geometry | Arbitrary shapes and radii | Radius 2, 42 circles | Explicitly bounded | No | New evidence required |

## 17. Tests reviewed / tests added

- **Reviewed:**
  - `test_peer_layers.py` (3), `test_dynamic_obstacles.py` (10) and
    `test_collision_precision.py` (4).
  - Verifiers and generators: `verify_mutation_oracle.py`, `make_mutation_oracle.py`,
    `summarize_dynamic.py`, `drive_dynamic.py`, `live_control.py`, `client_control.py`
    and `run_dynamic.py`.
- **Hash guards:** re-verified. All 29 accepted files and all 22 historical files are
  byte-identical.
- **Re-run by this review:**
  - combat_gateway: 212 run, all passing, with 1 expected failure (the new N1 test).
  - dev_gateway: 101, all passing.
  - The 19 PostgreSQL persistence tests were **not** re-run, because project PostgreSQL
    was left stopped by cleanup and I did not restart services. `tests.json` was not
    regenerated.
- **Added:** `server/combat_gateway/tests/test_phase7d1_review.py`, one
  `@expectedFailure` regression for N1. The full suite is now 332 cases including that
  expected failure. It stays green and turns into an unexpected success when N1 is fixed.
- **Scratch-only checks**, not committed and kept in the session scratchpad:
  - Per-phase packet-stream reconstruction for one-05 and pair-08.
  - The present/restored oracle-equivalence check.

## 18. Files changed by this review

- `analysis/phase7d1-dynamic-collision/OPUS_REVIEW.md` (this file).
- `server/combat_gateway/tests/test_phase7d1_review.py` (new, expected-failure regression).

No production code, fixture, accepted test, evidence JSON or document of the
implementation was modified.

## 19. Recommended next action

**Short 7D-1 closure pass (documentation only), then 7D-2 with corrected framing.**

Closure pass:
1. Identify building 27 as `BUILDING_BASE` (sub_type 61) in REPORT,
   `building_obstacle_contract.md`, `movement_after_mutation.md` and HANDOFF. State that
   the dev transition is a mechanism proof on a state ordinary play does not produce.
2. Replace "match-local" with "process-scoped in the analysis runner; one match per
   process". List per-match registry ownership as a prerequisite for any non-analysis
   wiring (C2).
3. Disclose the 120 distinct mutation setups, the 48 duplicates and the narrow mid-run
   coverage (N2/N3). Record N1 in `unresolved.md`.

Re-scoped 7D-2, still without damage:

a. **Settle whether any catalogued footprint is ever removed.**
   - Cross-reference all native callers of `0xa26340`/`0xa6fc20`, and the building
     destructor `0xa36aac`, beyond the Python binding.
   - Check `SafeReleaseUnit`/delay-delete and match teardown.
   - If none exist, record that tower and base footprints persist after death. In that
     case 7D-2 needs no mapper mutation for towers.

b. **If dynamic collision is still needed, pick one actually removable subtype.** The
   candidates are summon door (68), summon building (35) and map cure (73).
   - Trace its runtime `AddBuilding` (spawn) and `RemoveBuilding` (release) through the
     registry. This requires runtime placement creation with native-matched footprints,
     possibly OBB.
   - Settle whether `InitUnitTrace` follows natively. If not, align the server's trace
     reset to native per-unit semantics before relying on mid-run parity.

c. **Carry forward:**
   - Keep `world.lock` released before any network send.
   - Fix N1 before early-disconnect or reconnect claims.
   - Keep F2, F4 and UDP/KCP lost-stop as existing gates.
