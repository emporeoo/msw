# Combat connection source audit

Before live use, active Python establishes the following:

- CONFIRMED: `player_combat_logic.YieldConnectCombat` creates `game_<subid>` after
  a 1000 ms yield. Active `connect_combat.ConnectGate` creates a distinct
  `AsioUdpGateClient(is_combat=True, proto='msgpack')`, using the player entity id
  and device UDID in `start_game`. Hall remains in `genv.gate_client`.
- CONFIRMED: `_connect_server` sends NEW_CONNECTION, then immediately calls
  `enable_compressor(True)`. It has no combat branch in reply decoding or compression.
  Thus the first server response must be compressed, despite the plain first request.
- CONFIRMED: shared matched ARM64 `IGateClient.connect_reply` index 2 uses
  `ConnectServerReply`, required field 2 enum CONNECTED=1. Optional routes,
  entityid and extramsg are unnecessary for this new connection. Plain frame
  `0400000002001001`; fresh zlib stream yields `4889626160606062106004000000ffff`.
- CONFIRMED: active `_ConnectReplyCb(CONNECTED)` removes connection callbacks and
  returns, sending no RPC. `_ConnectSucc` already closes the waiting circle and
  marks hall entry ENTERED. No PlayerAvatar creation or hall proxy replacement occurs.
- CONFIRMED: current configuration disables encryption. Fresh combat object means
  distinct channel, encoder and compressor; runtime acceptance remains to be measured.
- CONFIRMED: RE_CONNECTION is a different path, using stored `combat_verify_code`
  as authmsg. RECONNECT_SUCCEEDED invokes the existing player's reconnect callback.
- UNKNOWN: original combat UDP/KCP preference in other runtime states.

Next live behavior: send only compressed CONNECTED; observe without a session callback.
