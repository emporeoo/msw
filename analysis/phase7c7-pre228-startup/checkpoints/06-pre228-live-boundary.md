# Checkpoint 06 — live pre-228 boundary (pregame-02)

Same retained aid 2 / role_guid 2 / region 4, PvE Clash Easy, Captain America 1001
plus nine temporary AI. Original controls throughout (two late privacy dialogs were
confirmed by tapping their original buttons).

Wire (gateway capture): 175 startup notifications —
235×1, 222×10, 245×55, 246×1, 350×1, 325×100, 409×1, 591×3, 556×3. The nine post-409
packets left within 23 ms of 409 (13:04:58.934–.957Z). Boundary event at .961Z with
no missing prerequisites. Client then sent 546, four 515 (`accurate_select` False)
and `SetRedundancyCnt {rdcnt: 0}`; all were validated and applied in memory with no
reply. One later `RequestCombatServerTime` service frame was ignored. The socket stayed
healthy until the planned boundary close 30 s later.

Client runtime (observer): 221 receiver entries = 221 completions; zero tracebacks;
no observer errors; 228 never received.

| Item | Value |
|---|---|
| game status | 3 LOADING |
| client_step | 5 WAITING |
| Visual | original VS loading screen, ten cards, 100% |
| Actors / hero models | 10 / 10 |
| unit_dict / building_dict | 53 / 40 |
| Grass | 100 |
| Map components | spawn, building_boom, res_occupy, monster (live iteration order) |
| Boss heads | 10007, 10008, 10009 |
| Boss spawn times | 398000 / 248000 / 1208000 ms |
| Main unit | 11 |
| Server clocks | current 0, total 0; client total_tick 0, sync_server_tick None |
| Last accepted server packet | 245 God unit 65 |
| Outstanding client requests | none (all applied, none expects a reply) |
| Exact next source action | 228 `NotifyStartGameGo` |
| Stability | WAITING samples for 722 s after 409; no transition without 228 |

Run pregame-01 reached FINAL_PREPARE but was closed by a pre-existing gateway poll race
(see attempts.json); it produced no post-409 evidence and was fixed before pregame-02.
