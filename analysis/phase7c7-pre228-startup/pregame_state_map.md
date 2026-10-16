# Pre-game state map

| Layer | Server (adapter) | Client (live pregame-02) |
|---|---|---|
| Game status | PLAYING 4 (`game_info.stat`), session PLAYING | combat_game.status LOADING 3 |
| Step | startup started, map init sent, pregame complete | client_step WAITING 5, VS UI 100% |
| Clocks | current/total tick 0, multiplier 1, one 235 | total_tick 0, sync_server_tick None |
| Actors | 1..10 (human 1, AI 2..10) | 10 actors, human main unit 11 |
| Units | heroes 11..20, buildings 21..62, helpers 63..65 | unit_dict 53, building_dict 40, hero_dict 10 |
| Grass | 100 system grasses | 100 |
| Map components | spawn, monster, res_buffer, res_occupy, building_boom, river (server source; state not simulated) | spawn, building_boom, res_occupy, monster |
| Boss UI | events 10007/10008/10009 with next-spawn times | heads registered; detail times 398000/248000/1208000 |
| Client settings | recommend_equips 6 ids, 4 battle settings, rdcnt 0 (memory only) | sent once by 246 receiver |
| Persistence | none; cleared on disconnect | — |
| Withheld | 228, 388, SendGameLoaded, all timers/coroutines/buffs/immunity | — |

The server-side PLAYING vs client LOADING split is the original design: the server
enters PLAYING at the all-loaded edge; the client only moves to PLAYING on 228.
