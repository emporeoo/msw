# Phase 5D: AccountAvatar promotion accepted, region boundary captured

**Complete at the permitted blocker boundary.** The real ARM64 3.23.1327 client
accepted exactly one become_player. The original AccountAvatar callback assigned
genv.account, installed the hall disconnect listener and entered AccountLogic.login.
Its region lookup returned 0, so the original code reset login, destroyed the
account and closed the gate before sending TryLoginGame. No login/player request
was captured or answered. No PlayerAvatar or login response was implemented.

Run 2026-10-14, package com.netease.g104na.gb, versionName 3.23.0 / versionCode 164,
scripts 3.23.1327. Server 950104 Phase5A_DEV, 192.168.1.42:22104. Installed/native
SHA256 63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.

## Exact method, schema and target

**Server-to-client IGateClient.entity_message index 5**, protobuf
**mobile.server.EntityMessage**, output Void. Its inner entity RPC is inherited
**AvatarEntity.become_player, CLIENT_STUB, no arguments**, salt '0',
**index 1487976255**. That inner index is not a gate/frame method number.

| EntityMessage field | Number | Type / wire | Label / default | Sent |
| --- | --- | --- | --- | --- |
| routes | 1 | bytes / 2 | optional / empty | omitted |
| id | 2 | bytes / 2 | optional / empty | raw 12-byte AccountAvatar ID |
| method | 3 | Md5OrIndex / 2 | required | index=1487976255 |
| parameters | 4 | bytes / 2 | optional / empty | omitted, explicitly routed as {} |
| reliable | 5 | bool / 0 | optional / true | omitted, native callback observed true |

Md5OrIndex.md5=1 is optional bytes/wire 2, default empty. index=2 is optional
sint32/wire 0, default -1, ZigZag varint. The index is the final four bytes of
MD5(become_player+'0'), big endian with the high bit masked. Live registration
and dispatch independently confirmed that value and salt.

Target: raw **MSW5CACC0001**, hex/ObjectId **4d5357354341434330303031**. This is
the same entity created on the fresh connection, not an SDK/device identifier.
Creation proof establishes registry membership, the class, correct proxy owner/
stub, received_seq=1 and absent global account/player. The id='channel' alias
requires a PlayerAvatar and is not used. Reliable promotion advances local
received_seq 1 -> 2; no wire sequence field or immediate ack is present.

Matched ARM64 descriptors were re-extracted from the hashed library and compared
byte-for-byte with preserved native descriptors. EntityMessage/Md5OrIndex match
the selected active Python messages. Native service order remains authoritative.
Read-only Ghidra confirms index 5 forwarding and the required method presence bit.
The existing mapped AARCH64 image retains separate hash/provenance; five bounded
native code ranges are also checked against the original ARM64 ELF bytes.
[Schema](become_player_schema.json), [dispatch](promotion_flow.md),
[native export](native/entity-message.txt), [source selection](source_evidence.json),
[bytecode](bytecode_audit.json).

## Validated and actually sent packet

Protobuf, 22 bytes:

```text
120c4d53573543414343303030311a0610fedc858b0b
```

Plain RPC, 28 bytes: LE32 body length 24, LE16 method 5, then protobuf:

```text
180000000500120c4d53573543414343303030311a0610fedc858b0b
```

Actual compressed bytes, **22 bytes**:

```text
92004ab33208a1084bb109fcbbd3dacd0d000000ffff
```

This continues the same compressor after connect_reply
4889626160606062106004000000ffff and create_entity
9206d2cc0c426c023fd6bee8e594e2f10d0e37757674763630303054626c00000000ffff.
No reset or second zlib header occurs. Settings remain level=-1, window=12,
memory=5, Z_SYNC_FLUSH; encryption false. Synthetic validation inflated the
three successive frames exactly before any live promotion.
[Synthetic](synthetic_become_player.json), [actual send](live_become_player.json).

## SDK, UID, region and login behavior

SDK UID/UIN/SESSION are empty, native is_login=false and account_info initially {}.
The normal BuildChannelInfo supplies identity fields from UIN and SESSION;
the old diagnostic continuation did not run it. login locally accepts the empty
map and adds normal client/device metadata. No auth UID/token was invented.

GetSauthJson actually returned **479 bytes of SDK-generated SAUTH_JSON**. It was
preserved unchanged, not replaced with an empty or fabricated auth string. Its
shape/hash are published; raw SDK/device data stays ignored and private. A
nonempty SDK JSON string does not establish authenticated login.

Region lookup returned **0**: account_login_region=0, account_region_dict={},
auth.u absent and the default-region queue empty. OVERSEA=True then invoked
GotoLoginStage, whose InitLoginStage/ClearLoginConnection destroys the active
account and disconnects the gate. Country code MY is present but is a different
field and does not automatically populate the login region.

A nonzero existing ERegionCode through the original region/default API is the
smallest additional local state needed to reach the outgoing call. UID is not
strictly required by the local lookup when its default fallback is populated.
That is a source-backed development continuation, not live validated here or
authentication. It was intentionally left for the next task after the single
promotion. [All reads/prerequisites](try_login_game_prerequisites.md),
[SDK/region path](sdk_uid_region.md), [runtime SDK observation](sdk_observation.json).

## Runtime proof and first boundary

| Host UTC | Event |
| --- | --- |
| 07:13:47.094076 | First expected 22-byte UDP probe |
| 07:13:52.249555 | Natural TCP fallback, 5155.4805 ms after probe |
| 07:13:52.286350 | One compressed CONNECTED reply |
| 07:14:07.310246 | One AccountAvatar creation after CONNECTED proof |
| 07:14:07.568871 | One promotion after original creation proof |
| 07:14:07.598476 | Client-initiated EOF |
| 07:14:08.106849 | Gateway verified original promotion proof, ACCOUNT_PROMOTED |
| 07:14:08.106955 | Gateway stopped |

Device-local evidence, kept separate from host UTC:

```text
[15:14:04.697] entity_dispatch: reliable=true, index=1487976255, empty parameters
[15:14:04.699] original on_become_player, id:4d5357354341434330303031
[15:14:04.700] login_enter: account_is_entity=true, received_seq=2, hall_net_status=1
[15:14:04.712] sauth_read: empty=false, length=479
[15:14:04.713] region_read: 0; original [Region] no region to login
[15:14:04.714] GotoLoginStage entered with account active; account destruction began
[15:14:04.820] original callback completed; registry/account/player absent
```

Original assignment is proved by object identity at original login entry, after
the callback assigned it. The observer assigns no account, proxy, registry,
sequence or login input. Hall status changes NONE(0) -> NORMAL(1), and original
callback completion plus native dispatch show acceptance beyond sendall success.
There is no decode/dispatch/schema/compression error or traceback.

genv.account **became active but did not remain active**. AccountLogic.login ran;
**TryLoginGame was never invoked/sent**. is_doing_login stayed false. stage stayed
LOGIN(0); login_step was already WAIT(2) before promotion, after a normal discovery
refresh, then restarted HTTP(1) during region cleanup. No ONLINE/player-login
event occurred. The login UI restarted and the external Google chooser reopened.

Only the initial 40-byte connect_server arrived on TCP. There were **zero
post-reply TCP application bytes**, zero outgoing entity RPC observations and
no first login/player frame. The 20-second maximum observation ended early on
client EOF. The gateway waited briefly only for the runtime proof after EOF.
[Evidence](live_evidence.txt), [observation](post_promotion_observation.json),
[first-request absence](first_login_request.json), [timeline](timeline.json).

The predicted next request is IGateService.entity_message index 3, EntityMessage,
inner TryLoginGame index 1900374146, reliable=true, ten-field MessagePack map.
This is source prediction only. No raw/compressed login request is manufactured
to substitute for a capture, and there is no request to answer yet.

## Server, tests and experiment limits

Added server/dev_gateway/promotion.py and tests/test_promotion.py. Extended
protocol.py for the schema's bool field, schema.json with the verified messages,
server.py with --become-player and proof ordering, and README.md. Existing
bootstrap/framing/entity-payload/transport code and both prior test files are
unchanged. The gateway records CONNECTED -> ACCOUNT_CREATE_SENT -> ACCOUNT_CREATED
-> PROMOTION_SENT -> ACCOUNT_PROMOTED. The last state requires original runtime
proof, including transient account activation, rather than assuming acceptance.
Any next RPC is captured and closes the experiment without a response.

**34/34 tests passed before live send**, including all 25 unchanged prior tests.
Nine new tests cover exact native method/schema and inner index, minimal encoding,
target routing, bool defaults, malformed/wrong entity/method rejection, ordered
runtime proofs, persistent three-frame zlib with bytewise receive/reset rejection,
one promotion followed by an unanswered unknown request, wrong-target proof
rejection, and preservation of accepted proof after client-initiated EOF.
[Results](tests.json).

One initial socket test failed because an unread stdout pipe filled with packet
logs; directing its stdout away from that pipe fixed the test harness. Packet
bytes were not changed. A proof watcher started before the agreement UI expired
without releasing creation or promotion, then was restarted on the same gateway
and same connection attempt. The live session sent exactly one creation and one
promotion, 74 total server application bytes across all three RPCs. No speculative
packet retry, authentication placeholder or region change occurred.

Project-owned promotion_observe.py and prepare.py add logging around original
dispatch/promotion/login/destroy and actual SDK/region reads. Original methods
are retained across KCP-to-TCP fallback. Recovered modules are never compiled,
executed on the host or copied to the device. Only authored observer source is
compiled by the client's proven NXS wrapper.

## Cleanup and next step

Original neox.xml and setup_config restored; all **21** document hashes match the
fresh backup. Overlay, server_list, generated agreement file and device screenshot
removed. Installed APK/OBB/native and document NPK hashes unchanged. App, gateway,
logcat and bounded Ghidra processes stopped. TCP/UDP 22104 are free. The reopened
external chooser was dismissed without selecting an account. MuMu remains running.
Normal runtime logs, ignored private backups/SDK/device captures and project-owned
code/evidence are retained. [Cleanup](cleanup.json), [validation](validation.json).

HANDOFF.md and ROADMAP.md now record promotion, transient account activation and
the precise pre-TryLoginGame region boundary. Next: one explicitly scoped original
region/default continuation in a fresh dev connection, then capture the actual
TryLoginGame request and stop without replying. PlayerAvatar/login success remains
outside this completed task. [Next-task readiness](phase5e_readiness.md).
