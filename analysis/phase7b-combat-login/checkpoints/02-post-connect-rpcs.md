# Post-connect source boundary

CONFIRMED by active `AsioUdpGateClient.connect_reply` and patched 3.23.1305
`connect_combat._ConnectReplyCb`: CONNECTED returns without sending an RPC.
The existing PlayerAvatar is shared through EntityManager. A combat-stream gate 5
entity_message can therefore deliver its typed `ConnectCombatSuccCb` without
creating or promoting another avatar. Live sender channel is to be established.

The callback has wire argument names `map`, `stub`, `code`, `time`, types
Str, Int, Str, Int. Its implementation sets playing_map_guid and constructs
`data={map_guid,is_reconnect:False,is_watch,watch_guid,d_i:GetDeviceInfo().Pack(),
hs:hall_stub,use_kcp:os.environ['USE_KCP']=='True'}`. It initializes the combat
proxy and calls CombatService.PlayerLoginCombat, then MATCH_IDLE and IN_BATTLE.

InitCombatData initializes the original visual environment in synchronous mode,
client step LOGIN. This is original pre-login setup, not a server implementation
of hero selection, loading or synchronization. No later bootstrap is authorized here.
