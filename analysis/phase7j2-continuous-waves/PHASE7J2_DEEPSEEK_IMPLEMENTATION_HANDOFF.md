# Phase 7J-2 — Continuous minion waves: DeepSeek implementation handoff

2026-10-21. Prepared by Opus (research and scoping only). **Verdict: READY FOR DEEPSEEK
IMPLEMENTATION.** No blocker was found. One historical-contract mechanism needs care
(§6.2, the 7J-1 wave golden successor); it is fully specified below.

This handoff describes a reconstructed replacement server. The original dedicated server is
unavailable. Client native code in `RUN_ENV_SERVER` stands in for native behaviour; it does not
prove dedicated-server parity. Never claim that parity.

Labels: **CONFIRMED** = recovered client Python/data read as text, or accepted project
evidence; **INFERRED**; **UNKNOWN**. Recovered Python is never imported or executed as host code.

Companion files in this folder:

| File | Role |
|---|---|
| `research-entry.json` | HEAD, index and tree state when this handoff was written |
| `source_hashes.json` | SHA-256 of every cited recovered source and every inspected production/evidence file |
| `derive_7j2_research.py` | Hash-gated derivation from the committed 7J-1 research extract (JSON only, restricted formula evaluator) |
| `wave2_research_tables.json` | **Research oracle**: 30-minute spawn timeline, per-wave composition, per-level stats/speed for all 16 soldier units, per-level rewards, spell and animation rows. Not production data. `--check` reproduces it byte-identically. |

---

## 0. Assignment and authority

The owner authorizes DeepSeek to complete Phase 7J-2 **end to end**:

- further source and bounded native investigation where it is genuinely needed;
- production implementation, including narrow integration changes in existing modules;
- new tests, a new phase runner, versioned evidence and goldens;
- the full regression suite;
- original-client live validation;
- debugging, corrections, cleanup, the implementation report and review package.

DeepSeek resolves ordinary technical problems itself. Routine code decisions, extra tests,
bounded native experiments and implementation fixes need **no** owner approval. There is no
file allowlist: any narrow integration change is allowed when it is explained in the report,
covered by tests and recorded in the pins.

Hard limits (unchanged project rules, `CLAUDE.md`):

- Never modify frozen historical tests, goldens, seals, source pins, accepted evidence, the APK,
  OBB, NPKs, native library, extracted masters, the retained database rows or guest credential.
- New artifacts are versioned; nothing is overwritten.
- No staging, committing or pushing. The owner handles Git.
- Do not execute recovered client Python.
- Do not start 7K, 7L, 7M, 7N, EQ-2 or any multiplayer expansion.

Stop only for the conditions in §10. After implementation, **Opus independently reviews and
fixes defects** before owner acceptance. Finish **READY FOR OPUS REVIEW** or **BLOCKED**.

## 1. Verified baseline and dependencies

| Item | Verified value |
|---|---|
| HEAD | `213347257fbb61f8634431d24cfa44169bc39489` "Complete 7J-1", `main`, tracked tree clean, index empty |
| 7J-1 | **Committed** at `2133472`, including Opus's review fixes (D1–D4 in `soldier_combat.py`/`soldier_ai.py`) and `golden_wave_v2.json` (`a30f7695…63b1e42`). All 113 files in `implementation_pins_v8.json` match HEAD. |
| Last full suite | `tests-opus-review-2.json`: 926 run / 925 successful / N1 sole expected failure (pins v7); `tests-opus-review-3.json` confirmation (pins v8) |
| 7J-1 runner | **HEAD-locked to `7810efd`** (`analysis/phase7j1-first-wave/preflight.py`:68 via `implementation-entry.json`). It refuses at `2133472`. Never run it. 7J-2 needs its own runner (§6.1). |
| Stale docs | HANDOFF.md and ROADMAP.md still say 7J-1 is uncommitted. Correct them at 7J-2 start (§11). |
| Database / gateways | Stopped at HEAD time per HANDOFF; retained rows: two accounts, two players |
| Device | MuMu primary `127.0.0.1:16384`, secondary `16416` |
| ARM64 | `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`, headless `arm64-final` only |
| First-wave cost | Opus timing of the accepted 90 s first-wave simulation on this host: mean 0.654 ms, p99 1.756 ms, max 4.07 ms per 15 Hz frame, 24 soldiers alive at peak, 940 journal records, 545 combat events |

Accepted foundations 7J-2 reuses (do not create a parallel engine):

- `MatchRuntime` (one clock, phase order, ALL/FACTION/RECIPIENT journal);
- `CombatDamage` (lock, units, GUIDs, death drain, rewards, DirectKill);
- `wave_spawn.WaveSpawn`, `soldier_ai.SoldierAI`, `soldier_combat.SoldierCombat`,
  `wave_sight.WaveSight`, `wave_rewards`, `ai_movement.AIMovement`;
- `tower_combat`, `structure_combat`, `building_entities`, `match_economy`, `match_end`.

## 2. Required outcome

Under an explicit opt-in **continuous** wave schedule, a PvE Clash Easy match spawns the source
waves every 30 seconds for the whole match on all three lanes and both factions, with source
soldier levels, stats, speed scaling and rewards; siege soldiers from wave 10; `soldier_enhance`;
super minions after the matching enemy tier-3 tower dies, with `soldier_super_enhance`; and
bounded state through the match, game over, teardown and re-queue. The accepted first-wave mode
and every accepted no-wave path stay byte-identical.

The number of humans is irrelevant to waves. Do **not** add N-human, matchmaking or PvP work
(see `analysis/phase7-pve-clash-audit/`).

## 3. Source behaviour to implement (CONFIRMED source unless marked)

Primary sources (full hashes in `source_hashes.json`):
`gcore/maps/components/map_spawn_component.py` (`037393b6`),
`gcore/maps/entities/spawn_soldier_event.py` (`419d053a`),
`gcore/systems/unit_system.py` (`6832c884`), `gcore/combat_env.py` (`49a0d5ef`),
`gcore/spells/soldier_enhance.py` (`2dcd8c81`), `gcore/spells/soldier_super_enhance.py`
(`b0a72ec9`), `gcore/components/event_comp.py` (`c9371aa4`), `gcore/systems/damage_system.py`
(`977033b8`), `gcore/systems/building_system.py` (`1a331826`), `gcore/events/attr_trigger.py`
(`4bf6b2f4`), `gcore/systems/mod_system.py` (`51b65e1b`), `game_data/MapUnitBuffProto.py`
(`7f32f5ca`), `game_data/AttrProto.py` (`3054e21d`).

### 3.1 Event schedule

All 44 `5v5_marvel` events (`MapEventProto_sub_5v5`) are already in
`analysis/phase7j1-first-wave/wave_research_data.json` `events`.

- `SpawnSoldierEvent.Init` (419d053a:34-45): `init_spawn_time = init*1000 + combat_vx_time (8000)`,
  `spawn_interval = spawn_diff*1000` (30 000 for every event), `max_spawn_times = spawn_times`
  (−1 = unlimited), `next_spawn_time = init_spawn_time`.
- `_UpdateMapSpawnSoldierEvent` (037393b6:143-221), in `UpdateFrame_Map`:
  1. return while the global `spawn_next_time > total_tick`;
  2. for each event in dict order whose `next_spawn_time <= total_tick`:
     - if `cur_soldier_level < have_spawned_times`, set `cur_soldier_level = have_spawned_times`
       (before incrementing);
     - `have_spawned_times += 1`; `PushPvpSoldierEvent(event)`;
     - if `0 < max_spawn_times <= have_spawned_times`, mark completed and remove after the loop;
  3. for each remaining event with `next_spawn_time <= total_tick`, add `spawn_interval`
     (schedule-based, so no drift); `spawn_next_time` = the minimum `next_spawn_time`.
- Dict order is ascending event id (INFERRED: CPython 2.7 dict of 44 consecutive small ints in a
  128-slot table; it matches 7J-1's accepted order).
- Push/creation mechanics are unchanged from 7J-1: F1 `appendleft`, F2 `append` per lane queue;
  creation in the **next** frame's spawn phase, one lane per frame round-robin, `pop` (F2) then
  `popleft` (F1), at most two creations per frame.
- `spawn_replace_event_dict` is never populated for this map: no `5v5_marvel` row has a `replace`
  key. (`_InitSpawnSoldier` would also write an undefined `replace_event_dict`.) Replace events
  are therefore inert here. Do not implement them.
- The "Spawn Soldier Error" monitor only logs. Do not implement it.

Resulting timeline (oracle: `wave2_research_tables.json` `waves`/`pushes`, 61 waves to 30 min):

| Wave k | Due (total_tick ms) | Side lanes, per faction | Mid lane, per faction | Soldiers |
|---|---|---|---|---|
| 0 | side 8000–11000; **mid 13000–16000** | melee, melee, ranged, ranged | melee, melee, ranged, ranged (one-shot events 2007–2010/2029–2032) | 24 |
| 1–9 | `8000 + 30000k` + 0/1/2/3 s, **all lanes together** | melee, melee, ranged, ranged | same (2011–2014 / 2033–2036; 2012–2014 run 9 times) | 24 |
| ≥ 10 | `8000 + 30000k` + 0/1/2 s | melee (2001), **siege** (2005/2021 → 4120; F2 2027/2043 → 4121), ranged (2006) | melee (2011), **siege** (2015 → 4037; F2 2037 → 4038), ranged (2016) | 18 |

From wave 10 (308 000 ms) each lane has three soldiers: events 2002–2004 (10 firings) and
2012–2014 (9 firings) have completed, and the 301/302-second events take over.

### 3.2 Soldier level

- `CreateServerUnit` (6832c884:1446-1448): `lv = max(cur_soldier_level, base_level 0)`, then
  `min(lv, EUnitMaxLevel.SOLDIER = 50)`, then `modInitAttrByLambda()`, `health = max_health`.
- Level = wave index k (the first event of wave k has `have_spawned_times == k`), capped at 50
  (wave 50, 1 508 000 ms).
- Living soldiers **never** re-level. `OnSoldierLevelUp` (6832c884:2314-2323) has no caller in
  recovered Python, and `UpdateFrame_UnitLevel` (2287-2298) levels only bosses and buildings. Do
  not send `NotifySoldierLevelUp` (266).
- Non-hero `PackBaseData` omits `lv` (7J-1 finding). The level reaches the client only through the
  245 attribute mods (max health, attack, armour, resist, speed).

### 3.3 Stats per level

`MapUnitProto` lambdas for all 16 soldier units are already extracted (7J-1
`wave_research_data.json` `units[*].lambda`). Evaluate them with Python 2 semantics (`level / 2`
is integer division for an int). The per-level results for levels 0–50 are in
`wave2_research_tables.json` `stats`. Examples:

| Unit (kind, sub_type) | Level 0 | Level 10 | Level 50 |
|---|---|---|---|
| 4124/4122/4041/4039 melee (42) | HP 1226, atk 24, armour 0 | 1421, 29, 0 | 2201, 49, 0 |
| 4125/4123/4042/4040 ranged (41) | 765, 60, 0 | 975, 70, 0 | 1815, 110, 0 |
| 4120/4121/4037/4038 siege 炮车 (44) | 3296, 90, armour/resist 30 | 4416, 110, 43 | 8896, 120, 60 |
| 4126/4127/4043/4044 super 超级兵 (43) | 1560, 140, 300 | 3460, 190, 300 | 11060, 390, 300 |

### 3.4 Speed scaling

`_CreateAndInitPvpSoldier` (6832c884:1871-1888) after creation:

```text
if lv > soldier_speed_min_level (9):
    add = soldier_speed_ratio (4*0.1 = 0.4) * (lv - 9)
    new = min(soldier_max_speed (300*0.1 = 30.0), speed + add)
    ModUnitAttr(soldier, 'speed', 'val', new - speed, is_add=True)   # is_notify=True
```

`map_info` has no `soldier_*` overrides, so the `combat_env` defaults apply (49a0d5ef:58-60,
328-330). Speed is 22.4 at level 10, 22.8 at 11, and 30.0 from level 29.

- The mod goes through `CombineModifyUnitMod` and the per-frame `UpdateFrame_NotifyUnitMod`
  combined notification (mod_system 51b65e1b:117-145). Reuse the existing 261 mod flush; verify
  the exact packet and its frame position from source.
- `attr_trigger` speed hook (4bf6b2f4:20) calls `mapper.SetSpeed(guid, max(round(speed, 2), 1e-05))`.
  The mover must use the rounded speed. WALK records carry `int(speed*100)` (2240 at 22.4); the
  native substep is `f32(speed)/30` per 33 ms. Speeds 22 and 30 were native-measured in 7J-0;
  other speeds are INFERRED by the same formula (§9 offers a cheap native check).
- `direct_kill_damage` is updated to the newest **melee (42)** soldier's `atk_damage` at each
  creation (1886-1887). It therefore grows with level. Super minions (43) do not update it.

### 3.5 Rewards per level

`GetUnitGold`/`GetUnitExp` (6832c884:1100-1112): `t = lv * 30`; gold key
`'time_diff_%d' % min(t, 1500)`, EXP key `'time_diff_%d' % min(t, 840)` in `MapUnitGoldProto` /
`MapUnitExpProto`; a missing row or key gives 0. All 16 units' rows are in the 7J-1 research
extract; per-level values are in `wave2_research_tables.json` `rewards`. Examples: melee level 1
39 gold / 57 EXP, level 10 50/102; siege level 10 100/204; super level 10 75/244. Everything
else in 7J-1's `_CalcGoldAndExp_Monster` port (sharing, radius 103, level-difference ratio, pool,
rounding) is unchanged. `wave_rewards.validate` currently refuses `attacker.level != 0` and uses
level-0 rows only; that must be generalized.

### 3.6 New soldier kinds

Rows already extracted (7J-1 `wave_research_data.json`: `units`, `spells.active`, `anims.active`;
active rows equal base rows):

| | Siege 炮车, sub_type 44, model 6 | Super 超级兵, sub_type 43, model 7 |
|---|---|---|
| Units | 4120 (F1 side), 4121 (F2 side), 4037 (F1 mid), 4038 (F2 mid) | 4126 (F1 side), 4127 (F2 side), 4043 (F1 mid), 4044 (F2 mid) |
| Attack spell | 203810 `soldier_atk` "炮车普攻": distance 40, `ai_distance` 50, guided missile type 3, speed 60, missile sfx 80076 | 204311 `soldier_atk` "超级兵普攻小": melee distance 15, `ai_distance` 40 |
| Damage powers (other/building/hero, type 1, base 1 + power × source 20) | 1 / **3** / 0.7 | 1 / 0.25 / 0.5 |
| `attack1` event (len 1000) | `missile` at 210 | `hit` at 266 |
| `atk_speed` | 1.0 | 1.0 |
| Radius / model radius | 3.0 / 3.0 | 3.0 / 4.5 |
| Passives | 204303 `soldier_enhance` | 204302 `soldier_super_enhance`, 204303 |
| Soldier-AI target priority (lower wins; 7J-1 `priorities`) | 30 | **10** |
| Tower `SELECT_SOLDIER_PRIORITY` (higher wins) | 9 | **10** |
| Tower `DAMAGE_PROTO_INDEX` | 2 | 3 |

- Tower tables in `server/combat_gateway/tower_data.json` already contain 43/44 priority and index
  entries. `soldier_combat.py`:74-75 refuses sub_types other than 41/42 and other attack spells,
  and line 115 treats only 41 as ranged. Generalize by spell data (missile present ⇒ ranged), not
  by hard-coded unit lists.
- Derive the cooldown and anim rate for `atk_speed 1.0` from `CalcSpellAnimRate` (`a5e7d797`)
  exactly as 7J-1 did for 1.25 and 0.667 (U9). Hit range is 1.5 × spell distance against the
  target's `model_radius`, as in 7J-1.
- `NotifySoldierEvent` 472 is sent once per new `(faction, sub_type)` pair (6832c884:1875-1880).
  Siege produces it at its first creation (wave 10); super minions at their first creation.
- The ranged-missile lifecycle (core-only, no 601/602, callback survives caster death) is reused
  for siege missiles.

### 3.7 Super minions (tier-3 tower trigger)

- `_InitSpawnSoldier` registers `super_minion_trigger` unit ids (037393b6:123-141). `_OnUnitDie`
  (ON_UNIT_DIE global) calls `_TriggerSuperSoldier(victim.unit_id)` for **any** dying unit whose
  `unit_id` is registered (037393b6:88-97, 236-242). Each listed event still in the dict
  permanently switches `spawn_unit_id` to `super_minion_id` (`ReplaceSpawnUnitId`, 419d053a:47-52).
- Only the first melee event of each lane carries the fields. The one-shot wave-0 mid events
  (2007, 2029) are already removed, so `.get` returns None and nothing happens for them.

| Your faction / lane | Events switched | Super unit | Trigger = enemy tier-3 tower (sub_type 633) |
|---|---|---|---|
| F1 top | 2001 | 4126 | 4068 F2 上路3塔 (212, 452) |
| F1 mid | 2011 (2007 gone) | 4043 | 4061 F2 中路3塔 (294.6, 294.6) |
| F1 bot | 2017 | 4126 | 4074 F2 下路3塔 (452, 212) |
| F2 top | 2023 | 4127 | 4065 F1 上路3塔 (-452, -212) |
| F2 mid | 2033 (2029 gone) | 4044 | 4053 F1 中路3塔 (-294.6, -294.6) |
| F2 bot | 2039 | 4127 | 4071 F1 下路3塔 (-212, -452) |

So destroying the enemy's tier-3 tower in a lane makes the first soldier of each later wave in
that lane a super minion, permanently. The rest of the wave is unchanged. Super level follows
§3.2.

- Hook: towers die through `TowerCombat._destroy_tower` → `BuildingEntities.kill_tower` →
  `on_building_die(guid)`. `on_building_die` is a **single** callback slot currently owned by
  `structure_combat` (`structure_combat.py`:46). Add a second subscriber without displacing it
  (for example a small ordered list, structure first). Map the GUID to its `unit_id` via the
  building catalogue. Record the unit id; trigger on the unit id, as the source does.
- Big-boss "super soldier" events (`ON_SUPER_SOLDIER_BEGIN`, `KillBossEvent`, `create_cb_func`)
  are published only by `big_boss_passive` (`92d74154`) through `Action_KiilBossCbForNextSpawn`
  (`240048e3`:806-807). They need the jungle (7L). Dormant: do not implement.
- `ON_SUMMON_MONSTER` special soldiers come only from `monster_summon` (`fa1b2308`). Dormant.

### 3.8 `soldier_super_enhance` (204302)

`SpellStart` (b0a72ec9): at the inborn passive cast, if the enemy faction's alive tier-3 tower
count (`f1_tower3_count`/`f2_tower3_count`, building_system 1a331826:60-61, 105-109, 184-188) is
**0**, `Action_AddBuffByIndex(caster, spell, 0)` adds buff **2043021**:
`MapUnitBuffProto` 2043021 inherits 2043001 (`can_clear False`) with attr
`({'id': 1043, 'value': 0.3}, {'id': 1044, 'value': 1.0})` = **+30 % `max_health` (pct), +100 %
`atk_damage` (pct)** (AttrProto 1043/1044).

- It applies only to super minions created after **all three** enemy tier-3 towers are dead
  ("三路被破后超级兵强化"). It is evaluated once, at creation.
- A `max_health` increase (not equipment) adds the difference to current health
  (`_ModUnitAttr_MaxHealth`, 4bf6b2f4:30-44), so the unit stays at full health. Mods go out
  through the combined mod notification.
- Minimal dependency: one permanent attribute-percentage buff on a soldier. Implement exactly
  that through the existing buff/attribute code (7I-1's minimal buff service) or a narrow
  extension. Verify from `buff_system.AddBuff` whether any buff packet (for example an add-buff
  notify) is sent for a buff without `notify_client`; send exactly what the source sends.

### 3.9 `soldier_enhance` (204303)

`SpellStart` (2dcd8c81) runs `yield 1` (the next frame), then once per soldier:

```text
if caster is gone: return                                  # "born and die in one frame"
building_diff = alive towers of my faction on my way - enemy's on my way
                (building_system.GetTowerCountByWay over wayid_tower_dict, 1a331826:283-291)
level_diff    = hero_average_level(my faction) - hero_average_level(enemy)
if building_diff < 1 and level_diff < 1: return
(enhance, reduce) = (1.9, 0.7) if building_diff >= 2 and level_diff >= 2
               else (1.2, 0.9) if building_diff >= 1 and level_diff >= 1
               else (1.1, 0.95)                             # exactly one of them >= 1
subscribe ON_BEFORE_MAKE_DAMAGE (_OnMakeDamage) and ON_BEFORE_TAKE_DAMAGE (_OnTakeDamage)
```

- `_OnMakeDamage` appends `enhance` to `event_ratio_change_list` unless the **victim is a hero**.
  `DealDamage` multiplies the damage by every listed ratio (977033b8:203-207), after the
  crit/`dont_crit_extra_damage` step and before resistance. Place the multiplier at that exact
  point in the 7J-1 `wave_damage` pipeline.
- **The take-damage reduction has no effect in source.** `_OnTakeDamage` *returns*
  `damage * (1 - reduce)` unless the caster is a hero. `EventComponent.eventPublish` discards
  every callback's return value (c9371aa4:112-140), and `DealDamage` reads only
  `event_reduce_damage_list` (977033b8:209-212), which this callback never fills. Reproduce the
  source: compute and subscribe, but apply **no** reduction. Test it, and record it as a
  CONFIRMED source quirk, not a fix.
- `wayid_tower_dict` holds every building whose `MapUnitProto` row has `waypoint_id`, minus dead
  ones (1a331826:114-119, 204-206). `tower_data.json` gives `waypoint_id` for the 18 lane towers.
  **Verify** whether the tower pedestals (基座 4301–4320) or any other buildings also carry
  `waypoint_id`. If they do, they count; if they never die, they cancel out in the difference.
  State the result.
- `hero_average_level_f1/f2` come from `CalcAverageLevel` (already in `match_economy`). Use the
  values current at evaluation time.
- The soldier's way is `waypoint_list_id` (its spawn lane).
- With idle computer heroes, `level_diff` can reach 1 once the human out-levels its allies enough,
  and `building_diff` changes as towers fall. Both branches must be reachable in tests.

### 3.10 Interactions that stay as accepted

Soldier AI tree, hate, leash, 127/128 cadence, sight lifecycle, tower targeting and protection,
tower destruction by soldiers (already supported: `tower_combat.py`:884-901), base kill →
KILL_BASE game over, hero death by soldiers, rewards and the EXP pool. 7J-2 extends inputs (more
soldiers, levels, two new sub_types), not these rules.

## 4. Recommended integration points

These are recommendations, not an allowlist.

| Area | Recommendation |
|---|---|
| Schedule | A new source-shaped scheduler (for example `wave_schedule.py`) that owns the 44 events, `have_spawned_times`, `cur_soldier_level`, `spawn_next_time`, completion and super-minion replacement. Plug it into the existing `WaveSpawn` queues/creation so creation, queues and the round-robin stay one implementation. |
| Data | A **new** production data file (for example `wave_schedule_data.json`) from a new hash-gated extractor. **`wave_data.json` must stay byte-identical**: accepted `test_wave_data.py` regenerates it and asserts 24 events, `max_waves == 1` and every `due_ms <= 16000`. Precompute per-level stats, rewards and templates as data (no runtime lambda evaluation). |
| Switch | Keep `enable_waves()` / `waves_enabled=True` / `--waves` meaning the accepted **first wave** (`max_waves=1`). Accepted `test_full24_one_pass_cap_and_creation_visibility` drives to 40 000 ms and expects exactly 24 creations. Add an explicit opt-in, for example `enable_waves(schedule='continuous')` and CLI `--wave-schedule continuous` (requires `--waves`). Default-on waves are **not** part of 7J-2. |
| Creation | Level-aware `SoldierState` (level, level-scaled attrs and 245 mods per unit), speed scaling plus the combined mod record, `direct_kill_damage` from the newest melee. |
| Combat | `soldier_combat.py`: sub_types 43/44 by spell data; siege missile reuse; per-unit cooldown/anim rate. |
| Damage | `combat_damage.wave_damage`: the `soldier_enhance` make-damage multiplier at the source position; no take-damage reduction. |
| Rewards | `wave_rewards.py`: per-level rows, all 16 units, attacker level > 0. |
| Tower hook | `building_entities.on_building_die` fan-out (structure first, super-minion trigger second). |
| Buff | Minimal permanent pct-attribute buff 2043021 on super minions (§3.8). |
| Journal | Bounded retention in continuous mode (§5.2). |
| Live tooling | A phase-local driver/gateway subclass that extends the stock 180 s combat window (the production 180 s boundary stays; 7G-1 used a phase-local 1800 s driver). |

Fail closed on anything unsupported, as 7J-1 does (`UnsupportedCombat`).

## 5. Acceptance criteria

### 5.1 Gameplay

| ID | Criterion |
|---|---|
| G1 | In continuous mode, every push (event id, faction, lane, unit id, due tick, level) for at least 30 simulated minutes equals `wave2_research_tables.json` `pushes`, built independently of production code. Creations follow the 7J-1 queue rules. |
| G2 | All three lanes of both factions keep producing waves; wave composition changes exactly at wave 10 (308 000 ms); one-shot and limited events complete and are removed. |
| G3 | Each created soldier's level, max health, attack, armour, resist and speed equal the oracle for its wave; speed is scaled only above level 9 and capped at 30.0; the 245 mods and the speed mod record carry those values. |
| G4 | `soldier_enhance` applies exactly the source ratio table to non-hero victims, never to heroes, with no take-damage reduction; it is evaluated once, one frame after creation, and skipped for a soldier that died in its creation frame. |
| G5 | Super minions appear only in the lane whose enemy tier-3 tower died, only on the first melee event, from the next firing on, permanently; never before. `soldier_super_enhance` applies buff 2043021 only when all three enemy tier-3 towers are dead. |
| G6 | Siege and super minions walk, acquire targets by source priority, attack with their own spell timing and damage index, and are targeted by towers with priorities 9/10 and indices 2/3. |
| G7 | Soldiers of overlapping waves fight each other, towers and heroes; die; and award level-correct, source-shared rewards and pool EXP; human last hits pay the level row exactly. |
| G8 | Towers, structure protection, base kill → KILL_BASE, hero death/respawn, economy and surrender keep working with waves running. |

### 5.2 Runtime correctness

| ID | Criterion |
|---|---|
| R1 | Exactly one scheduler per match, no matter how many sessions drive or drain it (single and paired matches). Re-entering a frame, a stale `advance_to` or two sessions polling never schedules or creates twice. |
| R2 | GUIDs come only from the match allocator and are never reused; no two live units, triggers or in-flight missiles share an identity. Key missile authorization by (shooter GUID, magic GUID): the source magic GUID `-(guid % 10000)*1000 + 10n` repeats for shooters 10 000 GUIDs apart. |
| R3 | Per-soldier state (AI, combat, cooldowns, timers, loops, sight masks, movers, triggers, enhance subscriptions, hate notifications) is released when the soldier is deleted. After any frame, these structures hold only live soldiers plus documented in-flight items (pending delete, missiles in flight). |
| R4 | **Bounded retention in continuous mode.** The runtime journal and the combat event list (with its index maps) do not grow with match length once every consumer has drained. Compaction keeps logical (absolute) cursor semantics, never drops an entry a live consumer has not drained, and is **off in first-wave and no-wave modes** (accepted tests and goldens read `runtime.journal` in full). Diagnostic lists (`deaths`, `results`, `trace`) are bounded in continuous mode or justified with a measured per-hour size. |
| R5 | Game over during a wave freezes spawning, AI, movement and combat (no new pushes, creations, casts or rewards after OVER); shutdown and teardown release every wave structure; a re-queued match starts at wave 0, level 0, a fresh allocator and empty queues. |
| R6 | Performance: a simulated 30-minute continuous match with towers and stationary heroes reports per-frame cost. Budget: mean ≤ 10 ms, p99 ≤ 33 ms, max ≤ 66 ms on the dev host (state the hardware). Peak alive soldiers and retained-structure sizes are recorded at 5, 10, 20 and 30 minutes. If over budget, profile and fix within scope; if still over, report the measurements honestly. |
| R7 | No regression: the accepted first-wave mode, every no-wave path and all historical goldens are byte-identical (§6.2). |

### 5.3 Verification

| ID | Criterion |
|---|---|
| V1 | New focused unit and integration tests (§6.3), plus the full suite under the new 7J-2 runner: N1 the only expected failure; no other failure, error, skip, exclusion or unexpected success. Exact counts reported. |
| V2 | Historical goldens unchanged. New references are separately versioned in the 7J-2 folder. |
| V3 | Original, unmodified client live proof of **multiple consecutive waves** and sustained lane activity (§7). |
| V4 | Negative paths: game over during an active wave; surrender after unlock with waves running; teardown; fresh re-queue; repeated session activity (two sessions on one match, rocker/attack input during waves, human death and respawn during waves). |
| V5 | Clear logs and captures, commands, measurements and honest pass/fail per gate. |

**Not required for 7J-2:** full native pathfinding, crowding/push-out parity, native AOI/sight
rasterization, guided-bullet flight parity, tower level-up over time, N-human or five-human PvE
Clash, PvP, reconnect, UDP/KCP.

## 6. Tests and historical integrity

### 6.1 Runner

- Create `analysis/phase7j2-continuous-waves/run_tests.py` with its own `preflight.py` and
  `implementation-entry.json` recorded at HEAD `2133472` before any production change.
- Follow 7J-1's pattern (`analysis/phase7j1-first-wave/preflight.py` and `run_tests.py`):
  re-verify every earlier contract (7J-1 source manifests, its 156 production entries via
  scoped successors, the 1,886 protected paths, the 154 frozen 7J-0 files, 7J-0 pins v9, EQ-1,
  7I-2, 7H-2 and 7I-1 goldens) **without** older HEAD locks.
- Record each changed production file as a scoped successor in
  `implementation_pins_vN.json` (original hash, resulting hash, reason).
- Always use a fresh label. Never run an older phase's runner.
- Use the real retained PostgreSQL: start it without reset; stop it afterwards if it was stopped.

### 6.2 The 7J-1 wave golden (precise mechanism)

Accepted `analysis/phase7j1-first-wave/tests/test_wave_engagements.py`:176 calls
`golden_wave.verify()`. `verify()` refuses if any of its 12 hashed production inputs changed
(`golden_wave.py`:74-92: `wave_data.json`, `wave_spawn.py`, `wave_sight.py`, `soldier_ai.py`,
`soldier_combat.py`, `wave_rewards.py`, `ai_movement.py`, `combat_damage.py`, `basic_attack.py`,
`tower_combat.py`, `match_runtime.py`, `match_economy.py`). 7J-2 will change several of them.

Use the successor mechanism Opus built for exactly this (`golden_wave.py --write N`):

1. Finish production changes with first-wave mode unchanged.
2. Run `golden_wave.py --write 3` once (it refuses to overwrite and simulates twice).
3. **`golden_wave_v3.json` must be byte-identical to `golden_wave_v2.json`**
   (`a30f76957fd9447a315f766f8783ae4a90aaa85d5b3f2d8484ff06aef63b1e42`). Only
   `golden_wave_v3_replay.json`'s `inputs` differ.
4. Record the successor and both hashes in the pins and the report.

If the v3 seal differs from v2 by even one byte, first-wave behaviour changed. Fix production.
If it cannot be made identical, that is STOP condition 1 (§10). Never edit v1/v2 files or the
accepted tests.

### 6.3 New tests (independent oracles, not built from production helpers)

New tests live in `analysis/phase7j2-continuous-waves/tests/`. Cover at least:

- **Data:** extractor determinism and hash gate; the 44-event table; per-level stats and rewards
  for all 16 units against an independent evaluation (or `wave2_research_tables.json`); the
  siege/super spell, anim, priority and index rows.
- **Schedule:** G1 for 30 minutes; mid wave-0 offset then synchronization; the wave-10
  composition change; completion/removal of limited events; level = wave index; level cap 50;
  no drift; replace events inert.
- **Creation:** level-scaled 245 mods (independent packer), the speed mod record and
  `round(speed, 2)` in the mover, WALK `int(speed*100)`, 472 once per new `(faction, sub_type)`
  including 44 and 43, `direct_kill_damage` from melee only.
- **Super minions:** each of the six triggers switches only its lane's first melee from the next
  firing; non-trigger tower deaths change nothing; the switch is permanent; super-enhance buff
  only when all three enemy tier-3 towers are dead; health stays full after the buff.
- **Enhance:** every branch of the ratio table; hero victims excluded; no take-damage reduction
  (a test that fails if a reduction were applied); one-frame delay; born-and-died skip.
- **Combat:** siege missile timing and building index 1 (power 3); super melee hit at 266 with
  range 1.5 × 15; tower priority and index 9/2 and 10/3; soldier-AI priority 10 for super.
- **Rewards:** per-level human last hit; sharing and pool at level > 0; siege and super rewards.
- **Lifecycle and bounds:** R1–R5, including two sessions on one paired match, a stale and a
  repeated `advance_to`, OVER during creation/cast/flight, teardown, and re-queue at level 0.
- **Performance:** R6, as a measured record (not a flaky timing assertion in the unit suite).
- **Switch off / first wave:** no-wave and first-wave modes byte-identical; continuous mode is
  identical to first-wave mode up to the frame before 38 000 ms (prefix equivalence on the
  journal and positions).
- **Goldens:** a new continuous-mode golden in the 7J-2 folder (for example
  `golden_continuous_v1.json`, at least 340 s so it includes wave 10 and the first siege
  creations), captured by a draining recorder (because compaction is on in this mode), replayed
  twice byte-identically. Optionally a second golden with a staged tier-3 tower death covering
  a super minion, labelled as staged.

### 6.4 Native tier (optional, bounded)

Not a prerequisite. If DeepSeek wants it, the established 7J-0/7J-1 client-native oracle
procedure can add one or two fresh-mapper cases at speed 22.4 (and/or 30.0 with the scaled WALK
field) to confirm the speed generalization. Hash-gate against the exact ARM64 image; use headless
`arm64-final` only; never the interactive ARMv7 Ghidra session. Restore the device byte-identically.

## 7. Original-client live-proof procedure

Follow the 7J-1 procedure (`analysis/phase7j1-first-wave/live/`, `live_driver_wave.py`,
`evaluate_live_wave.py`): fresh device backup; reversible overlays; the passive pass-through
observer (decode, log, call the original receivers; never synthesize packets or assign state);
retained guest through the original Guest → PvE Clash → Easy UI, Accept, select and lock; screen
recording and client samples; continuous mode enabled on the server.

- The production gateway closes `entry`/`sync`/`move` combat after 180 s (`gateway.py`:344).
  Use a phase-local driver subclass that extends that window (for example to 900 s), as 7G-1
  did. Do not change the production boundary in 7J-2.
- Human positioning: genuine rocker input; a disclosed server-side initial human position near a
  lane is allowed, as in 7J-0/7J-1. Disclose it either way.
- Super minions: natural tier-3 destruction is impractical live (protection chain, full-health
  balance). A **disclosed** server-side staging of one enemy tier-3 tower's death through the
  production destruction path (as 7I-2 staged lane/base kills) is allowed. Spawn rules,
  levels, stats and rewards are never staged.

| Gate | Criterion |
|---|---|
| LW1 Consecutive waves | At least three consecutive waves (0, 1, 2) create own-faction soldiers in an observed lane at the source positions, with server emission at the scheduled frame (trace exact) and client receipt within the calibrated ±67 ms frame bracket for each observed creation. A receipt outlier is recorded and diagnosed as delivery latency with byte-identical spawn bytes, never re-fitted (the 7J-1 attempt-8 treatment). |
| LW2 Sustained lanes | The match runs continuously through at least wave 11 (≥ 340 s) with lane activity in at least two lanes: 127 loops, 252 batches, soldier-attributed deaths and deletions in several waves, and at least one tower-on-soldier damage batch. |
| LW3 Scaling | Observed 245 mods for wave-k soldiers equal the level-k table for at least two different k > 1. At wave 10 the siege soldier renders (model 6), 472 for `(own faction, 44)` arrives once, and WALK records for level-10 units carry 2240. |
| LW4 Rewards | At least one human last hit on a wave soldier of level ≥ 1 pays the level row exactly (gold and EXP, accounting for salary and level-up as 7J-1 did). |
| LW5 Super minion | After a disclosed staged tier-3 tower death, the next wave's first soldier in that lane is a super minion (model 7, 472 for sub_type 43 once), and it walks and fights. If the original client cannot complete this after diagnosis, prove G5 at integration tier and say so; do not mark LW5 passed. |
| LW6 Match end | After surrender unlocks (428 s), surrender with waves running: game over, results, hall, and a fresh re-queue whose first wave is level 0 with fresh GUIDs. |
| LW7 Health | Zero tracebacks, observer errors or receiver/notify exceptions after wave start (time-located scan). |
| LW8 Integrity | Restoration, guest, DB and gateway-shutdown records pass. |

Soldier-on-human damage and enhance effects are live gates when observed, otherwise
integration tier, labelled. Keep raw videos, logs and screenshots in ignored `private/`; publish
hashes and sanitized measurements only.

## 8. Cleanup, rollback and preservation

- Every device session: fresh backup first; restore 113 documents/configs, neox.xml, APK/OBB/
  native and NPKs byte-identically; remove overlays and temporary device copies; record it.
  Guest credential unchanged.
- Retained DB: never reset; rows and migration fingerprints unchanged; return it to its entry state.
- Gateways and drivers stopped at the end; ports free.
- Publication/secret audit before completion; raw evidence stays under `analysis/**/private/`.
- No staging, commit or push.

## 9. Known uncertainties and fallbacks

| ID | Item | Tier | Handling |
|---|---|---|---|
| W1 | Dict iteration order of the 44 events | INFERRED (CPython 2.7) | Ascending id; matches 7J-1. Only same-frame pushes depend on it. |
| W2 | Speeds other than 22 and 30 in native movement | INFERRED formula | Optional native case (§6.4). |
| W3 | Exact combined mod packet and frame position for the speed mod and buff 2043021 | Verify from source | Reuse the 261 flush; follow `UpdateFrame_NotifyUnitMod`. |
| W4 | Buff packets for 2043021 | Verify from `buff_system.AddBuff` | Send exactly what the source sends. |
| W5 | Buildings counted by `GetTowerCountByWay` beyond the 18 lane towers | Verify `waypoint_id` in `MapUnitProto` | Report the result (§3.9). |
| W6 | Crowding/push-out with overlapping waves (7J-1 U7) | UNKNOWN | Not a 7J-2 gate. Units may overlap; label it. |
| W7 | Super minion model radius 4.5 in the INFERRED building trigger edge | INFERRED (7J-1 U4) | Reuse the 7J-1 edge rule; test a super minion approaching a tower. |
| W8 | Siege missile flight (straight line) | INFERRED (7J-1 U8) | Reuse. |
| W9 | `ActiveSoldierAI` decompile ambiguity (sleeping soldiers) | INFERRED (7J-1 review) | Keep the accepted reading; watch for starvation with many soldiers. |
| W10 | Tower level-up over time (`UpdateFrame_UnitLevel` → `BuildingLevelUp`) | Not implemented; carried gate | **Out of 7J-2.** Soldiers scale while towers stay at base level, so late-match tower-vs-soldier balance diverges from source. Label it in the report. |
| W11 | Magic-GUID repetition for GUIDs 10 000 apart | CONFIRMED source behaviour | R2 keying. |
| W12 | Dedicated-server behaviour | UNKNOWN | Never claimed. |

## 10. Genuine STOP conditions (only these)

Stop and finish **BLOCKED**, with exact evidence, only if:

1. Completing 7J-2 would require changing an accepted test, golden, seal, pin, frozen file or
   protected historical path, and no byte-preserving design exists. This includes a
   `golden_wave_v3.json` that cannot be made byte-identical to v2. Write `CONTRACT_CONFLICT.md`.
2. It would require executing recovered client code; modifying the APK/OBB/NPK/native library;
   client-side authority; packet spoofing; or an emulated-native architecture.
3. The original client systematically rejects or crashes on a required wave packet (for
   example a model-6/7 creation or a 472 for sub_type 43/44), and no source-shaped correction
   exists after a documented diagnosis.
4. Device restoration or guest integrity fails and cannot be repaired, or the retained DB would
   need a reset.
5. A required behaviour provably needs a fundamental scope change (for example a full jungle to
   make super minions appear at all). The tier-3 trigger does not need one.

Everything else is an ordinary problem to solve: residuals, failed attempts, flaky setup, an
unexpected native value (explain it), performance tuning.

## 11. Deliverables and reporting

All in `analysis/phase7j2-continuous-waves/`:

- `REPORT.md`, `REVIEW_PACKAGE.md`, `unresolved.md`, `checkpoints/`;
- the extractor, data and its determinism record; the runner, preflight, entry and pins;
- test records (`tests-<label>.json`), the performance record, goldens and replays;
- live acceptance, device integrity and DB/service records; publication/secret audit;
- private raw evidence in ignored `private/`.

Documentation:

- At start: correct the stale HANDOFF.md/ROADMAP.md 7J-1 commit status (owner committed at
  `2133472`) and mark 7J-2 as the scoped milestone.
- At completion: rewrite HANDOFF.md's current state in place (short), update the ROADMAP 7J-2
  row, and update `server/combat_gateway/README.md` only for the new continuous-schedule switch.
  Do not touch the master scope or `CLAUDE.md`.

Report exact test counts, what was not rerun, every live gate with its evidence tier, every
residual with its label, and every production file changed with its reason. Finish
**READY FOR OPUS REVIEW** or **BLOCKED**.
