# Phase 7H-1 — Hero death, hero-kill rewards and respawn

Baseline `b59496d594e6dd1b64b60f744319bdb74b315097` (owner-closed 7G-2B, clean tree,
`HEAD == origin/main`). Frozen scoping: [SCOPING.md](SCOPING.md) +
[scoping_frozen.json](scoping_frozen.json) at `2026-10-18T08:58:05Z`, before any
production or test change.

**Status: implemented, tested and golden-verified; independently reviewed — see
[FINAL_REVIEW.md](FINAL_REVIEW.md). The review repaired bounded defects (the 461 kill-event
list, missing coincident-salary and level-while-dead tests, a latent settlement refusal)
and found that the frozen scope departs from the master-scope 7H-1; the owner re-scoped 7H-1
([SCOPING_ADDENDUM.md](SCOPING_ADDENDUM.md)); the original-client run then passed
(FINAL_REVIEW Part F, [live_verified-attempt-3.json](live/live_verified-attempt-3.json)).** Nothing is staged, committed or
pushed. Where this report and FINAL_REVIEW.md disagree, FINAL_REVIEW.md is current.

---

## 1. What the milestone delivers

A real, existing enemy computer hero can now be killed by the match's own authoritative
damage path, paid a correctly attributed hero kill, kept dead for the source-derived
countdown and revived at its faction well with source-restored state and the source
notification sequence — in the project-owned server, with the packet shapes the original
client's own handlers expect.

| Capability | Tier |
|---|---|
| Hero victim accepted by the authoritative damage path with a full fail-closed matrix | **CONFIRMED (test)** |
| Source death settlement: HP floor, `is_dead`, `status = DIE`, death tick/position | **CONFIRMED (test)** |
| 253 → 258 → 461 → 248 → 251, then 249 next frame, then 247 after the countdown | **CONFIRMED (test, byte-level)** |
| Solo hero-kill reward: 200 bounty + 60 first blood gold, 36 EXP at equal level | **CONFIRMED (test + independent oracle, 12 level pairs)** |
| Source respawn countdown from `ExpConfigProto.reborn_time_pvp` (8000 ms at level 1) | **CONFIRMED (test + oracle)** |
| Respawn at the faction well (501.0, 500.01) with full health/mana and `NORMAL` status | **CONFIRMED (test)** |
| Dead hero keeps earning salary gold/EXP and can level while dead | **CONFIRMED (test)** |
| OVER freezes the respawn countdown | **CONFIRMED (test)** |
| One event, one reward, one timer per kill under two sessions and two drivers | **CONFIRMED (test)** |
| Fifteen sealed 7G-2B golden scenarios still byte-identical | **CONFIRMED (golden digest)** |
| Original client receives 461/248/251/249/247 | **NOT EXECUTED** (§9) |
| Original dedicated-server parity | **UNKNOWN, never claimed** |

---

## 2. Source evidence

Every table is derived by [extract_hero_death_data.py](extract_hero_death_data.py) through
the project's constrained AST literal reader; no recovered module is imported or executed.
[source_hashes.json](source_hashes.json) pins all 22 cited recovered files.
[hero_death_data.json](hero_death_data.json) is the derived table the server loads, and it
is byte-identical to `server/combat_gateway/hero_death_data.json`.

**CONFIRMED (source)** — the pipeline reproduced, from `gcore/systems/unit_system.py`
`KillUnit`:

1. `is_gameover` / already-dead guard, then `last_death_position`.
2. A hero victim does **not** touch `kill_soldier_cnt`.
3. `_GetDeathRecord` → `ExtractAssistsInfo` → `_CalcGoldAndExp`. **Rewards are paid before
   `unitDie()`.** `ExtractAssistsInfo` explicitly removes the attacker from the assist
   list, so a solo kill yields `assist_list == []`.
4. `unitDie()` sets `health = 0, is_dead = True, status = DIE(1)`; then
   `ForceStopMove` and `_DeathRemove` (release for death/mapper, clear buffs and passive
   spells). **No unit deletion.**
5. `_DeathRecord` → `KillHero` → `RecordKillHeroCount` → **461
   `NotifyUIKillHeroEvent`**.
6. **248 `NotifyUnitDie`** with hero `gold_infos`/`exp_infos` and
   `is_shutdown = last_kill_count >= 3`.
7. `finally`: `_DeathRegisterReborn` → `CalcUnitRebornTime` → **251
   `NotifyRegisterUnitReborn(unit, left_time)`**.
8. `yield 1`: **249 `NotifyDelUnit`** on the next frame. `delay_del_time` defaults to −1
   and hero death never sets it.

**Entity lifetime is retained, not deleted/recreated.** The server keeps the hero object
in the reborn registry and `RebornUnit` re-adds it; only the client's local unit is
deleted by 249 and re-created by 247. *(Review erratum F7: `NotifyUnitReborn` has no
`PreNotify`. The retention evidence is server `CombatUnitMgr.DelUnit`, which never
`Release_Unit`s a `HERO`, and 251's `PostNotify`, which registers the client reborn entry
before 249 removes the live unit.)* The soldier 248/249 lifecycle was therefore
**not** reused by assumption.

**CONFIRMED (source)** — respawn, from `CoreGameUpdateFrame` / `UpdateFrame_UnitReborn` /
`RebornUnit` / `CalcUnitRebornTime`:

- the reborn countdown runs in the `500_1` slot (accumulator starts at total ≥ 100 ms),
  exactly the slot 7G-2A reserved and 7G-2B documented as "reborn is not in this
  milestone";
- `UpdateTimer(delta)` decrements every entry by the **whole 500 ms phase delta**, so a
  hero registered mid-phase is over-credited by at most one phase. This is the source's
  own behaviour and is reproduced, not "fixed";
- `RebornUnit` → `statisticOnReborn` (clears the assist window), `unitInitForBorn`
  (`health = max_health`, `mana = max_mana`, `is_dead = False`, `status = NORMAL(2)`,
  `resource = max_res` only for `ENERGY`), faction well position for a hero,
  `unitInitForMapper(..., 0.0, is_computer)`, `AddUnit`, `RemoveUnitReborn`, **247**;
- `CalcUnitRebornTime` uses `ExpConfigProto[lv]['reborn_time_pvp'] * 1000` because
  `pvp_5v5_match_pre_com` has no `exp_key_list`, and `sync_5v5_basic_com` has no
  `ex_reborn_time_ratio` (the extractor fails closed if either appears). At
  `tick_time_sec < 300` the ratio is 0, so **level 1 = 8000 ms, level 2 = 10000 ms,
  level 3 = 12000 ms**.

**CONFIRMED (source)** — hero-kill reward, from `_CalcGoldAndExp_Hero`:

- a solo kill gives `assist_hero_num = 0`; every `unit_type 1` row of
  `ExpGoldShareProto` carries `hero_num` 1..5, so no row matches and all three ratios are
  the source defaults 1.0;
- `ExpKillWeightProto[1].weight == 0.0`, so the total-EXP difference term is exactly 0;
- `CostShangjinGold` on a fresh victim selects bounty row 0 by `cur_death_count`,
  `death_count_bonus = 200`, `farm_count = 200 > 0` so the farm bonus is 0;
- `first_blood_reward = 60` when `statistic_system.is_first_blood`, applied **before**
  `RecordKillHeroCount` clears it;
- `int(base_kill_exp × HeroLevelDiffExpProto[attacker.lv − victim.lv] × 1.0 + 0 × 0.0)`.

**Derived result: 260 gold and 36 EXP for the match's first solo hero kill at equal
level.** At attacker level 1 / victim level 2 the ratio is 1.1 → `int(58 × 1.1) = 63` EXP.

---

## 3. Implementation

| File | Change |
|---|---|
| `server/combat_gateway/combat_damage.py` | hero-victim entry points, hero death settlement, hero-kill rewards/statistics, reborn registry and respawn, `snapshot`/`close` |
| `server/combat_gateway/match_runtime.py` | `phase_500_1` now runs `combat.reborn_phase(delta)`; 500_2 stays reserved |
| `server/combat_gateway/hero_lifecycle.py` | new: pure source-shaped arithmetic over `hero_death_data.json` |
| `server/combat_gateway/hero_death_data.json` | new: derived tables |
| `server/combat_gateway/tests/test_phase7h1_hero_death.py` | new: 36 tests (39 after the review) |

No parallel scheduler, economy or result calculator was created. `MatchEconomy.add_unit_exp`,
the shared attribute model and the existing 252/253 damage flush are reused unchanged.

### 3.1 Entry points

- `hero_victim(guid)` — resolve a registered hero victim.
- `apply_hero_damage(context, victim, base, damage_type=7)` — the controlled, source-backed
  damage event. Validates, decides every unsupported branch **before any health mutation**,
  then reuses `_apply_health` → `_drain_deaths`.
- `schedule_hero_damage(event_id, due, context, victim, base)` — the same event on the
  match clock; the scheduled loop dispatches on the victim type.

The accepted soldier `apply_direct_damage` contract is untouched: its guard sequence, its
signed overkill, its reward path and its 248/249 bytes are unchanged, and
`test_soldier_death_contract_is_untouched` pins the sequence.

### 3.2 Frame ordering reproduced

```
death frame:  253 NotifyDamage → 258 NotifyUnitExp (or the level-up chain)
              → 461 NotifyUIKillHeroEvent → 248 NotifyUnitDie → 251 NotifyRegisterUnitReborn
next frame:   249 NotifyDelUnit
+ 8000 ms:    247 NotifyUnitReborn   (emitted from phase_500_1, before that frame's 235)
```

This matches `KillUnit`'s order (rewards before `unitDie`, `KillHero` inside
`_DeathRecord`, `NotifyUnitDie` at step 14, reborn registration in the `finally`, 249 after
`yield 1`). The runtime's `_phases` order (500_1 → 500_2 → 500_3 regen → 1000 salary/235)
is the source's `CoreGameUpdateFrame` order.

### 3.3 Fail-closed matrix (checked before any mutation)

`game_over`, `is_no_die`, unknown hero, same-faction/self victim, already dead, stale
context, dead or non-human attacker, identity drift, `invincible`, `immune_damage`, a
non-zero `immune_health_pct`, `fake_dead`, `reward_proxy`, non-hero unit type, an
unsupported level, cross-layer, `in_different_space`, a second hero in the assist window,
another attacker-faction hero within 103 units, a non-integral or non-type-7 damage value,
a bound movement lane or an active attack cast on the victim, and **any hero kill after
the first**. Each returns `applied=False` or raises `UnsupportedCombat` with no HP, reward,
event or timer change.

### 3.4 Clock, locks and teardown

One `MatchRuntime` clock; one `CombatDamage.lock` (RLock) shared by the runtime; no new
lock. `reborn_phase` runs inside `_phases` under that lock, appends to `combat.events`, and
`_copy_combat` journals it in the same frame. A lag lump advances the reborn timers through
the existing `_accumulate`, like regen and salary. `close()` clears the registry and resets
the match-scoped counters, so a requeued match starts clean.

---

## 4. Numeric results (independent oracle)

[hero_death_oracle.py](hero_death_oracle.py) re-reads the derived tables and re-implements
the formulas **without importing** `hero_lifecycle`, so a mistake in the production helper
cannot hide behind itself. `IndependentOracleTests` compares the engine's `deaths` record
and the 251 payload against the oracle for victim levels 1–4 × attacker levels 1–3:

| victim lv | attacker lv 1 | attacker lv 2 | attacker lv 3 |
|---|---|---|---|
| 1 (kill EXP 36) | 36 EXP / ratio 1.0 | 32 EXP / ratio 0.9 | 28 EXP / ratio 0.8 |
| 2 (kill EXP 58) | 63 EXP / ratio 1.1 | 58 EXP / ratio 1.0 | 52 EXP / ratio 0.9 |
| 3 (kill EXP 120) | 144 EXP / ratio 1.2 | 132 EXP / ratio 1.1 | 120 EXP / ratio 1.0 |
| 4 (kill EXP 153) | 198 EXP / ratio 1.3 | 183 EXP / ratio 1.2 | 168 EXP / ratio 1.1 |

Gold is 260 in every row: bounty row 0 is selected by the victim's own
`cur_death_count == 0`, not by level, and the first-blood bonus is unconditional on the
supported branch. All twelve pairs are asserted against the oracle at run time.

Countdown and bounty are asserted directly: `reborn_time_ms(1, 0) = 8000`,
`(1, 299999) = 8000`, `(1, 300000) = 8000`, `(1, 330000) = 8080`, `(1, 900000) = 9600`,
`(18, 9000000) = 60000`; bounty row 0 = 200 gold / 100 assist gold; `MAX_SHANGJIN = 1000`;
`kill_weight(0) = 0.0`; `level_diff[0] = 1.0`, `level_diff[-2] = 1.2`.

---

## 5. Wire results

Decoded from the production journal (`golden_candidate.json`, scenario
`level_one_solo_hero_kill`):

```
253 NotifyDamage              [Ext43(11), Ext43(16), 0, 7, 2140, False, False, False, True]
258 NotifyUnitExp             [Ext43(11), 36, 36]
461 NotifyUIKillHeroEvent     [11, 16, [],
                               {'event': [16, 31, 19],   # review F1: was [16]
                                '11': [1,0,0], '12': [0,0,0], …, '16': [0,1,0], …,
                                'vs': {1: 1, 2: 0},
                                'gold_obtain_info': {b'11': [[560, 560], 260]},
                                'cur_kill_count': 1,
                                'victim_cur_death_count': 1,
                                'victim_left_shangjin': 0}]
248 NotifyUnitDie             [Ext43(11), Ext43(16), False, {b'11': [[560,560], 260]},
                               {b'11': 36}, True, False, False, False]
251 NotifyRegisterUnitReborn  [Ext43(16), 8000]
249 NotifyDelUnit             [Ext43(16)]                (next frame)
247 NotifyUnitReborn          [Ext43(16), 501.0, 500.010009765625, True, [True, True],
                               {'is_dead': False, 'fake_dead': False}, 2140.0]
```

Every row is `ALL`-scoped. `461`'s `PackParms` returns plain integers for attacker and
victim (not unit references) and a `kill_data` map keyed by `str(guid)`, matching
`ui_notify.py`. `gold_obtain_info` carries the post-grant `(gold, total_gold)` pair and the
shown amount, matching `__HeroAddGold` and `DisplayExpAndGold`. `500.01` is float32 on the
wire because `notify_frame` packs with `use_single_float=True`, the project's established
convention; the error is ~1e-5 world units.

---

## 6. Tests

**Review re-runs supersede this section: `tests-review-postrepair.json` is 649 run / 648
successful / N1 only with no exclusions (`coverage_complete: true`); see FINAL_REVIEW.md
Part C. The text below is the implementer's original record.**

**Accepted record `tests-final.json` (after the final re-pin; `tests-full-5.json` and
`tests-review-baseline.json` are identical): 610 run / 609 successful / N1 the sole
expected failure / 0 failures / 0 errors / 0 skips / 0 unexpected successes.**
36 tests were excluded for two host-level restrictions and are listed by id in the record:

- `server.persistence.tests.test_guests.PostgreSQLTests` (19) — the host terminates any
  process that connects to the retained PostgreSQL cluster, with **and** without the
  sandbox bypass (`SIGTERM` at `psycopg.connect`; a plain `SELECT 1` probe is killed the
  same way).
- `server.combat_gateway.tests.test_phase7g2b_tooling` and
  `…test_phase7g2b_closure.RedactionPinTests` (17) — the sandbox denies the recursive
  cleanup of their `TemporaryDirectory` fixtures under
  `analysis/phase7g2b-economy-leveling/private`.

`coverage_complete: false` is recorded in the JSON so this can never be mistaken for a full
green run. Neither restriction touches 7H-1 production code; Opus must re-run the suite in
an unrestricted environment before closure.

Attempts are all preserved and labelled: `tests-full-3.json` (failed: the PostgreSQL
cluster was stopped, so the DB tests errored and the tooling fixtures were blocked),
`full-1`/`full-2` (terminated by the host guard, log only), `full-4`, `full-5`,
`review-baseline` and `final` (identical results; `final` is the last record).

### Coverage map

| Requirement | Tests |
|---|---|
| Valid damage/death, exact HP, attribution, statistics, no hero deletion | `test_lethal_damage_settles_once_with_the_source_notification_order`, `test_dead_state_health_floor_and_attribution`, `test_hero_entity_is_retained_not_deleted`, `test_reward_amounts_are_the_independently_derived_values` |
| Soldier path unchanged | `test_soldier_death_contract_is_untouched` |
| Respawn threshold, catch-up, restoration, payload | `test_reborn_fires_on_the_first_phase_at_or_after_the_countdown`, `test_countdown_never_fires_with_a_phase_still_remaining`, `test_catch_up_advance_produces_exactly_one_reborn`, `test_reborn_restores_source_state_and_position`, `test_reborn_registration_carries_the_source_countdown` |
| Dead-hero salary/EXP/level | `test_dead_hero_still_earns_salary_and_levels_without_healing`, `test_dead_hero_keeps_zero_hp_until_the_countdown_expires` |
| Unsupported branches refuse before settlement | `test_repeat_hero_kill_is_refused_before_settlement`, `test_scheduled_repeat_hero_kill_is_recorded_as_rejected`, `test_unsupported_victims_are_refused_without_mutation`, `test_immunity_and_space_refusals`, `test_game_over_refuses_before_settlement`, `test_assist_in_window_is_refused_before_settlement`, `test_nearby_ally_is_refused_before_settlement`, `test_dead_victim_refused` |
| One event/reward/timer per kill, two sessions, two drivers | `test_each_scope_sees_each_event_once`, `test_two_sessions_do_not_duplicate_or_drop`, `test_concurrent_drivers_settle_once` |
| OVER freeze, fresh match | `test_over_freezes_the_reborn_timer`, `test_fresh_match_carries_no_hero_lifecycle_state` |
| Teardown race | `test_teardown_during_the_dead_window_leaves_no_orphan` |
| Independent expectations | `IndependentOracleTests` (3 tests, 12 level pairs) |
| Real match integration (10 heroes, lane, lifecycle) | `test_real_match_hero_kill_and_reborn_cycle`, `test_real_match_driver_schedule_nonlethal_then_lethal`, `test_real_match_delivers_each_event_once_to_the_session` |

---

## 7. Golden evidence

`run_tests.py` recomputes [golden_candidate.json](golden_candidate.json) and requires byte
identity:

- **sealed 7G-2B replay** — 15 scenarios / 1,427 frames, digest
  `2df0c2dbc059ae731c0ca0e8482d99383d0d601522a09dcfaecd6ecdec497689`, historical seal
  `a7b6c4e06c0d3b2317b6e866dd6dbbe9d934bd1e27a3ba5062b6a4641f60218c`. Unchanged from the
  accepted 7G-2B candidate, i.e. **7H-1 changed no historical wire output**.
- **7H-1 candidate** — 3 scenarios / 60 journal rows, digest
  `8d4951b5b6615d2d4392f9ae2c0c94a7910c3ec424512382c922a7120c4c6282`, reproducible
  byte-identically across two runs (`private/golden-repeat.json`, compared in-process).

The golden harness is phase-local and read-only with respect to production code.

---

## 8. Pin and seal integrity

`pin_supersession.json` records exactly which bytes 7H-1 changed:

| Path | Previous | Why |
|---|---|---|
| `server/combat_gateway/combat_damage.py` | 7G-2B hash | hero victim, death settlement, reborn |
| `server/combat_gateway/match_runtime.py` | 7G-2B hash | `phase_500_1` reborn countdown |

plus 12 files that are new in 7H-1. The 7G-2B closure runner, its two records, the 7G-2B
golden candidate, the 7G-2A traces and every earlier seal are **byte-identical**; the 7H-1
runner reuses only the byte-verified guard functions and re-checks the 7G-2A preserved
hashes, the 7G-2B test supersession and the F8 redaction.

---

## 9. Original-client evidence — prepared, not executed

> **Superseded by the review: executed and PASSED** (receiver evidence for
> 253 → 258 → 461 → 248 → 251 → 249 → 247, zero client errors, byte-identical restore;
> visual proof partial — banner/score/countdown on screen, victim model off-screen). See
> FINAL_REVIEW Part F. The text below is the implementer's original record.

**Not executed. No live claim is made for 7H-1.**

- The bounded driver [run_live.py](run_live.py) is written: it schedules one non-lethal
  (500) and one lethal event on the match clock through `apply_hero_damage`, records state
  at each change, and stops after a 22 s proof window. It never writes HP/dead/reborn/
  position, never fabricates a result packet and never moves the clock.
- It **starts**: a 20 s bind probe bound `192.168.1.42:22104/22105` and emitted
  `listeners_bound` / `combat_listener_bound`
  (`private/live/attempt-1.json`, a bind probe only — **not** an acceptance record).
- It **cannot complete in this session**: the L0 retained-guest entry needs the project
  PostgreSQL, and the host terminates any process that connects to that cluster (§6). The
  same restriction blocks the 19 real-PostgreSQL tests.
- Device state: MuMu `127.0.0.1:16384` and `emulator-5554` were reachable and were **not
  modified**; no client was launched, no overlay staged, no capture written. Ports
  22104/22105 are free again. The retained guest, the database and the 113 client
  documents are untouched by 7H-1.

Owner/Opus command once the cluster is reachable:

```
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/run_live.py ^
    --prove-hero-death --out analysis/phase7h1-hero-death-respawn/private/live/attempt-2.json
```

Expected: 253/258/461/248/251, then 249, then 247 with `(501.0, 500.01)` and full health,
one `kill_count`, gold +260 and EXP +36, all inside the unchanged 180 s gateway window
(the countdown is 8000 ms at level 1 / 10000 ms at level 2).

**Visual observability is not achievable in this milestone.** The enemy computer hero
stands at its born position ≈1400 world units from the human spawn, outside the camera.
7H-1 therefore claims client *receipt and state*, not a visible kill, and says so rather
than manufacturing one with a teleport, a camera trick or a fabricated hero entity.

---

## 10. Deviations from the frozen scope

Recorded as an addendum rather than a rewrite of [SCOPING.md](SCOPING.md).

1. **No separate `hero_statistics.py`.** The statistic state lives on `HeroState` (one
   state object per hero, no second store) and the arithmetic lives in `hero_lifecycle.py`.
   This is more cohesive than the anticipated split and changes no behaviour.
2. **`_flush_damage` was generalised** from a hard-coded `self.target` to a per-victim
   health map, so a hero can be damaged in the same frame as the soldier fixture. The
   soldier-only byte output is unchanged (`test_soldier_death_contract_is_untouched` and
   the sealed golden both confirm it).
3. **Hero HP is floored at 0** inside `_apply_health`; the soldier fixture keeps its
   accepted signed-overkill value, which its own tests pin.
4. **The countdown's phase granularity** was measured, not assumed: because
   `UpdateTimer` consumes whole 500 ms phase deltas, the reborn fires on a phase boundary
   at most one phase *before* `death_tick + left_time`. This is the source's behaviour; the
   tests assert the real bound (`death_tick + left − 500 … + 500 + one frame`) instead of a
   false exact-tick claim.
5. **`exclusive_owner` is not set on a hero victim**, because the project overloads that
   field as "last damager" for the soldier fixture and setting it would corrupt the
   summon-ownership check in `context()`.
6. **The 7H-1 runner had to replace one locale-dependent historical reader.** The accepted
   `run_tests_rescoped.phase_targets()` uses `Path.read_text()` without an encoding and
   fails under `PYTHONUTF8=1` on a non-UTF-8 byte in the 7G-2B
   `owner_approval.json`. The 7H-1 runner re-implements that guard with a byte-pinned,
   encoding-tolerant read and keeps the same hash checks. The historical runner is not
   modified.

## 11. Carried gates

- **N1** — still the sole expected failure.
- **7G-2B F1** — omitted attack-speed cooldown-UI rescale notification; **deferred to 7K**,
  deliberately not fixed here.
- **F2** — WAN send backpressure; **F4** — simultaneous duplicate hero selection;
  **UDP/KCP**; **reconnect**; **SendGameLoaded** external callback; **D1–D3**;
  **180 s production capture boundary**. All unchanged.
- New, carried from this phase: **repeat hero kills are refused** (they need the
  `phase_500_2` combat-status and kill-streak state machine, i.e. 7M/7I); **hero assists
  and multi-recipient shares are refused**; **organic hero-on-hero melee does not exist**;
  **heroes are not registered in the mapper**, so `unitReleaseForMapper` /
  `unitInitForMapper` have no counterpart and are recorded as explicit no-ops;
  **`visible_dict` uses the accepted `[True, True]` convention** because the project has no
  sight model.

## 12. How to reproduce

```
# PostgreSQL must be reachable for the 19 integration tests
.venv\Scripts\python.exe -m server.persistence.dev_db start
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/run_tests.py review-1
.venv\Scripts\python.exe -m server.persistence.dev_db stop

# derivation and golden
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/extract_hero_death_data.py
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/golden_hero_death.py \
    --out analysis/phase7h1-hero-death-respawn/private/golden-review.json \
    --compare analysis/phase7h1-hero-death-respawn/golden_candidate.json

# publication audit (read-only)
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/publication_audit.py
```

In an unrestricted environment `run_tests.py` needs no `--exclude` arguments; the
exclusions exist only to record what this session's host refused to run.
