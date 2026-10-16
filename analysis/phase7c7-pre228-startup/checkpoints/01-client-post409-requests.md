# Checkpoint 01 — post-409 client requests (546, 515, SetRedundancyCnt)

## Cause and timing (CONFIRMED)

All three request kinds come from the human-only 246 receiver, not from 409:

`NotifySetMainUnit.RunNotify` (01913d0a) → when `gui.combat_ui` exists and the client
is neither watching nor autocard → `equip_visual.InitEquipmentRecommend()` → 546;
later in the same receiver → `config_visual.RefreshBattleSetting()` → four 515 via
`UpdateSetupData` → then `genv.player.CallCombatServiceMethod('SetRedundancyCnt',
{'rdcnt': 1 if network_rd else 0})`. Bytecode check: InitEquipmentRecommend precedes
RefreshBattleSetting; the four `UpdateSetupData` calls precede `SetRedundancyCnt`.

The 7C-6 private capture shows all six in that order after 409 (546 at
12:01:35.900861Z, four 515 through 12:01:35.944954Z, then gate4 `CombatService`
method index 994915640 = `rpc_index('SetRedundancyCnt')` with `{rdcnt: 0}` at
12:01:35.950683Z). 7C-6 recorded the first five; the sixth was present but not
reported. 7C-6's report also said all four 515 values were True; the capture shows
`accurate_select` is **False**.

In the original server, `StartServerGame` runs 235→…→409→components→…→228→388 in
one synchronous call without `yield`. These requests can only be read afterwards, so
they never gate 228.

## 546 NotifySetRecommendEquipments

| Field | Value |
|---|---|
| Name / opcode | `NotifySetRecommendEquipments` = 546 (`both/opcode.py`) |
| Direction / gate | C→S, `IGateSvr.notify_message`, gate 7 `NotifyMessage.message` |
| Wrapper | MessagePack `[unit, equips, 546]` |
| Arg 1 | EXT43 unit reference: ASCII decimal unit GUID, here `'11'` = human main unit |
| Arg 2 | list of equipment proto IDs from the player's saved/hero recommendation, captured `[1060,1051,1071,1075,1093,1076]` |
| Sender | `EquipVisual.NotifySetRecommendEquipments` sets local `unit.recommend_equips`, then `NotifyServer` |
| Server handler | `RunNotify(unit, equips)` → `equip_system.UnitSetRecommendEquips`: `unit.recommend_equips = equips`; `recommend_over = not equips` |
| Response | none (no notify in handler; CONFIRMED bytecode) |
| Consumers | AI/tuoguan auto-buy (`common_func` line 161, `equip_visual`), rebuild data |
| Gates 228? | no |
| Ignoring | source-incorrect only in that the unit fields would stay default; harmless before gameplay |

Implemented: `Pregame.receive` validates the EXT43 against the single human main
unit (11), requires a list of positive ints (≤32), stores `recommend_equips` /
`recommend_over` in memory only. No reply, no SQL.

## 515 NotifyBattleSettingChange

| Field | Value |
|---|---|
| Name / opcode | `NotifyBattleSettingChange` = 515 |
| Wrapper | `[main_unit EXT43, BIN key, BOOL val, 515]` |
| Keys | exactly `low_health_first`, `free_target_mod`, `cast_spell_by_rocker`, `accurate_select` (RefreshBattleSetting tuple) |
| Captured | True, True, True, **False** |
| Server handler | `main_unit.UpdateSelectConfig(key, val)` (select_comp): low_health_first → MIX/[MINHEALTH,MINHEALTHPCT] vs DISTANCE; free_target_mod → `is_lock_mode = not val`; cast_spell_by_rocker → auto-select expiry ROCKER vs SIMPLE; accurate_select → `is_accurate_select` |
| Independence | each message sets one key; no batching, ordering or ack |
| Response | none |
| Gates 228? | no; affects later target selection only |

Implemented: four independent in-memory keys, strict key whitelist and bool type.

## CombatService.SetRedundancyCnt (gate 4)

`ServiceMessage` to `CombatService` subid 1, entity `MSWLOGIN0001`, method index
994915640, parameters `{rdcnt: 0}` (network redundancy setting off). Server source is
not in the client package (UNKNOWN body); the client sends it fire-and-forget and has
no callback. Implemented as validated in-memory `redundancy_cnt` with no reply.

## Classification

CONFIRMED: names, opcodes, wrappers, argument types, handlers, absence of replies,
246 causality, synchronous-original timing. INFERRED: `SetRedundancyCnt` server effect
(no server source). UNKNOWN: none blocking.
