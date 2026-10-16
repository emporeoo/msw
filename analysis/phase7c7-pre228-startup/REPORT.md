# Phase 7C-7 complete: post-409 startup to the pre-228 boundary

**Complete.** Every one-shot client-facing step that the original server performs
between 409 and `NotifyStartGameGo` is implemented, live-accepted, and stopped exactly
before 228. 228 was not sent. There is no recurring 235, update frame, movement, buff,
damage or AI simulation.

Two live attempts. pregame-01 was closed during FINAL_PREPARE by a pre-existing
gateway poll race (the FINAL_PREPARE deadline crossed between two clock reads, so the
run was treated as an expired selection). That race was fixed, given a regression
test, and the full suite was rerun. pregame-02 reached the boundary and is the
accepted checkpoint.

## 546 / 515 (checkpoint 01)

Both come from the human-only 246 receiver, not from 409. `NotifySetMainUnit` calls
`InitEquipmentRecommend` (546), then `RefreshBattleSetting` (four 515 followed by a
gate-4 `CombatService.SetRedundancyCnt {rdcnt: 0}`). 7C-6 had captured that sixth
request but not reported it.

- **546** `NotifySetRecommendEquipments` is `[EXT43 unit '11', [equip ids], 546]`. The
  server sets `unit.recommend_equips`/`recommend_over` and sends no reply.
- **515** `NotifyBattleSettingChange` is `[EXT43 main unit, BIN key, BOOL, 515]` over four
  fixed keys, each an independent `UpdateSelectConfig`, with no reply. The captured
  values are True, True, True, **False**; 7C-6 had said all True.
- `StartServerGame` is synchronous (no `yield`), so in the original these requests are
  read only after 228 has been sent. They cannot gate 228.

Implemented: validated, in-memory application with no reply and no SQL.

## Exact post-409 order (post409_order.md, checkpoints 02–04)

`MapInit` sends 409 first. It then runs the six 5v5 components in CPython 2.7 dict
order: spawn, monster, res_buffer, res_occupy, building_boom, river. `py2dict.py` models
this, and the same model predicted the client's own component order, which pregame-02
confirmed live. After that come quanshui, faction spell, rules, world-view sound,
dynamic data, MVP, hero interaction, then 228 and 388.

The required client-facing subsequence (nine packets) is:

```text
409 | 591 [10007,52,398000,5102] 556 [5102,10007]
    | 591 [10008,51,248000,5104] 556 [5104,10008]
    | 591 [10009,51,1208000,5105] 556 [5105,10009]
    | 245 helper 63:4086 F1 | 245 helper 64:4099 F2 | 245 God 65:2085 neutral | STOP
```

Deferred by scope (not referenced by the 228 receiver): `NotifyAddImmune` 102 on
helpers and God; the faction spell 10016 buff 100161 with its 2 s timer; all spawn,
monster, mark and countdown timers; the dynamic-data coroutine; the game-over timer.
Spell 208001 learning is server-only.

## 228 contract (checkpoint 05, start_game_go_228.json)

- Wire: gate 8 `[228]`, plain frame `0700000008000a0391cce4`, no arguments.
- Receiver: closes the VS loading UI and moves the client WAITING 5 → PLAYING 6 and
  LOADING 3 → PLAYING 4, starting battle sound/UI and `MapStartGameVisual`.
- Recurring simulation starts at the next PLAYING `CoreGameUpdateFrame`, not in 228
  itself. 388 and `SendGameLoaded` follow 228.
- Prerequisites were all met live (`missing_prerequisites: []`).

## Live boundary (checkpoint 06, pre228_live.json)

- **Wire:** 175 startup packets, 235×1 and no 228. The client's 546, 515×4 and
  `SetRedundancyCnt` were applied in memory.
- **Receivers:** 221 of 221 completed, with zero tracebacks.
- **Client state:** WAITING 5 / LOADING 3, original VS screen at 100%, held for 722 s.
- **World:** 10 actors, unit_dict 53, building_dict 40, 100 grasses, main unit 11.
- **UI:** boss heads 10007/10008/10009 registered, with spawn times
  398000/248000/1208000 ms.
- **Clocks:** all still 0.
- **Next source action:** 228.

## Tests, integrity, cleanup

- **Tests:** 252/252 pass. All 236 prior cases and their 21 sources are unchanged
  (the 18 7C-6 hashes are verified). There are 16 new tests in `test_pregame.py`.
- **Bytecode:** `audit_bytecode.py` passes 19 ordering checks over 55 methods.
- **Database:** account/player/migrations are identical before and after; no rows
  were added.
- **Device:** 113 document hashes and the package/config hashes are restored.
- **Shutdown:** the client, gateways, watchers and PostgreSQL are stopped, and all
  five port checks pass.
- **Secret audit:** zero matches across 875 publishable files. Raw evidence stays in
  the ignored `private/`.

Classification and limits: `unresolved.md`. Next task: `phase7c8_readiness.md`.
