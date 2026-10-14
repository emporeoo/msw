# Ordered hall dependencies

CONFIRMED from selected active source. Live iterations subsequently accepted the
required activity/pong/time callbacks and proved stable hall entry; see checkpoint 04.

1. PlayerAvatar construction initializes activity logic. RequestHallActivity calls
   GetHallActs; without a proxy it schedules a 100ms one-shot retry. Successful
   local submission ends this retry, independently of any reply. ActTimerUpdate
   every 10s updates local UI, with a new request only across a day change.
2. Ordered creation/promotion enters ONLINE and EventOnPlayerLogin assigns
   genv.player. Original OnLoginSucc skips SDK account bookkeeping without auth.u.
3. UploadUserInfo/GameLoginSuccess/RegisterPushService/QueryCurrency are SDK work.
   ngpush_RegisterService has no client result handler in its component.
4. hall_main.Start creates HallEnv/cache, sets HALL stage, switches to HallUI,
   calls StartLoadUI and schedules EnterHall. UIStage.CreateUI iterates component
   create hooks, then sets is_loaded. EnterHall waits for this flag.
5. EnterHall closes common loading and calls ActionOnEnterHall. Its ordered steps
   choose-level, newbie combat and season settlement precede scene creation.
   TrainComp defaults first_login/new_guide_player/force_match_guide=False allow
   these tutorial paths to return without entering practice/combat.
6. ActionStep_CreateHallScene opens hall.hall_scene, waits for local scene resource
   progress, closes loading, plays scene effect, waits for panel completion.
   This is a rendering dependency, not an activity RPC callback.
7. ActionStep_SetPlayerStatus_OnEnterHall marks entered. login_type NEW_CHAR or
   LOAD_PLAYER additionally transitions IN_HALL/MATCH_IDLE/OUTOF_GROUP. The Phase
   5 profile leaves login_type absent. Passive runtime showed [11,0,0,0] after
   entry; hall-only LOAD_PLAYER metadata then proved [11,1,16,5] through original FSM.
8. Later guide/activity/reward/social steps depend on original defaults. Activities
   are empty until GetHallActivityCb; no invented activity content is required.
   activity_show_ui.act_show_ShowActivity waits for update_hall_acts_count > 0
   for up to 10 seconds, then logs 'wait hall_acts fail'. Thus the callback is
   required for error-free completion of this later activity step, although it
   does not gate initial HallUI component loading or scene resource loading.
9. EventOnPlayerLogin also requests settings/talents/missions/social/legion/race
   data. Catalog live requests and determine whether any actually blocks UI.
10. hall_main._UpdateNetLayer calls TickPing each frame. TCP HallPing occurs every
    >10s and HallPong echoes the original time to clear is_pinging. RequestServerTime
    is a separate 120s timer. Connection stability must be tested past these timers.

Source evidence is recorded in source_evidence.json. Active updater hall_scene
and UI component registration are decoded as data, never executed on the host.
The decompiler renders string-list elements as integers in some modules; preserved
marshal constants provide the actual 34 component names. Live sampling must record
loaded state, common loading visibility, scene visibility, pending entry coroutine,
FSM, connection state, ping and callbacks rather than relying on a screenshot.
