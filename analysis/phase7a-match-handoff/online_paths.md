# Online match entry candidates (active 3.23.1327)

Sources: active-selected `game_data/MatchUIProto`, `GroupProto`, `MatchIdProto`, `MatchProto`
(literal AST join, `extract_modes.py`), `hall_scene.CreateGameByMode`, `mode_select_main`,
`player_team_logic`, `player_match_logic`, `gui.StartMatch` (runtime replacement 077c2662).
Hashes: [source_evidence.json](source_evidence.json).

Every visible online mode first creates a server-owned **team (group)**: `CreateGameByMode`
calls `RequestMatch` directly only when `faction_count * faction_size <= 1`; no visible mode
satisfies that. All other paths call `team_CreateTeam(mode_id, invite_list)`; the team's
Start button (`gui.StartMatch`) then calls `RequestMatch(group.match_id, {})`.

| UI mode | Name | match_id | MatchProto type | need_match / need_confirm | Group | Humans / AI | Verdict |
|---|---|---|---|---|---|---|---|
| 110 | Match 5v5 | 1 | 1 | T / T | match_5v5 1x5 | needs 10 humans | rejected: multi-human |
| 202 | Rank | 2 | 2 | T / T | match_5v5 | rank/progression, `paiwei_IsOpen` | rejected |
| **121** | **PvE Clash - Easy (人机匹配-简单)** | **6** (COM5V0) | **3** | **T / T** | **match_5v5 1x5** | **faction_player_count [5,0]; enemy is computer** | **selected** |
| 122 / 123 | PvE Normal / Hard | 13 / 15 | 3 | T / T | match_5v5 | same as 121 | equivalent alternates |
| 131/132/133/134 | Rooms 5v5 | 16/17/27/25 | 4 | F / F | room_5v5 2x5 | needs roster per side or server `team_AddRobot` | rejected: room roster/robot fabrication |
| 136 | solo room | 35 | 13 | F / F | room_1v1 2x1 | needs second participant | rejected |
| 141/142/145 | Arcade/Infinite | 24/26/44 | 12/1 | T / T | match_5v5 | multi-human queues | rejected |
| 161-164 | Operation 44 (TD) | 40-43 | 14 | T / T | match_5v5 | tower-defence unlock progression | rejected |
| 410 | Legion | 30 | 11 | T / T | legion 2x5 | guild/legion | rejected |
| 330/320 | Training / local | 301 | 100 | - | - | local `StartLocalGame` | excluded (Phase 6C local path) |
| (none) | COM1V0 / ALL_AI | 105 / 136 | 105 / 200 | - | - | not exposed by MatchUIProto | excluded: hidden/internal |

Why 121: smallest *visible* server-allocated path that still exercises the complete original
online chain (team -> RequestMatch -> queue -> match found -> confirm -> combat handoff) with one
human. The enemy side is computer-controlled by mode definition; `match_confirm.SetInfoToEnptyTeam`
renders computer placeholders for an empty second team only for COM5V0/HARD/HELL (6/13/15),
so no robot or bot account is fabricated in the hall. No rank, tendency, room, invitation,
legion or tower-defence state is involved. Classification: CONFIRMED (source + live UI).

Exact UI path: **HallUI -> MATCH -> PvE Clash -> Easy -> (first-entry F.R.I.D.A.Y. tips: Next,
Confirm) -> team UI "5V AI / PvE Match - Easy" -> Match -> FIND MATCH panel -> Accept**.
