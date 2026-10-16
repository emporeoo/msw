# Checkpoint 05 — NotifyStartGameGo 228 contract (not sent)

| Field | Value |
|---|---|
| Sender | `CombatSystem.StartServerGame`: `notify_mgr.NotifyAll('NotifyStartGameGo')`, after `HeroInteractSystemStart` |
| Gate / wrapper | S→C gate 8 `IGateClient.notify_message`, `NotifyMessage.message` |
| MessagePack | `[228]` — no arguments (the receiver's only parameter, `rebuid=False`, is used locally by the rebuild path) |
| Plain frame | `0700000008000a0391cce4` |
| Receiver | `gcore/notifys/game_notify.py` `NotifyStartGameGo.RunNotify` |

Receiver effects (source): `load_visual.OnGameStart` → `LoadingPostProcess`, stop the
loading check, `gui.FinishLoading()` (closes the VS loading UI); `client_step` WAITING 5
→ PLAYING 6; `combat_game.status` LOADING 3 → PLAYING 4; scene head light;
`StartBattleSound`; `combat_ui.NotifyUIGameStartGo`, soft-guide panel,
`CorrectPanelState(False)`; `map_visual.MapStartGameVisual` (needs the 409 components;
res_occupy returns for non-yule); music, `ON_COMBAT_BEGIN`, `GameStartRecord`.
`PostNotify` starts the DC network tool. So 228 moves the client from loading/waiting
to visible gameplay.

228 does not start the server loop by itself. Recurring simulation begins when
StartServerGame returns and the next PLAYING `CoreGameUpdateFrame` runs: timers fire,
component Play_Update runs, and the 1000 ms accumulator sends recurring 235
(`is_force=False`, gold sync). Immediately after 228 the source sends 388
`NotifyStartCombatVX [unit guids..., 388]` (its sender PreNotify adds buffs 100043/
100045/100044 to heroes), then `SendGameLoaded(map_guid)` and sets `is_game_start_go`.

Prerequisites (`Pregame.start_prerequisites`): server PLAYING 4 with ticks 0; initial
235; ten 222; ten hero 245 + human 246; 42 building 245 + 350; 100 grass 325; 409;
post-409 components and subsystems; helper/God units; clocks still 0. All were met at the
live boundary (`missing_prerequisites: []`).

Tests: exact frame hex, `[228]` decode, gate 8, empty prerequisites only after the
chain, clock-advance breaks the prerequisite, `release_start_game_go()` raises, the
socket stage never emits 228. `start_game_go_228.json` holds the machine-readable form.
