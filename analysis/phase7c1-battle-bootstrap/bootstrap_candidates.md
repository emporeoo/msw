# Candidate order and classification

The ordering evidence is the recovered NotifyPlayerLogin body and the live send.
Names alone establish no order. Every item below is S->C unless marked internal.
All notifications are one-way, gate8 NotifyMessage.message bytes, implicit current
PlayerAvatar on the combat socket, encoded [arguments...,opcode]. All entity RPCs
use gate5 EntityMessage on raw MSWLOGIN0001, typed named MessagePack parameters.

| Candidate | Index / opcode | Parameters | Classification and role |
|---|---:|---|---|
| NotifyInitCombatGame | 223 | game_info:map, this_faction:int, combat_factions:list | CONFIRMED first battle initialization: explicit first NotifyOne inside fresh NotifyPlayerLogin; live accepted LOGIN -> INITCOMBAT |
| NotifyRebuildSystem | 441 | system_name:int, data_list:list | CONFIRMED follows init inside PlayerLoginGame -> Rebuild. LOGINING packs an empty [False,{}] for RebuildSelectHeroSys; no state advance or pending callback. Not required for this accepted edge, unsent |
| NotifyStartHeroSelect | 1400 | hero_select_info:map | CONFIRMED separate hero-preparation handler, INITCOMBAT -> SELECTHERO -> gui.GotoHeroSelect. Next original fresh path, unsent; full roster/selection contract left to 7C-2 |
| NotifyRebuildSelectHero | 442 | hero_select_info:map, ban_hero_info:map | CONFIRMED alternative nested rebuild path to SELECTHERO, not the initial fresh init. Unsent |
| NotifyRefreshSelectHero | 443 | game_info:map, status:int | CONFIRMED refresh of existing selection; no evidence it can replace first init |
| NotifyStartLoading | 225 | map_name:str, is_reconnect:bool, this_faction:int | CONFIRMED requires combat_game, sets LOADING=4 and starts loading generator. Later subsystem, unsent |
| NotifyInitMapVisual | 409 | none | CONFIRMED invokes MapInit using initialized map name. Later map construction, unsent |
| NotifyStartGameGo | 228 | rebuild:bool=False | CONFIRMED PLAYING transition and scene/main-unit dependencies. Synchronization/game start, excluded |
| ConnectCombatSuccCb | salted entity RPC 81488578 | map:str, stub:int, code:str, time:int | CONFIRMED preceding session edge, already implemented in 7B; not post-login bootstrap |
| UpdateCombatServerTime | see response catalog | t:int | CONFIRMED infrastructure clock setter; no LOGIN transition, unsent |
| CombatPong | see response catalog | time:int | CONFIRMED infrastructure ping setter; no LOGIN transition, unsent |
| CombatSync | see response catalog | combat_info:map | CONFIRMED hall status/reconnect entry requiring combat_stub/gate_port. Not fresh post-login bootstrap |
| ReconnectCombatGameSuccCb | see response catalog | map:str, stub:int, time:int | CONFIRMED reconnect branch requests PlayerRequestReconnectCombatData using client step; not fresh login |
| CombatGameCancel | see response catalog | ret:int, map:str | CONFIRMED failure/cancellation branch, clears map and restores MATCH_IDLE; not bootstrap |
| PlayerLoginCombatResult | UNKNOWN | UNKNOWN | No registration, handler or source call found. No such success packet implemented |
| NotifyPlayerLogin / NotifyPlayerData | internal core opcodes482 /481 | player_guid/player_data (+forbid_heroes for data) | CONFIRMED core-side member/login handlers. CombatService adapter is unavailable: RPC-to-internal adapter association INFERRED. Never send these to the visual client as bootstrap |

NotifyInitCombatGame routing and all arguments are exact. Original server scheduling,
full AI roster at allocation, and whether the original service begins at LOGINING
or SELECTHERO when a late player logs in remain UNKNOWN. The bounded fresh edge
uses LOGINING and stops before any hero-selection content. Reconnect is a separate
path, and the rebuild fallback must not be mistaken for a fresh login result.
