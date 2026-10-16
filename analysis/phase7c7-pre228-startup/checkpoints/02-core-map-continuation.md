# Checkpoint 02 — core MapSystem continuation after 409

`MapSystem.MapInit` (d3eb7bf7) sends 409 first, then constructs the 5v5 tuple
`(SPAWN, MONSTER, RES_OCCUPY, RIVER, RES_BUFFER, BOOM)` into a plain dict and runs
`Play_Init` over `itervalues()`. Bytecode confirms 409 precedes construction.

Iteration order is CPython 2.7 hash order. `py2dict.py` gives the server order
`spawn, monster, res_buffer, res_occupy, building_boom, river` (32- and 64-bit agree).
The same simulator predicts the client MapVisual order `spawn, building_boom,
res_occupy, monster`; pregame-02 recorded exactly that from the live client VM
(`pre228_live.json.client_map_component_iteration`). This validates the method on the
genuine NetEase runtime. The server order itself is INFERRED from that validated model
(no server binary exists); 7C-6 had recorded only a JSON-sorted component list.

| Component | Client-facing output | Deferred |
|---|---|---|
| spawn | none | 3 event subscriptions; 44 SpawnSoldierEvents (first wave 38 s) |
| monster | 591/556 for boss events 10007, 10008, 10009 | 19 spawn timers, countdown timers, 2 mark timers, `_PartMonsterEvent` coroutine |
| res_buffer, res_occupy | none (`event_name` is `5v5_marvel`, not `yule`) | — |
| building_boom | 245 for helpers 4086 (F1) and 4099 (F2) | kill subscription, spell 208001 learn, NotifyAddImmune 102 |
| river | none | river buff configuration |

All of it runs synchronously with total tick 0. No component Play_Update runs before
the first PLAYING `CoreGameUpdateFrame`. CONFIRMED source/bytecode; dict order INFERRED
for the server, CONFIRMED for the client.
