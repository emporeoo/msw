# Phase 7J-1 research: first minion wave

2026-10-20. Opus research and scoping only. No production code, accepted test, golden, pin,
seal, frozen 7J-0 file, database, device, guest credential or Git state was changed.
Recovered client code was read as text, never imported or executed. Nothing here claims
original dedicated-server parity; client native in `RUN_ENV_SERVER` remains a stand-in.

The implementation brief derived from these findings is
[SOL_IMPLEMENTATION_HANDOFF.md](SOL_IMPLEMENTATION_HANDOFF.md). Open questions are in
[unresolved.md](unresolved.md).

Tiers used throughout: **CONFIRMED (source)** = recovered active Python/data read as text;
**CONFIRMED (native)** = matched ARM64 static or client-native oracle evidence already
recorded; **INTEGRATION** = existing gateway code/tests; **INFERRED**; **UNKNOWN**.

## 0. Baseline (verified)

| Item | Value |
|---|---|
| Branch / HEAD | `main` at `7810efd649c24a63bb6479b5cde57861d578b536` ("Completed 7J-0") |
| 7J-0 | **Committed by the owner at `7810efd`.** HANDOFF.md/ROADMAP.md still say "uncommitted": stale (not edited here; see §9). |
| Working tree at entry | clean; only this folder is new (`research-entry.json`) |
| 7J-0 protected history | all 1,886 `entry.json` protected paths unchanged; only the two authorized 7J-0 production successors differ from the 7J-0 research entry |
| Latest runner | `analysis/phase7j0-native-movement/run_tests.py`. **CONFIRMED: it refuses at this HEAD.** `preflight.verify()` requires HEAD `e4279e4` (7J-0's entry). 7J-1 needs its own runner that re-verifies 7J-0 without that lock, as 7J-0 did for EQ-1. |
| Database / device / Ghidra | not touched; no suite rerun (documentation/research only) |

Active-source rule applied. The installed updater (`analysis/runtime-alignment/updated_script_diff.json`)
replaces none of the wave code modules. It does replace two data tables this milestone needs:

- `MapUnitSpellProto` (`480f4d08`);
- `AnimSkDataProto` (`88bd78fe`).

Both updater blobs were decoded as data with the repaired (P4) decoder into ignored
`private/active-source/`. **For every row 7J-1 uses (soldier spells 203810/203900/204000/204302/204303/204311
and models 4–7), the active rows equal the base rows** (`wave_research_data.json`
`spells_active_equals_base`, `anims_active_equals_base`). The P4 overlay affects `unit_system`
and `ai_system` only in hero-waypoint offsets and an unrelated position list, so the soldier
paths are unaffected. 7J-1 cites the P4 copies anyway.

## 1. Spawn and first-wave initialization (CONFIRMED source)

Call chain, in source frame order (`combat_update.CoreGameUpdateFrame`, 61ccb70a:269-330):
`move_system.UpdateFrame` → bullets → timers → commands → `trigger_system.UpdateFrame_Trigger`
→ `ai_system.UpdateFrame_AI` → summons → **`unit_system.UpdateFrame_EventSpawnQueue`** →
`building_system.UpdateFrame_Buildings` → anim → **`map_system.UpdateFrame_Map`** (spawn component
`Play_Update`) → `damage_system.UpdateFrame_Damage` → 500/1000 ms phases.

1. `combat_env.InitCombatEnv` (49a0d5ef:338-360) loads `map_info_proto['event_name']` and calls
   `unit_system.InitCreateSoldierUpdateFunc()`. `SOLDIER_LINE_OPEN` defaults True (49a0d5ef:41).
2. `map_spawn_component.Play_Init` → `_InitSpawnSoldier(event_name)` (037393b6:63-120) builds one
   `SpawnSoldierEvent` per `MapEventProto` row whose `event` equals the map's event name.
   `SpawnSoldierEvent.Init` (419d053a:37-50): `init_spawn_time = proto*1000 + combat_vx_time`,
   `spawn_interval = spawn_diff*1000`, `max_spawn_times = spawn_times`.
3. `_UpdateMapSpawnSoldierEvent` (037393b6:139-222), in `UpdateFrame_Map`: every due event
   increments `have_spawned_times` and is pushed by `PushPvpSoldierEvent`; then each due event's
   `next_spawn_time += spawn_interval`. `cur_soldier_level` rises only when an event's
   `have_spawned_times` exceeds it, so it stays **0 for the first pass**.
4. `PushPvpSoldierEvent` (6832c884:1843-1853) queues by `way_point_id - 1`: F1 `appendleft`, F2 `append`.
5. Next frame, `UpdateFrame_EventSpawnQueue` → `_UpdateCreatePvpSoldier` (6832c884:1890-1906):
   round-robin over three lane queues starting at `cur_soldier_spawn_index`; for the **first
   non-empty** lane it `pop()`s (right end: the F2 event) then `popleft()`s (the F1 event).
   At most two creations per frame, one lane per frame.
6. `_CreateSoldierUnit` (6832c884:1855-1869): `posx, rotate, posz = event.pos`,
   `rotate = -radians(rotate)`, `CreateServerUnit(unit_id, faction, posx, posz, rotate)`, then
   `ai_system.InitCreatureImpl(soldier, ai_id, way_point_id)`.
7. `CreateServerUnit` (6832c884:1422-1505): soldier `lv = max(cur_soldier_level, base_level)`,
   `modInitAttrByLambda`, `health = max_health`, spell init, then
   `NotifyAll('NotifyCreateUnit', ..., visible_dict = [mapper.IsInSightOfByFaction(f, guid) for f in combat_factions], ...)`,
   then `CastPassiveSpellInborn`.
8. `_CreateAndInitPvpSoldier` (6832c884:1871-1888) sends `NotifySoldierEvent` (472) once per
   `(faction, sub_type)` per match, applies speed scaling only when `lv > soldier_speed_min_level`
   (default 9; never in wave 1), and sets **`direct_kill_damage = soldier.atk_damage`** for
   `SOLDIER_CLOSE`.

Ordering consequence: an event that becomes due is pushed in `UpdateFrame_Map` and **created in
the following frame**, before buildings act.

## 2. First-wave data (CONFIRMED source; `wave_research_data.json`)

Map `pvp_5v5_match_pre_com`: event `5v5_marvel`, `combat_vx_time` 8000 ms, rule `sync_5v5_basic_com`,
`is_show_fog` False, `is_grass_block_sight_on` False. All 44 `5v5_marvel` events are in
`MapEventProto_sub_5v5`; `ai_id` 1003 maps to `AIProto` main tree `soldier_ai`.

**First wave = the first firing of the events with `init_spawn_time` < 30**:

| Faction / lane (way) | Spawn (x, rot, z) | Events: due ms → unit |
|---|---|---|
| F1 top (1) | (-415, 315, -347) | 2001 8000→4124 melee, 2002 9000→4124, 2003 10000→4125 ranged, 2004 11000→4125 |
| F1 mid (2) | (-344, 0, -344) | 2007 13000→4041 melee, 2008 14000→4041, 2009 15000→4042 ranged, 2010 16000→4042 |
| F1 bot (3) | (-347, 45, -415) | 2017–2020, same times/units as top |
| F2 top (1) | (347, 225, 415) | 2023 8000→4122 melee, 2024 9000→4122, 2025 10000→4123 ranged, 2026 11000→4123 |
| F2 mid (2) | (344, 250, 344) | 2029 13000→4039 melee, 2030 14000→4039, 2031 15000→4040 ranged, 2032 16000→4040 |
| F2 bot (3) | (415, 150, 347) | 2039–2042, same as F2 top |

That is 24 soldiers: per faction, two melee and two ranged per lane. The mid lane's first wave
uses one-shot events (`spawn_times` 1) 5–8 s after the side lanes. Later waves are events
2011–2014/2033–2036 at 30–33 s, the repeats of 2001–2004 etc. at +30 s, and the 301/302-second
super/special events. They all belong to 7J-2.

The existing 7F-1/7J-0 fixture unit 4039 is the source F2 mid melee soldier.

Level-0 stats (`MapUnitProto` lambdas at level 0; all `phy_armor`/`mgc_resist` 0, `speed` 22,
`attack_sight` 55, `sight` 100, `radius` 3.0, `model_radius` 2.5, passive 204303 `soldier_enhance`):

| Kind | Units | sub_type | max HP | atk | atk_speed | atk spell | spell distance | model |
|---|---|---:|---:|---:|---:|---|---:|---:|
| Melee | 4124/4122/4041/4039 | 42 | 1226 | 24 | 1.25 | 203900 `soldier_atk` | 12 | 4 |
| Ranged | 4125/4123/4042/4040 | 41 | 765 | 60 | 0.667 | 204000 `soldier_atk`, guided missile speed 60 | 55 | 5 |

Attack damage protos (`[0]` other/soldier, `[1]` building, `[2]` hero; type 1 physical,
`base 1 + power × source 20`): melee powers 1.4/0.85/0.5, ranged 1/0.85/0.5. Animation
`attack1` (len 1000): melee `hit` at 414, ranged `missile` at 256. Rewards at level 0
(`MapUnitGoldProto`/`MapUnitExpProto` `time_diff_0`): melee 38 gold / 52 EXP, ranged 33 / 39.

Waypoints (`map_data/5v5_marvel/waypoint.py`, ways 1–3). `InitAllWayPoints` (1c5f43ae:1050-1067)
gives F1 the list forward and F2 the reversed list, as `{'x','z'}` dicts.

## 3. Path, target, attack, damage, death and rewards (CONFIRMED source)

**Creation-time AI** (`ai_system._InitSoldierAi` 1c5f43ae:321-335; `ai_comp._aiSoldierInit` ab306e84:911-929):

- The first action is `mapper.MovePathPoints(guid, waypoint_list)`, the full lane. The native
  side trims it to the forward-nearest point.
- `aiInit(1003)` loads the `soldier_ai` tree. `_aiSoldierInit` installs two native unit triggers,
  both `filter_hostile`:
  - sight, radius `max(attack_sight, atk distance)` = 55, `tick_interval` 0, which feeds `ai_enemy_dict`;
  - attack distance, radius 12 or 55, `tick_interval` 100, which feeds `ai_attack_range_enemies`.
- It subscribes take-damage, knock-up, debuff and die events, then ticks the tree once.

**Activation.** Sight-trigger callbacks (enter or leave) call `ActiveSoldierAI(self, True)`.
The AI-enabled soldier joins `soldier_update_deque`. `_UpdateSoldierAINew` ticks about
`len/5` soldiers per frame, each at most once per 300 ms. The tree also ticks immediately from
`_OnSoldierEnemyEnterSpellDistance` and from the per-attack cooldown timer `SoldierTriggerTick`.
`SoldierSleep` deactivates AI when it is idle and moving, and re-issues `MovePathPoints`.

**Tree** (`soldier_ai` 7d9b9e3f), a selector over three branches:

1. Leash back to the lane. This is a sequence:
   - the soldier has a valid target that is not a building (type 6), **and**, checked at most
     every 1500 ms, it is more than 60 from its way (`Surtur_FarAwayFromWay`). It then runs
     `SoldierSetOutCombatStatus`: clear target/hate and `Action_StopAICmd`.
   - then `SoldierMoveToClosestPointToWay`: while a blackboard close-point exists, `ai_func.MoveTo`
     → `MoveToPos(ai_move)` → native `mapper.CheckMoveLocation`.

   If the first step fails, the selector falls through to branch 2.
2. Fight: `SoldierCanCastSpell` → (`SoldierHasHateTarget` | `SoldierSelectNearestTarget`) →
   `SoldierAttackTarget`.
   - Priority, lowest value wins: melee/ranged soldier 30, building 40, summon 50, hero 60,
     base 70. Ties go to the nearest.
   - Targets inside the attack set are preferred over the sight set.
   - Validity requires alive, `IsInSightOfByFaction`, damageable/selectable, same space.
   - Out of range → `MoveTarget(target, 0)`: `MoveToUnit(ai_move, distance 0)`, native `mapper.SetTarget`.
     A building target uses a `CheckMoveLocation` point instead.
   - In range → `CastSpell(atk_spell)`; on success with `AI_SOLDIER_ATK_MODE_2` (True in the
     base and active `switches`), `NotifySoldierCastSpell` 127 goes to all on a new target or
     every 5th attack. A cooldown timer re-ticks the tree.
3. Walk: no valid target in sight → `ai_func.MoveWayPoints(0)` (`MovePathPoints(waypoint_list)`)
   → `SoldierSleep`. Soldiers never use the greedy pathfinder: `CheckMovePathFindingMove` is
   hero-only (d01ff6bd:406-419).

**Hate** (`ab306e84:1033-1055`; `6026da12:101-120,239-255`). When an enemy hero or soldier damages
an allied hero in a soldier's sight, the soldier's `HATE_TARGET` becomes the attacker for
`SOLDIER_HATE_TIME` 2000 ms. On first use against a hero, `NotifySetSoldierHateTarget` 296 is
sent to that hero's player at the end of `UpdateFrame_EventSpawnQueue`.

**Attack** (`soldier_atk` cd2eae89):

- Melee hits at the `hit` event if the target is within 1.5 × 12.
- Ranged creates a smart-guided core bullet at `missile`, with `NOTIFY_TYPE ONLY_CORE`, so
  **no 601/602 is sent** (688b555f:41-80). Damage lands on arrival.
- `MakeDamage` → `Action_DealDamage(damage[idx])`.
- `DirectKill` (977033b8:330-342) applies only to hero attackers on soldiers: if the victim's
  health is below 20 % of max or below `direct_kill_damage`, the damage equals the victim's health.

**Towers vs soldiers** (`building_system` 1a331826):

- The attack trigger adds enemy soldiers to `soldier_enemy_set`.
- `_ModifyBuildingDefenseAttr(soldier_in)` toggles the `bd_damage_reduce` `pctr` and sends 
  `NotifyUnitMod`; `_ModBDState` toggles buff index 2.
- `FindAttackTargetInEnemySet` keeps the current hero, then hate heroes, then the nearest hero
  **only when no soldier is present**, then soldiers by `SELECT_SOLDIER_PRIORITY` (melee/ranged 8),
  then nearest.
- `MissileHitCallback` uses `DAMAGE_PROTO_INDEX[sub_type]` (melee 0, ranged 1) for soldiers and
  removes the stacking buff.

**Death** (`unit_system.KillUnit` 6832c884:724-805) runs `_GetDeathRecord` → `_CalcGoldAndExp`
→ `_CalcGoldAndExp_Monster` for soldiers (6832c884:961-1112):

- Recipients are `SelectAroundHero(victim pos, attacker faction, victim faction, 103)`.
- A hero attacker gets the kill share; other listed heroes get the share ratios
  (`ExpGoldShareProto` unit_type 4: one hero gets gold 1.0 kill / 0.65 share and EXP 1.0 / 1.0;
  2–5 heroes have their own rows).
- If **no** hero is present, the soldier's EXP is added to `exp_soldier_pool[attacker faction]`
  and the gold is lost.
- The level-difference ratio and the pool bonus (`_GetExpPoolBonus`, using `hero_average_level`)
  apply. Support-equipment and Chengjie branches are dormant here.
- Then `NotifyUnitDie` 248 (`attacker` may be a soldier or tower), `ai_system.OnUnitDie`,
  `_DeathRemove` (triggers deleted), and `NotifyDelUnit` one yield later.

Hero victims killed by a soldier follow the hero branch: `ExtractAssistsInfo` credit, then a
reward only if the credited killer is a hero, exactly like the 7I-1 tower-kill credit.

## 4. Movement and native dependencies

| Primitive soldiers use | Existing evidence | Status for 7J-1 |
|---|---|---|
| `MovePathPoints` along a lane | 7J-0: exact for 11 single-unit cases on clear straight segments; forward trim; 33 ms substeps of 22/30; WALK/STOP cadence | **CONFIRMED (native)** for clear segments. `lane_geometry.json` shows **top and bottom lanes are fully straight-line clear** (both factions). |
| `MovePathPoints` across an obstacle | none | **Mid lane is not clear.** The first segment from each mid spawn (±344,±344)→(±275,±275) crosses the in-base mid tier-3 tower footprint (4053/4303 at (-294.6,-294.6); 4061/4307 mirrored), and so does the last segment into the enemy base. Native path-follow around static obstacles is **UNKNOWN**; the 7J-0 guard refuses such a path. |
| `SetTarget` chase (melee soldiers, 55 → 12) | binding `0xa17f78` (7D-2 binding table; re-verify on ARM64) | **UNKNOWN** cadence, x2/x3 contents and arrival |
| `CheckMoveLocation` / `MoveToPos` (return to lane, building approach) | binding `0xa2246c` | **UNKNOWN** |
| `StopMove` on cast | 7J-0 C4 | **CONFIRMED (native)** |
| Unit triggers (`AddGadgets` GADGET_TRIGGER_UNIT, `UpdateTrigger`) | bindings `0xa13234`, `0xa214a8`; 7I-1 polls distance with an INFERRED edge | radius/edge and `tick_interval` semantics **UNKNOWN**; the polled model is INFERRED |
| Faction sight (`IsInSightOfByFaction`, movement masks) | 7J-0 `SIGHT_FINDINGS`: mask lifecycle CONFIRMED (own bit; enemy bit from the buffered sight grid; AOI-enter then current-state WALK/STOP; AOI-leave; NEUTRAL dropped); server config main/secondary 100 ms, fade 350 ms, height 12 (49a0d5ef:396-427) | lifecycle **CONFIRMED**; eligibility geometry **UNKNOWN**. 7J-0 explicitly warned against presenting Euclidean distance as native sight. |
| Multi-unit record order within one faction list | 7J-0: no global GUID sort; pool order | **UNKNOWN** for more than one mover |
| Crowding / unit radius 3 vs 4 / push-out | none | **UNKNOWN**; 7J-0 and the master scope carry it as a separate risk |

The device-side client-native `RUN_ENV_SERVER` oracle procedure of 7J-0 Stage A
(`make_movement_probe.py`/`movement_probe.py`, reversible overlay, fresh mapper per case, the
same 42 static buildings) can measure the unknown movement and trigger primitives directly. It
is the established, owner-approved evidence tier for this kind of question.

## 5. What the gateway already provides (INTEGRATION)

| Need | Existing | Gap |
|---|---|---|
| Clock, lock, journal, cursors, teardown | `MatchRuntime` 15 Hz; `CombatDamage.lock`; ALL/FACTION/RECIPIENT journal | wave phases in source order |
| AI movement and opcode 6 | `ai_movement.AIMovement`: exact clear-segment path follow, forward trim, WALK/STOP, AOI-enter/refresh, faction scopes, death/OVER/teardown | hard-wired to `combat.target` 4039, speed 2200, and an explicit fixture entitlement; no chase, move-to, obstacle path or sight eligibility |
| Unit registry and HP | `SoldierState`, `units`, `mapper_units`, `create_target` (a single fixture) | multiple typed soldiers from protos |
| Hero attack on a soldier | `basic_attack` 100101 timing, physical damage, secondary targets | validation hard-wired to the single fixture; no chase to soldiers; no `DirectKill` cutoff from waves |
| Soldier death and reward | `_drain_deaths`: hero last hit, one recipient, empty pool, level 0 only (`_reward_state` refuses anything else) | soldier/tower killers, sharing, `SelectAroundHero` 103, pool, ratio rows |
| Hero death by a non-hero | 7I-1 `_tower_kill_credit` / `_tower_death_state` / `_settle_tower_kill` | generalize the killer kind |
| Towers | 7I-1/7I-2 targeting, bullets, damage, stacking, guard reduction, destruction rewards | `soldier_enemy_set` always empty; soldier priority and index; `bd_damage_reduce` toggle; tower hit on a soldier |
| Economy | salary, level-up, `level_diff_exp_ratio`, `exp_pool_bonus`, `add_unit_exp` | `hero_average_level` use for the pool |
| Guided bullet | 7I-1 straight-line flight at missile speed (INFERRED) | ranged soldier missile (core-only) |
| Creation frame | `static_world.unit_frame` (always `[True, True]`), 4039 template in `damage_data.json` | per-unit templates and a computed `visible_dict` |

## 6. How 7J-0 movement must generalize (design input)

1. **Identity.** A mover may be any registered live wave soldier, layer 0, not only `combat.target`.
   The 4039 fixture path, its explicit `grant_visibility`, and its accepted tests stay byte-identical.
2. **Speed.** Use the unit's speed: WALK field `int(speed*100)`, step `f32(speed)/30` per 33 ms
   substep. All wave-1 units have speed 22 because scaling starts at level 9, so the 7J-0
   arithmetic carries over exactly.
3. **Commands.** Path (exists), chase (`SetTarget`), move-to (`CheckMoveLocation`) and stop
   (exists), each with native-measured semantics.
4. **Obstacles.** Mid-lane spawn and base segments need the native behaviour for a blocked segment.
5. **Visibility.** Replace the fixture-only entitlement, for wave units only, with a per-unit
   faction mask that has the confirmed lifecycle. The mask's eligibility source must be labelled
   (§4 sight row).
6. **Ordering.** Movement runs first in the frame; command-time records precede `Update` records.
   The per-faction order of records for several units must follow the native pool order, not
   GUID sorting.
7. **Lifecycle.** Remove the mover on death (already wired in the three death paths) and on
   OVER/teardown (already wired).

## 7. Exactness boundaries

- **Exact by construction from source data:** composition, positions, due times, queue and
  creation order, levels, stats, damage protos, animation events, reward tables, priorities,
  constants and packet shapes.
- **Native-measurable, unmeasured today:** chase, move-to, blocked-segment path follow,
  trigger edges, multi-unit record order and sight eligibility. A bounded oracle can fix each one.
- **Not reproducible within 7J-1 and not required:**
  - full sight-grid rasterization with height/fade parity;
  - crowding and push-out;
  - native guided-bullet flight timing (7I-1 carries it as INFERRED);
  - dedicated-server behaviour (UNKNOWN; never claimed).

## 8. Explicitly out of 7J-1

The following are out of 7J-1:

- Belongs to 7J-2: wave 2 and later, level/speed scaling, `soldier_enhance`
  (204303 is passive and inactive at equal lanes), super/special/baigui soldiers,
  `super_minion_trigger`, kill-boss events, replace events and cleanup at scale.
- Computer-hero AI (7M), jungle (7L), the hero kit (7K) and EQ-2.
- Full sight/AOI and fog, greedy pathfinding, reconnect, UDP/KCP and matchmaking.
- The carried N1/F2/F4 and D1–D3 gates.

## 9. Documentation state noticed

HANDOFF.md and ROADMAP.md still describe 7J-0 as uncommitted and awaiting owner Git actions.
Git shows it committed at `7810efd`. Per this assignment, which allows research artifacts only,
neither file was edited. Suggested correction (owner or Sol at 7J-1 start): 7J-0 committed at
`7810efd`; current scoped milestone 7J-1; next action = Sol implementation per
`analysis/phase7j1-first-wave/SOL_IMPLEMENTATION_HANDOFF.md`.

## 10. Research artifacts (this folder)

| File | Role |
|---|---|
| `research-entry.json` | HEAD/status at research time; the 7J-0 runner HEAD-lock finding; protected-path check |
| `extract_wave_research.py` | Hash-gated restricted-literal extractor (reuses the 7I-1 reader; string-parent inheritance added) |
| `source_hashes.json` | 38 pinned sources (data tables, both active updater decodes, every cited code module) |
| `wave_research_data.json` | Derived map/rule/events/waypoints/units/spells/anims/rewards/share/AI rows |
| `lane_geometry.py`, `lane_geometry.json` | Lane polylines vs the accepted static grids (project collision port only) |
| `private/active-source/` | Ignored updater decodes (`480f4d08`, `88bd78fe`) |
