# Phase 5B: first accepted replacement-server response

**Complete.** The real installed ARM64 MSW client sent `connect_server`, accepted
one evidence-backed `connect_reply`, and reached the CONNECTED gate state. It
sent no further TCP bytes or RPCs during the 15-second observation. No account,
player, login service, persistence, lobby, matchmaking or combat was implemented.

Run: 2026-10-14, package `com.netease.g104na.gb`, versionName 3.23.0,
versionCode 164, active scripts 3.23.1327. Development gate: server 950104,
Phase5A_DEV, 192.168.1.42:22104. Matched library SHA256:
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.

## ARM64 verification

The original GUI Ghidra MCP still held ARMv7. This task created a separate
AARCH64 project, correctly mapped both ELF load segments and defined-symbol
relocations, and queried it through Ghidra MCP. The derived image has its own
explicit hash, not the installed hash. No ARMv7 address is used as ARM64 evidence.
The existing unwind-import problem was avoided with bounded mapped-image
analysis, without broad autoanalysis or redoing the encrypted handshake.

ARM64 descriptors: client_gate.proto at ELF VA 0x1f8ae38, 1631 bytes;
common.proto at 0x1f8baa8, 2168 bytes. Both blobs exactly match Phase 4 native
dumps. ConnectServerReply also exactly matches the recovered Python message.
Native gate method order contains additional methods omitted from Python.

`IGateClient.connect_reply` is **index 2**, input
`mobile.server.ConnectServerReply`, declared output Void. It is a separate
server-to-client RPC, not a response payload appended to connect_server's Void.
ARM64 native dispatch at 0x13eed80 selects method 2; callback at 0x13be484
forwards type/entityid/extramsg to Python. Required presence is checked at
0x13f52c0. See [method table](arm64_method_table.md) and raw MCP exports in native/.

## Exact schema and minimum values

| Field | Number | Wire type | Label | Default | Chosen value and reason |
| --- | --- | --- | --- | --- | --- |
| routes | 1 | 2, bytes | optional | empty bytes | Omitted; native callback does not forward it |
| type | 2 | 0, enum | required | explicit BUSY=0 | CONNECTED=1; fresh success branch and required presence |
| entityid | 3 | 2, bytes | optional | empty bytes | Omitted; entity lookup only occurs for RECONNECT_SUCCEEDED |
| extramsg | 4 | 2, bytes | optional | empty bytes | Omitted; extra reconnect handling is unused |

Enum: BUSY=0, CONNECTED=1, RECONNECT_SUCCEEDED=2, RECONNECT_FAILED=3,
FORBIDDEN=4, MAX_CONNECTION=5, INVALID=6. No session/key/token/account field exists.
No fields were invented. Omitting the required type is invalid despite its default.
Full descriptor, comparisons, wire types and field decisions:
[connect_reply_schema.json](connect_reply_schema.json).

Plain protobuf: `1001`. Plain RPC frame: `0400000002001001`.
The frame is 8 bytes total, LE32 body length 4, LE16 method index 2,
protobuf length 2. Receive and transmit paths use the same frame structure.
No wire sequence ID, channel ID, flag, session wrapper or crypto marker is added.

## Compression and session boundary

A passive preflight was necessary: plain connect_server did not establish the
next converter state. The actual client has `zipped_enable=1`. It sends that
first request plain, then enables compression immediately afterward.

ARM64 verifies persistent zlib: default compression level -1, method 8, window
12, memory level 5, strategy 0, flush 2 (Z_SYNC_FLUSH), and inflate window 15.
The converter transforms the entire RPC frame, including its length and index.
There is no added outer compressed-length header. Encryption remains disabled;
no seed request, RSA, ARC4 key exchange or crypto-session object is created by
this branch. Normal RPC/channel objects exist, and the compressor is allocated
after connect_server. connect_reply itself changes no converter state.

The exact bytes sent were **16 bytes**:

```text
4889626160606062106004000000ffff
```

Persistent inflate recovers `0400000002001001`, without terminating the stream.
See [synthetic packet](synthetic_connect_reply.json),
[session state](session_state.md) and ARM64 compression MCP exports.

## Server and tests

Project-owned implementation: `server/dev_gateway/server.py`, `framing.py`,
`protocol.py`, `transport.py`, `schema.json`, `README.md`, and tests/ with the
unchanged Phase 5A live fixture. The passive dev_gate_probe remains separate.

The gateway observes UDP without answering KCP, accepts TCP fallback, parses
fragmented frames, requires method 2 and the known fresh field set, logs the
decoded request, sends exactly one compressed CONNECTED reply, and captures the
next traffic. Unknown RPCs are never answered. It stops on a next complete RPC,
disconnect, malformed stream or the configured short observation boundary.

**15/15 tests passed before live send.** They cover frame parsing/serialization,
all split points, coalesced frames, incomplete EOF, malformed lengths, the real
request fixture, required protobuf fields, enum/wire-type validation, reply
round trip, exact index/lengths, zlib bytes and persistent stream behavior.
Loopback socket tests prove one response and capture of an unknown next request,
and prove that a wrong initial method receives nothing. Sandbox-restricted
socket connections were rerun successfully with authorized local access.
See tests.json and validation.json. No recovered game Python was executed.

The override gained observation-only logging and a selected-row guard fix.
The first passive audit hit a discovery-refresh race: the same validated server
had a new row object, and the old identity comparison rejected TCP fallback.
The correction validates server number and exact endpoint pool instead. A
second passive audit received connect_server and measured compressor activation.
These were no-response preflights, not speculative reply retries.

## Real exchange and immediate behavior

| Event, host UTC | Result |
| --- | --- |
| 04:21:50.709488 | First 22-byte UDP probe, unchanged 01 plus 21 zeros |
| Before TCP fallback | Ten one-byte 01 retries and one 19-byte UDP packet, retained without interpretation |
| 04:21:55.863181 | TCP accept, 5153.6731 ms after first probe |
| 04:21:55.898996 | Valid connect_server, method 2, 40-byte frame / 34-byte protobuf |
| 04:21:55.899955 | One 16-byte compressed connect_reply sent |
| 04:22:10.901372 | Observation ended after 15.0006 seconds; gateway closed TCP |

Native KCP timeout in the client log was 5.012 seconds. Host and device clocks
are labeled separately; no timing above subtracts different clocks.

Request deviceid: `6acf0360421aa9434517318b`, generated by native transport.
type=NEW_CONNECTION(0); entityid/authmsg/dstn explicitly empty; routes absent.
This is the same Phase 5A shape with a new generated transport device ID.
Exact frame and decoding: [live_request.json](live_request.json).
Exact response record: [live_response.json](live_response.json).

The runtime logged, at device time 12:21:53.040-53.041:

```text
PHASE5B_CONNECT_REPLY type=1 entityid='' extramsg=''
before_connect_reply: status=5 con_type=0 reply_callbacks=1
after_connect_reply:  status=5 con_type=1 reply_callbacks=0
```

Both states have encrypted=False, compressor=True, sessionseed=None,
login_step=3 (LOGIN), stage=0 (LOGIN), account_present=False, player_present=False.
The wrapper calls the original callback; it does not assign those values itself.
Thus acceptance is supported by actual native dispatch and original callback
execution, not just sendall succeeding or TCP staying open.

The login screen remained visible with Phase5A_DEV selected, without a reply
error prompt. **No next RPC or TCP bytes arrived.** No entity creation began and
no retry occurred inside the observation window. The next observed state is an
accepted CONNECTED gate while still in LOGIN, with no account/player. Existing
source indicates that CONNECTED returns without an outgoing login request and
the later account flow is server initiated; that is a source-backed inference,
not a captured account event.

No framing, schema, dispatch, compression or session error was observed at reply
receipt. At the planned gateway close, ChannelClient2 logged connection failed
and on_channel_disconnected. That later disconnect is harness-induced, not a
rejected reply. The client was then force-stopped. Full evidence:
[post_reply_capture.json](post_reply_capture.json), live_evidence.txt and ignored
private runtime/logcat captures. No second response was sent.

## Cleanup and next boundary

Original loose neox.xml and setup_config restored. All 21 original document
files match the fresh pre-task backup byte-for-byte. Override, server list,
agreement file and temporary device screenshot removed. Installed APK, OBB and
ARM64 library hashes still match; document NPKs are unchanged. Client, gateway,
logcat recorder and task-owned Ghidra backend are stopped. Ports 22104 TCP/UDP
and 8082 TCP are available. MuMu was already running and remains running.
No development file is intentionally retained on device; local source, project,
backups and evidence are preserved. See [cleanup.json](cleanup.json).

HANDOFF.md and ROADMAP.md record the first implemented server RPC and first
successful client/server request-response exchange. The exact next task is a
bounded matched-build audit of native `create_entity` index 3 and active
AccountAvatar initialization/promotion requirements before planning one entity
creation experiment. No AccountAvatar or PlayerAvatar is fabricated in this task.
See [Phase 5C readiness](phase5c_readiness.md).
