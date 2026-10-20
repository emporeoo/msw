# Phase 7J-1 independent Opus review

2026-10-20. This is an independent review of Sol's 7J-1 candidate, judged against
`SOL_IMPLEMENTATION_HANDOFF.md`. It covers a source reconstruction. The matched
client ARM64 library stands in for native behaviour. Nothing here proves parity with the
original dedicated server, which remains UNKNOWN.

**Verdict: FIXED — READY FOR OWNER FINAL ACCEPTANCE.** I found and fixed one genuine
packet and scheduling defect and three node-level AI deviations. The fixes touch only two
7J-1-owned production modules. All historical contracts, the v1 candidate seal and
Sol's tests are unchanged.

## 1. What I verified myself

| Area | Independent check | Result |
|---|---|---|
| Spawn data and order | Read `wave_spawn.py` against `PushPvpSoldierEvent`, `_UpdateCreatePvpSoldier`, `_CreateAndInitPvpSoldier` (6832c884) and `_UpdateMapSpawnSoldierEvent` (037393b6). | **CONFIRMED.** F1 is `appendleft` and F2 is `append`. Creation is round-robin from index 0, one lane per frame, `pop` (F2) then `popleft` (F1). A due event is created in the next frame's spawn phase. 472 carries one unit reference, once per (faction, sub_type); the receiver (eeeec4e9) takes `soldier`. `direct_kill_damage` is taken from sub_type 42. `max_waves=1` is enforced in the constructor. The independent-packer 245 test covers all 24 creations. |
| Frame order | `CombatDamage` wave phases against `CoreGameUpdateFrame` (61ccb70a). | **CONFIRMED.** The order is bullets, timers, trigger, AI, spawn queue (296 flush at its end), buildings, animation, map push, then damage flush. |
| Soldier AI tree | `soldier_ai.py` read node by node against `soldier_ai` (7d9b9e3f), `soldier_nodes` (6026da12), the `ai_comp` soldier callbacks (ab306e84) and `ActiveSoldierAI` / `_UpdateSoldierAINew` (1c5f43ae). | Leash interval, priorities, tie-breaking, attack-set preference, hate thresholds, the throttle and `len/5` all match. Four deviations were found (§2). |
| Attack and 127/128 | `soldier_combat.py` against `soldier_atk` (cd2eae89), `CalcSpellAnimRate` (a5e7d797), `unitGenMagicBulletGuid` (61300108), the 127/128 receivers (4734ca0b) and the client soldier visual loop (c4edaf55). | Melee timing (800 ms at rate 1000/900), ranged timing (1499 ms at rate 1), the 1.5 × 12 hit range against target `model_radius`, core-only missiles, the magic GUID sequence and `int(cd*100)` all match. **Defect D1** (§2). |
| Damage and DirectKill | `wave_damage` and the basic-attack path against `DealDamage` / `DirectKill` (977033b8). | **CONFIRMED.** Indices 0/1/2, `max(int(...),1)` resistance rounding, victim `damage_reduce` for towers, and DirectKill limited to hero attackers on soldiers below 20 % or below `direct_kill_damage`. |
| Towers vs soldiers | `tower_combat.py` against `FindAttackTargetInEnemySet`, `MissileHitCallback`, `_ModifyBuildingDefenseAttr` and `_ModBDState` (1a331826). | **CONFIRMED.** The current hero is kept, then hate heroes, then the nearest hero only when no soldier is present. Soldiers are chosen by highest `SELECT_SOLDIER_PRIORITY` then nearest. Index 0/1 is set by sub_type, the stack buff is removed, and the defence toggle sends 260. |
| Rewards | `wave_rewards.settle` against `CalcGoldAndExpByHeroList_Monster`, `SelectAroundHero`, `GetSupportHero` and `__HeroAddGold`. | **CONFIRMED.** Radius 103 uses center distance (`need_radius=True`). The attacker is removed from the list or counted. Sharing heroes are paid before the last hit. Gold is `int(gold*ratio)`. Share EXP is `int(share*levelratio + pool bonus)`. The last hit's pool bonus and base are separate `AddUnitExp` calls. With no recipient, EXP goes to the pool and gold is dropped. The support branch is dormant and refused by `validate`. |
| Movement replay | Reran both replays from production into `movement-replay-opus-review-1.json`. | 7J-0: **11/11 exact, 34 own records.** 7J-1: **6/10 exact**, byte-equal to the committed `wave_movement_replay.json`. F1 mid is off by at most 3.05e-5 (one float32 ULP at ±300) with exact records. Chase errors are 2.0, 9.252 and 6.018. |
| Golden | Verified the v1 seal (`3fc154b2…`) twice, byte-identically, before any change. | **Matched.** v1 is kept unchanged as the candidate record. |
| Original client, attempt 7 | Hashes of the video, final log, events and server trace; L6 rescan; L1 clock arithmetic; video frames. | All hashes match `live-acceptance-final-1.json`. There are **0** traceback/exception/error lines after the wave start (line 4766), and 30 banner lines before it. The bracket `[-3.2735, 33.2458]` ms is the intersection of the seven samples. For soldier 132, receipt is 17.48 ms after emission (log `.952` against server `14:15:38.934524`). Its first WALK uses the measured corner (-302,-278). In the video, the mid engagement is visible at game time 00:28 and a "+38" last-hit popup at 00:42. |

Packet-shape notes:

- 128 carries a raw GUID. 127 and 248 carry Ext43 references.
- For a missile that outlives its shooter, 248 keeps the source caster reference. The
  client resolves it to None only after its own 249, which the evaluator ties to the exact
  prior delete (three cases in attempt 7, two in attempt 8).
- Soldier attacks do not emit 601/602.

## 2. Defects found and fixed

**D1. Non-source 128 packets and a lost retick on death (genuine defect).**

- *What happened.* `SoldierCombat.remove` and `advance_animations` called `stop()` whenever
  a soldier died, either as the caster or as the target. That sent
  `NotifySoldierStopCastSpell` for the dying soldier and for every attacker, and it discarded
  the attacker's `SoldierTriggerTick` cooldown timer.
- *What the source does.* The source sends 128 only from AI nodes (`SoldierAttackTarget`,
  `SoldierSleep`) and from move commands (`MoveToCommand`, `MoveTargetCommand`).
  `KillUnit`, `_DeathRemove` and `OnUnitDie` never send it. The attacker's timer survives,
  and the next tree tick either retargets with 127 or abandons the loop with 128. The
  client's `UpdateFrame_SoldierVisual` already drops loops whose soldier or target is dead.
- *Scale.* A traced v1 golden run (`review/opus_stop_origins.py`) showed **44 of 53** 128s
  coming from death paths. One of them named the dying soldier itself.
- *Fix.* Death now drops the loop silently and keeps the attacker's loop and timer. A dead
  target ends the cast animation without a 128.
- *After the fix.* All 26 remaining 128s come from AI nodes. The 127 count (132) and the
  outcome are unchanged: 24 created, 20 soldier deaths, pool 468/468.

The three node-level deviations below are fidelity defects with small effects. I fixed them
because the brief requires a node-by-node port.

- **D2 `_attack_enter`.** `_OnSoldierEnemyEnterSpellDistance` applies `SoldierPriorityPk`
  whenever the current target is valid, not only when it is in range. The candidate ticked
  the tree even when an entrant had no higher priority.
- **D3 `select_nearest` and walk.** `SoldierSelectNearestTarget` keeps the blackboard target
  when the sight set is non-empty but nothing in it is valid. `MoveWayPoints` and
  `SoldierSleep` do not clear it either. The candidate cleared it in both places.
- **D4 hate.** `OnSoldierHasHateTarget` keeps an unexpired hate target while it is invalid,
  so attacks resume if it becomes valid within 2000 ms. It also starts the timer and sends 296
  on first use. The candidate dropped invalid hate at once.

Changed production files:

- `server/combat_gateway/soldier_combat.py`
- `server/combat_gateway/soldier_ai.py`

These are 7J-1-owned files, recorded by the fresh `implementation_pins_v7.json` and
`implementation_pins_v8.json`. The ten historical successor slots are unchanged from v6.

New review tests are in `tests/test_opus_review_fixes.py` (8 tests): death without 128,
retained retick with a 127 retarget, a dead-target animation, the PriorityPk edge, a retained
blackboard target, retained and resumed hate, and a golden check that no 128 names a soldier
in or after its death frame. Each test asserts behaviour that the earlier code exhibited.
Sol's tests were not edited.

I also made a versioned golden successor:

- `golden_wave.py` now verifies the highest seal version and `--write N` refuses to
  overwrite.
- `golden_wave.json` and `golden_wave_replay.json` are byte-identical to the candidate
  (`3fc154b2…`).
- `golden_wave_v2.json` is `a30f76957fd9447a315f766f8783ae4a90aaa85d5b3f2d8484ff06aef63b1e42`.
  It covers 1,350 frames, 24 creations, 20 soldier deaths, 940 journal records, 514 casts,
  483 hits and 309 missiles, and replays twice byte-identically.
- v1 and v2 are identical through journal frame 653 (≈43.5 s, the first death-path 128). That
  includes all 30 creates, the spawn trace and every position up to tick 44133.

## 3. Regression and native results

| Record | Production | Result |
|---|---|---|
| `tests-opus-review-1.json` | Candidate (pins v6) | **918 run / 917 successful / N1**, golden_error null |
| `tests-opus-review-2.json` | Fixed (pins v7) | **926 run / 925 successful / N1**: 826 inherited + 92 Sol + 8 review. No failures, errors, skips or unexpected successes; golden_error null |
| `tests-opus-review-3.json` | Final (pins v8, documentation pinned) | Confirmation run; see the record |

All runs used the 7J-1 runner on retained PostgreSQL. The runner re-verified:

- the source manifests;
- 1,886 protected paths;
- the 154 frozen 7J-0 files;
- 7J-0 pins v9 and its successors;
- the EQ-1, 7I-2, 7H-2 and 7I-1 goldens.

The movement replay does not depend on the changed modules, so the rerun above stands.
No new ARM64 oracle run was needed or made.

On the six-of-ten native result: the four non-exact cases are not hidden gaps.

- **F1 mid** is one ULP of arithmetic, with exact records.
- **Chase** cannot be exact without native grid quantization and crowding, which U7 excludes.
- **Moving chase** residuals of up to 9.25 units shift when, not whether, a 12- or 55-unit
  trigger fires. The leash (60) and the resulting repath (300 ms) are unaffected in kind.
- **Stationary chase** stops 8 units short and inside melee range 12, so attack acquisition
  is preserved.

These residuals are INFERRED primitives, not tolerance changes.

## 4. Original-client evidence

Attempt 7 is Sol's run on the pre-fix bytes. I re-verified it (§1). L1–L6 pass, with exact
38/52 and 33/39 human last hits and exact +24/52 and +21/39 nearby shares at 32.79 and 19.99
units.

Attempt 8 is my run on the final fixed production, session `completion-client7`, private and
ignored. It used:

- a fresh backup and the observer epoch;
- the same disclosed server-side human start (-20,-20);
- the retained guest through the original Guest→PvE Easy UI, Accept, and captain select and
  lock;
- 31 genuine attack-button and policy taps.

`live-acceptance-opus-review-attempt-8.json` records the results:

| Gate | Result on the final production |
|---|---|
| L1 | **Strict record false.** All four mid soldiers have 59–88 distinct positions over more than 21 s with run, idle and attack animations, and source positions match. Soldiers 136, 140 and 144 arrive 31–53 ms after emission (within the calibrated frame). The first mid creation, 132, arrived 105.6 ms after emission, a delivery delay outside the ±67 ms bracket. The spawn and movement bytes are byte-identical to attempt 7's tested path (§2), and attempt 7 passes L1 with the same code. L1 is therefore carried by attempt 7 and is unaffected by the fix. This is labelled, not re-fitted. |
| L2 | Pass: hidden enemy AOI reveal and refresh. |
| L3 | Pass: 123 completed loops, 209 damage batches, soldier-attributed deaths and deletions. |
| L4 | Pass: exact 38/52 (tick 50400) and 33/39 (tick 55333) human last hits. |
| L5 | Pass live: exact +24/52 at 43533 and +21/39 at 60733. |
| L6 | Pass. Lines 4893–14625 contain 0 traceback, exception or error lines, no malformed records and no unmatched entries. Received counts are 123 × 127 and 30 × 128 (59 × 128 in attempt 7), 24 × 245, 24 × 248, 24 × 249 and 4 × 472. |
| Correspondence | Pass: 608 completed notifications, none missing from the server capture. |

Final-video frames show the human attacking in mid at game time 00:38, with gold going from
348 to 404 by 00:44. That is consistent with +38 plus passive salary.

Attempt-8 artifacts:

- video SHA-256 `1a94a35025ec6248a940c08797157eec79c7b4edd5a96ac634f5d411223a2fd0`;
- log SHA-256 `2999278f…`;
- clock bracket `[-2.64, 32.06]` ms, from `review/opus_clock_bracket.py`.

Infrastructure note: the venv lacks Pillow, so `gameplay_ui.py` was run with the system
Python. The first launch failed at import before taking any input, and its log is kept as
`attempt-8-gameplay-pil-missing.txt`.

The observer is passive: it decodes, logs and then calls the original receivers. All gameplay
state comes from the replacement server. The APK, OBB, NPKs and native library were not
modified.

Evidence tiers:

- **LIVE.** Spawn, walking, reveal, soldier and tower combat, deaths, last hits and shares.
- **INTEGRATION.** Soldier-on-human damage and kills, death during walk, cast or flight,
  detached missile authorization, OVER, teardown and two-match isolation.
- **INFERRED.** Sight geometry, trigger edges, chase and straight-line bullet flight.

## 5. Integrity and publication

`integrity-opus-review-1.json` is **PASS**. It covers:

- 8 gameplay device restorations (113 documents, neox, APK/OBB/ARM64 and NPKs identical,
  guest unchanged, overlay removed);
- 10 identical backup inventories, gameplay and native;
- retained DB rows and migrations identical (2 accounts and 2 players; no reset);
- the v2 golden;
- an empty index.

`live/device_integrity-attempt-8.json` records the attempt-8 restoration. The database was
stopped at review entry, started without reset, and stopped again at the end. The driver
exited, so both gateway sockets are closed. The final publication audit is
`publication-audit-opus-review-1.json`. Raw videos, logs, screenshots and backups remain under
the ignored `private/`. Screens taken during login show the emulator's Google chooser and
are private only. No staging, commit or push was performed.

## 6. Remaining deferrals (none claimed)

- Native sight-grid, fog and height.
- Trigger physics and tick edges.
- Exact guided-bullet flight and RemoveUnit bullet side effects.
- General pathfinding: the mid detours are a measured bounded table.
- Crowding and push-out (U7).
- Waves 2 and later, scaling, soldier_enhance and special soldiers (7J-2).
- Computer-hero AI (7M).
- The source `ActiveSoldierAI` decompile is ambiguous. If read literally, sleeping soldiers
  popped from the deque would be re-appended. The candidate's reading, which stops ticking
  them until a trigger, is reasonable but INFERRED.
- Dedicated-server parity.
- The carried gates: N1, F2/F4, UDP/KCP, D1–D3.

## Review evidence added

- `FINAL_REVIEW.md`
- `tests/test_opus_review_fixes.py`
- `golden_wave_v2.json` and `golden_wave_v2_replay.json`
- `golden_wave.py` (versioned successor support)
- `implementation_pins_v7.json` and `implementation_pins_v8.json`
- `movement-replay-opus-review-1.json`
- `review/opus_stop_origins.py` and `review/opus_clock_bracket.py`
- `tests-opus-review-{1,2,3}.json`
- `live-acceptance-opus-review-attempt-8.json` and `live/device_integrity-attempt-8.json`
- `live/observer_hashes-completion-client7.json`
- `integrity-opus-review-1.json`
- `publication-audit-opus-review-1.json`
- private `live/attempt-8`, `completion-client7` and the test logs

**FIXED — READY FOR OWNER FINAL ACCEPTANCE**
