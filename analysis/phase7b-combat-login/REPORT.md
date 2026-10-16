# Phase 7B combat handshake and session login: complete

The real persisted guest reached the first **CombatService.PlayerLoginCombat** call
through the original hall match flow and a separate project combat TCP gateway.
The call was captured, decoded and validated, then left unanswered. Phase 7B is
complete. No hero selection, loading or combat synchronization was implemented.

Two live attempts were used, with the full suite passing before each new response
behavior. The final suite passes **148/148 tests**, including all 120 historical
tests and 28 combat tests. All 12 historical test files retain their original hashes.

## Source and evidence

The required 7A handoff, catalogs, checkpoints, runtime selection and existing server,
persistence, overrides and tests were read first. Fourteen active modules were selected
against the installed script archive and hashed in [source_evidence.json](source_evidence.json).
The active device-info/device-util and connect_combat patches were selected rather than
assuming the base versions. Recovered game Python was read as data, never executed on
the host. Existing matched ARM64 descriptor/native compression evidence was sufficient;
no new Ghidra analysis, native transformation or binary patch was needed.

Checkpoints: [handshake](checkpoints/01-combat-connect-reply.md),
[post-connect source path](checkpoints/02-post-connect-rpcs.md),
[verification semantics](checkpoints/03-session-verification.md),
[captured login](checkpoints/04-player-login-combat.md).

## Handshake and transport

Both runs repeated HallUI -> Match -> PvE Clash -> Easy -> Match -> Accept with
the existing persisted player, aid=2 / role_guid=2 / region=4. The unchanged hall
chain allocated the endpoint 192.168.1.42:22105, subid=1. gate_ip remains msgpack BIN.

The combat listener received one 74-byte **plain** first frame: LE32 body length 70,
LE16 index2, ConnectServerRequest NEW_CONNECTION(0), fresh 24-character deviceid,
entityid raw `MSWLOGIN0001`, private 16-byte UDID in authmsg, dstn `game_1`. Entity,
destination, device shape and active allocation membership are checked before replying.
The request is not a new guest login; no account or player is created.

CONFIRMED: the same AsioUdpGateClient class/schema handles combat connect_reply.
IGateClient method 2 takes ConnectServerReply; required enum field 2 is CONNECTED=1,
with routes/entityid/extramsg omitted. Plain frame `0400000002001001` becomes
**`4889626160606062106004000000ffff`**, 16 wire bytes. The first server response is
already compressed because the client enables compression immediately after sending
its plain connect_server. It is not a plain response followed by compression.

Persistent zlib uses window 12/memory 5/default level and Z_SYNC_FLUSH; input inflate
accepts the negotiated zlib header. Separate hall and combat compressor/decompressor
instances reconstructed both directions independently from captures. Runtime observer
confirmed combat `compressor=True`, `con_type=1`, `status=5`, `encrypted=False`.
No seed/key exchange or combat-specific connect-reply field was required.
[transport_verification.json](transport_verification.json),
[response catalog](combat_response_catalog.json).

CONFIRMED: the initial development combat connection uses TCP, with USE_KCP=False
from hall fallback. UNKNOWN: original fresh combat preference in another runtime state.
After the planned combat close, the original reconnect code briefly tried KCP. No KCP
listener/response, binary change or transport-matrix testing was added.

## Incremental attempts and RPC order

| Attempt | Exact new behavior | Actual result |
|---|---|---|
| connect-01 | Only compressed CONNECTED | Accepted; 20 samples with both sockets connected; no next combat application bytes for 20 s; hall ping/pong continued |
| session-02 | Add one ConnectCombatSuccCb on combat stream | Accepted on existing PlayerAvatar; time request then PlayerLoginCombat captured; automatic ping recorded unanswered |

The first proof watcher was started before the new log replaced old evidence and
rejected the stale records. It was restarted after fresh startup, before login. No
combat reply was sent during that tooling issue. There were no extra live combat
attempts or speculative packet changes. Details: [attempts.json](attempts.json).

Session-02 wire order:

| Direction | RPC | Gate / inner index | Treatment |
|---|---|---|---|
| C->S | connect_server | 2 | Validate plain first frame |
| S->C | connect_reply CONNECTED | 2 | Compressed first reply |
| S->C | ConnectCombatSuccCb | 5 / 81488578 | Same combat zlib continuation |
| C->S | RequestCombatServerTime | 4 / 339456955 | No parameters field; unanswered |
| C->S | PlayerLoginCombat | 4 / 1790729274 | Capture and validate; stop boundary |
| C->S | CombatPing | 4 / 994814091 | Automatic call 3 ms later; recorded, unanswered |

ResetCombatTickInfo starts a generator that sends RequestCombatServerTime before
its first 60-second yield. That request does not block login: the client immediately
continues without its UpdateCombatServerTime callback. The automatic ping likewise
requires no reply to prove the login call. No response to any C->S combat RPC exists.
[request catalog](combat_request_catalog.json).

## Session identity and verification

The session binds the existing hall PlayerAvatar to the current HANDED_OFF allocation,
its human membership, map_guid, match_id 6, team and endpoint. The loaded GuestPlayer
provides aid/role_guid/region. deviceid is transient transport identity; authmsg is
device identity, not the project guest credential. No durable IDs are inferred from it.
Callback stub 1 routes CombatService calls through native ServiceId.service_guid 1,
exposed by Python as service_subid. Session state is CONNECTED -> SESSION_SENT ->
LOGIN_CAPTURED -> CLOSED. Duplicate active sockets/connect frames are rejected;
disconnect clears code/device bytes and session registry. No SQL state was added.
[combat_session_map.md](combat_session_map.md).

CONFIRMED: server-to-client ConnectCombatSuccCb has typed arguments
`map:Str, stub:Int, code:Str, time:Int`, target the existing PlayerAvatar through
combat gate 5. It sets playing_map_guid and initializes the combat proxy. The string
code is stored verbatim; if it contains no hyphen the client appends `'-' + udid`.
There is no client hash, cipher, native transform or comparison in this path.
The first login does not echo code. Later RE_CONNECTION uses the stored suffixed
code as authmsg; ClearPlayerCombatData clears it. No hall-state comparison was found.

The local implementation supplies a deterministic per-allocation ASCII session label
(`7b` followed by map_guid), stored only with the in-memory allocation/player. The client
accepts it and appends UDID itself. This is enough for the fresh login and is not a new
authentication system. UNKNOWN: original server generation, entropy, expiry, hall-to-
combat transfer and reconnect validation. Those original server-only rules were not
claimed or invented. INFERRED: original server equality of destination subid and
callback stub; the client path supports the local consistent value and accepted it.

## PlayerLoginCombat contract and stop

CONFIRMED: C->S IGateService.service_message gate 4, native ServiceMessage containing
EntityMessage with raw PlayerAvatar id, method.index **1790729274**, parameters map;
ServiceId `{service_type:'CombatService', service_guid:1}`, hash_key 0. Reliability is
the omitted/default True. Plain frame length 1165 in the captured run.

```text
{'data': {
  'map_guid': allocated map handle,
  'is_reconnect': False,
  'is_watch': False,
  'watch_guid': None,
  'd_i': DeviceInfo.Pack(),
  'hs': 0,
  'use_kcp': False
}}
```

Envelope/map keys and map_guid use msgpack BIN/Python2 str. d_i is the active 45-key
device-info map, including the patched oaid field. Its UDID matches connect authmsg
privately. Exact keys, logical types and wire types are published with every device
value redacted in [player_login_combat.json](player_login_combat.json). Raw bytes remain
in ignored evidence. There is no aid, role_guid, team, mode, map name or verify-code
parameter in the login payload; those associations come from the allocation/routing.

Original callback completes MATCH_END -> MATCH_IDLE and IN_HALL -> IN_BATTLE;
live FSM becomes [11,2,15,5]. Original InitVisualBuiltIn creates a synchronous visual
environment at client step LOGIN. No server bootstrap was sent. No named synchronous
PlayerLoginCombatResult was found. UNKNOWN: exact first subsequent battle bootstrap;
it is the first Phase 7C audit. No acknowledgement was needed or implemented.

## Hall relationship and cleanup ordering

Hall and combat are distinct sockets targeting the shared PlayerAvatar. Hall remains
ONLINE through handshake/login; it does not become HOSTED merely because combat
connects. Hall owns team/match/allocation lifecycle. Attempt 1 shows 20 s of both sockets
connected and continuing hall pongs. Its later HOSTED12 follows planned hall teardown.

After the captured login the gateway deliberately closes combat after 3 s. A valid
HallPing/HallPong completes about 719 ms later, proving hall transport remains intact.
The original client's reconnect-failure handler then clears both connections and
closes hall. This is later client cleanup, not compressor corruption. Raw run.json
retains `stop_reason=client_closed`; the earlier capture event proves success. Final
code retains the milestone when later transport cleanup closes hall and freezes
application dispatch after capture. No third live attempt was needed.

## Validation, integrity, privacy and files

[tests.json](tests.json): 148/148, zero skips/failures/errors, real PostgreSQL integration.
Coverage includes first-frame splits/coalescing, zlib activation and independence,
connect/entity/destination validation, callback encoding, native service routing,
player/map/device association, duplicate/malformed traffic, disconnect cleanup and
strict dispatch stop. All120 historical tests and their 12 source files remain unchanged.

[before-db.json](before-db.json) and [after-db.json](after-db.json): exactly one account
and one player2; profile, creation/update timestamps, guest-hash reference and migration
rows identical. No reset, duplicate guest, migration or temporary session persistence.

New server package: server/combat_gateway/{server,gateway,transport,session,rpc}.py,
README and tests. Shared gateway changes are limited to an injected combat factory/
boundary lifecycle, ServiceMessage/ServiceId descriptors and int32 decoding. Added
combat-observe mode and read-only observer. Analysis contains four checkpoints,
redacted catalogs, session map, test/source/integrity evidence and reusable tooling.
HANDOFF.md, ROADMAP.md and relevant READMEs describe the new boundary.
The complete inventory is in [changed_files.json](changed_files.json).

[cleanup.json](cleanup.json): client/gateways/watchers stopped, PostgreSQL stopped with
data retained, guest retained unchanged, temporary overlay/config/server-list/local
files restored or removed, all 113 original document and APK/OBB/native/NPK hashes
verified, no new updater assets, development ports free, emulator left running.
The pre-existing 7A app-private crash dump is retained; no new crash occurred.

[secret_audit.json](secret_audit.json): zero secret matches in publishable Git candidates.
The existing audit checks actual project guest/database/SDK secrets and both raw/hex
UDID forms, with an added session-label check. Raw captures remain ignored/private.

Recommended next task: [Phase 7C readiness](phase7c_readiness.md), audit the first
server battle bootstrap expected after the captured, unanswered PlayerLoginCombat.
Do not treat the automatic time/ping calls as a combat bootstrap contract.
