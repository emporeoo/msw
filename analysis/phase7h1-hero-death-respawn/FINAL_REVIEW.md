# Phase 7H-1 — independent implementation, architecture and scoping review (Opus)

Reviewer: Claude Opus 5.5, independent of the scoper/implementer (DeepSeek).
Mandate: [OPUS_REVIEW_PROMPT.md](OPUS_REVIEW_PROMPT.md) plus the owner's appended
instructions (review the scoping decisions as critically as the code; full suite including
the 36 excluded tests; database integrity and bounded cleanup; owner-attended live
verification; coincident death/salary ordering against the approved 7G-2B policy; freeze
findings before repairs; stop for owner approval on substantial re-scoping; no commit).

Part A is frozen before any repair. Its SHA-256 (bytes from the top of this file through
the end-of-Part-A marker) is recorded in [review/findings_frozen.json](review/findings_frozen.json).
Later sections never edit Part A.

---

## Part A — frozen pre-repair findings

### A.1 What was checked independently

| Check | Method | Result |
|---|---|---|
| Accepted 7G-2A/7G-2B records | `git hash-object` vs `HEAD` blob; mtimes | 7G-2B closure runner, `tests-closure-1/2.json`, `continuation/golden-candidate.json`, `current_hashes_v4.json`, 7G-2A `prechange/traces.json`: **byte-identical to HEAD** (identical blobs, all mtimes before the 08:57Z freeze). `git diff HEAD -- analysis/phase7g2a-match-runtime analysis/phase7g2b-economy-leveling` is empty. CONFIRMED |
| `pin_supersession.json` | read | exactly two changed production files (`combat_damage.py`, `match_runtime.py`) plus 14 new files. CONFIRMED |
| Reward/respawn tables | own AST literal decoder over the raw recovered protos (no import/execution), plus `hero_death_data.json` | see A.2. CONFIRMED |
| Full regression suite | `run_tests.py review-prerepair`, **no exclusions**, PostgreSQL running | **646 run / 645 successful / N1 sole expected failure / 0 failures / 0 errors / 0 skips / 0 unexpected successes; `coverage_complete: true`; golden reproduced (`8d4951b5…`)**. Record `tests-review-prerepair.json`. CONFIRMED |
| Retained database | `review/db_review.py inspect pre-review` (read-only) | PostgreSQL 18.1 healthy; schemas: only `public`; accounts {2,3}, players {2,3}, one migration `001_guest.sql a684c5e5…`. **No `probe_*` or `phase6b_test_*` schema exists.** Nonsecret snapshot equals the last accepted 7G-2B closure snapshot (`db-after-closure-1.json`) field for field (excluding timestamps). CONFIRMED |

### A.2 Source arithmetic (challenge 1) and assist logic (challenge 2)

Recomputed from the raw tables and from `hero_death_data.json` without `hero_lifecycle.py`:

- `HeroKillGoldModifyProto[0]`: `death_count_bonus 200`, `death_assist_bonus 100`,
  `farm_count 200`, `farm_count_bonus 50`. A fresh victim selects row 0 by
  `cur_death_count == 0`; `more_exp_gold = 0 − enemy/4.6 ≤ 0 < 200`, so the farm loop
  breaks at once (bonus 0); `left_shangjin 0`. `CostShangjinGold` 200 ≤ 1000.
- `ExpGoldShareProto`: the ten `unit_type 1` rows carry `hero_num` 1..5 only, so
  `assist_hero_num == 0` matches none, both protos stay `{}`, all three ratios are 1.0.
  `ExpKillWeightProto[1].weight == 0.0`. **CONFIRMED.**
- Gold `int(200 × 1.0) + 60 = 260`; EXP `int(36 × 1.0 × 1.0 + max(Δ,0) × 0.0) = 36`.
  Twelve level pairs reproduce the REPORT table exactly
  (`[36,32,28] [63,58,52] [144,132,120] [198,183,168]`).
- `CalcUnitRebornTime` (Python 2 integer division in both `/ 1000` and `/ 30`):
  299 999 → 8000, 300 000 → 8000, 330 000 → 8080, 900 000 → 9600, lv 18 at 900 s →
  48000, at ≥ 1680 s → 60000. **The 70 s cap is unreachable on this map** (max
  40000 × 1.5); the cap code is correct but untestable with real rows.
- `GetDistanceUnitToUnit` with the default `need_both_radius=True` is centre distance, and
  `GetHerosByFaction` includes heroes in the reborn registry; the implementation's
  `hypot` over all same-faction heroes matches. **CONFIRMED.**
- `UpdateTimer` subtracts the whole accumulated 500_1 delta, so the reborn can fire up
  to one phase *before* `death_tick + left`; the REPORT's correction of the frozen
  "8000/8499/8500" claim is right. **CONFIRMED.**

### A.3 Findings

Severity is the reviewer's judgement. Class: **defect**, **undisclosed limitation**,
**incorrect justification**, or **acceptable bound**.

#### F1 — 461 kill-event list is wrong on the supported branch (MEDIUM, defect, CONFIRMED)

`statistic_system.RecordKillHeroCount` (`7d99c710.py` 238–287), for an attacker hero with
an empty hero assist list, appends after `FIRST_BLOOD`: the `for … else` **`SINGLE_KILL`
(31)**, and, because `faction_first_blood_list` starts empty, **`FACTION_FIRST_BLOOD`
(19)**. The source list for the supported first solo kill is `[16, 31, 19]`
(`FACTION_WIPE_OUT` 18 would precede 31 if every victim-faction hero were dead).
`_kill_hero_event` emits `[16]`, the test pins `[16]`
(`test_dead_state_health_floor_and_attribution`), the golden carries it, and REPORT §5
claims the payload "matches `ui_notify.py`". The client passes `kill_event` to
`NotifyShowKillEvent`, `NotifyUIShowStreak` and `EmotionOnKillEvent`, so the banner/
broadcast input is incomplete. The extractor did not extract either constant. Bounded fix:
extract both constants, keep a match-scoped `faction_first_blood_list`, emit the source
order, re-derive the golden.

#### F2 — the frozen scope silently departs from the owner-approved master-scope 7H-1 (HIGH, scope, CONFIRMED)

`analysis/phase7-master-scope/SCOPING.md` defines 7H-1 as:
§9 "The bounded proof needs **no new attacker**. The human uses the **existing organic
attack** against an idle enemy computer hero … so DirectKill does not apply";
§23 "reuses 7F-2 organic attack … Generalizes NB-1 drain to hero victims";
§585 "dies with hero rewards/**assists**"; §563 live gate "**Visual reborn proof**";
§185 "UR Unit registry generalization [7H-1 → 7I-1]".
7H-1 SCOPING.md replaces the trigger with a controlled type-7 event, refuses every assist,
declares the visual proof unreachable, and never cites or reconciles the master scope. The
delivered work is a sound **hero death/reward/respawn core with a controlled trigger**, not
the master-scope 7H-1. Whether that is an acceptable 7H-1 is an owner decision; it cannot
be closed as 7H-1 by review alone.

#### F3 — "organic hero melee requires 7M AI movement and 7I-1 towers" does not hold (MEDIUM, incorrect justification, CONFIRMED source / INFERRED feasibility)

The bots are idle at their born points (no AI movement is needed to *be attacked*), and no
tower attacks in this baseline (towers are inert until 7I-1), so neither cited milestone is
a dependency. Faction 1 born rows are near (−500, −500) and faction 2 near (+500, +500):
≈1414 units, ≈39 s at speed 36 — inside the 180 s window (INFERRED; path collision not
live-tested). The real blockers are **project-internal 7F-2 restrictions**:
`basic_attack.validate` pins the target to the `(4039, 4, 42, 0, 0, 2, 1226)` fixture,
`_isolation` refuses any enemy within the secondary-swing radius (the five bots stand
clustered, so the secondary swing would hit other heroes — multi-victim damage and assist
windows become necessary), and chase is unsupported. Those are exactly the UR/attack
generalisation work the master scope assigned to 7H-1.

#### F4 — "a second kill needs the `phase_500_2` combat-status machine" is false for kill #2 (MEDIUM, incorrect justification, CONFIRMED)

`RecordKillHeroCount` reads `enter_combat_status` only under `attacker.cur_kill_count > 2`,
i.e. a **third** kill without dying. Kill #2 needs only the combo check
(`combo_kill_count`, `last_kill_tick`, `DOUBLE_KILL_INTERVAL` 10000 /
`QUINTUPLE_KILL_INTERVAL` 15000, both already extracted), `NORMAL_KILL`/`DOUBLE_KILL`,
`SINGLE_KILL`, no first-blood bonus, and bounty row 1 for a re-killed victim
(`cur_death_count 1`). Because the human cannot die in 7H-1, victims never carry
`cur_kill_count > 0`, so the kill-streak bounty branch is also unreachable. From kill #3
the source does need combat status (entered by `statisticMakeDamage/TakeDamage`, left by
`UpdateFrame_HeroCombatStatus` after 5 s). Refusing all repeat kills is a *defensible
conservative* first slice (fail-closed, no wrong payout), but it is narrower than the
source requires, the stated reason is wrong, and in a live match it means the human can
kill exactly one hero per match. The boundary is acceptable only with explicit owner
approval and a named follow-up.

Human hero death: master scope §9/§405 deliberately proves it in 7I-1 *by a tower*; that
is a sequencing choice, not a source dependency. Its real prerequisites are an enemy
attacker context (only human contexts exist), dead-state gating of movement/commands
(7G-2A lanes, D-gates), the main-unit `NotifyEnterDeathReplay` path, and camera reset on
247. Excluding it from 7H-1 agrees with the master scope (acceptable bound), but
SCOPING's bare "(7I-1)" should say why.

#### F5 — coincident death/salary: frozen scenario contradicts approved policy and is untested (MEDIUM, scoping error + undisclosed omission, CONFIRMED)

Approved 7G-2B policy (`CONTINUATION.md` §3, `FINAL_REVIEW.md` A.2): the combat block
(damage, FX, **death drain**) runs **before** regen/salary, 235 and the final 261 flush;
kill EXP uses **pre-salary** levels. 7H-1 SCOPING §9 scenario 9 instead requires "salary
output precedes the death output". The code is correct *by the approved policy*
(`_lifecycle` → `combat.advance` → `_drain_deaths` before `_phases`), but no 7H-1 test
covers a hero kill in a 1000 ms salary frame and the REPORT never mentions scenario 9.
Bounded fix: add the test under the approved policy; record the scoping correction.

#### F6 — scenario 8 "levels while dead without healing" is not tested (LOW, defect in coverage, CONFIRMED)

`test_dead_hero_still_earns_salary_and_levels_without_healing` checks only gold and the
eventual reborn. Bounded fix: kill at ≈85 s so the 89 s salary level-up lands in the dead
window; assert level 2, `health == 0`, `is_dead`, then reborn at the level-2 maximum.

#### F7 — a cited client fact is wrong (LOW, documentation, CONFIRMED)

SCOPING §2.1 and REPORT §2 say `NotifyUnitReborn.PreNotify` calls `DelUnit` again. That
class (`01913d0a.py` 443–498) has only `RunNotify` and `PostNotify`. The conclusion still
holds for other reasons: server `CombatUnitMgr.DelUnit` (`6ebe9923.py` 125–134) never
`Release_Unit`s a `HERO`, and 251's `PostNotify` registers the client reborn entry before
249 removes the live unit, so 247 resolves through `FindUnit(find_dead=True)`. Fix: an
erratum (SCOPING stays frozen).

#### F8 — the 36 exclusions and the database side effect (resolved by re-run, disclosed honestly)

The host restriction does not apply in the review environment: the suite runs
completely (A.1) and the disclosed `probe_*` / `phase6b_test_*` schemas **do not exist**
(the diagnostic `CREATE SCHEMA` evidently never committed, and killed fixtures left
nothing). Retained rows and migrations are identical to the 7G-2B closure snapshot. No
cleanup is required; nothing was dropped. Acceptable; the original disclosure was honest.

#### F9 — the live tier is incomplete as tooling and its "not observable" premise is wrong (MEDIUM, defect in deliverables, CONFIRMED)

SCOPING §11 promised `run_live.py` **plus observer/device/integrity tooling**. Only the
server driver exists: no fresh device backup, reversible observer staging, client runtime
log capture, or byte-identical restore, so even an executed run would carry no receiver
evidence. The driver fires at 15 s. "Visual observability is not achievable" is also
wrong without any trick: the owner can walk the human to the enemy base (≈40 s) before the
controlled event fires; the faction-2 well (501, 500.01) is beside the born points, so the
reborn is in view too. Per the owner's instruction, live verification is **mandatory**
before closure. Bounded fix: complete the 7H-1 device/observer tooling on the established
7G-2B pattern and make the fire time owner-triggered/late enough for a visual proof.

#### F10 — `settlement_salary` is not checked on the hero branch (LOW, latent defect, CONFIRMED)

Source `_GetDeathRecord` pays nothing when `gaming_settlement_salary` is false; the
soldier path refuses that state, the hero path does not. Unreachable today (always
`True`). Bounded fix: add it to `_hero_death_state`.

#### F11 — 252 health list may include a hero hit by 253 in the same frame (LOW, acceptable bound, INFERRED)

The generalised `_flush_damage` reports every victim damaged in the frame, including a
lethally hit hero whose damage went out as 253. Only reachable when a non-lethal batched
hit and a lethal hero hit share a frame; no bounded fixture does that, the sealed 15 are
byte-identical. Source semantics for that mix: UNKNOWN. Record, do not change.

#### F12 — a death-drain block can leave a hero alive at 0 HP (LOW, acceptable bound, CONFIRMED by inspection)

If `_hero_death_state` passes in `apply_hero_damage` but fails at the next drain (only for
direct calls outside `advance` where state changes in between), the inherited NB-1
pattern retains the queue entry; regen then lifts the hero above 0 and the entry is
skipped. Scheduled events check and drain under one lock in one `advance`, so the
supported paths cannot reach it. Record.

#### Other mandatory challenges — no defect found

- **Packet shapes (3).** 248 args and defaults match `NotifyUnitDie(attacker, victim,
  fake_dead, gold_infos, exp_infos, play_visual, destroy_model, cache_model,
  is_shutdown)`; `gold_infos` value `[(gold,total_gold), add]` after `__HeroAddGold`;
  `exp_infos` after `AddUnitExp`. 461 `PackParms` plain GUIDs; the `kill_data` key set
  matches `KillHero` (all heroes; source skips heroes with `actor is None` — INFERRED all
  ten have actors). Bytes keys (`gold_infos`, `exp_infos`) follow the accepted soldier
  convention; `kill_data` uses str keys — both decode to Python 2 `str` on the client
  (INFERRED harmless). 251 `(unit, left_time)`, 249 `(unit)`, 247 seven arguments. No
  trailing-default trimming applies: every argument is sent explicitly, as the accepted
  soldier 248 does.
- **Recipients (4).** All seven rows enter `combat.events` with no faction/recipient tag →
  `ALL`; two cursors and the real session see each once. CONFIRMED (tests + inspection).
- **Entity lifetime (5).** `heroes` is never popped; `pending_delete` touches only
  `units`; second lethal → `already_dead`; stale queue entries skip on
  `is_dead`/`health > 0`; `close()` clears registry and counters. CONFIRMED.
- **Locks/clocks/OVER (6).** `reborn_phase` runs in `_phases` under the shared RLock;
  lag lumps reach it through `_accumulate`; `_frame` returns before `_phases` after OVER.
  The OVER test sets `engine.game_over` directly rather than via `MatchEnd` (weak but the
  runtime freeze path is covered by 7G-2A tests).

### A.4 Pre-repair verdict

**Engine core: SOUND WITH REQUIRED FIXES** (F1, F5, F6, F7, F9, F10 are bounded).
**Milestone closure as "7H-1": BLOCKED pending owner decisions** on F2–F4 (the master-scope
definition versus the delivered controlled-trigger core) and on the owner-attended live run
(F9). Those are scope decisions, not bounded repairs, so they stop for the owner.

<!-- END OF PART A (frozen) -->

---

## Part B — bounded repairs (after the freeze)

No accepted test, seal or historical record was edited. All changes are to 7H-1-owned,
not-yet-accepted files.

| Finding | Repair | Files |
|---|---|---|
| F1 | Extractor now derives `SINGLE_KILL` (31) and `FACTION_FIRST_BLOOD` (19) from `both/consts.py EKillEvent`; `CombatDamage` keeps the match-scoped `faction_first_blood` list (reset by `close()`, shown in `snapshot()`); `_kill_hero_event` emits the source order `FIRST_BLOOD, [FACTION_WIPE_OUT], SINGLE_KILL, [FACTION_FIRST_BLOOD]`. Test now asserts `[16, 31, 19]` from the derived constants and `faction_first_blood == [1]` | `extract_hero_death_data.py`, both `hero_death_data.json` copies, `combat_damage.py`, test file |
| F5 | New `CoincidentSalaryTests.test_kill_in_a_salary_level_up_frame_settles_before_salary_and_235`: a lethal hit in the 89 000 ms salary/level-up frame produces, in one frame, 253 → kill-driven level-up chain (255/256/262/92) → 461 → 248 → 251 → salary level-ups → 366 → 235 → 261. Kill EXP 36 and the 8000 ms countdown come from **pre-salary** levels (post-salary would be 58 / 10000); the frame's 235 carries the +260 gold; attacker ends level 2 / EXP 38 / gold 713 versus the no-kill baseline level 2 / 2 / 453 | test file |
| F6 | New `test_dead_hero_levels_from_salary_without_healing`: the victim dies 2 s before the 89 s salary, levels to 2 while dead with `health 0`, `is_dead`, `status DIE`, then reborns at the level-2 maximum and 247 carries it | test file |
| F10 | `_hero_death_state` refuses `settlement_salary == False` before any mutation; new `test_settlement_without_salary_is_refused_before_mutation` | `combat_damage.py`, test file |
| F7 | Erratum in REPORT §2 (SCOPING stays frozen) | `REPORT.md` |
| — | Re-pinned with the existing `pin_implementation.py`; runner constants updated. The supersession set is still exactly `combat_damage.py` + `match_runtime.py` | `current_hashes.json`, `pin_supersession.json`, `run_tests.py` |

Not repaired: **F2–F4** (scope; owner decision), **F9** (live tooling/run; depends on the
owner's scope decision and needs owner attendance), **F11/F12** (acceptable bounds,
recorded). F8 needed no action.

Golden: only the three 461 frames changed (msgpack `91 10` → `93 10 1f 13`); the 15 sealed
7G-2B scenarios still digest to `2df0c2db…` (historical seal `a7b6c4e0…`); two
regenerations are byte-identical. New candidate `09e26578…`; the pre-repair candidate is
kept as `private/review/golden_candidate.pre-repair.json`. `scoping_frozen.json` is a
pre-implementation record and is left untouched; its derived-data hash `8e5acaf5…` is
superseded by `2bd7b1d9…` for the reason above.

## Part C — re-verification

| Item | Result |
|---|---|
| Full suite pre-repair, no exclusions (`tests-review-prerepair.json`) | 646 run / 645 successful / N1 only / 0 F / 0 E / 0 skip / 0 unexpected; `coverage_complete: true` |
| Full suite post-repair, no exclusions (`tests-review-postrepair.json`) | **649 run / 648 successful / N1 only / 0 F / 0 E / 0 skip / 0 unexpected; `coverage_complete: true`; golden `09e26578…` reproduced** |
| 7H-1 module alone | 39 tests OK |
| Database (`review/db-pre-review.json`, `review/db-post-suite.json`) | only `public`; accounts {2,3}, players {2,3}, migration `001_guest.sql a684c5e5…`; nonsecret snapshot identical before and after both suites and identical to the 7G-2B closure snapshot; nothing dropped, never reset; cluster returned to its initial stopped state |
| Recovered-source pins | 23 entries, `source_hashes.json` unchanged by re-derivation |
| Not rerun | native probes (none relevant), live client (F9, pending owner) |

Post-repair production hashes: `combat_damage.py 09f79c53…`, `match_runtime.py dbe67306…`
(unchanged by the review), `hero_death_data.json 2bd7b1d9…`, test file `5054c104…`.

## Part D — verdict

**Engine core (death settlement, rewards, respawn, ordering, delivery, lifetime, OVER):
SOUND after the bounded repairs above.**

**Milestone 7H-1 as defined by the master scope: NOT CLOSED — owner decisions required.**

1. **Scope (F2–F4).** Either approve a re-scope that names the delivered work (controlled
   trigger, one first-blood kill, no assists) as 7H-1 and moves organic hero attack,
   repeat kills and assists into a named follow-up, with SCOPING justifications corrected
   (no 7M/7I-1 dependency; kill #2 does not need `phase_500_2`); or extend 7H-1 to the
   master-scope definition (organic 7F-2 attack generalised to hero targets incl. the
   secondary swing, assists, kill #2).
2. **Live (F9).** Mandatory before closure: complete the device backup/observer/restore
   tooling and run the owner-attended original-client proof of
   253/258/461/248/251 → 249 → 247 with receiver evidence (runtime log, screenshots) and a
   byte-identical device restoration record.

### Gates carried forward

N1; 7G-2B F1 (to 7K); F2; F4; UDP/KCP; reconnect; SendGameLoaded; D1–D3; 180 s capture
boundary; plus from 7H-1: repeat hero kills refused (kill #2 source-reachable, kill #3+
needs combat status), hero assists/shares refused, organic hero-target attack absent, human
hero death (7I-1 by master-scope sequencing), heroes not in the mapper (INFERRED no-op),
`visible_dict` constant (UNKNOWN), F11, F12, live tier pending.

Publication audit (`publication_audit.py`, read-only): **clean, 41 proposed paths, 0
findings**. To satisfy its digest rule without weakening it, the review's own hash records
were restructured after they were written, with the same values: `review/findings_frozen.json`
lists `{path, sha256}` objects, and the DB records list migrations as `{version, sha256}`.
Part A's hash still verifies.

## Part E — owner decision and live-tier status

**Scope (F2–F4): owner chose "Re-scope + follow-up".** It is recorded in
[SCOPING_ADDENDUM.md](SCOPING_ADDENDUM.md) with the corrected justifications. 7H-1 closes
as the controlled-trigger, first-kill, no-assist core. Organic hero-target attack, assists,
repeat kills and the organic visual proof move to a proposed **7H-2**.

**Live (F9): tooling built; run not executed.** The owner asked for the run to be driven
over ADB without manual attendance. Built:

- [live/device_session.py](live/device_session.py): backup / observer / stage / launch /
  cleanup, a phase-local copy of the accepted 7G-2B pattern that writes
  `live/device_integrity.json`;
- [live/ui.py](live/ui.py): recorded taps and screenshots;
- `run_live.py`: proximity-or-fallback trigger, background screenshot and runtime-log
  capture at fire / probe / dead / dead-late / reborn / final, and `live_summary.json`.

A **fresh read-only backup** was taken (113 document hashes; ARM64 `63a1f6e4…` and the
retained guest present; app force-stopped). The next step, **staging** the reversible
observer, `neox.xml` and `server_list` on the emulator, was **refused by the session's
permission classifier**. A later read-only `adb shell ls` was refused as well. No overlay
was pushed and nothing on the device was written. PostgreSQL was started for the run and
stopped again. 7H-1 therefore stays **NOT CLOSED** until the live run is executed with
permission for device writes.

Final records after this part: `tests-review-final-2.json` **649 run / 648 successful /
N1 only, no exclusions, `coverage_complete: true`, golden `09e26578…`**. The retained DB
is unchanged (`review/db-post-final-2.json`, only `public`). The publication audit is
clean (47 paths). The pin set is re-pinned with the review and live tooling, and the
changed-production set is still exactly `combat_damage.py` + `match_runtime.py`.

## Part F — original-client live verification (owner-authorised autonomous ADB run)

**Result: PASSED — receiver evidence CONFIRMED; visual proof PARTIAL (labelled below).**
Record: [live/live_verified-attempt-3.json](live/live_verified-attempt-3.json), 17/17
checks. Raw logs and screenshots stay in ignored `private/`.

**Attempt 2 (failed, recorded):** DeepSeek's driver never started the guest-proof watcher
that the hall gateway waits for before AccountAvatar creation. The client got CONNECTED,
then closed after 11 s (Prompt Code 42). This is the F9 tooling defect, and it is the same
failure as the 7G-2B `live1`–`live4` attempts. The device was restored byte-identically
([device_integrity-attempt-2.json](live/device_integrity-attempt-2.json)).

**F9 tooling fix (analysis tooling only, no production change):**
- `run_live.py` now builds the retained-guest bridge, checked against the backup hash so it
  can never create a credential, and runs the phase-local copy of the accepted 7G-2B
  watcher, [live/guest_proofs.py](live/guest_proofs.py) (same predicates; 7H-1 epoch and
  run root).
- `device_session.py` builds a fresh epoch, injects the read-only receiver observer
  [live/client_observer.py](live/client_observer.py) for opcodes
  252/253/258/262/461/248/251/249/247, and launches through the original `.Launcher`.

**Attempt 3 (passed).** Flow:
- Fresh backup verified on stage (113 documents, ARM64 `63a1f6e4…`, retained guest);
  endpoint `192.168.1.42:22104` only.
- Google chooser dismissed with Back, no account selected; retained guest confirmed;
  stock service notice and privacy prompts accepted.
- Original login proved by the connected/created/promoted/guest-online proofs, with the
  retained guest resolved (`LOAD`, account 2 / player 2).
- HallUI → MATCH → PvE Clash → Easy → Match → Accept → Captain America.
- The human walked toward the enemy base. The driver fired on its own at tick 86 733,
  reason `near_victim`, distance 237.

Received by the original client in source order, with every handler completed:

| Opcode | Client tick | Content |
|---|---:|---|
| 253 | 90 717 | lethal, victim health 0 |
| 258 | 90 717 | EXP 6 → 64 (+58) |
| 461 | 90 717 | events `[16, 31, 19]`; KDA 11 = 1/0/0, 16 = 0/1/0; `gold_obtain_info` +260 |
| 248 | 90 717 | gold 456 → 716; victim `is_dead` |
| 251 | 90 717 | `left_time` 10 000; client `reborn_line_time` 100 717 |
| 249 | 90 785 | next frame |
| 247 | 100 309 | (501, 500.01), health 2322.88 = level-2 maximum, alive |

The victim reached level 2 through salary between scheduling and the lethal hit. Kill EXP
therefore came from the level-2 row (`int(58 × 1.0)`), and the countdown is the level-2
10 000 ms. Both are independently derived from `hero_death_data.json`, and they are the
coincident-level case F5 tests. The reborn came 408 ms before `death + left`, inside one
500 ms phase, as source `UpdateTimer` does. 18 receiver entries / 18 completions; **0
observer errors, 0 tracebacks, 0 `UIKillHeroEvent failed` warnings.** The server record
agrees (death tick 90 733, 260 gold, 58 EXP, events `[16, 31, 19]`, reborn 10 000, final
alive at the well, empty registry, collision masks unchanged, both events applied).

**Visual: PARTIAL, not a visual death/reborn proof.** On screen: the "First K.O." banner
with both Captain America portraits, score 1–0, kill counter ×1, gold 719, and the
enemy-portrait respawn countdown 9 → 5 → 0 (`dead`, `dead-late`, `reborn` captures). The
victim model was ~237 units beyond the camera, so its death and reborn animations are
**not** visible. The human was blocked by base geometry at that distance.

**Restoration and data:** [device_integrity-attempt-3.json](live/device_integrity-attempt-3.json)
— 113 documents, `neox.xml`, APK/OBB/native/NPKs byte-identical; guest unchanged; overlay,
`server_list` and client-generated extras removed; client stopped. PostgreSQL retained
rows/migrations are identical before and after (`review/db-post-live.json`), and the
cluster is back to stopped. No gateway port is listening.

**Closure record:** `tests-review-closure.json` — 649 run / 648 successful / N1 only, no
exclusions, `coverage_complete: true`, golden `09e26578…`; re-pinned with the final live
tooling; production supersession still exactly `combat_damage.py` + `match_runtime.py`.

### Final verdict

**7H-1 (owner-re-scoped core): SOUND — bounded-complete, pending owner commit.**
Carried: the gates listed in Part D, plus the visual victim-model death/reborn proof
(→ 7H-2 organic play).
