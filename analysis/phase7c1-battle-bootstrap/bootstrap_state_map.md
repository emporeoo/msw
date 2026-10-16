# State and data ownership

    Hall allocation HANDED_OFF (in memory, existing account/player2)
      -> separate combat CONNECTED
      -> SESSION_SENT (map/stub/code/time)
      -> PlayerLoginCombat validated / LOGIN_CAPTURED
      -> PREPARED BattleBootstrap associated with the same current allocation
      -> one gate8 opcode223 / BOOTSTRAP_SENT
      -> client LOGIN1 -> INITCOMBAT2, original CombatGame constructed by unpack
      -> STOP: pre-hero roster preparation
      -> disconnect clears session.bootstrap and session registry

The hall owns Teams, MatchRequests and Allocations. Combat owns the socket,
session, validated login and one temporary bootstrap record. No battle SQL rows,
account/profile edits or AI accounts exist. Hall/combat zlib streams stay separate.

| Data | Ownership / origin | Minimum behavior |
|---|---|---|
| aid2, role_guid2, region4, name, hall_stub | SERVER-SUPPLIED existing PostgreSQL player | Read only; role_guid and name/hall_stub copied to member |
| map/battle guid | SERVER-SUPPLIED existing allocation | Same canonical allocated handle in callback, login and game_info.guid; no separate battle ID needed |
| match_id6, map name | SERVER-SUPPLIED choice backed by STATIC CONFIG | MatchIdProto6 inherits13, map pvp_5v5_match_pre_com |
| type1 MATCH, stat1 LOGINING | SERVER-SUPPLIED source enums | Describes current fresh bootstrap, not PLAYING |
| faction1, first slot0, group guid, MAN1 | SERVER-SUPPLIED bounded assignment | One existing human; original server side balancing UNKNOWN |
| slot5, camps[1,2] | SERVER-SUPPLIED values backed by STATIC CONFIG | MapRuleProto sync_5v5_basic_com inherits sync_1v1 and overrides faction_slot_num to(5,5) |
| full AI roster / other human slots | UNKNOWN original policy, next subsystem | No AI/member filler invented; one human is accepted for this edge |
| visual player_guid | CLIENT-DERIVED | Existing PlayerAvatar GUID set by InitCombatData |
| hero selection type 'aitrain' | CLIENT-DERIVED from STATIC CONFIG | VisualEnv derives it when absent. UnpackCombatGame.select_type retains None until a later update |
| map grid, mapper name5v5_marvel, map rules, camera, events, unit pools | CLIENT-DERIVED from STATIC CONFIG | Original initialization reads local map data. No scene loading generator or entity spawn notification |
| faction list | SERVER input plus CLIENT-DERIVED append | Original init appends [1,2] to supplied [1,2]; runtime duplicate mask for F2 observed, no patch |
| settings, player_infos, group_info, talk restrictions, select/skin/talent fields | CLIENT defaults / later server data | Omitted here; defaults audited in Unpack methods; no ownership grant |
| time | SERVER-SUPPLIED existing session callback | No additional bootstrap timestamp, delay or timeout field |
| seed, sync frame/tick, actors/entities | UNKNOWN future server requirements | Not consumed by this init and not supplied |

Synchronous VisualEnv.InitCombatGame creates CombatGame(None), then UnpackCombatGame.
It does not call core InitCombatMembers. That core method can fill server/local AI
slots according to is_ai_fill and generate ai_fill GUIDs, but it is not executed
on this receiver. The local practice proof does not imply online client AI fill.

Client distinctions: playing_map_guid is set by the existing session callback;
visual_env.map_guid is established here. PlayerAvatar.map_guid remains None after
InitCombatData clears it. Do not persist or assign it to conceal that behavior.
