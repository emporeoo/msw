# Online path selection

Active archive selection (`audit_sources.py`, device script.npk sha256 a06eb4d5...) shows all
match/team/combat modules identical to the original blobs except `game_hall/connect_combat.py`
(3.23.1305 patch: adds `enter_hall_status = ENTERED` after combat connect success; irrelevant
before the first packet). `both/consts.py` and `game_ui/gui.py` come from the recovered
3.23.1327 runtime replacements. Original game code was read as data only.

No visible mode calls RequestMatch without a team: `hall_scene.CreateGameByMode` requires
`faction_count*faction_size <= 1` for a direct call. Selected **UI 121 -> match 6 (COM5V0,
MatchProto type 3, need_match/need_confirm True, group match_5v5 1x5)**. Full candidate table
and rejection reasons: [online_paths.md](../online_paths.md). Live UI labels: MATCH ->
"PvE Clash" -> "Easy"; team screen "5V AI / PvE Match - Easy".

Hidden COM1V0(105)/ALL_AI(136) and the revival offline selector were not used. Local Hero
Training (Phase 6C) was not used. ORIGINAL ONLINE FLOW only; no REVIVAL CLUE was needed.
