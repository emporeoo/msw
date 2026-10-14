# First actual lobby boundary and stop

CONFIRMED actual lobby boundary: original hall_main.Start entered at device
17:39:01.237, then InitHall/stage HALL and original UI stage switch. This is
the first proven lobby initialization state after player promotion. Client
continued its already-running original callback; backend implemented no lobby
behavior and sent no response after the player pair.

First captured post-promotion network RPC is login-side ngpush_RegisterService,
inner index=457666973, gate index=3/EntityMessage, PlayerAvatar target, original
device_token and platform='niepush'. Selected player_ngpush_logic.py and
channel_util.RegisterPushService prove the call before hall_main.Start.
Raw push token stays ignored/private. Gateway stopped on this frame without
replying; its raw state UNCLASSIFIED_BOUNDARY predates offline identification.
This RPC is not mislabeled as GetHallActs or as a lobby dataset.

GetHallActs was never answered. The activity's original timer was not disabled
or modified. No activity/hall/profile response, database or broad lobby work.
Original UI/hall completion was passively captured, then client force-stopped.

Later native connection failure and ONLINE -> HOSTED happen after the planned
gateway close. They are harness-induced and do not invalidate the proven ONLINE
login transition. No reconnect was answered. No further live iteration follows.
