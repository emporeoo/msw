# Phase 7B starting boundary

Phase 7A stops at the first combat transport packet, captured unanswered (handoff-03):
a new TCP connection from the client to the allocated `gate_ip:gate_port` carrying one
plain `IGateService.connect_server` frame — NEW_CONNECTION, fresh deviceid,
`entityid = MSWLOGIN0001` (PlayerAvatar id), `authmsg = device udid` (16 bytes),
`dstn = 'game_1'`. Encryption disabled, `zipped_enable=1`. The hall connection stays up.

Recommended Phase 7B milestone: **bounded combat-gate session establishment**, ending at the
first CombatService request after login, not at combat synchronization:

1. Separate `server/combat_gateway/` (now justified: the client opens a distinct gate
   connection with its own connect_server/zlib stream). Reuse framing/protocol/transport only.
2. Validate the combat connect_server shape (non-empty entityid must equal the hall player
   allocated to this map; dstn must equal `game_<subid>`; authmsg treated as opaque device id,
   never logged raw).
3. Reply `connect_reply` CONNECTED (index 2, `0400000002001001`) and verify the client
   enables persistent zlib on the combat stream (expected, source + hall precedent).
4. Audit `ConnectCombatSuccCb(map, stub, code, time)`: which connection carries it (combat
   gate dispatches entity messages to the same PlayerAvatar via the shared EntityManager),
   minimal `stub` (Int), `code` (Str verify code; client appends `-<udid>` when absent) and
   `time` (server ms). Determine whether any server-side verification of `code` exists in the
   client; do not invent tokens.
5. Capture the first combat-proxy call `CombatService.PlayerLoginCombat {data:{map_guid,
   is_reconnect, is_watch, watch_guid, d_i, hs, use_kcp}}` (service_message path,
   `service_subid = stub`) and stop there.

Not yet: hero selection on the combat server, loading/StartGame, sync=true NotifyServer /
notify_message traffic, AI simulation authority, results, multiple humans. Phase 7A's local
Hero Training and hall match chain must remain unchanged (run_tests.py: 120 tests).

Known open items: [unresolved.md](unresolved.md). Startup: server/dev_gateway/README.md.
