# Login completion attempt: early lobby request boundary

2026-10-14, installed ARM64 client com.netease.g104na.gb, versionName 3.23.0,
versionCode 164, active scripts 3.23.1327. Native SHA256 remains
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Development server 950104 Phase5A_DEV, 192.168.1.42:22104.

**Region resolved, actual TryLoginGame captured, PlayerAvatar creation accepted.
Stopped at GetHallActs, the first lobby dataset request. Login success remains
incomplete: no PlayerAvatar promotion, genv.player, ONLINE or login UI exit.**

The boundary occurs earlier than the expected sequence. PlayerAvatar's activity
component starts RequestHallActivity during its constructor, before a proxy
exists. Original code schedules a 100ms retry. After the gateway installs the
proxy and initializes the entity, that retry emits GetHallActs before the host
releases promotion. This is a confirmed lobby-specific request, so the task's
hard stop applies. No third live run or lobby response was attempted.

## Region

CONFIRMED active GetLocationCodeByUid falls back to location_info_default.mq
when auth.u is absent. Original login_stage.SetDefaultLocation writes through
DataQueue.push_int. ERegionCode.MAS=4 exists in the active consts and maps to
SOUTH_ASIA; country MY is consistent with choosing it for development. CHN=0
cannot pass this OVERSEA guard. No new region protocol or SDK region was invented.

The reversible client hook calls that original setter only at the guarded dev
endpoint with absent SDK identity and default 0. KCP sets default 4; natural TCP
fallback reads 4. Original AccountLogic.login reads 4, does not reset, and sends
TryLoginGame. The region is also a server argument. The default queue was restored
byte for byte after both runs. [Checkpoint](checkpoints/01-region.md).

## Actual login request

CONFIRMED C->S IGateService.entity_message index **3**, protobuf
mobile.server.EntityMessage. Target raw **MSW5CACC0001**, ObjectId hex
4d5357354341434330303031. Inner TryLoginGame index **1900374146**, salt '0'.
routes/reliable absent, reliable defaults true. There is no typed TryLoginGame
protobuf. Parameters are MessagePack, including Python 2 strings encoded as bin.

| Top-level field | Actual value |
| --- | --- |
| auth | 14 metadata entries, including d_i with 45 device fields; no u/t |
| entry | 0 |
| pid | empty string |
| is_new | false |
| sauth | Original SDK-generated JSON, 479 bytes, unaltered |
| debug_key | empty string |
| is_audit | false |
| region | 4 |
| hotfix_version | 0 |
| intranet_login | false |

auth: c_v=3.23.1327, e_v=3.23.0, b_v=gbform, m_v='1', r_s=false, b_i='',
l_c=g104naxx2gb@google_play, lang=en, time_zone=GMT+08:00,
time_zone_offset=28799, country_code=MY, super_account_login=false,
login_package=global. d_i contains the original SDK/device/generated metadata;
guest_uid, isp and pharos_ip are empty. Its proto reflects natural TCP fallback.
No selected-server number is sent as a separate request field: entry remains 0.

live-1 plain frame **1841 bytes**, protobuf **1835 bytes**, compressed **1159 bytes**.
Plain SHA256 57dea6173cdcbe2d1c2b5bb78fca8beef9598ea4941527eec0bf388d147e3b6a.
The second natural request is also 1841 bytes, with different generated metadata.
Both persistent incoming streams were decoded and checked against captured frames.

Every actual field value, full plain/protobuf/compressed bytes and runtime send
observation are preserved locally in ignored evidence:
[decoded values](private/actual-login.json),
[first capture](private/live-1/post_reply_capture.json),
[runtime](private/live-1-runtime.txt).
[Public summary](actual_login_summary.json) records field names, empties and hashes.
No synthetic request was substituted for the live capture.

## Identity and success semantics

| Field | Classification and evidence |
| --- | --- |
| SDK UID/UIN/SESSION | Empty live; not structurally required for the captured request; ignored by replacement backend. Official authentication semantics remain unknown |
| auth.u/auth.t | Absent live; request accepted structurally. auth.u is read by OnLoginSucc for local bookkeeping; absence makes it return early. That later branch was not exercised |
| SAUTH_JSON | Original SDK-generated compatibility metadata; backend ignores it. No signed credential was created or validated |
| SDK provider/channel/platform | Runtime metadata, recorded unchanged; no SDK emulation |
| Transport/device IDs | Generated locally/native; recorded, not used as an authentication credential |
| region | Nonzero required locally for OVERSEA, recorded as 4 by backend |
| player account/aid/role_guid | Project-owned compatibility identity: msw-development / 1 / 1. aid supports SDK reporting's int() requirement; role_guid is a local-data key |
| player login_entry | Integer required by SDK success reporting; uses selected development server 950104 |
| player name | Original empty default; no immediate construction requirement |
| reconnect token | Default retained, never fabricated; semantics remain outside this fresh-login milestone |

CONFIRMED selected TryLoginGameResult handles failures and its fallback, with no
normal success branch. No fabricated success code was sent. Source-backed success
is PlayerAvatar creation -> inherited become_player -> ONLINE FSM ->
EventOnPlayerLogin -> genv.player -> OnLoginSucc -> hall_main.Start.
This success sequence is source-confirmed but **not live-confirmed** here.
[Semantics checkpoint](checkpoints/03-login-response.md).

## Server progression and PlayerAvatar

The opt-in experimental path parses the actual login map, records in-memory
identity/region/pending-player state, waits for account promotion proof, and sends
one PlayerAvatar creation. Stable transport, protobuf framing, account bootstrap
and promotion packets were reused. No database, account CRUD, authentication
service or lobby handler was added.

CONFIRMED PlayerAvatar class index **1873386716**, salt '0'; raw ID
**MSWLOGIN0001**, ObjectId hex **4d53574c4f47494e30303031**. Native create_entity
index 3 and EntityInfo remain the proven wire path.

Minimal init contains six keys: server epoch milliseconds plus five maps:
base_comp, hero_comp, combat_comp, rank_comp, display_comp. Base carries only
project identity, login_entry=950104, hall_stub=0 (existing constructor default),
region=4. Other four maps are empty; optional component maps use client defaults.
No progression, inventory, hero ownership or rank records were invented.

The selected source audit covers **127 active modules**, including updater
replacements, with archive/blob/source hashes. Source and bytecode were treated
as data; recovered game Python was never executed on the host or staged.
No further native reverse engineering or native patch was needed.

live-2 original constructor, init and creation callback completed. The registry
contains AccountAvatar and PlayerAvatar, proxy owner/stub match, received_seq=3,
aid=1 and region=4. No initializer/local-data traceback or dispatch error occurred.
Player FSM remains [0,0,0,0]. PlayerAvatar promotion was implemented as an
experimental proof-gated capability and unit-tested, but **never sent live**.
[Player checkpoint](checkpoints/04-player-avatar.md).

## First lobby boundary and final state

CONFIRMED **GetHallActs**, C->S gate index 3, EntityMessage, PlayerAvatar target,
inner index **1110560292**, parameters **80** ({}), reliable omitted/default true.
Selected source player_activity_logic.py proves the constructor/timer call path.

Plain frame:
1b0000000300120c4d53574c4f47494e303030311a0610c8b88ea308220180

27-byte incoming zlib continuation:
92668057983efeee9e7ed00af3c48ebec51c4a8c0d00000000ffff

Host UTC capture **09:06:14.823381**; device outgoing observation **17:06:11.940**
is separately labeled. [Exact boundary packet](first_lobby_request.json).

At the boundary: AccountAvatar active and doing login, PlayerAvatar registered
and initialized, genv.player absent, LOGIN step=3/stage=0, player FSM NONE.
No EventOnPlayerLogin, ONLINE, OnLoginSucc, hall_main.Start or login UI exit was
observed. The server closed immediately without replying. Later connection
failure/account destruction was induced by the harness close, not a rejected
bootstrap or a server TryLoginGameResult.

The runtime proof watcher saw successful creation after the packet boundary had
already closed the gateway. Its diagnostic "Gateway stopped before promotion
proof" reflects this early boundary; it is not an entity failure.
[Success assessment](checkpoints/05-login-success.md).

## Tests, iterations and changed files

**44/44 final tests pass**, including all **34 prior tests with unchanged sources**.
37 passed before live-1, 43 before live-2, then one actual GetHallActs regression
was added. Tests cover decoding/types/malformed inputs, Python 2 bin strings,
target/method IDs, compatibility state ordering, creation-proof rejection,
persistent five-frame zlib, and the early boundary forbidding late promotion.
Preserved captures independently validate both incoming/outgoing zlib streams.
[Tests](tests.json), [validation](validation.json), [attempts](attempts.json).

Two live iterations: live-1 sent three previously validated frames and captured
real login; live-2 sent those three plus PlayerAvatar creation, then stopped at
GetHallActs. No packet values were randomly varied. Total live PlayerAvatar
promotions=0; lobby responses=0. No cryptographic/native/state-corruption major
blocker occurred. The required stop was entry into a lobby data subsystem.

Server files changed/added:
server.py, login.py, state.py, player.py, login_experiment.py, requirements.txt,
tests/test_login.py, tests/test_player.py, README.md, all under server/dev_gateway.
Existing protocol/framing/transport/bootstrap/promotion files and prior tests
were left unchanged. Development tooling changes: prepare.py, login_observe.py,
README.md under dev-overrides. This analysis directory holds the five checkpoints,
reports, attempts, schemas/capture metadata, source audit and repeatable tooling.

## Cleanup and next milestone

Original neox.xml, default-region queue and setup_config restored. All **21**
document hashes match the fresh backup; APK/OBB/ARM64 native/document NPK hashes
unchanged. Staged overlay, server_list, agreement file and screenshot removed.
MSW force-stopped; gateways finished; TCP/UDP 22104 free. No task logger or Ghidra
process was started. MuMu remains running. Captures/backups/normal logs preserved.
[Cleanup](cleanup.json).

Login milestone is **not complete**. Recommended next bounded milestone:
**PlayerAvatar promotion and ONLINE before the 100ms activity retry**: use the
now-proven creation to audit a tightly ordered creation/promotion pair, verify
EventOnPlayerLogin/genv.player/hall_main.Start, and stop with GetHallActs still
unanswered. A later milestone can audit minimal hall bootstrap. Do not treat
creation or the early lobby request as completed login. HANDOFF.md and ROADMAP.md
record this distinction instead of falsely marking login success complete.
