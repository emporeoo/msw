# Selection period contract before live use

CONFIRMED active source: StartHeroSelect sends1400 at NONE0, then EnterNextPeriod
WAITING1. BaseWaiting duration0 moves on the next update to SELECT_HERO3.
BaseSelectHero.EnterPeriod calls PlayerStartSelectHero for all10 members, setting
hero0/statusSELECT1 and active membership before NotifyUpdatePeriod1402.

Gate8 IGateClient.notify_message, required protobuf message field1 bytes:
[1,{BIN left_duration:0},1402], then
[3,{BIN left_duration:45000,BIN active_player_list:[10 BIN GUIDs]},1402].
The duration is relative milliseconds, not an epoch timestamp or absolute deadline.
The client adds it to visual_env.total_tick_time. No roster is carried by1402.
The normal receiver does not change client member status; that stays0 until1405.
Server member SELECT1 and client active list establish eligibility at this edge.

CONFIRMED1405: [EXT47(human GUID),{BIN select_hero:1001,BIN select_status:1,
BIN hero_info:{}},1405]. ProtoEncoder uses bson_msgpack.msgpackext/ext_hook to
resolve EXT47 to the existing member. A GUID BIN alone is not equivalent.
GetHeroSelectInfo(NONE) returns an empty hero map for this retained empty profile.
No optional skin/loadout/timer/faction/slot is needed inside that map.

CONFIRMED UI: hero tile ->1452[guid,hero,false]; separate Lock button ->
1453 NotifyPlayerConfirmSelectHero[guid,hero,true]. Confirmation would emit1406,
statusCONFIRM2; it does not immediately load. All members confirmed or timeout
leads FINAL_PREPARE4 (aitrain20s), then END5 -> StartLoading225.
Normalized bytecode confirms the true-confirm branch jumps over cancellation;
the decompiled indentation around resetting status is misleading.

Implementation preserves historical select stage. period sends only1402 and
captures1452 unanswered. accept also sends1405 and captures1453 unanswered.
Neither stage implements1406, period4/5, auto-confirm or225. Expiry disconnects.
AI timed picks are server-owned but not required for human lock request; deferred.
Baseline169/169; expanded190/190, all15 historical test sources unchanged.

Live period-01 confirms client_step3/period3, active list10, timer end45033,
visual tick13358 at the inspected sample; displayed countdown32. No traceback.
Captain America tile generated1452[human_guid,1001,false]. It was left unanswered.
Client member status0 is the source-defined pre1405 state, not a failed period.
