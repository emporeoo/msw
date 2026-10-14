# Phase 5 development login success

**Complete through the first proven lobby boundary.** The real installed client
accepted PlayerAvatar promotion, assigned genv.player, reached ONLINE, executed
original EventOnPlayerLogin and OnLoginSucc, exited LoginUI, and completed
hall_main.Start into HallUI. The backend stopped without answering GetHallActs
or any post-promotion request. No lobby response or broad lobby implementation.

Run 2026-10-14, package com.netease.g104na.gb, versionName 3.23.0/versionCode 164,
scripts 3.23.1327, ARM64 native SHA256
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Server 950104 Phase5A_DEV, 192.168.1.42:22104.

## Correct promotion and ordering

CONFIRMED server-to-client **IGateClient.entity_message index 5**, protobuf
**mobile.server.EntityMessage**, inner inherited **become_player index
1487976255**, salt '0', no arguments. Player target raw **MSWLOGIN0001**, ObjectId
hex **4d53574c4f47494e30303031**. id=2 bytes; method=3 required Md5OrIndex, whose
index=2 is sint32/ZigZag. routes/parameters/reliable omitted; parameters dispatch
as {}, reliable defaults true. No session/sequence/auth field was invented.

Exact **28-byte** plain frame:

```text
180000000500120c4d53574c4f47494e303030311a0610fedc858b0b
```

Actual **13-byte** compressed continuation:

```text
42f215dcc5305f01000000ffff
```

The previous task's external runtime proof polling missed the activity
constructor's 100ms retry. The new opt-in mode encodes the already-proven player
creation followed by promotion through one persistent compressor, concatenates
the two continuations and performs **one sendall**. The native/client gate
synchronously completes creation/proxy/init/registry before dispatching the next
frame. This reuses proven packets and removes the polling delay without changing
the original activity timer, client dispatch, SDK, FSM or globals.

Live original creation callback at device **17:39:01.231**, original promotion
at **17:39:01.232**. received_seq **3 -> 4**. The paired write is **177 bytes**:
164 creation + 13 promotion. Preceding accepted connect/account stream is 74
bytes. Total server application bytes **251**, exactly **five server frames**.
Persistent compression in both directions was independently verified afterward.
[Packet](promotion_packet.json), [ordering checkpoint](checkpoints/01-promotion-order.md),
[acceptance checkpoint](checkpoints/02-player-promoted.md).

The same minimal profile was used: server milliseconds, base_comp and four
empty hero/combat/rank/display maps. Project-owned account msw-development,
aid=1, role_guid=1, login_entry=950104, hall_stub=0, MAS region=4. Other data
uses original client defaults. No progression/inventory/rank records were added.

## Proven original login success

| Signal | Live result |
| --- | --- |
| PlayerAvatar creation/proxy | Accepted, original init and creation callbacks, sequence 3 |
| PlayerAvatar promotion | Original on_become_player entered and completed, sequence 4 |
| Player FSM | NONE -> ONLINE **11**, status [11,0,0,0] |
| EventOnPlayerLogin | Original callback entered and completed |
| genv.player | Exactly PlayerAvatar MSWLOGIN0001, assigned by original callback |
| OnLoginSucc | Original function entered and returned |
| Login UI | gui.login_ui cleared; current controller LoginUI -> HallUI |
| UI type | LOGIN **3** -> HALL **2** |
| Stage | LOGIN **0** -> HALL **1** |
| hall_main.Start | Original entry and completion observed |
| GetHallActs | No response; original timer left unchanged |

The original FSM sets ONLINE before invoking its finish callback. At
EventOnPlayerLogin entry genv.player is absent; at original OnLoginSucc entry
it is exactly the entity. This demonstrates the original assignment, rather
than an observer assigning it. Source/observer wrappers call originals and
record values; they do not set player/FSM/UI state.

Original GotoUi completed at device **17:39:03.133** with HallUI, ui_type=2,
stage=1, login_ui absent and ONLINE=true. hall_main.Start completed at
**17:39:03.348**, EventOnPlayerLogin completed at **17:39:03.368**, promotion
completed at **17:39:03.434**. login_step stays 3; the original stage/UI/player
FSM show the successor transition. It was not forced to an invented login step.

The screenshot shows the hall UI behind the existing native SDK privacy-policy
overlay. It was not dismissed or used to continue testing.
[Runtime proof](success_runtime.json), [verified result](login_success.json),
[event checkpoint](checkpoints/03-login-events.md),
[private screen](private/boundary-screen.png).

## Identity limitation

SDK UID/UIN/SESSION and auth.u remain absent; original SDK SAUTH is unchanged.
Original OnLoginSucc takes its missing-auth.u early return and logs the expected
warning, skipping local account-saving bookkeeping. Its caller continues through
SDK reporting and HallUI normally. This is proven development login/bootstrap
success, **not official authenticated SDK login or persistent account support**.
No Google/NetEase authentication, signed token or native SDK implementation was
fabricated. There is no new cryptographic/authentication dependency blocking this
milestone. The project-owned numeric player aid satisfies original SDK reporting.

## First lobby boundary and stopping

CONFIRMED first actual lobby initialization boundary is **hall_main.Start**,
entered at device **17:39:01.237**, followed by original InitHall, HALL stage,
GUI switch and hall UI loading. The user goal's UI exit occurs inside this
original hall call, rather than before it.

The first captured post-promotion network RPC is **ngpush_RegisterService**,
inner index **457666973**, C->S gate index 3/EntityMessage, PlayerAvatar target,
parameters device_token and platform='niepush'. Active player_ngpush_logic.py
and channel_util.RegisterPushService confirm this is original login-side SDK
reporting before hall_main.Start. The original push token is kept private.
It is not mislabeled as GetHallActs or a lobby dataset request.

Gateway captured that frame at host UTC **09:39:04.118802** and closed without
replying. Raw gateway state UNCLASSIFIED_BOUNDARY records the runtime stop before
the RPC was identified offline. It is preserved unchanged. Original callback/UI
completion was passively recorded afterward, then the client was force-stopped.
No further server frame, experiment, lobby handler or response followed.
[Boundary](first_lobby_boundary.json), [checkpoint](checkpoints/04-lobby-boundary.md).

The planned socket close later triggers ONLINE -> HOSTED. That is harness-induced
disconnect handling after proven success, not a rejected promotion or unexplained
state corruption. No reconnect was answered. Host UTC and device times remain
separately labeled and are never subtracted from each other.

## Evidence, tests and attempts

**One evidence-backed live attempt, no retries.** The reason was the earlier
proof-polling delay; the exact change was a contiguous creation/promotion write.
No protocol field was varied. [Attempts](attempts.json).

**49/49 tests passed before live send; 51/51 final tests pass.** All **44 prior
tests and their source files remain unchanged**. Added seven tests cover exact
player promotion, one pair after account proof, all compressed-pair split points,
unanswered GetHallActs, full loopback CLI ordering and strict original success
proof including missing/wrong/out-of-order/UI-incomplete rejection.
[Results](tests.json), [validation](validation.json).

Audit/validation covers **134 selected active source hashes**, including active
GUI updater bytes. Native method/schema evidence reuses the matched ARM64 Phase
5D audit and the inherited method proven by AccountAvatar promotion. No additional
Ghidra work or native patch was needed. Recovered Python was treated as source/
bytecode data and never executed on the host or staged to the device.

## Changes and cleanup

Server files under server/dev_gateway:

- server.py: opt-in --login-success and single-write paired encoding.
- success_experiment.py: modular contiguous creation/promotion coordinator.
- success_proof.py: strict callback/player/FSM/UI evidence validation.
- tests/test_login_success.py and tests/test_success_proof.py: seven regressions.
- README.md: usage, proven result and scope.

Development tooling: dev-overrides/prepare.py, src/success_observe.py and README.md.
Existing login_observe.py/account/promotion observers and prior server modules/
tests are unchanged. New analysis directory includes four checkpoints, reports,
attempts, protocol findings, source evidence, packet/runtime summaries, tests,
validation and device/audit/proof/publishing tools. Private logs, screenshots,
SDK/device captures and backups remain ignored locally.

Cleanup initially halted on two newly generated document files. Active source
confirmed player_chat_logic.ReadDBMsg creates the player-ID .mq chat queue and
hall_util.WriteCombatMark creates combat_not_patch. Both were preserved then
removed as exact task-generated files. No unknown file was deleted blindly.

Final cleanup verifies original neox/default queue/NTDetectCache/setup_config,
all **21** original document hashes, unchanged APK/OBB/ARM64 library/document NPK
hashes, removed overlay/server-list/agreement/player local data/chat queue/combat
marker/screenshot, stopped client and gateway, and free TCP/UDP 22104. No task
logger or Ghidra process was started. Emulator stays running; external chooser
was dismissed without choosing a Google account. [Cleanup](cleanup.json).

**Phase 5 development login milestone is complete.** HANDOFF.md/ROADMAP.md now
record account/player creation and promotion, ONLINE, genv.player, UI exit and
first actual lobby initialization. Recommended next milestone is a separately
scoped **Phase 6A minimal hall bootstrap audit**, starting with GetHallActs and
the first hall datasets. No Phase 6 response was implemented in this task.
