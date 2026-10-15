# Match found, confirmation and allocation

`MatchSuccess(map_guid, start_tick, confirm_info)` 1680144567 moves MATCHING -> CONFIRMING and
opens `match.match_confirm`. confirm_info is a list of at most two teams of
`MatchPlayer.PackConfirm` dicts {guid, group_guid, icon, frame, is_robot, confirmed,
confirm_delay}. For COM5V0/HARD/HELL an empty second team is rendered as five computer
placeholders that auto-confirm locally (`SetInfoToEnptyTeam`/`RenjiDaojishi`). Sent
`[[self], []]`; live panel: FIND MATCH, 5/6 ready, 30 s countdown.

Accept -> `ConfirmMatch {map}` 254487820 -> `ConfirmMatchResult(ret 0, confirm_player=self,
map_guid)` 185209989 -> CONFIRM_SUCC. With every human confirmed the allocation becomes
ALLOCATED and the server sends `CombatGameStart` (checkpoint 04).

Temporary state (in memory only): team MSWGRP000001, request #1, map MSWMAP000001, one human,
no bots, endpoint subid 1 / 192.168.1.42:22105. Closed with the connection. PostgreSQL row,
profile and timestamps unchanged ([after-db.json](../after-db.json)).
[allocation_state.json](../allocation_state.json),
[match_dependency_map.md](../match_dependency_map.md).
