# Match allocation dependency map (vs-computer, match 6)

All C->S calls: IGateService.entity_message (gate 3), EntityMessage target PlayerAvatar
`4d53574c4f47494e30303031`, MessagePack map. All S->C callbacks: IGateClient.entity_message
(gate 5), typed CLIENT_STUB, MessagePack map of named arguments (`call_with_key`; missing keys
default, wrong types abort the callback). Index = md5(name+'0') last 4 bytes & 0x7fffffff.

| # | Step | Dir / index | Trigger | Owner | Response semantics | FSM mutation (client) | Required | Evidence |
|---|---|---|---|---|---|---|---|---|
| 1 | HallUI action | UI | Easy card (mode 121) | client | - | checks IN_HALL, MATCH_IDLE, OUTOF_GROUP | yes | CONFIRMED live stack |
| 2 | **GROUP** create | C->S `team_CreateTeam` 1200695837 `{mode_id:121, invite_list:[]}` | CreateGameByMode:317 | server team | awaits `team_EnterTeamResult` | GROUP start OUTOF_GROUP->IN_GROUP | yes | CONFIRMED passive-01 (unanswered leaves edge pending; re-entry prompt; no auto retry) |
| 3 | GROUP joined | S->C `team_EnterTeamResult` 1576973610 `(ret, err_msg, group_data)` | step 2 | server | ret=TEAM_OK(0); group_data per BaseGroup.UnpackGroup, member GroupPlayer.Unpack | GROUP finish IN_GROUP; team UI opens | yes | CONFIRMED handoff-02/03 |
| 4 | **MATCHING** request | C->S `RequestMatch` 336729417 `{match_id:6, match_args:{version:'1', combat_setting:{can_watch:F, can_play_local:T}, match_setting:{}}}` | team Match button -> gui.StartMatch | server queue | awaits `RequestMatchResult` | MATCH start MATCH_IDLE->MATCHING (need_match) | yes | CONFIRMED |
| 5 | queue accepted | S->C `RequestMatchResult` 1228862504 `(ret, match_id, leader_guid, err_msg, estimated_time, need_match, need_confirm, params)` | step 4 | server | ret=SUCC(0), need_match=T, need_confirm=T (MatchProto 3) | MATCH finish MATCHING; matching bar | yes | CONFIRMED |
| 6 | **match found** | S->C `MatchSuccess` 1680144567 `(map_guid, start_tick, confirm_info)` | queue completes | server matchmaker | confirm_info = [[PackConfirm per human], []] | MATCHING->CONFIRMING; `match.match_confirm` panel (30 s) | yes | CONFIRMED (start_tick only logged) |
| 7 | **ALLOCATION** confirm | C->S `ConfirmMatch` 254487820 `{map: map_guid}` | Accept | server allocation | awaits `ConfirmMatchResult` | CONFIRMING->CONFIRM_SUCC start | yes | CONFIRMED |
| 8 | confirm ack | S->C `ConfirmMatchResult` 185209989 `(ret, confirm_player, map_guid)` | step 7 | server | ret=0, confirm_player=self guid | CONFIRM_SUCC finish | yes | CONFIRMED |
| 9 | **COMBAT ASSIGNMENT** | S->C `CombatGameStart` 2032088632 `(combat_info)` | all humans confirmed | server allocation | combat_info {subid, gate_ip(str/bin), gate_port, is_room?} | CONFIRM_SUCC->MATCH_END; YieldConnectCombat after 1000 ms | yes | CONFIRMED |
| 10 | **GAME SERVER** connect | new gate client `AsioUdpGateClient(is_combat=True)` `start_game(10, 'game_<subid>', player.id, udid)` | step 9 + 1 s | client | TCP to gate_ip:gate_port | waiting circle `enter_combat` 90 s | yes | CONFIRMED live |
| 11 | **COMBAT transport first packet** | C->S IGateService.connect_server (2) plain | channel established | combat gate | awaits connect_reply | - | Phase 7B | CONFIRMED [first_combat_packet.json](first_combat_packet.json) |
| 12 | combat login (not reached) | S->C `ConnectCombatSuccCb(map, stub, code, time)` then C->S CombatService `PlayerLoginCombat` | after connect_reply | combat server | verify code, stub, server time | MATCH_IDLE, IN_BATTLE | Phase 7B | INFERRED from source only |

Separation kept: matchmaking (request queue) != room/team (group) != allocation (map, confirm,
endpoint) != combat transport (separate socket). Ranking, rewards, progression, social,
inventory and tokens are not involved before step 11. No token exists in CombatGameStart;
the verify code appears only in step 12 (UNKNOWN semantics).

Failure/timeout paths (source, not exercised): RequestMatchResult ret!=0 -> error UI and
MATCHING failed; CancelMatch -> CancelMatchResult(ret, reason) (implemented, unit-tested);
team_LeaveTeam -> team_LeaveTeamResult (implemented, unit-tested); CombatGameCancel; MatchSync
for resync; confirm timeout 30000 ms (EMatchConsts.CONFIRM_TIMEOUT). Combat connect failure:
`_ConnectFailed` retries `combat_gate_max_connect_times`(3) ~2 s apart, then `_CheckTCPConnection`
-> HandleConnectFailed (prompt 2238, RpcPlayerConnectFailed) — observed live after the gateway stopped.
