# Phase 5 login-success findings

CONFIRMED: PlayerAvatar promotion uses the inherited no-argument become_player,
gate index 5/EntityMessage, method index 1487976255, salt '0', same unique player
ID as creation. Parameters omitted, reliable default true, local sequence 3 -> 4.

CONFIRMED: two continuous zlib frames in one TCP sendall eliminate external
proof latency. Native dispatch installs/initializes the player before dispatching
its immediately following promotion. Live create callback -> promotion is 1ms
in device logs. No timer/FSM/entity-dispatch behavior was patched.

CONFIRMED: ONLINE=11 before EventOnPlayerLogin, original assignment to genv.player,
original OnLoginSucc, hall_main.Start, stage HALL=1, UI HallUI=2 and login_ui=None.
Original player promotion and login-event callbacks completed normally.

CONFIRMED: no SDK credential is required for this development login transition.
auth.u absent makes original OnLoginSucc skip local account-saving bookkeeping,
with a warning; the event caller continues normally. Official authentication and
persistence are not provided or inferred from this milestone.

CONFIRMED: first captured post-promotion RPC ngpush_RegisterService=457666973 is
SDK push reporting, not GetHallActs. First proven actual lobby boundary is
hall_main.Start/InitHall and GUI stage change. No post-promotion RPC was answered.

UNKNOWN and out of scope: first hall datasets and their response semantics,
profile sufficiency after login, native SDK privacy dialog handling. No broad
lobby implementation. GetHallActs remains unanswered.
