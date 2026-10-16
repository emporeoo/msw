# Real bootstrap accepted

Two combat attempts, same guest2 and original visible PvE Clash Easy path.

Passive-01 enabled only 7B replies and held combat for 75 seconds. Login was
validated. Visual LOGIN1, no combat_game/map/roster, FSM [11,2,15,5]. Follow-ups
were CombatPing and the 60-second RequestCombatServerTime, both unanswered.
No local battle construction, login retry or bootstrap request appeared.

Bootstrap-02 added only gate8 NotifyInitCombatGame opcode223. All156 tests passed
before that new live response; all148 historical tests/sources unchanged.

2026-10-15 UTC host wire order:

1. C->S connect_server2 (plain)
2. S->C connect_reply2 CONNECTED1 (compressed)
3. S->C ConnectCombatSuccCb gate5/81488578
4. C->S RequestCombatServerTime gate4/339456955
5. C->S PlayerLoginCombat gate4/1790729274 at03:27:31.095133
6. S->C NotifyInitCombatGame gate8/opcode223 at03:27:31.097134
7. C->S automatic CombatPing gate4/994814091
8. C->S NotifyUploadVoiceState gate7/opcode1800 [human_guid,0,0], unanswered

Notify frame183 plain bytes /127 compressed bytes, same persistent combat stream.
Raw frame/device/session bytes remain private. Both combat zlib directions verified
independently. Hall continued with separate valid ping/pong traffic during bootstrap.

Device11:27:31.099 notify enter -> original mapper5v5_marvel loaded -> InitVisualEnv
completed -> AddCombatMember exact human/MAN1/slot0 -> InitCombatGame exact map GUID
-> original CCTalkGameStart -> notify completed11:27:31.172. No initialization traceback.
Visual step2, syncTrue, map pvp_5v5_match_pre_com, match6, CombatGame.stat1, one human.
Detailed sample counts, spans and both-socket-connected evidence: live_state_evidence.json.

No ack, empty rebuild or second bootstrap was necessary to complete this edge.
The next notification is an automatic voice report from ccmini_mgr.UploadVoiceState,
called by CCTalkGameStart. It has no bootstrap continuation or response wait.
Hall also sees PushUpdateSetupData and UploadCCVoiceState, captured unanswered.

No hero/roster request was emitted. No hero UI or loading screen was opened. The
prior match confirmation UI counts down and returns to the team view while the
visual environment remains INITCOMBAT. This UI is not evidence of hero selection.
The server intentionally closes combat after20s and hall12s later. The original
client attempts reconnect; no reconnect response or new session is implemented.
