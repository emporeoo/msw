# Remaining scope after completed development login

RESOLVED live: Player promotion, sequence 4, ONLINE(11), original genv.player
assignment, EventOnPlayerLogin, OnLoginSucc, hall_main.Start and LoginUI -> HallUI.
Stopped at the first proven actual lobby initialization boundary. GetHallActs
received no response, and no lobby behavior was implemented.

Known limitation: SDK UID/UIN/SESSION and auth.u remain absent. Original
OnLoginSucc returns early from local account-saving bookkeeping; its caller
continues normally to HallUI. This is completed development login bootstrap,
not official authenticated SDK login or persistent-account support.

Future scope only: hall dataset semantics, GetHallActs response, profile/lobby
bootstrap and any required lobby-side defaults. Native SDK privacy UI appeared
over HallUI and was not dismissed. These do not authorize further work in this
task. No unresolved cryptographic/native ambiguity or major state corruption.
