# 7F-1 independent review: authoritative direct damage

Reviewer: independent adversarial review, 2026-10-17. Baseline `20fa26e`; no commit or push.
Recovered client Python was read as text or parsed as AST data only, never imported or executed.
No Ghidra session, native probe or live-client run was started for this review.

## 1. Verdict

**SOUND WITH REQUIRED FIXES (documentation/evidence-label only, applied).**

The bounded claim stands. One isolated 4039 melee soldier is created through ordinary 245.
Match-owned authoritative HP goes 1226 → 1126 → 1026 → 0 through a type-7 path that follows
the source. The original client receives 252/252/253/258/248 and next-tick 249. Hero 11
gets +38 gold and +52 EXP exactly once, and later 235s keep the reward. No organic combat
is claimed. Production code needs no change.

## 2. Executive conclusion

I re-derived the damage → death → reward path from the pinned recovered sources
independently. Wire shapes, ordering and arithmetic match the implementation. I also
re-derived the 4039 data with my own AST reader, not the phase's extractor: HP 1226, base
122600, 38 gold, 52 EXP, radius 3, type 4/42. The live driver only creates the fixture and
queues `schedule_damage` events. HP, death, reward and deletion all run in production
`CombatDamage.advance`. Adversarial probes found no double payout, double death or double
deletion:

- a same-frame lethal storm (exact zero, overkill, +1 and a repeat);
- 50 lethal events advanced by 8 concurrent threads;
- repeated and post-death triggers.

The allocator holds cures 66–71 → target 72, 8000 concurrent allocations unique, and no
rewind. The full suite re-ran green. Re-running the live summarizer's checks over the raw
private evidence reproduces `live_proof.json` byte-for-byte in content for all three attempts.

The required fixes are label and precision corrections:

- the native creation-position difference was observed only in attempt 2, not in the
  attempt-3 visual proof;
- several "no-op" or "no vision" statements are bounded choices, not source behaviour.

## 3. Critical findings

None. Damage is not faked. HP is real match state. Packet semantics match the source. No
duplicate payout or death was reproducible. Reward sync does not roll back. Allocator and
paired ownership are sound. The live evidence supports the claim.

## 4. Required fixes

| ID | Class | Fix | Status |
|---|---|---|---|
| RF-1 | Evidence/docs | REPORT and unresolved say the native initial mapper position "differs from constructor coordinates" without naming the attempt. Raw client records show attempt 2 server (−389.61, −419.01) → client mapper (−398, −426). Attempt 3, the visual proof, matches exactly: server (−273.38, −368.97) = client (−273.38, −368.97). Native radius reads 4.0 in both. | Applied (REPORT.md, unresolved.md) |
| RF-2 | Docs/labels | Bounded choices were not labelled as departures from source (§10, §19). (a) In source `Action_DealDamage`/`DoModifyHealth`, game-over does not stop damage; only `KillUnit` returns. The `game_over` no-op is a fail-closed simplification, not source behaviour. (b) Source `Action_DealDamage` defaults to `expose_vision=True` and a hit FX index. The proof's `expose_vision=False` and no-FX inputs are controlled-input choices. (c) Source `AddUnitExp` multiplies by `newbie_exp_ratio` (1.0, so EXP becomes float 52.0 on the wire). The implementation sends int 52, which the client accepted. A ratio of 1.0 is INFERRED for this map, since only newbie/stress-test map spells change it. | Applied (unresolved.md) |
| RF-3 | Docs/status | Canonical status after review: ROADMAP row and HANDOFF current state. HANDOFF had stayed byte-preserved under the owner exception and still described 7E-1 and "no damage". | Applied (ROADMAP.md, HANDOFF.md) |

No production, test or accepted-evidence JSON was changed.

## 5. Non-blocking findings

- **NB-1 (production hardening; unreachable through the supported path).**
  `_drain_deaths` swaps the queue out, then rechecks `_reward_state`. The recheck matches
  source: `_GetDeathRecord` evaluates rewards at kill time. If it raises, the queued death
  is dropped and the exception escapes `advance`. The victim is left at HP ≤ 0, not dead,
  after a 253 (probe P3: a direct `apply_direct_damage` lethal, then a friendly hero moving
  within 103 before the next advance). The production scheduler cannot reach this:
  positions update at the top of `advance`, and apply plus drain run in the same locked
  call. The direct public API can reach it. Recommendation for a later milestone: make the
  drain fail closed without losing the candidate, or reject at drain without raising.
- **NB-2 (tests).** `test_frames_are_delivered_after_locks_released` only asserts the
  RLock is unowned after a call returns; it does not exercise gateway send ordering, which
  holds by construction because `GameplayStart.update` returns frames to the caller.
  `test_guid_allocator_cures_and_soldier_never_collide` allocates the target before the
  cures, the reverse of the live order, and swaps `e.guids` by hand. Probe P4 covers the
  live order. The paired test uses `SimpleNamespace` sessions and no concurrent threads.
  Probe P2 covers concurrent `advance` at engine level. None of these hide a defect.
- **NB-3 (behaviour change, benign).** `PairedMatch.update_lifecycle` now seeds hero
  positions from the combat state's last known positions. A disconnected peer's last
  position, not its startup position, therefore feeds the 7E-1 lifecycle proximity checks.
  This is more faithful. Inherited lifecycle tests are unchanged and pass.
- **NB-4 (scope note).** Source `UpdateFrame_HeroSalary` accrues passive gold, which this
  replacement server has never implemented; 235 was constant before 7F-1. "Correct gold"
  means the start gold plus the kill reward under the existing no-salary model. That is
  carried, not a 7F-1 regression.
- **NB-5 (workspace).** `.gitignore` changed `.codex-remote-attachments/` to
  `.codex-remote-attachments/*` at 14:28. That is after `changed_files.json` (14:25), and
  the package does not record it. The content stays ignored. The owner should confirm the
  change is theirs and keep it out of, or record it in, the 7F-1 commit.
- **NB-6 (evidence trivia).** `private/attempt3/stopped.png` is byte-identical to
  `damage-state-1226-0.png`: the same capture, saved twice. Harmless.
- **NB-7.** `game_over`/`is_no_die` are never set by production code, so those guards are
  exercised only in tests.

## 6. Independent source-path re-derivation (CONFIRMED from pinned sources)

`0e910edd.py` `Action_DealDamage`:

- type 7 (`EDamageType.DIRECT_DAMAGE`; `REAL` is 3) forces subtype ADDITION 5;
- `IS_NO_DIE` returns first;
- per target, it skips None, `is_dead`, INVINCIBLE and IMMUNE_DAMAGE;
- type 7 takes `damage + target_bonus`, with no `DealDamage`: no armor, crit, shield or vamp;
- `_CheckCanDamage` → `_CheckCanImmune` tests the TRUE_DAMAGE immunity only for type 3,
  so type 7 is not blocked by it;
- `DoModifyHealth` (`977033b8.py:376–434`) checks:
  - different space returns silently;
  - `immune_health_pct` floor;
  - ON_BEFORE_CAL_HEALTH reducers;
  - `make_death=False` clamps the reduction to `health-1`;
  - the fatal proxy;
  - `ModifyUnitHealth` (`51b65e1b.py:61–80`): signed `unit.health`, `real_mod` clamped
    at 0, `is_below_zero`;
  - `PackDamageData`: `health == 0` → immediate `NotifyDamage` 253 with unit refs,
    otherwise cache `(attacker.guid, victim.guid, 0, …)`;
  - statistics on `real_reduce`;
  - `death_unit_list.append((GetExclusiveMaster() or attacker, victim, spell))`;
- `CoreGameUpdateFrame` (`61ccb70a.py:300,340`) runs `UpdateFrame_Damage` (252 with
  `int(unit.health)` per victim) before `UpdateFrame_CheckUnitDeath`. That check runs
  `KillUnit` only for `health <= 0 and not is_dead`.
- `KillUnit` (`6832c884.py:724–790`):
  - gameover/dead guard;
  - `kill_soldier_cnt++`;
  - `_GetDeathRecord`: soldier → no assist extraction, `assist_list=[]`, rewards and
    `NotifyUnitExp` 258 come from `AddUnitExp`;
  - `unitDie` (health 0, `is_dead`, status DIE 1);
  - `_DeathRecord`, then `_DeathRemove` (`unitReleaseForMapper`);
  - `NotifyUnitDie` 248 `(attacker, victim, fake_dead, gold_infos, exp_infos, play_visual=True,
    destroy_model=False, cache_model=False, is_shutdown=False)`;
  - `yield 1` → `NotifyDelUnit` 249, because `delay_del_time` defaults to −1.

The implementation reproduces each stage. `unitDie` sets `is_dead` synchronously, so a
duplicate candidate is skipped exactly as in source.

Deviations:

| Stage | Deviation | Classification |
|---|---|---|
| Reward preconditions | Checked before HP mutation and fail-closed | Bounded simplification |
| Game-over | No-op instead of damage-without-death | Bounded simplification (RF-2) |
| Cross-layer | Rejected (source has no layer test in damage) | Bounded simplification |
| `expose_vision` / FX | Disabled | Controlled input (RF-2) |
| EXP | Int, where source gives float | Wire-compatible, INFERRED (RF-2) |

None is fatal.

## 7. 4039 HP / reward derivation (CONFIRMED, independent AST reader)

MapUnitProto 4039 resolves through compressed rows 4039 → 4124 → 2048:

| Field | Value |
|---|---|
| `unit_type` / `sub_type` | 4 / 42 |
| `radius` / `model_radius` | 3.0 / 2.5 |
| `sight` | 100 |
| `spells` | (204303,) |
| `atk1` | 203900 |
| `max_health` | `min(4346, int(1226 + 19.5*int(level/2)*2))` = **1226** at level 0 |

245 packing matches the inherited templates: base 2 = HP×100 = 122600; mod 6 = 1226000;
mod 1 = atk 24×1000; mod 14 = speed 22×1000; armor/resist 0. Every inherited template
already had base 17/18 = 0, so the new `tile_id` parameter leaves earlier 245s byte-identical.

Rewards:

- MapUnitGoldProto[4039]`time_diff_0` = **38**; MapUnitExpProto = **52**. The key is
  `lv*30 = 0`.
- With one hero, `CalcGoldAndExpByHeroList_Monster` gives `hero_num` 1 and an empty share
  list, and skips the support branch (it needs `hero_num > 1`).
- Last hit: `gold*kill_ratio(1.0)` = 38, `int()`'d; Chengjie ratio excluded.
  `exp*kill_ratio*GetLevelDiffExpRatio`: all heroes are level 1 → `enemy_avg_diff` 0 and
  `max_diff` 0, giving ratio 1.0. `_GetExpPoolBonus` returns 0 (diff > −1), and the pool
  is required empty.
- Threshold: `ExpConfigProto[1]` gives 180 under `exp_per_lv` (270 under `exp_per_lv1`).
  52 is below both, so no level-up either way.
- `SelectAroundHero` uses Euclidean centre distance ≤ 103, includes alive non-fake heroes,
  and the attacker is always paid. This matches `_reward_state`.

Level 0 is a fixture choice. Wave soldiers' level is time-based and outside scope.

## 8. Damage provenance (CONFIRMED)

`run_live.py` waits for a stopped hero, places the fixture 24 units away in clear,
isolated space (no friendly hero within 110), and calls only `create_target` and four
`schedule_damage` calls. It never edits HP, never calls drain or death, and never crafts
248 or 249. Production `advance` applies them. The context is the registered human hero's
source atk1 metadata: 1001 → 100101, NORMAL 1, not passive, configured damage type 1.
This is checked against csSpellProto via the extractor's pins. The context is
identity-locked to the match and labelled "controlled direct action; source spell metadata
only". The explicit type-7 input is distinct from the configured physical attack, and the
docs say so.

## 9. HP / overkill / same-frame (CONFIRMED by source and probes)

- **Separate frames.** 252 with `[[11,72,0,7,100,F,F,F,T]]` / `[[72,1126]]`, then
  `[[72,1026]]`. The third field is the source's literal 0 placeholder; the client
  `NotifyDamageList` reads victim HP from the health list. Exact zero gives an immediate
  253 `(ref11, ref72, 0, 7, 1026, F,F,F,T)`.
- **Overkill.** Signed HP (−74), sent in 252, normalised to 0 at death. Matches source.
- **Hit after an exact zero, before drain.** Applied; HP −100, `real_reduce` 0, a second
  candidate is queued. This matches source, because `is_dead` is only set by `unitDie`.
- **Probe P1** (1226, 5000, 1, 1226 in one frame) produces 245, 253, 252, 258, 248, 249,
  one death, gold 338 and EXP 52.
- **Probe P2** (50 lethal events, 8 threads) gives the same result.
- **After death:** `already_dead`, including after deletion.

No blanket clamp is applied or claimed.

## 10. Guards / rejection review

These are covered by tests and match source:

- missing, stale or cross-match context and victim;
- detached or deep-copied objects;
- attacker unit/actor/faction drift;
- wrong victim config, type, subtype or actor;
- dead victim → `already_dead`;
- IS_NO_DIE, INVINCIBLE and IMMUNE_DAMAGE no-ops;
- different-space no-op;
- HP floor;
- `make_death=False`;
- invalid numbers;
- bonuses, `expose_vision`, shields, health callbacks, fatal and before-kill proxies;
- reward proxies, support equipment and Chengjie;
- nonempty pool, multiple recipients, wrong levels and level transitions;
- settlement off.

Unsupported active branches raise `UnsupportedCombat`. Scheduled events record
`rejected=True` with no HP change. Game-over is a bounded no-op, not source (RF-2).

## 11. Attribution / packet review (CONFIRMED)

- Immediate source, exclusive owner and credited killer are hero unit GUID 11.
  `GetExclusiveMaster() or attacker` gives the hero for an unsummoned hero.
- Victim GUID 72; assists `[]`; `fake_dead` False. No actor or account ID is used as a
  unit reference.
- Reference types: raw ints in the 252 damage tuple and health row (as source caches
  `.guid`); ext-43 unit refs in 253/258/248/249 (as source passes unit objects).
- Maps: gold `{b'11': [[338,338],38]}` (source `[(gold,total), add]`), EXP `{b'11': 52}`.
  Byte-string keys follow the established actor-name precedent, and the live client
  displayed +38.
- Server send timestamps: 245 at T, 252 at +3.93 s and +7.93 s, then 253/258/248 inside
  the same 0.3 ms at +11.94 s, then 249 58 ms later, on the next frame. 258 precedes 248.

## 12. Reward / 235 persistence (CONFIRMED)

`Sync.update` replaces its rows with `combat.gold_rows()` on every send. The rows are
`(guid, gold*100, total*100, shangjin*100, enemy_shangjin*100)`, matching source
`SyncGoldPer5Sec`:

- 11: 33800/33800/3800/0;
- enemy heroes: enemy bounty 3800;
- allies: unchanged.

The reward is mutated once, in the drain, guarded by `is_dead`. 235 has no EXP field;
EXP lives in authoritative state and 258/248. The raw attempt-3 client observer shows main
gold 338, EXP 52 and total 52 at 248, 249 and later 235s (5 client samples, 6 server rows).
Retention is therefore observed client-side, not just server-side. There are no SQL calls
in combat and `persisted=False`. The DB has 2/2 before and after, unchanged.

## 13. Allocator review (CONFIRMED)

`RuntimeGuids` is a single locked counter starting at 66; `BuildingEntities` creates it,
and both single (`init_combat` → `lifecycle.guids`) and paired (`bind_combat` →
`building_entities.guids`) paths hand it to combat. No other subsystem allocates:
`next_guid` and `allocate()` appear only there, and earlier hard-coded 66 starts were
removed. It never rewinds, including after `close()`. A new match gets a new allocator.
Probe P4: cures 66–71 → target 72, 8000 concurrent allocations unique. Live attempt 3
target is 72.

## 14. Paired-match / race review (CONFIRMED within the bounded two-peer path)

- `bind_combat` creates one `CombatDamage` per `PairedMatch` under `shared.lock`, and
  rejects divergent hero startups.
- `update_lifecycle` holds `shared.lock` → `combat.lock`. No path takes them in the
  reverse order, and `frames_since` takes only `combat.lock`.
- `advance` is idempotent for equal or lagging ticks. Event IDs dedupe via `submitted`.
  Cursors are per-`GameplayStart`.
- Frames are returned and sent by the caller after both locks are released.
- First disconnect keeps the state; final disconnect closes combat before the lifecycle.
- Combat events are unfiltered, as the source uses `NotifyAll` (AOI carried).

No double damage, death or payment was constructible. F2 is unchanged.

## 15. Radius / placement assessment

**Harmless carried UNKNOWN, with the evidence/docs precision fix applied (RF-1).**

- 245 does not carry radius; the client takes it from its own data.
- The server's `mapper_units` radius is bookkeeping consumed by no collision path.
- Static masks are unchanged on both server and client.
- In attempt 3 the client mapper position equals the server constructor exactly. Entity
  identity, packets and the visual proof are therefore unaffected.
- The attempt-2 offset (about 11 units) and native r = 4.0 remain UNKNOWN native
  placement/radius behaviour, relevant only to future moving-minion and crowding work.

No new native work is required for 7F-1.

## 16. Test review / rerun

All 44 new tests were read: 7 construction, 15 damage, 8 death, 6 reward, 8 integration.

- Packet assertions use exact values.
- The overkill test asserts signed −74 in 252.
- Same-frame tests count deaths and payout.
- Sync tests check three later 235s, and the integration test checks a runtime 235.
- The 53 inherited test pins and 54 source pins are verified by the runner, and all 6
  phase manifests (source 54, data 4, tool 14, implementation 9, inherited 53, observer 1)
  match current bytes.
- Weak spots are listed in NB-2.

Rerun (`run_tests.py review`, PostgreSQL started from stopped, stopped afterwards):

- **418 run, 417 pass, 1 intentional N1 expected failure**: 298 combat, 101 dev, 19 PostgreSQL.
- Zero failures, errors, skips or unexpected successes.
- Accepted `tests.json` SHA-256 is identical before and after (`7782e3ae…934a`).
- Record: `tests-review.json`.
- Not rerun: native probes, live client.

## 17. Live-evidence audit

- Private evidence was inspected.
- `visual_qa.json` image hashes match the files.
- I viewed the attempt-3 screenshots myself:
  - the stationary target sits beside Captain America;
  - the red bar shows a visible gap at 1026;
  - the death pose shows a floating "38" and HUD gold 338.
- The red-run widths are internally consistent: 84/0.918 ≈ 91.5 and 77/0.837 ≈ 92.0
  full-bar pixels.
- The summarizer's assertions re-run over raw events and client logs reproduce
  `live_proof.json` for all three attempts.
- Attempt 1 has no combat data and is correctly excluded.
- Attempt 2 is used for state and packets only.
- EXP 52/52 comes from the client observer, not the screen.

No new live run is needed: no verdict question depends on one.

## 18. Integrity audit

These records are consistent with each other and with what I checked:

- 113 documents/neox/APK/OBB/NPK/native restored (native SHA matches the policy hash);
- guest unchanged; staging removed; processes stopped; ports free;
- DB 2/2, stopped, no reset;
- `git check-ignore` confirms `private/` and `__pycache__/` are ignored.

The HANDOFF pre-existing bytes matched `85a84696…` until RF-3; the correction is preserved
in `preexisting_handoff.diff`. The secret audit was re-run with output written outside the
repository after this review's files were added; see the closure note in §21.

## 19. CONFIRMED / INFERRED / UNKNOWN corrections

- **CONFIRMED:** everything in the claim; the source ordering in §6; 4039 data in §7;
  client-side reward retention.
- **INFERRED:**
  - game-over no-op is a bounded simplification, not source;
  - `expose_vision=False` and no hit FX are controlled inputs;
  - `newbie_exp_ratio = 1.0` for this map;
  - int EXP on the wire is compatible with the source float;
  - fixture level 0.
- **UNKNOWN:**
  - native radius 4 vs input 3;
  - the attempt-2 initial-position adjustment (attempt 3 had none);
  - dedicated-server parity.

## 20. Carried gates

N1, F2, F4, UDP/KCP, reconnect, SendGameLoaded/results/game-over/hall return, D1/D2/D3,
door-68 OBB, full fog/AOI, concurrent production matches, hero salary/passive gold, organic
attacks, formulas, skills, waves/AI, towers, hero death. None is weakened by 7F-1.

## 21. Closure requirements

1. RF-1–RF-3 applied (done in this review).
2. Owner confirms NB-5 (`.gitignore`) attribution before committing.
3. Secret audit re-run result recorded below.

Re-run secret audit, after all review edits. Output was written outside the repository
and the accepted `secret_audit.json` hash is unchanged:

- **1280 publishable files checked**: the accepted 1277, plus `FINAL_REVIEW.md`,
  `review_probes.py` and `tests-review.json`;
- **0 raw secret matches**;
- 2 guest credentials, 25 SDK values, 34 device-identity forms and 2 session-code forms
  checked;
- private evidence ignored.

Review artifacts added: `FINAL_REVIEW.md`, `review_probes.py` (independent probes P1–P6;
not part of the accepted suite) and `tests-review.json`.

## 22. Recommended next action

Close 7F-1 as complete and reviewed. The owner decides on committing it. NB-1 should be
picked up when a later milestone adds a non-scheduler damage caller. No next milestone is
started or proposed here.
