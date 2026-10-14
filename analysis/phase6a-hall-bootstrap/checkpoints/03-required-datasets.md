# Minimal responses after passive hall observation

Iteration 2: 60s connection held, HallUI loaded, scene present/visible, common
loading false, enter_hall_status='entered' and entry coroutine finished. Activity
callback count stays zero, activity-show logs its 10s timeout. HallPing repeats
about every 10s; is_pinging/hall_waiting stay true without a response.

Implement only:

- GetHallActs -> GetHallActivityCb positional one empty list. Active salt 0 and
  registered receive index 121271383 confirmed by both live gates.
- HallPing -> HallPong=24376704, typed parameter key 'time', exact original integer
  timestamp echoed. Active player_time_logic uses time to clear is_pinging and
  compute local round-trip milliseconds. No heartbeat token/sequence invented.
- RequestServerTime=213694837 -> UpdateServerTime=755078075, typed key 't' holding
  current server epoch milliseconds. Source timer is 120s, matching creation's
  svr_time semantics. Observe this during the longer live run.

Additional required metadata: Phase 5 leaves login_type absent and FSM [11,0,0,0]
even after entry. Active player_hall_logic.ActionStep_SetPlayerStatus_OnEnterHall
branches on EPlayerLoginType.LOAD_PLAYER=2 (active consts), causing original FSM
transitions IN_HALL, MATCH_IDLE, OUTOF_GROUP. Hall-only profile adds login_type=2
for the existing in-memory compatibility player. This claims no durable record.
Phase 5 profile stays unchanged; no client FSM assignments/patches are added.

Optional background: friends/invites, settings upload/download, talents, missions,
credit, jiban, quick phrases, badges, limited heroes, app channel, mail/rewards,
race and store. These did not block the passive UI. GetHotStoreData is a separate
async FriendService request with a caught 10s timeout; shop is outside minimal
hall usability. SDK product query 404 and absent-auth.u warning are also separate.
Combat-server ping upload is background probing, not match creation. No match
creation or combat request is sent by this server.

Next iteration: proven empty activities + pong/time handling + login_type metadata,
180s observation, original callbacks and FSM, usable UI panels, no critical spinner.
