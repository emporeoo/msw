# Phase 7I-1 independent closure review (v1)

Reviewer: Claude Opus 5.5, 2026-10-19. Scope: Sol's owner-authorized closure continuation
(addendum A2: tower-destruction rewards, 462, building bookkeeping) over the previously
reviewed v3 bytes. [FINAL_REVIEW.md](FINAL_REVIEW.md) is historical and byte-identical to
closure entry (`11b29cde…`); this document does not replace it.

**Verdict: SOUND WITH REQUIRED FIXES — FIXES APPLIED, READY FOR OWNER ACCEPTANCE.**

Nothing was staged, committed or pushed. HEAD `c2978b733756be38444f50cc135b680f6fcaeb47`,
branch `main`, empty index. No device, native probe or recovered-code execution.

## 1. Findings by severity

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| R1 | **High** | 462 sent `attacker.guid, target.guid` as raw ints. In the source, `NotifyUIKillTowerEvent` keeps the base `Notify.PackParms` pass-through (`5c357121.py`), so `KillTower` passes unit objects and `bson_msgpack` (`7bee0c97.py:14-15`) packs each `CombatUnit` as `ExtType(43, str(guid))`. The client's `ext_hook` (`:29-32`) turns them back into units. `NotifyUIKillTowerEvent` (`eeeec4e9.py:95`) defines no `UnpackParms`, so the delivered ints reached `RunNotify` unchanged. `Kill` → `ProcessKillEvent` → `_GetKillProtoId` (`5c3a93d7.py:530`) then reads `victim.sub_type` and raises `AttributeError`. `_RunInReceiver` (`85a212ac.py:318-330`) logs it, and the banner would never appear on the original client. Unlike 462, 461 has its own GUID `PackParms` (`eeeec4e9.py`), which is why the reviewed 461 path is correct with ints. Sol's closure test asserted the wrong contract `(11, ENEMY_TOWER, 462)`. | **Fixed.** `unit_ref(...)` for both units; closure assertion corrected; new production-journal test fails on the old bytes and passes on the new. |
| R2 | Low (doc) | A2 cites `6832c884.py:772` for "cure has no rewards". That line is reborn registration. The actual chain: `OnBuildingDie` → `ClearTowerCure` (`1a331826.py:1221`) → `KillUnit(tower, cure)`. The cure (unit 4999) is `EUnitType` 2 (MONSTER), so `_CalcGoldAndExp_Monster` applies, and no `MapUnitGold/ExpProto` row exists for 4999. Zero gold/EXP is CONFIRMED. The source may still send empty or zero-gain info dicts where the accepted 7E-1 cure 248 sends `None`. | Citation corrected in A2 by appended note. Cure 248 bytes are the accepted 7E-1 contract and display-only; **not changed**. Carried as UNKNOWN (unresolved U7). |
| R3 | Info (strengthened) | The native building-assist radius is `victim.atk_spell.distance` (`7d99c710.py:203`), not `shape[1]` directly. Resolving every tower spell through inheritance with the hash-locked AST extractor gives `distance` == `shape[1]` (80/70) for all 18. | The radius **value** is now CONFIRMED source; only the native circle-edge test stays INFERRED. Pinned by a new test. |
| R4 | Low | Tower `be_attacked` is stamped only when `real_reduce > 0`. Source `statisticTakeDamage` stamps any building `DoModifyHealth` that reaches it. On the supported hero path a tower hit is always ≥ 0.5 HP, so the two cannot differ today. | No change; noted for future zero-damage sources. |
| R5 | Low | `KillAnyUnit`'s per-unit-id `kill_unit_count_dict` / `statisticAssistAnyUnit` are represented only by the project's established scalar `kill_any_unit_cnt` (same as the 7H hero path). No wire effect. | Carried with the skeletal match-end statistics gap. |
| R6 | Info | An attack input on a destroyed tower is admitted as a `None` target, then rejected in the frame's `_command` without a hit. This is pre-existing behaviour for any unknown GUID. | No settlement risk; covered by a new test. |
| R7 | Info | HANDOFF recorded PostgreSQL stopped after closure; it was running at review entry. | Left running (initial state); no reset. |

No defect found in reward arithmetic, recipients, distance gate, EXP, ordering, audience,
exactly-once guards, lifecycle, synchronization, 461 or the prior Opus repairs.

## 2. Source fidelity (all read as text; no recovered code executed)

CONFIRMED against the eight hash-pinned sources:

- **`_CalcGoldAndExp_Building`** (`6832c884.py:1114`). Recipients are `GetHerosByFaction([attacker.faction])` (`6ebe9923.py:251`). That covers every registered faction hero, including dead and reborn-pending ones, and excludes only fakes. Nearby means `GetDistanceUnitToUnit(victim, hero) <= 80` (`7d81771c.py:77`, default `need_both_radius=True` = centre distance). `assist_gold / len(nearby)` goes to each nearby hero and `share_gold / len(all)` to each hero.
- **Separate truncation.** `__HeroAddGold` (`:913`) does `int(add_gold * ratio)` per call, so each pool truncates on its own. Tier rows 250/300/350 + 150 come from `BuildingGoldProto` (18 rows reproduced from AST literals). Worked cases: 280/30×4 with one near; 113×3 + 30×2 = 399.
- **EXP.** `eval(exp_formula)` only when present. All 18 tower templates lack it, so `AddUnitExp(hero, 0)` runs and `exp_infos[guid] = hero.exp`. The implementation adds 0 EXP, emits no EXP/level notification and carries current EXP in the infos.
- **Gating.** `gaming_settlement_salary` gates `_CalcGoldAndExp` only. `KillTower` still runs, with `gold_info=None`. The implementation matches.
- **`KillUnit` order** (`:724`): `_GetDeathRecord` (gold) → `_DeathRecord` (`KillAnyUnit`, then `KillTower`) → `_DeathLogic` (`OnBuildingDie` → cure death) → tower `NotifyUnitDie` with `gold_infos, exp_infos` → yield → delete. The implementation runs settlement + 462 → `on_tower_die` → `kill_tower` (cure 248, 362, tower 248) → deferred 249.
- **`KillTower`** (`7d99c710.py:353`). Building assists: recent `be_attacked_dict` heroes (find_dead, inclusive `tick + 10000 >= now`) ∪ living enemy heroes from native `Aggregate` at `atk_spell.distance`, minus the attacker. Then `destroy_building_count`, `assist_building_count`, `faction_kill_building_info[faction] += 1`, and `NotifyAll('NotifyUIKillTowerEvent', attacker, victim, {F1, F2, 'gold_obtain_info'})`. The faction keys are ints. Mutating the shared dict in the source and copying it in the implementation give the same payload.
- **462 vs 461.** These are different notifications. 461 (tower kills hero) is untouched and still uses plain GUIDs, by its own `PackParms`. 462 now uses unit refs (R1).
- **248 receiver** (`c4edaf55.py:96`). `DisplayExpAndGold` assigns `(unit.gold, unit.total_gold), add = gold_infos[guid]`, so the tower 248 infos (absolute gold plus delta) are display data that agree with the authoritative values.

**Nearby-assist proxy.** INFERRED centre distance ≤ radius, standing in for native
`Aggregate(..., AGGREGATE_CIRCLE)`; the radius value is CONFIRMED (R3). It is acceptable
within the documented limitation:
- it feeds only `assist_building_count`;
- gold recipients come from the separate explicit-Python `<= 80` test on all faction heroes, computed before and independently of the assist set;
- notification audiences are ALL, independent of assists.

So it **cannot alter gold allocation**, kill credit or delivery. Exact native edge: UNKNOWN.

## 3. Production path

The path is the original attack input (`attack_input.receive` → `combat.tower_target`) →
`BasicAttack` validate/chase → animation hit → `apply_physical_damage` (under
`CombatDamage.lock`, an RLock shared with `TowerCombat.lock` and `MatchRuntime.lock`) →
`hero_hit_amount` → `_apply_health` (lethal hit emits 253 and stamps `be_attacked`) →
`after_tower_hit`.

1. **Exactly once under the lock.** `after_tower_hit` re-checks `closed`, `game_over`, `is_dead` and `health > 0` under the lock before settling, and `kill_tower` sets `is_dead`. The `death_queue` entry for a TowerTarget is skipped because it is not in `units`.
2. **Nonlethal hits** return before settlement (tested through production).
3. **Duplicates.** Repeated `after_tower_hit`/`kill_tower` return False. A second attacker's in-flight hit is rejected by `validate_hero_attack` (`target.is_dead`), and a later input resolves to no target.
4. **Authoritative gold.** `hero.gold`/`total_gold` are the same fields that 235 `gold_rows` and match-end read (production test checks `gold_rows()[0][1] == int(gold*100)`).
5. **Audience.** 462 is `_emit`ted with faction None → `ALL`. Each faction drain sees exactly one (tested).
6. **Ordering** (journal): 253 in the hit frame; next frame 462 → cure 248 (infos None) → 362 → tower 248 (reward infos) → 249 ×2 (tested via the real journal).
7. **Lifecycle.** The deferred delete, the cure removal and the `on_tower_die` bullet blocking are unchanged from the reviewed bytes.
8. **461.** Unaffected; the reviewed 41-test module plus a new 461-encoding test both pass.

Sol's tests: 15 of 17 call `after_tower_hit` directly with a forced zero HP. That is
legitimate for arithmetic contracts, but only one drives production. This review adds two
more production-journal tests (R1 encoding; no re-attack/re-settlement).

## 4. Tests and regression

| Run | Result |
|---|---|
| Focused as delivered (`test_phase7i1_rewards_v1`) | 17 / 17 OK |
| Full as delivered, `tests-opus-closure-asdelivered.json` | **755 run / 754 OK / N1 only**: reproduces Sol exactly |
| Old-bytes check | New 462 test **fails** with `unit_ref` patched back to raw GUIDs (in-process only) |
| Focused after repair (closure + review modules) | 21 / 21 OK |
| Full after repair, `tests-opus-closure-review-1.json` | **759 run / 758 OK / N1 only**; zero failures, errors, skips, unexpected successes or exclusions; real PostgreSQL included and verified; 1,622 protected paths; exactly the five approved 7H-2 replacements; zero new supersession |
| Goldens (both runs) | 7H-1 `09e26578…` (3), 7G-2B `2df0c2db…` (15/1427), 7H-2 `6a16aa90…` (5), 7I-1 v2 `4c18dbce…` (4): byte-identical |

The `gateway: error: --practice requires…` console line is the existing
`test_practice` CLI-error case writing to stderr; it is not a failure. Not rerun: device,
native and live-client tiers (not required for this change).

## 5. Changes made in review

- `server/combat_gateway/tower_combat.py`: 462 attacker/victim → `unit_ref(...)`, with a source comment. One statement, no other behaviour.
- `server/combat_gateway/tests/test_phase7i1_rewards_v1.py`: Sol's unaccepted closure test. The single 462 assertion was changed from raw ints to `ExtType(43, …)`. This is stricter, not weaker; no other assertion was touched.
- `server/combat_gateway/tests/test_phase7i1_closure_review_v1.py` (new, 4 tests): 462 encoding through the production journal; no re-attack/re-settlement after destruction; 461 still plain GUIDs; assist radius equals inherited `distance` for all 18 towers.
- `analysis/phase7i1-tower-combat/pin_closure_review.py` (new) → `implementation_pins_v5.json`. The generator verifies v4 by hash, requires every other v4 pin/added/preserved file unchanged, records each repaired file's v4 digest and preserves the closure evidence. v1–v4 are byte-identical.
- `analysis/phase7i1-tower-combat/run_tests.py`: active manifest v4 → v5 (one line).
- Records: this file, `tests-opus-closure-asdelivered.json`, `tests-opus-closure-review-1.json`, `database-opus-closure-review-{before,after}.json`, `environment-record-opus-closure-review.json`. Raw logs stay under ignored `private/`.
- Docs: HANDOFF, ROADMAP, REPORT status line, unresolved U7, and an appended review note in A2 and REVIEW_PACKAGE.

## 6. Original-client evidence limits

- **Source:** everything in §2, plus the 462 encoding chain (R1).
- **Integration:** rewards, 462, 248 infos, ordering, audiences and exactly-once, all through the real runtime.
- **Native:** none new. The assist circle edge stays UNKNOWN.
- **Original client:** nothing new. The ExtType-43 unit encoding itself is the same convention the live-confirmed 248/253/286 frames already use, but the 462 banner, gold popups and destruction chain have **not** been observed live. The owner already accepted that boundary (decision A).

R1 does not need new client evidence to be accepted: it aligns 462 with a live-proven
encoding and the exact recovered receiver. A future live run should confirm the banner
opportunistically.

## 7. Git and protected-file integrity

- HEAD `c2978b7…`, branch `main`, 0 staged.
- The 1,622 protected paths and 7H-2 protection/source records were verified by the runner, before and after.
- Approved replacements: five.
- `golden_tower_v2.json` `4c18dbce…` is unchanged; `implementation_pins_v3.json` `ea7a0112…` and `implementation_pins_v4.json` `66d2d73c…` are unchanged.
- The existing 41-test tower module, oracle, fixture and golden generator are covered by the v4/v5 preserved digests.
- The publication scan of all 86 untracked/modified non-private paths found text files only. Its only hits were the already-committed LAN bind example and audit-tool regex sources: no credentials, captures, device identifiers or proprietary binaries. `private/` and `__pycache__/` are ignored.

## 8. Remaining risks and carried gates

- INFERRED flight, sight and trigger edges.
- INFERRED assist circle edge (UNKNOWN native).
- UNKNOWN cure 248 info shape (R2).
- Tower level-up not modelled.
- Skeletal match-end objective statistics: tower destroy/assist/faction counts are not yet in `match_end.build_result`, which is a future integration gap.
- Watcher, MVP and achievement hooks are not implemented.
- No live reward/banner/destruction observation.
- All N1/F2/F4/UDP-KCP/reconnect/D1–D3/180 s/F1 gates are unchanged.
- No dedicated-server parity is claimed. No 7I-2 code is present: protected tier-2/3 towers are still refused, and there is no well or victory code.

## 9. Files changed by this review

Modified:
- `server/combat_gateway/tower_combat.py`
- `server/combat_gateway/tests/test_phase7i1_rewards_v1.py`
- `analysis/phase7i1-tower-combat/run_tests.py`
- `HANDOFF.md`, `ROADMAP.md`
- `analysis/phase7i1-tower-combat/REPORT.md`, `unresolved.md`, `CLOSURE_SCOPE_ADDENDUM.md`, `REVIEW_PACKAGE.md`

Added:
- `server/combat_gateway/tests/test_phase7i1_closure_review_v1.py`
- `analysis/phase7i1-tower-combat/CLOSURE_REVIEW_v1.md`, `pin_closure_review.py`, `implementation_pins_v5.json`
- `analysis/phase7i1-tower-combat/tests-opus-closure-asdelivered.json`, `tests-opus-closure-review-1.json`
- `analysis/phase7i1-tower-combat/database-opus-closure-review-before.json`, `database-opus-closure-review-after.json`
- `analysis/phase7i1-tower-combat/environment-record-opus-closure-review.json`
- ignored `analysis/phase7i1-tower-combat/private/tests-opus-closure-{asdelivered,review-1}.txt`

## 10. Recommendation

Accept 7I-1 within its approved scope, with R1 applied. Commit is the owner's decision.
Do not start 7I-2 until scoped.
