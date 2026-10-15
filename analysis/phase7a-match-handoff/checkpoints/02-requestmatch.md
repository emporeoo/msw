# RequestMatch contract

`PlayerLogic.RequestMatch(match_id, match_args)` (player_match_logic.py) -> CheckOutOfJadeLimit
-> CheckPingLimitConfirm (only multi-member groups in multi-area regions) -> DoRequestMatch:
CheckBeforeMatch (rank open, tower-defence lock, IS_PASS_MATCH, MATCH_IDLE, IN_HALL, group
leader) -> MATCH FSM start MATCHING/CONFIRMING/MATCH_END by MatchProto -> PackSettingToMatch ->
`CallServerMethod('RequestMatch', {'match_id', 'match_args'})`.

Captured (handoff-03 order 52): C->S gate 3 EntityMessage, PlayerAvatar target, index
**336729417**, `{match_id: 6, match_args: {version: '1', combat_setting: {can_watch: False,
can_play_local: True}, match_setting: {}}}` (client packs str as msgpack bin). Solo queue:
CONFIRMED allowed (leader-only group passes IsReady/IsEnough for match 6). AI fill: by mode
definition (computer enemy); no client parameter. Room state: a team (group) must exist first
(`team_CreateTeam` 1200695837 `{mode_id:121, invite_list:[]}`; passive capture order 40).

Expected callback `RequestMatchResult(ret, match_id, leader_guid, err_msg, estimated_time,
need_match, need_confirm, params)`. Failures: NOT_ENABLE_PLAYER, INVALID_VERSION (patch-list
check), NOT_ENOUGH_HERO, TENDENCY_STATUS_CHANGE, RANK_CROSS_RANK_LEVEL, CREDIT_MATCH_PUNISH_TIME,
generic -> MATCHING failed and MATCH_IDLE. No client retry/timeout timer for RequestMatch;
PlayerStatus edges time out after 2 s only when re-checked. Unanswered team creation leaves the
GROUP edge pending and blocks re-entry with a prompt (passive-01).

Responses implemented: team_EnterTeamResult, RequestMatchResult (ret 0, need_match/confirm
True, estimated_time 0, params {}), CancelMatchResult and team_LeaveTeamResult (unit-tested,
not live-exercised). [response_catalog.json](../response_catalog.json).
