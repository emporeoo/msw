# Phase 7H-1 — Hero death, hero-kill rewards and respawn

**Status: FROZEN SCOPING, written before any 7H-1 production or test change.**
Frozen at `2026-10-18T08:57:18Z` on baseline commit
`b59496d594e6dd1b64b60f744319bdb74b315097` (owner-closed 7G-2B, clean tree,
`HEAD == origin/main`). The machine-readable freeze record with source hashes is
[scoping_frozen.json](scoping_frozen.json); this document is its prose form.

This is the **sole primary scoper's** own independent scoping. Opus has not reviewed
it. Later clarifications go into an addendum, never into retroactive rewrites of this
file.

---

## 1. Baseline verification (Step 0)

| Check | Result |
|---|---|
| `git branch` | `main` |
| `HEAD` | `b59496d` "Complete Phase 7G-2B economy and hero leveling" |
| `origin/main` | `b59496d` — identical, nothing ahead or behind |
| Working tree | clean; no staged, unstaged or untracked non-ignored paths |
| Latest versioned runner | `analysis/phase7g2b-economy-leveling/run_tests_closure.py` |
| Historical reported totals | 610 run / 609 pass / N1 expected; 15/15 golden scenarios |

Those totals are **historical reported values**, not a command to re-run a superseded
runner. `run_tests_closure.py` pins the SHA-256 of `server/combat_gateway/combat_damage.py`
and `match_runtime.py` through `closure/current_hashes_v4.json`; any 7H-1 production
change necessarily invalidates that pin set. 7H-1 therefore ships its own versioned
runner (§11) and leaves every 7G-2B record, seal and private original byte-identical.

PostgreSQL was not running at scope time and is not required to write this document.

---

## 2. What the recovered source actually says

All statements below are **CONFIRMED (source)** unless labelled otherwise. Source is the
recovered client Python under `recovered-client/original/py/`, read as text/AST only —
never imported or executed. Every cited file is hashed in `source_hashes.json`.

### 2.1 Death pipeline — `unit_system.KillUnit`

`gcore/systems/unit_system.py` `KillUnit` is a generator. In order:

1. `if core_env.is_gameover or not victim or victim.is_dead: return`
2. `victim.last_death_position = victim.position`
3. `if victim.is_soldier and attacker.is_hero: attacker.kill_soldier_cnt += 1` — a hero
   victim does **not** touch `kill_soldier_cnt`.
4. `_GetDeathRecord(attacker, victim)`:
   - hero victim → `statistic_system.ExtractAssistsInfo(attacker, victim)`, which reads
     `victim.be_attacked_dict` (10 s `MAKE_DAMAGE_EFFECT_DURATION` window), maps each
     recent damager to a unit, then **removes every assist whose faction equals the
     victim's faction or that is the attacker**. A solo kill therefore yields
     `assist_list == []`.
   - then `_CalcGoldAndExp(victim, attacker, assist_list)` → `_CalcGoldAndExp_Hero`.
     **Rewards are paid here, before `unitDie()`.**
5. `EventResultBeforeKillUnit()` defaults: `is_proxy=False, play_visual=True,
   destroy_model=False, reborn_time=None`.
6. `ForceBreakCurrentSpell` / `ForceBreakSpell(victim, DEATH)`.
7. `victim.unitDie()` → `health = 0, is_dead = True, last_death_tick, status = DIE(1)`.
8. `ClearUnitCacheCommand(victim)`; `move_system.ForceStopMove(victim)`.
9. `_DeathRecord` → `KillHero(attacker, victim, assist_list, gold_infos, ...)` and
   `KillAnyUnit`. `KillHero` runs `RecordKillHeroCount` (faction counters, per-hero KDA,
   kill event) and emits **461 `NotifyUIKillHeroEvent`**.
10. `_DeathLogic` (event publishes; `OnKillUnit` is falsy for a hero).
11. `_DeathInfoRemain` — buildings only.
12. `_DeathRemove` → `unitReleaseForDeath()`, `unitReleaseForMapper()`,
    `ai_system.OnUnitRemoveFromLogic`, `buff_system.ClearAllBuff`,
    `spell_system.ClearPassiveSpell`. **No unit deletion.**
13. `is_shutdown = victim.is_hero and victim.last_kill_count >= 3`.
14. **248 `NotifyUnitDie`**(attacker, victim, fake_dead, gold_infos, exp_infos,
    play_visual, destroy_model, cache_model, is_shutdown).
15. `finally`: `if victim.type == HERO and sub_type != HERO_FAKE and victim.can_reborn:
    _DeathRegisterReborn(victim, result.reborn_time or reborn_time)` →
    `CalcUnitRebornTime` → `RegisterUnitReborn` + **251 `NotifyRegisterUnitReborn`**.
16. `yield 1` — the *next frame*: `if victim.delay_del_time >= 0: DelayDelUnit(...) else
    NotifyAll('NotifyDelUnit', victim)` → **249 `NotifyDelUnit`**.

`delay_del_time` defaults to `-1` and hero death never sets it, so a hero **does** get a
249 on the frame after 248. It is *not* the soldier 248/249 lifecycle by assumption: the
soldier's 249 is the terminal delete, whereas the hero's 249 only removes the client's
local unit while the server keeps the entity in `unit_reborn_dict` and re-creates it with
247. `NotifyUnitReborn.PreNotify` even calls `DelUnit` again before `RunNotify`
re-initialises the visual, which is only coherent if the entity survives on the server.

**Entity lifetime: the server hero object is retained, not deleted/recreated.** It is
removed from the unit manager's *live* dictionaries and re-added by `RebornUnit`.

### 2.2 Respawn — `UpdateFrame_UnitReborn` / `RebornUnit`

`gcore/combat_update.py` `CoreGameUpdateFrame` runs, in source order:
`500_1` (accumulator starting at total ≥ 100 ms) → `UpdateFrame_UnitReborn`;
`500_2` (≥ 200 ms) → `UpdateFrame_HeroCombatStatus`; `500_3` (≥ 300 ms) → regen;
`1000` → salary + 235.

`UpdateFrame_UnitReborn` returns immediately when `is_autocard`. Otherwise
`unit_mgr.UpdateTimer(delta)` decrements **every** `reborn_left_time` by `delta`, collects
the GUIDs whose value became `<= 0`, sorts them, and calls `RebornUnit` for each.

`RebornUnit`:
- `unit.statisticOnReborn()` — clears `be_attacked_dict`, `be_supported_dict`,
  `take_damage_recent`, assist window, death replay;
- `unit.unitInitForBorn()` — `health = max_health`, `mana = max_mana`, `is_dead = False`,
  `status = NORMAL(2)`, clears rocker/move target/input, `resource = max_res` only for
  `EUnitResType.ENERGY`;
- position: `pos` argument if given, else the faction well
  (`building_system.GetFactionWell(faction).position`) for a hero with `sub_type == 0`
  in a non-autocard match, else `born_pos_tuple`;
- `unitInitForMapper(pos.x, pos.z, 0.0, is_computer)` — re-adds the mapper unit;
- `unit_mgr.AddUnit(unit)`; `unit_mgr.RemoveUnitReborn(guid)`;
- **247 `NotifyUnitReborn`**(unit, pos_x, pos_z, born_sfx=True, visible_dict,
  `{'is_dead': ..., 'fake_dead': ...}`, health).

`CalcUnitRebornTime(unit)`:
```
tick_time_sec = total_tick_time / 1000          # integer division in source
ratio = 0                                        if t < 300
      = (t - 300) / 30 * 0.01                    if t < 900
      = min(0.5, 0.2 + (t - 900) / 30 * 0.03)    otherwise
ex_ratio = 1, or the last map_rule row with time <= t
left = GetRebornTime(unit.lv) * (1 + ratio) * ex_ratio
left = min(70000, int(left * hero_reborn_time_ratio))       # ratio default 1
```
`GetRebornTime(lv) = ExpConfigProto[lv][reborn_time_key] * 1000` and `InitFromMapName`
selects `reborn_time_pvp` / `base_kill_exp` unless `MapInfoProto.exp_key_list` overrides
them. On `pvp_5v5_match_pre_com` there is **no** `exp_key_list`, and
`MapRuleProto['sync_5v5_basic_com']` has **no** `ex_reborn_time_ratio`, so the bounded map
uses the default keys and `ex_ratio == 1`. The extractor fails closed if either appears.

Derived (CONFIRMED, `hero_death_data.json`): level 1 → **8000 ms**, level 2 → 10000 ms,
level 3 → 12000 ms, level 18 → 40000 ms; `kill_exp` 36 / 58 / 120 … 1025.

### 2.3 Hero-kill rewards — `_CalcGoldAndExp_Hero`

```
hero_list = assist_list[:]
for hero in GetHerosByFaction([attacker.faction]):
    skip attacker; skip duplicates; skip mapper distance > 103
assist_hero_num = len(hero_list)
exp_proto, gold_proto = _GetExpGoldShareInfo(attacker, victim, assist_hero_num)
gold_kill_ratio = gold_proto.get('kill_ratio', 1.0)
exp_ratio      = exp_proto.get('assist_ratio', 1.0)
exp_kill_ratio = exp_proto.get('kill_ratio', 1.0)
gold, assist_gold = victim.CostShangjinGold('HeroKillGoldModifyProto')
weight   = ExpKillWeightProto[assist_hero_num + 1]['weight']
base_exp = GetKillExp(victim.lv)
if assist_hero_num: <assist loop — pays every hero in hero_list>
if attacker is a hero:
    first_blood_reward = 60 if statistic_system.is_first_blood else 0
    gold = int(gold * gold_kill_ratio) + first_blood_reward
    __HeroAddGold(attacker, gold)
    last_hit_exp = base_exp * GetLevelDiffExpRatio(victim, attacker) * exp_kill_ratio
                 + max(victim.total_exp - attacker.total_exp, 0) * weight
    AddUnitExp(attacker, int(last_hit_exp))
```
`GetLevelDiffExpRatio` for a hero victim is `HeroLevelDiffExpProto[attacker.lv -
victim.lv]['diff_exp_ratio']` (1.0 at equal level, 0.9 at +1, 0.8 at +2, 1.1 at −1 …).

`CostShangjinGold` → `GetHeroKillGold(proto, is_real=True)`:
- victim `cur_kill_count > 0` → row `min(cur_kill_count, len-1)`, `kill_count_bonus` /
  `kill_assist_bonus`;
- otherwise → row `min(cur_death_count, len-1)`, `death_count_bonus` /
  `death_assist_bonus`;
- `more_exp_gold = cur_shangjin_gold - cur_enemy_shangjin_gold / 4.6`, then the last
  `farm_count <= more_exp_gold` row contributes `farm_count_bonus`;
- `gold = kill_gold + farm_bonus + left_shangjin`; `CostShangjinGold` clamps at
  `MAX_SHANGJIN = 1000` and stores the excess in `left_shangjin`.

**Bounded branch chosen.** For a match with no soldier farming and a fresh victim:
`assist_list == []`, no other attacker-faction hero within 103, `assist_hero_num == 0`,
so `_GetExpGoldShareInfo` finds **no** row for `hero_num == 0` (every `unit_type 1` row
carries `hero_num` 1..5) and both protos stay `{}` → all three ratios are 1.0.
`ExpKillWeightProto[1].weight == 0.0` kills the total-EXP term. Bounty row 0 gives
`death_count_bonus = 200`, `farm_count = 200 > 0` so the farm bonus stays 0,
`left_shangjin = 0`.

**First hero kill of the match at equal level: 200 + 60 (first blood) = 260 gold and
`int(36 × 1.0 + 0 × 0.0) = 36` EXP.** Every one of those numbers is derived from the
pinned tables, not retyped.

### 2.4 Client-side shapes that constrain the server payload

- 248 `NotifyUnitDie`: `gold_infos[guid] = ((unit.gold, unit.total_gold), shown_gold)`
  and the client does `int(guid)` on the dict key (`gvisual/.../unit_visual.py`
  `DisplayExpAndGold`), so keys are `str(guid)` — bytes on the wire.
- 247 `NotifyUnitReborn` carries `(unit, pos_x, pos_z, born_sfx, visible_dict,
  {'is_dead','fake_dead'}, health)`.
- 251 `NotifyRegisterUnitReborn` carries `(unit, left_time)` and is what starts the
  client's own reborn countdown (`reborn_line_time = total_tick_time + left_time`).
- 461 `NotifyUIKillHeroEvent.PackParms` returns
  `(attacker.guid or 0, victim.guid or 0, assist_hero_guid_list, kill_data)` — plain
  integers, **not** unit references. `kill_data` must contain `str(guid)` →
  `(kill_count, death_count, assist_count)` for every hero, plus `'vs'`,
  `'gold_obtain_info'`, `'event'`, `'cur_kill_count'`, `'victim_cur_death_count'`,
  `'victim_left_shangjin'`; the client aborts with a warning if the local main unit's
  GUID is absent.

---

## 3. Chosen 7H-1 contract

### 3.1 Victim, attacker, trigger

| Role | Choice | Why it is the minimum honest path |
|---|---|---|
| Victim | an **existing computer hero** of the opposing faction, created by the normal ten-hero startup path, with its real `unit_id`, `actor_guid`, faction, level, attributes and born position | A real hero entity, not a synthetic unit; its identity, attribute model and level growth already exist in `CombatDamage` |
| Attacker | the **existing human hero** (1001) through its real `ActionContext` | Attribution is the match's own; no fabricated attacker |
| Trigger | an **explicitly controlled, source-backed direct-damage event** (type 7) delivered through the production `CombatDamage` damage path | The only damage route that exists in this baseline |

**Organic hero-on-hero basic attack does not exist in this baseline and is not
invented.** The 7F-2 melee path is pinned to the stationary 4039 fixture
(`basic_attack.validate` requires `(4039, 4, 42, 0, 0, 2, 1226)`), its `_isolation`
guard refuses any enemy unit within the secondary-swing radius, and the enemy computer
heroes stand at their born positions roughly 1400 world units from the human spawn
(`born` rows 1-5 at z ≈ −500, rows 6-10 at z ≈ +500). At the hero's `speed = 36` that is
≥ 40 s of unobstructed walking through native collision, and the enemy heroes stand
inside their own base next to towers. Implementing a reachable organic hero melee would
require AI movement (7M) and tower/building combat (7I-1). The controlled damage event
is therefore the honest trigger, and the report must say so.

### 3.2 In scope

1. **Hero victim in the authoritative damage path.** A new explicit entry point on
   `CombatDamage` that accepts a registered `HeroState` victim, validates it, and routes
   through the shared `_apply_health` / `_drain_deaths` pipeline. The accepted soldier
   `apply_direct_damage` contract is **not** touched.
2. **Hero death settlement**: HP floor at 0, `is_dead`, `status = DIE(1)`,
   `last_death_position`, spell/cast break, movement stop, mapper release, the source
   reward and statistic sequence, 461, 248, 251, then 249 on the next frame.
3. **Hero-kill rewards** for the bounded branch: bounty row from the victim's
   `cur_kill_count`/`cur_death_count`, first-blood bonus, level-difference EXP ratio,
   `MatchEconomy.add_unit_exp`, `kill_any_unit_cnt`, `kill_count`/`death_count`/
   `cur_kill_count`/`cur_death_count`/`last_kill_count` bookkeeping.
4. **Respawn** in the reserved `phase_500_1` slot, with the source countdown, the faction
   well position, `unitInitForBorn` restoration, `statisticOnReborn`, 247, and removal
   from the reborn registry.
5. **OVER freeze**: respawn timers stop when `MatchEnd` freezes the runtime, with no
   partial frame.
6. **Fail-closed refusals** for every unsupported branch, checked **before** any health
   mutation.
7. Phase-owned tests, an independent oracle, a phase-owned golden replay, a versioned
   runner, and a bounded owner-attended live run.

### 3.3 Explicitly out of scope

- Human hero death (7I-1), tower/fountain damage, recall.
- Organic hero melee, skills, spell upgrades, buffs, shields, damage interception,
  `fatal_proxy`, `before_kill_proxy`, `fake_dead`, `HERO_FAKE`/`HERO_GELUTE` subtypes.
- Assists from other heroes, multi-hero share splits, kill streaks/combos
  (`COMBAT_LIST`, `FIRST_KILL + n`, `SEVENTH_KILL_PER_THREE_KILL`), `END`, shutdown
  bounties, `FACTION_WIPE_OUT`, `statisticGold4Shangjin` for hero sources,
  `phase_500_2` hero combat status, `EKillEvent.END`/`FACTION_WIPE_OUT`.
- **A second hero kill in the same match.** The second kill is reachable in principle
  but needs the streak/combat-status state machine (`cur_kill_count > 2` reads
  `enter_combat_status`, which is only cleared by the reserved `phase_500_2`). Rather
  than half-implement it, 7H-1 refuses every hero kill after the first, before any
  settlement, and says so. The respawn loop is proven for one full cycle.
- `NotifySendDeathReplayData`, MVP, like-system, achievement hooks, watch/spectator
  notifications.
- Database tables, account progression, reconnect, WAN, UDP/KCP.
- 7G-2B **F1** (omitted attack-speed cooldown-UI rescale notification) stays deferred to
  7K; it is not silently fixed here.

### 3.4 Modules anticipated

| File | Change |
|---|---|
| `server/combat_gateway/combat_damage.py` | hero victim entry point, hero death branch, reborn registry, respawn, `snapshot` |
| `server/combat_gateway/match_runtime.py` | `phase_500_1` body; no ordering change |
| `server/combat_gateway/hero_death_data.json` | new, generated by `extract_hero_death_data.py` |
| `server/combat_gateway/hero_statistics.py` | new, small match-owned statistic state (kill/death/bounty/first-blood) shared by the death branch |
| `analysis/phase7h1-hero-death-respawn/*` | scoping, extractor, oracle, golden, runner, live driver, report set |

No parallel scheduler, economy or result calculator is created. `MatchEconomy.add_unit_exp`
and the existing attribute/level updates are reused unchanged.

---

## 4. Clock, lock and ordering boundaries

- One clock: `MatchRuntime`. `phase_500_1` uses the same `delta` the 500 ms accumulator
  already produced; the reborn tick is a `combat.events` append drained by
  `_copy_combat`, so it lands in the match journal inside the same frame as the rest of
  the frame output.
- One lock: `CombatDamage.lock` (`RLock`), reused by the runtime. No new lock.
- Source frame order inside a death frame: lethal 253 → reward 258 (or level-up chain) →
  461 → 248 → 251; next frame 249. Respawn 247 is emitted from `phase_500_1`, i.e. after
  the 1000 ms salary phase of an earlier frame and before the next frame's 235.
- Bounded catch-up: a lag lump advances the reborn timers by the lumped milliseconds
  through `_accumulate`, exactly as regen and salary already behave.

---

## 5. Fail-closed matrix (checked before any health mutation)

| Condition | Reason |
|---|---|
| `game_over` / `is_no_die` | `game_over` / `is_no_die` |
| victim not a registered `HeroState` of this match | `unknown hero victim` |
| victim is the attacker or same faction | `same-faction hero kill unsupported` |
| victim already dead / health ≤ 0 | `already_dead` |
| victim `exclusive_owner` set, `fake_dead`, `reward_proxy`, subtype fake | `unsupported hero victim state` |
| victim `invincible` / `immune_damage` / `immune_health_pct` / shield / interception | named refusal |
| attacker not human / stale context / identity changed / dead | `unsupported attack caster` |
| attacker in a different layer or `in_different_space` | `different_space` |
| any hero other than the attacker in the victim's assist window | `hero assist rewards unsupported` |
| any other attacker-faction hero within 103 of the victim | `multi-recipient hero reward unsupported` |
| `is_first_blood` already consumed | `repeat hero kill unsupported` |
| victim `cur_kill_count`/`cur_death_count`/`left_shangjin` outside the supported row | `unsupported hero bounty state` |
| damage not a positive integral type-7 value | `positive integral DIRECT_DAMAGE type 7 required` |
| victim has a bound movement lane or an active attack cast | `unsupported hero death cancellation` |

A refusal returns `applied=False` and mutates nothing: no HP, no reward, no event, no
timer. The lethal queue is never orphaned because the branch is decided before
`_apply_health`.

---

## 6. Live feasibility inside the 180 s production boundary

- The stock gateway closes `entry`/`sync`/`move` combat at **180 s**; that is unchanged.
- `CalcUnitRebornTime` returns 8000 ms for a level-1 victim and 10000 ms for a level-2
  victim, because `tick_time_sec < 300` sets `ratio = 0`. Both fit comfortably inside
  180 s.
- Therefore death **and** the complete respawn interval are observable in one original
  client run without bypassing any timer, and **no cutoff extension and no owner stop is
  required** for timing.
- **What is *not* visually observable:** the enemy computer hero stands at its born
  position ≈ 1400 units away and outside the human camera, so the death and reborn are
  delivered to and processed by the original client but not *seen*. 7H-1 will therefore
  claim **client receipt and state**, not a visual kill. This is stated up front rather
  than manufactured with a camera trick, a teleport, or a fabricated hero entity.
- The live driver is the proven pattern: `GuestBridge` L0 retained-guest entry, no Google
  identity, a `CombatGateway` subclass that only *schedules* a controlled damage event
  through production `CombatDamage`, and the existing asynchronous receiver/observer.
  It must not write HP/dead/respawn state, fire fabricated result packets, or move the
  clock.

---

## 7. Anticipated collisions with existing accepted tests

| Area | Projected conflict | Handling |
|---|---|---|
| `analysis/phase7g2b-economy-leveling/run_tests_closure.py` | `verify()` pins `combat_damage.py` and `match_runtime.py` hashes; a 7H-1 change fails it | **Do not edit it.** Ship `analysis/phase7h1-hero-death-respawn/run_tests.py`, which reuses its guard functions after hash-verifying its bytes and pins the 7H-1 set. Its records stay immutable |
| 15-scenario golden seal | Any byte change in an existing scenario | 7H-1 changes no wire output for a scenario without a hero death; the new phase golden replays the sealed 15 and must be byte-identical, then adds 7H-1 scenarios in a **new** file |
| `test_phase7f1_damage.py`, `test_phase7f2_attack.py` | Would break only if `apply_direct_damage`/`BasicAttack` contracts changed | The soldier contract is untouched; the hero entry point is additive |
| `test_phase7g2b_*` | Salary/EXP/level expectations if `add_unit_exp` changed | `add_unit_exp` is reused unchanged |
| `combat.snapshot()` shape | New keys | No test compares a full combat snapshot; `world.snapshot()` is only compared before/after an unrelated operation |
| N1 | Intentional expected failure | Stays the sole expected failure |

No accepted-test supersession is currently projected. If one becomes necessary it stops
for owner approval before any edit.

---

## 8. Source-versus-reconstruction deviations (declared now)

1. **Trigger.** The source reaches `KillUnit` from damage/skills/bullets that do not exist
   here. 7H-1 reaches it from a controlled type-7 event. The *pipeline after the lethal
   hit* is source-shaped; the *route into it* is a reconstruction.
2. **`be_attacked_dict`.** The source records it inside `statisticTakeDamage`. 7H-1
   records the attacker's GUID on the victim when damage is applied, which is the same
   information for a single attacker. It is cleared by `statisticOnReborn` exactly as the
   source does.
3. **Mapper.** The project never registers heroes in `mapper_units`; hero positions live
   on `HeroState`. `unitReleaseForMapper` / `unitInitForMapper` therefore have no mapper
   object to touch, and the runtime asserts that no mapper entry exists rather than
   pretending to remove one.
4. **Buffs / spells / commands / AI.** Those subsystems do not exist in this runtime.
   `ClearAllBuff`, `ClearPassiveSpell`, `ClearUnitCacheCommand` and
   `OnUnitRemoveFromLogic` have no counterpart and are recorded as explicit no-ops in the
   death record rather than silently omitted.
5. **Visible dictionary.** `IsInSightOfByFaction` needs a sight model the project does not
   have. 247 uses the same `[True, True]` convention already accepted for 245 create, and
   the report labels it a reconstruction.
6. **`exclusive_owner`.** The project overloads this field as "last damager" for the
   soldier fixture. 7H-1 does **not** set it on a hero victim, because it would corrupt
   the summon-ownership check in `context()`.
7. **Statistics are minimal.** Only the fields the bounded reward/banner branch reads are
   modelled; the achievement, MVP, like and watch subsystems are not.

---

## 9. Acceptance scenarios (source-backed)

1. A controlled type-7 lethal event on a registered enemy computer hero at level 1:
   `health` 2140 → 0 in one hit is *not* required; the test uses a lethal base and checks
   exact pre/post HP, `is_dead`, `status`, `last_death_position`, `death_tick`.
2. The frame's journal contains, in order: 253 (lethal damage), 258 (kill EXP, or the
   level-up chain), 461 (kill banner), 248 (death), 251 (reborn registration with
   `left_time == 8000`), and on the next frame 249.
3. Attacker gold `+260`, `total_gold +260`, EXP `+36`, `kill_count 1`, `cur_kill_count 1`,
   `kill_any_unit_cnt +1`; victim `death_count 1`, `cur_death_count 1`, `last_kill_count 0`,
   `cur_shangjin_gold 0`.
4. No 249 for a soldier victim changes; the soldier path stays byte-identical.
5. Respawn threshold: with 15 Hz frames the reborn fires on the first `phase_500_1`
   boundary at or after `8000 ms`, i.e. never before 8000 and never more than 500 ms +
   one frame late; the off-by-one boundary is asserted at exactly 8000, 8499 and 8500.
6. Phased/catch-up advance: a lumped advance crosses the boundary in the same
   `advance_to` call and produces exactly one 247.
7. After reborn: `health == max_health`, `mana == max_mana`, `is_dead False`,
   `status NORMAL`, position == faction well (501.0, 500.01), reborn registry empty, and
   247 carries exactly that position and health.
8. Dead-hero salary/EXP: the dead hero still receives salary gold and salary EXP, still
   levels, and levels while dead do not restore HP until reborn.
9. Coincident events: lethal on the same frame as a 1000 ms salary phase → salary output
   precedes the death output, and only one death is settled.
10. Already-dead victim, same-faction victim, unknown GUID, non-hero damage type, a
    second hero kill, an assist in the window, and a nearby second ally all refuse with
    zero mutation.
11. One 461/248/251/247/249 per event; two sessions with different cursors each see each
    event exactly once; a recipient-scoped event never leaks.
12. OVER freezes the reborn timer: no 247 after game over, and the timer resumes nowhere.
13. A fresh match has no reborn registry, no dead hero and no carried statistic state.
14. The 15 sealed 7G-2B scenarios replay byte-identically.

---

## 10. Risks and stop conditions

| Risk | Mitigation |
|---|---|
| 461 payload shape wrong → client UI exception | Build it from the source packer's exact key set; assert the decoded dict in tests; live receiver/observer must show zero protocol/reference errors |
| 247 for a unit the client deleted with 249 resolves to `None` and is dropped | This is the authentic source sequence; verify in the live run that the client processes 247 without an error. If it errors, **stop** and report rather than inventing a different sequence |
| Reborn at the well makes the hero overlap the well door collision | The hero has `SetNoObstacle`/radius-0 semantics in source; the project has no hero collision. Assert the mapper is untouched |
| Changing `combat_damage.py` invalidates the 7G-2B pin set | New versioned runner with an explicit pin-supersession record; old records untouched |
| Golden drift | Replay the sealed 15 and require byte identity before adding new scenarios |

**STOP and ask the owner** if: a hero death cannot be produced without changing an
accepted test, if the client rejects 461/247 for reasons that need a different protocol,
if the live run needs a cutoff extension or an identity change, or if the bounded branch
proves unreachable.

---

## 11. Deliverables

`SCOPING.md` (this file), `scoping_frozen.json`, `extract_hero_death_data.py`,
`hero_death_data.json`, `source_hashes.json`, the production change, a phase-owned
oracle, a phase-owned golden replay, `run_tests.py` with a pin-supersession record,
`run_live.py` + observer/device/integrity tooling, `REPORT.md`, `REVIEW_PACKAGE.md`,
`unresolved.md`, and `OPUS_REVIEW_PROMPT.md`.

## 12. Decision

**GO.** The contract is bounded, every number is derived from pinned recovered tables,
no accepted test needs to change, no new owner policy is required, and the full death +
respawn cycle fits inside the unchanged 180 s gateway boundary. Implementation proceeds
in this same conversation.
