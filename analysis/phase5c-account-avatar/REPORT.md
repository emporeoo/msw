# Phase 5C: accepted AccountAvatar creation

**Complete.** The real installed ARM64 client accepted one server-initiated
AccountAvatar. Original constructor, init and creation callback ran; EntityManager
contained the object and its AsioServerProxy had the correct owner and gate stub.
genv.account/player stayed absent. No next RPC arrived during 15 seconds.
No promotion, PlayerAvatar or login service was fabricated.

2026-10-14: com.netease.g104na.gb, versionName 3.23.0, versionCode 164,
scripts 3.23.1327. Server 950104 Phase5A_DEV, 192.168.1.42:22104. Matched ARM64
SHA256: 63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.

## Schema and dispatch

**IGateClient.create_entity, index 3, mobile.server.EntityInfo, output Void.**
Matched ARM64 descriptors are byte-identical to the Phase 5B/Phase 4 native blobs.
EntityInfo/Md5OrIndex/EntityMessage match active recovered Python messages. Native
service order wins over the incomplete Python service descriptor.

| EntityInfo field | Number | Type | Wire | Label/default | Sent |
| --- | --- | --- | --- | --- | --- |
| routes | 1 | bytes | 2 | optional/empty | omitted |
| type | 2 | Md5OrIndex message | 2 | optional/default message | index=1222445948 |
| id | 3 | bytes | 2 | optional/empty | 12 raw ObjectId bytes |
| info | 4 | bytes | 2 | optional/empty | MessagePack 80 |

Md5OrIndex: optional md5 bytes=1, wire 2, default empty; optional index sint32=2,
wire 0, declared default -1. **sint32 uses ZigZag**, not int32 encoding. No enum,
entity prefix or integer entity-ID field exists. Account class index is the
final four MD5(AccountAvatar+'0') bytes in big endian with high bit masked.
The gate uses raw class-name bytes when index is negative; the chosen indexed
path omits md5. Live class registration confirms salt='0', index=1222445948.
All protobuf fields are optional. Application dispatch still needs a resolvable
class, valid ID and decodable init payload. [Full schema](create_entity_schema.json).

The bounded read-only Ghidra audit used the preserved AARCH64 mapped image,
derived SHA256 cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c.
Its mapping provenance is Phase 5B native/mapping.json. The GUI MCP was inspected
and remains ARMv7, so no GUI address was used as matched ARM64 evidence. No broad
analysis, source/symbol change or backend was needed. [Native export](native/create-entity.txt)
contains instructions/pseudocode: CallMethod 0x13eed80 case 3/virtual +0x48,
stub 0x13ef5c4, callback 0x13be694, EntityInfo/Md5OrIndex IsInitialized
0x13fec20/0x13f6094 and server send_create_entity 0x13dd42c. Both IsInitialized
return 1, consistent with all fields optional. Callback forwards raw,index,id,info
with string,int,string,string types. After inflate/frame parsing, Python increments
received_seq, resolves INDEX2RPC, converts ObjectId, unpacks MessagePack, constructs
and registers AccountAvatar, attaches proxy, calls init and creation callback.
[Detailed dispatch/field audit](account_avatar_init.md).

## Minimum initialization and ID

The active updater replaces none of the 28 audited modules. Selected OBB entries
match original blobs byte for byte. This follows actual archive selection, not
embedded build filenames. [Selection/source hashes](source_evidence.json).
AccountAvatar.init_from_dict is LOAD_CONST None; RETURN_VALUE in normalized
bytecode, native bytes **8f000006**, also observed in the real runtime.
[Bytecode audit](bytecode_audit.json).

Minimum init: **{}**, MessagePack **80**. No UID/account credential, region,
name, avatar/profile or SDK field is read at creation. Constructor/component
defaults and runtime prerequisites are classified in account_avatar_init.md.
Missing or empty info bytes cannot replace encoded {}. Gate installs the proxy
before init/callback. Creation does not assign genv.account.

Chosen ID: raw **MSW5CACC0001**, exactly 12 bytes, hex/ObjectId string
**4d5357354341434330303031**. ObjectId accepts arbitrary 12 bytes; creation compares
the ID with no login/session/device value. EntityManager uses it as a unique
lookup key, so fresh runtime proof requires an empty registry before one send.
No semantic prefix exists. [ID rationale](entity_id.md).

## Exact validated and sent packet

Protobuf, 25 bytes:

```text
120610f8ade88d091a0c4d5357354341434330303031220180
```

Plain RPC, 31 bytes, LE32 body length 27 and LE16 method 3:

```text
1b0000000300120610f8ade88d091a0c4d5357354341434330303031220180
```

Actual compressed creation bytes, 36 bytes:

```text
9206d2cc0c426c023fd6bee8e594e2f10d0e37757674763630303054626c00000000ffff
```

Same persistent zlib compressor as connect_reply, whose preceding wire bytes are
4889626160606062106004000000ffff. level=-1/window=12/memory=5/Z_SYNC_FLUSH;
no new header, outer framing or encryption. Synthetic validation preceded live
staging and decompressed both frames exactly without stream termination.
[Synthetic](synthetic_create_entity.json), [actual send](live_create_entity.json).

## Implementation and tests

Changed server/dev_gateway/protocol.py, schema.json, server.py and README.md.
Added bootstrap.py, entity_payload.py and tests/test_account_bootstrap.py.
framing.py/transport.py reused unchanged. Encoding, MessagePack, framing,
compression and bootstrap stay separate. Gateway sends connect_reply and one
creation after fresh CONNECTED proof, then captures without answering unknown
RPCs. Logs include ID/class/init/protobuf/plain/compressed bytes and UTC timestamp.

**25/25 tests pass**, including all 15 unchanged Phase 5B tests. Ten new tests
cover schema labels vs application-required fields, class hash/ZigZag, canonical
ID, MessagePack, malformed creation, exact frame, continued zlib, fragmented
decompression, reset-stream rejection, and socket proof gating/one entity send.
Initial sandbox run denied four loopback connections; authorized local-access
rerun passed. [Tests](tests.json).

Project-owned account_observe.py/prepare.py wraps original constructor/init/
creation and gate dispatch. It logs original results and assigns no account,
registry, proxy or initialization value. Original game startup executes normally
on the device; recovered game Python was never executed on the host or staged
to the device. recovered-client sources and APK/OBB/NPK were not modified.

## Real acceptance

| Host UTC | Event |
| --- | --- |
| 06:31:30.246932 | First 22-byte UDP probe |
| 06:31:35.424981 | Natural TCP accept, 5178.049 ms after probe |
| 06:31:35.457031 | Fresh connect_server method 2 |
| 06:31:35.457978 | Accepted connect_reply sent |
| 06:31:35.981846 | Host verified original CONNECTED/class/empty-registry proof |
| 06:31:36.216056 | Exactly one create_entity sent |
| 06:31:51.216815 | Planned observation ended; gateway closed |

Device-local times are separately labeled and not subtracted from host times:

```text
[14:31:33.340] PHASE5C_INIT_FROM_DICT id=4d5357354341434330303031 info={}
[14:31:33.341] PHASE5C_ENTITY_CREATED id=4d5357354341434330303031 server=AsioServerProxy stub_is_gate=True owner_is_self=True
[14:31:33.341] create_entity:AccountAvatar (4d5357354341434330303031) successed
```

Original EntityManager addentity and inherited on_entity_creation also log the ID.
After dispatch: gate status=5/con_type=1, compression true/encryption false,
received_seq 0->1, registry=[(ID, AccountAvatar, AsioServerProxy, True, True)],
account/player absent, login_step=3/stage=0. Defaults: login_entries=[], doing
login false, login_in_combat false, hall_net_status=0, in_tutorial_map false,
roll_name_times=-1. [Runtime proof](live_evidence.txt), [observation](post_create_observation.json).

Client stayed connected throughout 15.0026 seconds; no next TCP bytes/RPC,
dispatch/schema/decode error or traceback. Login UI stayed visible, Phase5A_DEV
selected. Later connection failure at device 14:31:48.347 follows the deliberate
gateway close. No unknown request was answered.

An earlier no-entity preflight accepted connect_reply, but the host guard
mistakenly compared native opcodes with normalized bytecode and timed out without
sending an entity. KCP fallback also nested class observer wrappers. Corrections
used raw opcode evidence and retained original methods. No packet/class/ID/init
value was varied. Only one creation was sent across all live runs. Preflight is
preserved under private/live-1 and private/preflight-runtime.txt.

## Cleanup and next boundary

become_player **not attempted**. Catalog/source identifiers are known, but
promotion enters login logic with unestablished SDK/UID-region prerequisites in
the empty-identity diagnostic context. Runtime reports no UID-derived region.
Strict optional-continuation conditions were not treated as satisfied.
[Promotion readiness](become_player_readiness.md).

Original neox.xml/setup_config restored; all **21** original document files match
fresh backup byte for byte. Override/server_list/localdata.before_login/device
screenshot removed. APK/OBB/native hashes and all document NPKs unchanged. Gateway,
logcat and bounded Ghidra stopped; TCP/UDP 22104 can be rebound. MSW force-stopped;
MuMu left running. Normal logs and ignored local backups/captures are retained.
[Cleanup](cleanup.json), [validation](validation.json).

HANDOFF.md/ROADMAP.md record the first server-created entity and minimum bootstrap.
Exact next step: matched ARM64 entity_message/become_player and active SDK/UID-region
audit, then one bounded promotion experiment if resolved. No PlayerAvatar,
TryLoginGame handler, persistence, lobby, matchmaking or combat work was added.
[Phase 5D readiness](phase5d_readiness.md).
