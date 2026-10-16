# First PlayerLoginCombat captured: stop boundary

CONFIRMED in live `session-02` on 2026-10-15 at 02:07:17 UTC:

1. Plain connect_server gate 2, 74 bytes, NEW_CONNECTION, allocated PlayerAvatar,
   new 24-character device id, private 16-byte UDID, dstn game_1.
2. Compressed connect_reply gate 2, CONNECTED=1, 16 wire bytes.
3. Same compressor continuation: ConnectCombatSuccCb gate 5 / inner 81488578,
   existing PlayerAvatar, named map/stub/code/time parameters.
4. C->S RequestCombatServerTime 339456955, gate 4 ServiceMessage, parameters omitted.
5. C->S **PlayerLoginCombat 1790729274**, gate 4 ServiceMessage, 1165 plain frame bytes.
6. Automatic CombatPing 994814091 arrived 3 ms later and was recorded unanswered.

RequestCombatServerTime is emitted immediately inside ResetCombatTickInfo's yield
generator before its first 60-second yield. It is not a blocking prerequisite:
PlayerLoginCombat follows without waiting for a reply. Expected time callback is
UpdateCombatServerTime(t), but it was not needed or sent. CombatPing(time) would
use CombatPong(time); neither response is implemented in this phase.

Login routing: entity id raw MSWLOGIN0001, CombatService, subid 1 (native protobuf
ServiceId.service_guid), hash_key 0, reliable True. Payload:

```text
data = {
  map_guid: allocated map handle,
  is_reconnect: False,
  is_watch: False,
  watch_guid: None,
  d_i: DeviceInfo.Pack() (45 keys; runtime values private),
  hs: 0,
  use_kcp: False
}
```

There is no aid, role_guid, team id, mode id, map name or verification-code field
in this request. Those associations come from the active hall allocation, entity
and service routing. UDID in d_i equals connect_server authmsg (validated privately).
The exact redacted field/type contract is in player_login_combat.json.

The original callback completes, moves MATCH_END -> MATCH_IDLE and IN_HALL ->
IN_BATTLE: live FSM [11,2,15,5]. Visual environment is initialized in LOGIN by the
original callback; no server bootstrap, roster, selection or loading was sent.
No named PlayerLoginCombatResult or synchronous response contract was found.
The exact following battle-bootstrap sequence remains a Phase 7C audit, not a
reason to send an acknowledgement in Phase 7B.

The application boundary is complete. No PlayerLoginCombat response was sent.
The gateway closed combat after 3 seconds. Hall still completed HallPing/HallPong
about 719 ms after that close. Original combat reconnect failure then cleared both
client connections. Raw run.json preserves stop_reason=client_closed; the earlier
player_login_combat_captured event is the milestone evidence. Final code records
the success boundary separately from transport cleanup and freezes RPC dispatch.
