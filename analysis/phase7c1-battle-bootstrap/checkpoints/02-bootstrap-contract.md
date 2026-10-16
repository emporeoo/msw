# First bootstrap contract before live send

CONFIRMED active method NotifyInitCombatGame, notification opcode 223 (not a
salted entity RPC index). S->C IGateClient.notify_message index 8, NotifyMessage
required field 1 bytes. Matched ARM64 descriptor retained in Phase 5B inventory;
no native analysis needed. The combat connection implicitly targets genv.player
through AsioUdpGateClient.notify_message -> PlayerLogic.SvrNotify -> NotifyManager.

ProtoEncoder uses MessagePack with bin for Python2 str and opcode last:
[game_info, this_faction, combat_factions, 223]. One-way, no callback/result ID.
NotifyManager decodes, pops opcode, then RunNotify(*arguments).

Minimum bounded payload uses only the allocated human:

    game_info = {guid: allocated map GUID, type:1, stat:1, slot:5,
      map:'pvp_5v5_match_pre_com', match_id:6,
      mem:[{0:human GUID,1:persisted name,4:1,5:0,11:1,
            14:persisted hall_stub,15:allocated group GUID,28:persisted role_guid}]}
    this_faction=1; combat_factions=[1,2]

Strings/keys are msgpack BIN. Integer member keys follow active COMBAT_MEMBER_MAP.
MATCH=1, LOGINING=1, MAN=1, faction F1=1, slot0 are source-backed. Map and the
five-slot camp size follow MatchIdProto6 ->13 and MapInfo/MapRule inheritance.
Server chooses the first human camp/slot consistently with the existing team;
original server camp balancing is UNKNOWN. No new IDs, random seed or timestamp.

select_type is derived by the visual environment from MatchIdProto ('aitrain').
Other fields use UnpackCombatGame/UnpackCombatMember defaults. This is the minimum
initialization roster, not a claim that one human is a complete playable PvE match.
The synchronous receiver does not fill AI. Server-side/local core InitCombatMembers
can fill AI, but that constructor is not invoked here. AI roster policy belongs
to the next subsystem, and no AI entities are constructed in this phase.

Only opcode223 is enabled for bootstrap-02. Empty rebuild is not needed to advance
INITCOMBAT; hero/loading notifications remain disabled. Acceptance requires a real
CombatGame/map/human and completed original initialization, not just dispatch.
