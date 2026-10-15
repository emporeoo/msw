# First combat connection packet (STOP boundary)

handoff-03, host UTC: CombatGameStart sent 01:12:27.568939; TCP accept on 192.168.1.42:22105
from 192.168.1.42:57633 at 01:12:28.623038; first bytes 01:12:28.655586 (one 74-byte chunk =
one complete frame). Client log: `_ConnectSucc`, "we have success connected to gate server",
"session encryption is disabled", then `_connect_server` with is_combat=True.

Plain frame (authmsg redacted):
`46000000 0200 | 1000 1a18 <deviceid 24 ascii> 220c 4d53574c4f47494e30303031 2a10 <authmsg 16> 3206 67616d655f31`

- LE32 length 70, LE16 method 2 = IGateService.connect_server, ConnectServerRequest:
  type(2)=0 NEW_CONNECTION; deviceid(3)=`6ad0287c421aa9328ff31e68` (fresh genid; hall used
  `6ad02836421aa9328ff31e66`); entityid(4)=raw `MSWLOGIN0001`; authmsg(5)=udid, 16 bytes,
  sha256 668ed938...; dstn(6)=`game_1`.
- Same framing/descriptors as the hall gate (matched ARM64 schema), CONFIRMED by decoding.
- No further bytes during the 20 s unanswered observation; zero replies sent.
  [first_combat_packet.json](../first_combat_packet.json).

After the planned gateway stop the client retried 3x (~2 s), then HandleConnectFailed and
the hall went HOSTED — expected teardown, outside the boundary. Phase 7A complete; next is
[phase7b_readiness.md](../phase7b_readiness.md).
