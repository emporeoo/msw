# Exact post-409 source order to the 228 boundary

Source: `gcore/systems/combat_system.py` `CombatSystem.StartServerGame` (916b9d2b) and
`gcore/systems/map_system.py` `MapSystem.MapInit` (d3eb7bf7). `audit_bytecode.py`
verifies every ordering claim below in normalized bytecode (55 methods, 19 checks).

`StartServerGame` is one synchronous call with no `yield`. Everything from the
initial 235 through 228 and 388 is emitted inside the same server frame, before the
server reads another client packet. The client's 546/515/`SetRedundancyCnt` requests
are produced by the 246 receiver and could only be processed after 228 was already
sent in the original. They cannot gate 228 (CONFIRMED by source structure).

## Inside MapSystem.MapInit (after 409)

`MapInit` sends `NotifyInitMapVisual` 409 **first**, then builds the 5v5 component
tuple `(SPAWN, MONSTER, RES_OCCUPY, RIVER, RES_BUFFER, BOOM)` into the plain dict
`self.play_comps` and calls `Play_Init` via `itervalues()`. Iteration follows CPython
2.7 hash order, not tuple order. `py2dict.py` reproduces string hashing and dict
probing; 32-bit and 64-bit builds both give:

| # | Component | Play_Init effect | Client packets | Class |
|---|---|---|---|---|
| 1 | spawn | 1 NewGuid; subscribe ON_UNIT_DIE / ON_SUPER_SOLDIER_BEGIN / ON_SUMMON_MONSTER; 44 `5v5_marvel` SpawnSoldierEvents, first at 30s+8s | none | server-only, deferred spawning |
| 2 | monster | 5 event subscriptions; 19 MonsterEvents; FirstSpawn timers; boss events sync status and add unborn heads; 2 mark-event timers; `_PartMonsterEvent` coroutine (`yield 1`) | 591,556 ×3 | client-facing one-shot UI |
| 3 | res_buffer | `event_name != 'yule'` → return | none | server-only no-op |
| 4 | res_occupy | `event_name != 'yule'` → return | none | server-only no-op |
| 5 | building_boom | 1 NewGuid kill subscription; `CreateServerUnit(4086,F1,999,999,1)`, `CreateServerUnit(4099,F2,999,999,1)`; both learn spell 208001 `spl1` | 245 ×2 (+ deferred `NotifyAddImmune` 102 each) | static helper units |
| 6 | river | read `max_river_buff_angle`, river direction and speed times | none | server-only config |

Monster boss events in ascending event-ID order (int-keyed dict; all table sizes ≥128
iterate 10007→10009). Each event: `TriggerSpawn` creates a server timer, then
`SyncSpawnEventStatus` → 591, then `_InitEvent` → 556. `next_spawn_time = 0 +
start_sec + combat_vx_time(8000)`. All expire values exceed `countdown_sec`, so
countdowns are timers (no immediate `NotifyMinimapMonsterCountdown`).

| Event | Unit | Subtype | Special | 591 payload | 556 payload |
|---|---|---|---|---|---|
| 10007 | 5102 Surtur | BOSS_BIG 52 | 1 | `[10007,52,398000,5102,591]` | `[5102,10007,556]` |
| 10008 | 5104 | BOSS_SMALL 51 | HEIBAO 2 | `[10008,51,248000,5104,591]` | `[5104,10008,556]` |
| 10009 | 5105 | BOSS_SMALL 51 | ORI_BOSS 3 | `[10009,51,1208000,5105,591]` | `[5105,10009,556]` |

## StartServerGame after MapInit

| # | Step | Effect | Client packets | Class |
|---|---|---|---|---|
| 7 | `trigger_system.InitMapQuanshuiTrigger` | 2 NewGuid; two spring trigger circles (±500,±500,r70) via mapper gadgets; `quanshui` has no `sfx` key | none | server-only |
| 8 | `building_system.InitMapFactionSpell` | F1 base learns 10016 `computer_map_passive`; FastCastPassiveSpell adds buff 100161 to every F1 building and starts a 2000 ms soldier-buff timer; no `map_spell_f2` | NotifyAddBuff (deferred) | buff + recurring timer: deferred |
| 9 | `rule_system.InitGameStart` | `CreateServerUnit(2085 God, NEUTRAL, 999,999,1)`; `send_gold_sec` absent; game-over timer | 245 (+ deferred `NotifyAddImmune` 102) | static unit |
| 10 | `worldview_sound_system.WorldViewSoundSystemStart` | resets state; shipped `IS_USE_WORLD_VIEW_SOUND=False` → return before `NotifyLoadBank` | none | server-only |
| 11 | `dynamic_data_system.GameStart_DynamicSys` | starts `GlobalStatisticTimer` coroutine; first statement is `yield 10000` | none | recurring: deferred |
| 12 | `gaming_mvp_system.GamingMvpSystemStart` | reads `MapRuleProto.show_gaming_mvp` | none | server-only |
| 13 | `hero_interact_system.HeroInteractSystemStart` | `IS_HERO_INTERACT_ON`; builds interaction managers | none | server-only |
| 14 | `NotifyAll('NotifyStartGameGo')` | **228 — withheld** | `[228]` | gameplay start |
| 15 | `NotifyAll('NotifyStartCombatVX', unit_guids)` | 388; sender PreNotify adds buffs 100043/100045/100044 | `[[guids...],388]` | post-228 |
| 16 | `SendGameLoaded(map_guid)`; `is_game_start_go=True`; activity events | server bookkeeping | — | post-228 |

Continuous simulation begins at the next PLAYING `CoreGameUpdateFrame` after this
function returns: timers fire, spawn/monster/river Play_Update run, the 1000 ms
accumulator emits recurring 235. The adapter never enters that frame function.

## Implemented replacement subsequence

`server/combat_gateway/pregame.py` emits exactly the nine client-facing one-shot
packets above, in source order, immediately after 409 in the same poll:

```text
409 | 591 556 591 556 591 556 | 245(63:4086) 245(64:4099) | 245(65:2085) | STOP (228 withheld)
```

Helper/God GUIDs 63–65 continue the isolated deterministic allocation after heroes
11–20 and buildings 21–62 (INFERRED; original global NewGuid consumption by
subscriptions, spells and triggers is not reproduced).
