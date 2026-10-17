# Bounded development gateway

Phase 7G-1 adds transient match results through `match_results.py`:
project loaded/billing/finished state, CombatServiceCombatGameOver,
GetCombatGameOverInfo/GetCombatInfoResult callback echo, LeaveCombatGame and old
allocation release. No SQL settlement or progression is added. The original-client
results/return/re-queue path is live-confirmed in one client; the separate recovery
query remains source/test tier. Independently reviewed with required fixes applied; see the
[7G-1 report](../../analysis/phase7g1-match-end/REPORT.md). With the active combat
gateway, shutdown and hall return must both complete before a new match allocation.

Phase 7B adds a separate [combat gateway](../combat_gateway/README.md), hosted through
an injected listener factory. It preserves this hall CLI and Phase 7A passive mode.
The combat CLI serves only compressed connect_reply and ConnectCombatSuccCb, then
captures PlayerLoginCombat (1790729274) unanswered. Shared protobuf now also decodes
native ServiceMessage/ServiceId/int32 routing. No battle bootstrap is implemented.
At Phase 7B the full suite was analysis/phase7b-combat-login/run_tests.py, 148 passing.
The current full suite is the latest phase runner (now
`analysis/phase7g1-match-end/run_tests.py`; see [CLAUDE.md](../../CLAUDE.md) and
[HANDOFF.md](../../HANDOFF.md)). Database/profile remain unchanged.

Phase 7A is complete for the original online **vs-computer match handoff** (HallUI -> MATCH ->
PvE Clash -> Easy -> Match -> Accept). `--match-stage` builds on `--practice` and answers, in
memory only, team_CreateTeam, RequestMatch, ConfirmMatch (plus CancelMatch/team_LeaveTeam)
with the source-traced callbacks up to CombatGameStart. `--combat-port` (default 22105) opens a
passive UDP/TCP capture listener that never replies; the gateway stops 20 s after the first
combat frame. Modules: `room.py`, `matchmaking.py`, `allocation.py`, `match_experiment.py`,
`combat_capture.py`. See [Phase 7A report](../../analysis/phase7a-match-handoff/REPORT.md).

Stages: `passive` (record only), `team`, `request`, `confirm`, `handoff` (full chain).
CombatGameStart sends `gate_ip` as msgpack **bin** (client Python 2 `str`); msgpack str becomes
`unicode` and aborted the native client.

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe dev-overrides/prepare.py match-observe
.\.venv\Scripts\python.exe analysis/phase7a-match-handoff/device_session.py stage
.\.venv\Scripts\python.exe -m server.dev_gateway.server --match-stage handoff --project-guest-device 127.0.0.1:16384 --bind 192.168.1.42 --out analysis/phase7a-match-handoff/private/RUN-NEW --duration 3600 --observation 900
```

Launch with `device_session.py launch`, use the usual guest/notice/Enter Game steps and run
`analysis/phase7a-match-handoff/release_promotion.py RUN-NEW player`. Restore with
`device_session.py cleanup` and stop PostgreSQL. Regression: `python
analysis/phase7a-match-handoff/run_tests.py` (database running), **120 tests**.

## Phase 6C

Phase 6C is complete for the visible original **Match -> Training -> Hero
Training** path. `--practice` adds the installed public hero catalogue to the
SQL-backed bootstrap and records local start/leave notifications in memory.
The original client owns match301/mapm1 preparation, one bot and local combat.
Captain America1001 movement and connected return to HallUI are live-proven.
No hero ownership, match results, rewards or combat server is implemented.
See [Phase6C report](../../analysis/phase6c-practice/REPORT.md).

Start the retained database, rebuild/stage the reversible observer, then start
the gateway with a **new output directory**:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe dev-overrides/prepare.py practice-observe
.\.venv\Scripts\python.exe analysis/phase6c-practice/device_session.py stage
.\.venv\Scripts\python.exe -m server.dev_gateway.server --practice --project-guest-device 127.0.0.1:16384 --bind 192.168.1.42 --out analysis/phase6c-practice/private/practice-NEW --duration 3600 --observation 900
```

The completed cycle's verified private backup can be reused after cleanup.
For a fresh installation/cycle, preserve any earlier private backup first and
run `device_session.py backup` before staging. Never replace a backup during
an active test. The guest credential/database are retained, never reset.

Launch with `device_session.py launch`. Follow the existing guest/shutdown
continuation, select no personal account, and start the original proof watcher
near Enter Game: `release_promotion.py practice-NEW player`. Dismiss the existing
agreement/policy UI if shown. From stable hall press Match, Training, Hero
Training, Captain America, Start. Move with the joystick after loading. Settings
-> Quit Game -> Leave returns through original local result UI and clears the
temporary record. Keep the gateway running until return-to-hall proof is captured.
No new practice callback is sent; StartLocalGame is a one-way report.

Stop client/gateway, restore/verify using `device_session.py cleanup`, then stop
PostgreSQL with `python -m server.persistence.dev_db stop`. Data and guest remain.
Current regression command: `python analysis/phase6c-practice/run_tests.py` with
database running, **102 tests**. Exact Phase7 starting milestone is a separate
online allocation/combat handoff audit; no continuous combat-network packet was
encountered on this local path. No separate practice/game-server process exists.

Phase 6B adds `--project-guest-device` for SQL-backed guest identity and profile.
Start PostgreSQL with the [database workflow](../persistence/README.md), then
build `dev-overrides/prepare.py persistent-hall`, make a fresh client backup,
and stage using `analysis/phase6b-persistence/device_session.py stage`.

For a fresh evidence cycle, the exact preparation commands are:

```powershell
.\.venv\Scripts\python.exe analysis/phase6b-persistence/device_session.py backup
.\.venv\Scripts\python.exe dev-overrides/prepare.py persistent-hall
.\.venv\Scripts\python.exe analysis/phase6b-persistence/device_session.py stage
```

The completed Phase 6B cycle already has a verified backup under its ignored
private directory. Preserve that directory before a new backup cycle. To reuse
this cycle immediately after its verified cleanup, rebuild and stage against
the existing backup, then choose a new gateway output directory.

```powershell
.\.venv\Scripts\python.exe -m server.dev_gateway.server --project-guest-device 127.0.0.1:16384 --bind 192.168.1.42 --out analysis/phase6b-persistence/private/session-NEW --observation 180
```

Use a new output directory per run. This mode enables the proven responsive hall
path, automatically migrates PostgreSQL, and creates/reads a separate project
credential on the selected ADB client. It verifies its runtime association with
the current gate before replying. No game packet or SDK auth field carries the
credential. SQL lookup/create happens on original TryLoginGame; only committed
records build PlayerAvatar. DB/credential/association failures stop this mode.
See [identity flow](../../analysis/phase6b-persistence/identity_flow.md).

Launch with `device_session.py launch`. Cancel the Google chooser, confirm the
existing guest attempt, dismiss the shutdown notice, then press Enter Game and
the ordinary agreement if shown. Select no personal account. Start the original
runtime proof watcher around this login step:

```powershell
.\.venv\Scripts\python.exe analysis/phase6b-persistence/release_promotion.py session-NEW player
```

The gateway still requires fresh CONNECTED/AccountAvatar creation/promotion
proofs. Stop the client with `adb -s 127.0.0.1:16384 shell am force-stop
com.netease.g104na.gb`; it closes the socket and the bounded gateway exits.
Ctrl+C also stops a foreground gateway; its deadline always bounds the session.
After testing, use `device_session.py cleanup` to restore the backed-up original
configuration/files and verify hashes. The dedicated project guest credential
survives cleanup. The backup command requires a fresh private evidence directory;
preserve or archive an earlier backup before starting another staging cycle.
The emulator and PostgreSQL data are retained. This legacy mode preserves the
Phase6B minimal profile; practice requires the explicit `--practice` option.

Omitting `--project-guest-device` retains explicit legacy in-memory proof modes.
These preserve the historical fixtures and do not claim persistence.

Phase 6A is live-proven for a stable minimal hall. `--hall-bootstrap` preserves
the Phase 5 account proofs and contiguous player creation/promotion, then keeps
the connection open for a bounded observation. It supplies hall-only
`login_type=LOAD_PLAYER(2)` so the original hall entry code initializes its FSM.
Only GetHallActs, HallPing and RequestServerTime receive responses: empty
GetHallActivityCb, original time echoed by HallPong, and current server epoch
milliseconds in UpdateServerTime. Every other request is captured unanswered.

```powershell
.\.venv\Scripts\python.exe -m server.dev_gateway.server --hall-bootstrap --bind 192.168.1.42 --out analysis/phase6a-hall-bootstrap/private/live-RUN --observation 180
```

Use `prepare.py hall-observe`, a fresh device backup and
`analysis/phase6a-hall-bootstrap/release_promotion.py live-RUN` after ordinary
login UI entry. `--hall-passive` records the same flow with zero hall responses.
The hall observer logs original callbacks, loading/scene state and connection
health without assigning player/FSM/UI state. Observation is capped at 300s.
The gateway intentionally disconnects when its deadline ends; it is not a
persistent guest service. See analysis/phase6a-hall-bootstrap/REPORT.md and the
30-method catalog. All 60 tests pass, with all 51 Phase 5 tests unchanged.
No database, ownership, progression, practice, match or combat implementation.

Phase 5 login success adds `--login-success`, which encodes the proven player
creation and promotion as adjacent persistent-zlib frames in one TCP write.
This removes the external proof delay before the constructor's 100ms activity
retry. The real client reached ONLINE(11), genv.player, original login callbacks
and HallUI. See analysis/phase5-login-success/REPORT.md. All 51 tests pass,
including 44 earlier tests unchanged. No post-promotion request is answered.

```powershell
.\.venv\Scripts\python.exe -m server.dev_gateway.server --login-success --bind 192.168.1.42 --out analysis/phase5-login-success/private/live-RUN --observation 60
```

Use `prepare.py login-success` and the phase5-login-success proof watcher after
fresh device backup. The watcher still proves account ordering, then observes
player/UI success; it does not delay the paired player write. SDK credentials
stay absent. OnLoginSucc's local-save branch is skipped, but original caller
continues to hall entry. Stop at hall initialization; GetHallActs stays unanswered.

Login completion adds the opt-in `--login-bootstrap` experiment in separate
login/state/player modules. Install its dependency with
`python -m pip install -r server/dev_gateway/requirements.txt`.
It captures original TryLoginGame, requires account promotion proof, creates a
minimal PlayerAvatar and gates promotion on runtime creation proof. It never
responds to lobby requests. All 44 tests pass, with 34 prior tests unchanged.

The live run accepted PlayerAvatar creation but emitted `GetHallActs` from its
activity constructor's retry before promotion. This is the first lobby data
boundary, and the run stopped there. Player promotion/ONLINE/login success are
not live validated. See `analysis/login-completion/REPORT.md`. No further live
run is authorized by this completed bounded task.

```powershell
.\.venv\Scripts\python.exe -m server.dev_gateway.server --login-bootstrap --bind 192.168.1.42 --out analysis/login-completion/private/live-RUN --observation 60
```

Use the login-completion proof watcher with `live-RUN player`, and a fresh device
backup. Original region MAS=4 is selected through `prepare.py login-observe`.
The first post-login RPC always ends the experiment without an answer. Known
GetHallActs is classified as LOBBY_REQUEST_CAPTURED, and a late proof cannot
release any promotion after that boundary.

Phase 5D adds `--become-player`: send the accepted reply and AccountAvatar
creation, require `created.json` runtime proof for the registered target/proxy,
then send exactly one indexed promotion using the same compressor. The gateway
captures the next RPC without replying, or records the client's original reset.
`promoted.json` proves original account activation before ACCOUNT_PROMOTED is
recorded. In the live Phase 5D run, region 0 triggered the original login reset
before TryLoginGame could be sent. See analysis/phase5d-become-player/REPORT.md.

```powershell
.\.venv\Scripts\python.exe -m server.dev_gateway.server --become-player --bind 192.168.1.42 --out analysis/phase5d-become-player/private/live-RUN
```

Use `release_promotion.py live-RUN` after the agreement UI to publish fresh
CONNECTED, creation and promotion proofs from the original runtime log.
The promotion is IGateClient.entity_message=5, inner become_player=1487976255,
same AccountAvatar ID, omitted parameters and default reliable=true. Plain frame:
`180000000500120c4d53573543414343303030311a0610fedc858b0b`. Its 22-byte continuation:
`92004ab33208a1084bb109fcbbd3dacd0d000000ffff`. No login response or PlayerAvatar
is supported in Phase 5D mode. Its 34 gateway tests remain unchanged and pass.

The default mode implements `connect_server` index 2 to `connect_reply` index 2 for the
matched ARM64 library, SHA256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
Stable framing/transport use the Python standard library; the opt-in login parser
uses MessagePack. The gateway never loads recovered game Python.

The initial request must match the Phase 5A fresh-connection field set, with a
native-generated 24-character device ID and empty entity/auth/destination bytes.
The reply sets required `type=CONNECTED(1)` and omits all three optional fields.
Its complete plain TCP frame is `0400000002001001`.

The active development client disables encryption but enables compression
immediately after sending `connect_server`. The response is a stateful zlib
stream with default compression level, window 12, memory level 5 and sync flush.
Its wire bytes are `4889626160606062106004000000ffff`. Later incoming bytes use
the corresponding persistent inflate stream before plain frame parsing.
UDP is logged without any KCP response. No additional RPC is answered.

From the workspace root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s server/dev_gateway/tests -v
.\.venv\Scripts\python.exe -m server.dev_gateway.server --bind 192.168.1.42 --out analysis/phase5b-connect-reply/private/live-RUN
```

The output directory must be new. Default gate port is 22104. The listener waits
up to ten minutes for the request, sends one response, then records up to fifteen
seconds of traffic. It stops on the first next complete RPC, disconnect, malformed
stream, or observation deadline. Every received TCP chunk is retained, including
coalesced frames and incomplete data. Closing at the observation boundary is
explicitly distinguished from a client close in the capture.

The native schema extraction, ARM64 MCP exports, converter audit and live results
are under `analysis/phase5b-connect-reply`. `schema.json` records the matched
descriptor identities. The Phase 5A request fixture retains its original ARMv7
catalog provenance and the separately recorded active ARM64 identity.

Stage `dev-overrides/prepare.py observe` using the established staging procedure.
It adds state logging around the original connect methods without changing
session flags, reply handling or client state. Restore the loose config and all
document changes from a fresh pre-run backup after testing.
# Phase 5C AccountAvatar experiment

The existing Phase 5B mode and its 15 regression tests remain available.
`--account-avatar` adds exactly one AccountAvatar creation after the reply,
then observes without answering any further RPC. Use a new output directory
under analysis/phase5c-account-avatar. The gateway requires `out/connected.json`
containing fresh runtime evidence before it sends the creation. No proof means
no entity send. The capture is bounded to 15 seconds after creation by default.

Run `dev-overrides/prepare.py account-observe` and use the proven staging workflow.
Start the gateway with `--account-avatar --bind 192.168.1.42 --port 22104 --out
analysis/phase5c-account-avatar/private/live-NEW`. The project-owned
`analysis/phase5c-account-avatar/release_creation.py live-NEW` checks the original
callback logs and releases the creation, without generating client state. Start
it just before the final Enter Game/agreement action. It checks runtime class
index 1222445948, native no-op bytes 8f000006, CONNECTED, compression without
encryption, received_seq=0 and an empty registry.

Layers are separate: framing.py, protocol.py/schema.json, entity_payload.py,
transport.py and bootstrap.py. EntityInfo.type.index is sint32, ZigZag encoded.
ID is the 12 raw bytes MSW5CACC0001; info is MessagePack 80. The same compressor
encodes connect_reply then create_entity. No become_player or PlayerAvatar send
is implemented. Exact bytes and runtime evidence are in the Phase 5C report.

Validation: `.venv/Scripts/python.exe -m unittest discover -s server/dev_gateway/tests -v`
passes 25 tests with local socket access. The passive dev_gate_probe is separate.

