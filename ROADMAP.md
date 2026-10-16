# MSW Revival Roadmap

This roadmap describes work in stages. A stage is complete when its exit criteria are met and the result is recorded. Order may change as evidence arrives.

## Bounded Phase 7D-1 closed: dynamic building collision

- [x] Fix F1 current peer layer positions, idle12 interaction and AI fanout; live early-movement recheck.
- [x] Expand exact ARM64 oracle to438 cases/26,640 positions, both factions/three speeds/turns/re-press/correction.
- [x] Trace native add/remove/replace, query-disable distinction, source death/release and trace reset.
- [x] Extract42 actual footprints; preserve terrain, overlap, faction doors and layers without per-frame rebuild.
- [x] Match168 recorded mutation cases (120 distinct setups; mid-run with explicit InitUnitTrace)/10,800 positions and1,905,204 replacement/overlap cell queries exactly.
- [x] Prove one-human and two-real-human full crossing after dev removal of building 27 (`BUILDING_BASE` sub_type 61, mechanism proof) and blocking after restoration.
- [x] Verify shared state, both peer rendered positions, ownership and survivor continuation.
- [x] Pass331 tests with314 accepted/252 historical sources unchanged; retain DB2/2 and guests; restore/clean/audit.
- [x] Independent review and closure: 332 run, 331 pass plus 1 intentional expected failure (N1 early-disconnect F1 boundary).

Review: [CLOSURE](analysis/phase7d1-dynamic-collision/CLOSURE.md),
[OPUS_REVIEW](analysis/phase7d1-dynamic-collision/OPUS_REVIEW.md),
[REPORT](analysis/phase7d1-dynamic-collision/REPORT.md),
[REVIEW_PACKAGE](analysis/phase7d1-dynamic-collision/REVIEW_PACKAGE.md).
The accepted transition is explicit development native add/remove on the faction-1
base, a mechanism proof, not damage or original destruction gameplay. The dynamic
registry is process-scoped in the analysis runner; bind it per match before
non-analysis wiring. Radius2/known placements only. F2/F4/UDP-KCP gates and the N1
early-disconnect boundary remain.

## Next: Phase 7D-2 lifecycle of removable obstacles (re-scoped)

Do not assume "tower death -> RemoveBuilding". See [7D-2 readiness](analysis/phase7d1-dynamic-collision/phase7d2_readiness.md).

- [ ] Cross-reference all native callers of the remove path/destructor beyond the Python binding.
- [ ] Determine whether any catalogued tower/base/static footprint is removed in normal gameplay.
- [ ] If none are, record that their collision persists after death/release.
- [ ] Only if still needed, pick a removable runtime subtype (summon door 68, summon building 35, map cure 73).
- [ ] Trace its spawn, AddBuilding, lifetime, release and RemoveBuilding.
- [ ] Determine whether native InitUnitTrace or an equivalent path reset follows.
- [ ] Stay without damage unless lifecycle tracing requires a minimal source-backed trigger.

## Historical Phase 7C-9 complete: collision and two-client replication

- [x] Verify the exact installed ARM64 build and matching read-only Ghidra program.
- [x] Trace mapper stepping, collision,32-node rocker search, layers and correction.
- [x] Match47 native cases/2670 positions exactly with42 real static buildings.
- [x] Live-prove free motion, terrain-edge deflection and a held map-boundary stop.
- [x] Reconstruct intro layers and live-prove fountain exit/reentry and movement speed.
- [x] Implement bytecode-correct idle12 and bounded catch-up; test two real worker stalls.
- [x] Create an independent backend guest/player and prove both original clients in one match.
- [x] Verify own units, bidirectional movement fanout and isolated peer disconnect.
- [x] Audit transport/sight; retain TCP with explicit UDP/KCP and fog/AOI re-gates.
- [x] Pass314 tests, preserve252 historical cases/22 files, restore device originals and retain DB/guests.

Review: [REPORT](analysis/phase7c9-collision-replication/REPORT.md),
[REVIEW_PACKAGE](analysis/phase7c9-collision-replication/REVIEW_PACKAGE.md).
Next work must follow [these gates](analysis/phase7c9-collision-replication/phase7d_readiness.md).
Static collision and a healthy two-client PvE proof do not establish dynamic
obstacles, dedicated-server, packet-loss transport or competitive visibility parity.

## Historical Phase 7C-8 complete: healthy online movement and synchronization

- [x] Exactly one228; VS exit and battlefield PLAYING, source-traced388/start order.
- [x] Bounded15Hz frames, nonforce235 clock/gold,801/802 and owned human489/full12 movement.
- [x] Healthy accepted180s proof:2700 snapshots, visible movement/release, zero tracebacks.
- [x] Preserve C1 combat-only scheduled-send/owner failure isolation and regression.
- [x] Fix capture growth: ordered private JSONL worker,256-event tail/10s, gameplay1Hz/final flush.
- [x] Capture/ignore legitimate unsupported489 actions and null-unit re-sends without disconnect.
- [x] Pass288 tests (168 combat,101 dev,19 persistence); all252 historical tests/22 files unchanged.
- [x] Recheck retained DB/device/guest integrity, refresh evidence/audit and complete cleanup.
- [x] Record SendGameLoaded as a compatibility gap; re-gate results/reconnect/hall lifecycle.

Review: [REPORT](analysis/phase7c8-sync/REPORT.md), [REVIEW_PACKAGE](analysis/phase7c8-sync/REVIEW_PACKAGE.md).
No broad combat simulation was added. No closure live rerun was needed. Native
collision/pathfinding, scheduler/UDP/visibility parity and multiple humans remain open.

## Historical Phase 7C-7: post-409 startup to the pre-228 boundary complete

- [x] Audit 546/515 (and the uncovered SetRedundancyCnt): 246-caused, no replies, cannot gate 228; apply in memory.
- [x] Trace MapInit components in CPython 2.7 dict order and all StartServerGame subsystems before 228 (bytecode-verified).
- [x] Send the nine required one-shot packets: boss 591/556 x3, helper 245 4086/4099, God 245 2085.
- [x] Reconstruct and test the exact 228 contract and prerequisites; keep 228 withheld.
- [x] Live-prove the final pre-game state (pregame-02): 0 tracebacks, WAITING5/LOADING3, all prerequisites met.

Next: [7C-8 readiness](analysis/phase7c7-pre228-startup/phase7c8_readiness.md), a separately authorized single 228.

## Historical Phase 7C-6: bounded startup and map visual initialization complete

- [x] Preserve genuine487 readiness and apply the later all-loaded -> server PLAYING4/ticks0 edge once.
- [x] Reconstruct/test/live-accept one initial235 [0,[],true,1,235].
- [x] Accept ten ordered222 actors with separate IDs and correct human/AI/member/hero associations.
- [x] Construct ten heroes/human246,42 static buildings/350 and100 grasses from installed data.
- [x] Send exact [409] in original order; prove four visual map components and coherent runtime references.
- [x] Capture post-send546/515 and source-correlate their246 origin; stop before core post409 startup/228.
- [x] Pass236 tests with218 historical cases/18 test sources unchanged; retain DB and restore113 device hashes.
- [x] Stop task services/DB, verify free ports, retain guest/private evidence and run the secret audit.

Five gateway runs include three live startup checkpoints. No228 or recurring
simulation/synchronization exists. Client remains WAITING5/game LOADING3/VS100%.
Next: [7C-7 readiness](analysis/phase7c6-startup-map-init/phase7c7_readiness.md),
captured546/515 and original post409 core component initialization before planning
any separately authorized gameplay start. See the [report](analysis/phase7c6-startup-map-init/REPORT.md).

## Historical Phase 7C-5: loading verified; required pre409 startup scope blocked

- [x] Trace/handle486 and exact per-human BIN-guid227 progress; all33 live broadcasts accepted.
- [x] Capture genuine487, then apply temporary100/created/readiness with one human and nine AI.
- [x] Prove WAITING5/game LOADING3/100% VS UI with healthy independent hall/combat streams.
- [x] Reconstruct online409 as gate8 [409], zero arguments, and bytecode-check original ordering.
- [x] Preserve202 historical tests/17 sources, pass218 total, retain unchanged DB and restore113 device hashes.
- [ ] Send409 and capture the post409 edge. Blocked by this milestone's no-sync/no-spawn scope:
  initial235 and actors222/heroes/buildings/grass occur before409.

Full7C-5 completion is not claimed. Stop after487/readiness=True, before the
original server PLAYING/tick reset/235. No235/222/409/228 or combat simulation is
served. Seven gateway runs include three authenticated combat attempts and two
successful loading runs. See [report](analysis/phase7c5-map-init-boundary/REPORT.md)
and [next bounded task](analysis/phase7c5-map-init-boundary/phase7c6_readiness.md).
The next scope must permit the initial startup prerequisites; do not skip to409.

## 1. Preserve and inventory - in progress

- [x] Extracted APK and OBB contents are present in the workspace.
- [x] Script archive blobs have been unpacked with denpk2.
- [ ] Record source package versions, hashes, extraction commands, and tool revisions.
- [ ] Establish a clear generated-output and backup policy.

**Exit:** the source inputs and derived outputs are identifiable and repeatable without overwriting originals.

## 2. Understand the client - in progress

- [x] Recover redirect.nxs and document the script-loading pipeline.
- [x] Decode representative Python scripts and determine whether their opcodes are shuffled.
- [x] Validate 300 diverse scripts plus the original 35 and prepare resumable batch recovery.
- [x] Process both complete script archives, preserve normalized bytecode for every input, and publish verified source outputs with per-input manifests and failure records.
- [x] Investigate the seven source gaps, recover six from preserved bytecode, and document the remaining noncanonical call-stack case.
- [x] Complete Phase 3 overlay comparison: map all 988 inputs, generate mechanical diffs, classify changes and inspect all 21 revival-only scripts.
- [x] Inventory initial boot, login, player/profile, lobby, matchmaking/offline and battle setup flows from recovered-source evidence, with explicit runtime and wire-format limits.
- [ ] Identify network endpoints, message formats, state transitions, and client assumptions from evidence.
- [ ] Keep a protocol reference with packet examples scrubbed of account secrets.

**Exit:** there is a documented client flow and a tested local way to inspect relevant client behavior.

See HANDOFF.md and recovered-client/REPORT.md for full recovery: original 11,484/11,485 sources, revival 988/988 sources, all 12,473 normalized bytecode files, and one recorded source gap. The follow-up recovered revival login_main.py and corrected choose_friend.py. The earlier 335-script validation remains documented under dump/script-decoder/coverage300; the new 355-script regression is under dump/script-decoder/source-gaps.

Phase 3 analysis is complete under analysis/revival-diff: 7 identical bodies, 960 modified, 21 revival-only, zero unresolved comparisons; 61,257 added and 52,981 removed source lines. All 981 diffs reconstruct their overlay source bodies, and all original/overlay input, .pyc and .py hashes remain valid. The original global and overlay Taiwan build metadata differ, so not every edit is attributable to revival authors. The highest-signal change exposes an existing local-game path from login by removing internal-build UI restrictions. Normal online discovery/auth, player/profile, lobby, match and combat dependencies remain. All new scripts have evidence-linked role descriptions; alternate ability mode assignment remains untraced.

Phase 4 bounded investigation is recorded under analysis/protocol-login. Confirmed: discovery URL construction and server-list gate selection, document server_list append override, KCP/TCP call chain and initial KCP probe, native protobuf length/method framing, MessagePack entity payloads, separate AccountAvatar creation/promotion, TryLoginGame request fields and the PlayerAvatar success boundary. Native descriptors differ from the recovered Python schema; use the extracted native descriptors for wire IDs. A bytecode audit confirms retry/TCP branches jump over failure cleanup despite misleading recovered source indentation.

Phase 4 exit criteria remain partly open: packaged client config uses unsupported Oodle compression; active encryption/compression flags, native/Python session API compatibility, installed overlay precedence and full KCP data framing are unverified. The recommended first Phase 5 observation is a single dev gate with UDP logging and TCP accept on the same port: log the original KCP probe, allow timeout, capture the original TCP fallback's first seed_request/connect_server frame. See analysis/protocol-login/phase5_requirements.md. No live connection, server implementation or client patch was performed.

## 3. Define a playable first slice - not started

- [ ] Choose the smallest useful target flow, such as local boot to a lobby or a controlled practice session.
- [ ] Identify which client screens and services that flow requires.
- [ ] Decide whether the first milestone is an emulator, a partial service, or a full client connection.

**Exit:** the first playable slice has observable acceptance criteria and bounded scope.

## 4. Build the replacement server - in progress

- [ ] Document the server architecture and protocol boundaries before implementation hardens.
- [ ] Implement only the services required for the first playable slice.
- [ ] Add reproducible local setup and sample non-sensitive configuration.
- [x] Validate the first connect_server/connect_reply exchange against the installed ARM64 client.
- [x] Validate one server-initiated AccountAvatar creation against the installed ARM64 client.
- [x] Validate one AccountAvatar promotion and observe the original pre-TryLoginGame region boundary.
- [x] Resolve region through the original default API and capture real TryLoginGame.
- [x] Validate minimal PlayerAvatar creation and capture early GetHallActs boundary.
- [x] Validate PlayerAvatar promotion, ONLINE and EventOnPlayerLogin.
- [x] Validate the online vs-computer hall match chain up to the first combat gate packet (Phase 7A).

**Exit:** the chosen slice works in a local environment and its limitations are documented.

## 5. Expand and preserve - not started

- [ ] Add additional systems based on fan priorities and available evidence.
- [ ] Document compatibility, missing features, and known defects.
- [ ] Review distribution plans for code, assets, patches, and trademarks before publishing anything.

**Exit:** each expansion has a documented behavior target and validation evidence.

## Current blockers

- One source reconstruction gap remains: original lib/py_compile.py (d2e42803.bin). An adjacent JUMP_IF_TRUE_OR_POP creates different callable/argument stack positions on its two paths. Its validated .pyc is preserved. It is absent from the overlay, so it does not block the completed 988-file comparison or the next login investigation.
- Seven regular mappings remain unobserved in real scripts; full recovery exercised 111 of 118, without unknown opcodes or mapping changes.
- Phase 5 development login is complete: original MAS=4 default, real TryLoginGame, account/player creation and promotion, ONLINE, genv.player, original login callbacks, LoginUI -> HallUI and hall_main.Start are live-proven. The paired player write resolves the earlier 100ms retry ordering boundary. Official SDK identity/local account saving, complete KCP data framing and future hall responses remain outside this milestone. See analysis/phase5-login-success/REPORT.md.
- The obsolete guest SDK failure persists in the normal client. A proven reversible development-only hook bypassed only error 10/code 1002 with empty identity for Phase 5A; it was removed after capture. This does not provide an authenticated SDK account.
- Phase 6A stable minimal HallUI is complete: empty activity callback, hall pong/time responses, original IN_HALL FSM and responsive settings navigation proved over181s. Phase 6B subsequently added SQL guest/account/player persistence and restart proof. Optional shop/social/progression services and official SDK authentication remain unimplemented. See analysis/phase6b-persistence/REPORT.md.

## Phase 5A transport observation - complete

- [x] Resolve actual Android document directory and verify external write access without root or APK rebuild.
- [x] Stage an isolated single-gate document row and confirm runtime discovery admits server 950104.
- [x] Determine active PC address 192.168.1.42 and verify MuMu reachability to UDP/TCP port 22104 with separate synthetic traffic; no firewall changes.
- [x] Build and validate the passive probe under server/dev_gate_probe; all eight checks passed.
- [x] Record the SDK service-shutdown blocker, exact observation window and empty real-client captures under analysis/live-transport.
- [x] Prove a harmless runtime override through the loose runtime neox.xml discrete loader and project-owned .nxs marker.
- [x] Bypass only the observed obsolete SDK condition without creating account/player state or SDK credentials.
- [x] Prove the development gate is selected and receives real client transport traffic.
- [x] Capture the real 22-byte UDP probe, natural TCP fallback and first complete connect_server frame, method 2.
- [x] Restore all document bytes and loose config; remove overrides and stop client/listeners.

The initial attempt installed unchanged original APK/OBB and updated to script runtime 3.23.1327 on ARM64. The later development-only unblock captured a real 22-byte probe and nine one-byte retries, then TCP fallback after 5145.0978 ms and connect_server index 2. Runtime encryption is disabled; entityid/authmsg/dstn are empty. Phase 5A sent no protocol response and created no avatar. See analysis/phase5a-unblock/REPORT.md and dev-overrides/README.md. The matched-build audit and first response were completed in Phase 5B below.

## Phase 5B first server response - complete

- [x] Verify the exact installed ARM64 hash and native descriptors/method dispatch through a separate bounded Ghidra MCP project.
- [x] Confirm connect_reply index 2, ConnectServerReply fields and minimum required type=CONNECTED(1).
- [x] Measure zipped_enable=1 and compressor activation immediately after plain connect_server; verify stateful zlib and disabled encryption.
- [x] Implement the bounded gateway under server/dev_gateway and pass all 15 frame/protobuf/compression/socket tests before live send.
- [x] Receive real connect_server again, send one validated 16-byte zlib response, and observe original callback acceptance.
- [x] Capture the immediate next state: CONNECTED gate, LOGIN stage/step, no account/player, no further TCP bytes/RPCs during 15 seconds.
- [x] Restore all device files and stop task listeners/recorders, preserving hashes and evidence.

This is the first implemented server RPC and first successful client/server
request-response exchange. Plain frame 0400000002001001 became wire bytes
4889626160606062106004000000ffff through zlib. No entity or further response was
sent. The gateway's deliberate boundary close caused the later disconnect.
See analysis/phase5b-connect-reply/REPORT.md. Next: audit matched ARM64
create_entity index 3 and active AccountAvatar initialization/promotion before
planning one bounded entity-creation experiment. No broad login, persistence,
lobby, matchmaking or combat is part of this milestone.

## Phase 5C AccountAvatar creation - complete

- [x] Confirm matched ARM64 create_entity index 3, EntityInfo/Md5OrIndex schema and native dispatch.
- [x] Verify active archive selection, AccountAvatar no-op init bytecode and component defaults without executing recovered Python.
- [x] Establish a unique canonical 12-byte ObjectId ID and empty MessagePack init map.
- [x] Extend gateway with separated entity encoding/bootstrap and persistent zlib continuation.
- [x] Pass 25 tests, including all 15 unchanged Phase 5B tests, before live creation.
- [x] Verify CONNECTED/class/empty-registry state, send one creation and observe original callbacks, registry and proxy installation.
- [x] Capture 15 seconds with genv.account/player absent, LOGIN state and no next TCP bytes/RPC.
- [x] Restore all original device files/hashes and stop client/listeners/recorders.

This is the first accepted server-initiated entity. Minimal packet uses
EntityInfo.type.index=1222445948 (sint32 ZigZag, salt '0'), ID
4d5357354341434330303031 (12 raw bytes MSW5CACC0001), and info=80 ({}).
No profile, UID, region or SDK init field is consumed. Original constructor,
init and creation callback ran; EntityManager contains AccountAvatar and its
AsioServerProxy has the correct owner/stub. See analysis/phase5c-account-avatar.

become_player was deferred: the empty-identity diagnostic SDK flow has no
UID-derived region, and immediate login continuation is not established.
Exact next step: matched ARM64 entity_message/become_player and active SDK/UID-region
audit before one bounded promotion experiment. No PlayerAvatar, TryLoginGame
handler, persistence, lobby, matchmaking or combat work is authorized by this milestone.

## Phase 5D AccountAvatar promotion - complete at the region boundary

- [x] Verify matched ARM64 entity_message index 5, EntityMessage/Md5OrIndex schema and native forwarding.
- [x] Verify active inherited become_player CLIENT_STUB/no-argument path and salt-0 index 1487976255.
- [x] Audit AccountLogic.login, SDK identity/auth, original region/default fallback and reset semantics.
- [x] Select and inspect the updater's two changed device-info modules without executing recovered code.
- [x] Validate the smallest promotion and persistent zlib across all three server frames.
- [x] Extend the bounded gateway with target/state/proof guards; pass all 34 tests, including 25 unchanged prior tests.
- [x] Send one promotion to the proven created AccountAvatar and observe original callback, genv.account identity, sequence and hall status.
- [x] Observe the exact region=0 early exit, account destruction, login reset and client-initiated disconnect.
- [x] Confirm no TryLoginGame/outgoing entity RPC/post-reply TCP application bytes; implement no response.
- [x] Restore original config and all 21 document hashes, remove temporary files and stop task processes/listeners.

This task reached the allowed blocker boundary. genv.account became the actual
AccountAvatar at original login entry; received_seq=2 and hall_net_status=NORMAL.
SDK UID/UIN/SESSION and account auth remain absent, while the SDK supplied a real
479-byte SAUTH_JSON. OVERSEA=True and resolved region=0 trigger GotoLoginStage,
which destroys the active account and clears/disconnects the gate. Country MY
does not fill that region automatically. No real login/player request was sent.

Exact next step: an explicit original region/default continuation in a fresh
development run, followed by one accepted promotion and capture of actual
TryLoginGame. A default nonzero existing ERegionCode can pass the local no-UID
guard without inventing authentication. Do not answer that first request in the
capture task or fabricate PlayerAvatar. See analysis/phase5d-become-player/REPORT.md
and phase5e_readiness.md. Broad login/game services remain outside this milestone.

## Historical login completion attempt: early lobby boundary

- [x] Use original MAS=4 default selection, without assigning SDK identity.
- [x] Capture original TryLoginGame and its complete actual fields/wire bytes.
- [x] Confirm failure-only TryLoginGameResult and source-backed player success path.
- [x] Implement opt-in in-memory login state and minimal PlayerAvatar creation.
- [x] Observe original PlayerAvatar init/creation, registry/proxy and sequence=3.
- [x] Capture first lobby dataset request GetHallActs before player promotion.
- [x] Stop without a lobby response; restore device hashes and pass 44 tests.
- [ ] Prove PlayerAvatar promotion, genv.player, ONLINE and EventOnPlayerLogin.

Login success is incomplete. The activity constructor's 100ms retry emits
GetHallActs before the current proof watcher releases promotion. This is the
required hard lobby boundary, so no further live run was attempted. See
analysis/login-completion/REPORT.md and checkpoints/01 through 05.

Exact next milestone: audit tightly ordered proven PlayerAvatar creation and
promotion before that retry, verify ONLINE/EventOnPlayerLogin/genv.player/
hall_main.Start, then stop with GetHallActs unanswered. First hall response
implementation belongs to a later, explicitly scoped milestone.

## Phase 5 login success: complete through actual lobby entry

- [x] Audit inherited player promotion and contiguous creation/promotion ordering.
- [x] Send both proven frames through one persistent compressor/TCP write.
- [x] Observe original PlayerAvatar promotion, sequence 4 and ONLINE(11).
- [x] Prove original genv.player assignment and EventOnPlayerLogin completion.
- [x] Observe original OnLoginSucc and hall_main.Start entry/completion.
- [x] Observe LoginUI exit, HallUI selection and HALL stage.
- [x] Stop without answering GetHallActs or any post-promotion RPC.
- [x] Pass 51 tests with all 44 earlier tests unchanged, restore all device hashes.

One live attempt; no retries or native patch. Known limitation: auth.u absent
makes OnLoginSucc skip local account-saving bookkeeping. Its caller still reaches
HallUI. No official SDK authentication, persistence or lobby response is claimed.
See analysis/phase5-login-success/REPORT.md and checkpoints/01 through 05.

The separately scoped Phase 6A hall milestone was completed afterward, below.
No Phase 6 response was implemented during the historical Phase 5 task.

## Phase 6A stable minimal lobby: complete

- [x] Map original hall initialization, rendering, callback and timer dependencies.
- [x] Trace GetHallActs and its positional empty GetHallActivityCb response.
- [x] Catalog all initial traffic through 60 s passive and 181 s responsive sessions.
- [x] Implement only empty activities, HallPong and periodic UpdateServerTime.
- [x] Supply source-defined LOAD_PLAYER metadata for original hall FSM entry.
- [x] Prove loaded visible HallUI, completed entry, no blocking spinner/network wait.
- [x] Prove real settings navigation, 18 pongs and the 120 s time refresh.
- [x] Pass 60 tests with all 51 Phase 5 tests unchanged; verify persistent zlib.
- [x] Restore original 21 document/config hashes, remove development files, stop
  client/gateway/watchers and preserve normal updater assets unchanged.

Three iterations, 30 distinct methods/95 captured post-login RPCs. 34 healthy
post-entry samples span 165.581 s. Optional SDK/push/telemetry, store/social and
progression traffic deliberately stays unanswered. No native patch, guessed
fields, database, practice/match or combat implementation. See
analysis/phase6a-hall-bootstrap/REPORT.md and stable_hall_state.json.

## Phase 6B persistent guest/account/player data: complete

- [x] Audit identity semantics before schema design; no auth/protocol guessing.
- [x] Own one opaque project guest credential in a separate client document,
  associated through trusted ADB and read-only current-gate runtime evidence.
- [x] Provision isolated PostgreSQL18.1, loopback55432, persistent ignored data,
  project SCRAM credentials and reproducible START/STOP/explicit RESET commands.
- [x] Implement accounts/players, atomic create/idempotent load, SQL-owned IDs,
  minimal JSONB profile and checksummed transactional migrations.
- [x] Prove Session1 CREATE -> stable HallUI, account2/player2/aid2/role_guid2/MAS4.
- [x] Restart client/backend and PostgreSQL, prove Session2 LOAD with identical
  IDs/profile, unchanged timestamps and exactly one account/player, no duplicate.
- [x] Validate original callbacks, hall health/time refresh and both zlib streams.
- [x] Pass84 tests, all60 previous test sources unchanged, real PostgreSQL tests.
- [x] Restore112 original document/config/package hashes, remove staging files,
  stop clients/backends/database, retain SQL data and sole project credential.

See analysis/phase6b-persistence/REPORT.md, restart_comparison.json and five
checkpoints. No SDK identity recreation, public account platform, ownership/
progression grant or Phase6C handler. Local ADB/single-client limitations remain.
Startup workflow: server/persistence/README.md and server/dev_gateway/README.md.

## Phase 6C practice/match setup: complete for original Hero Training

- [x] Audit active exposed training entries and select visible single-player
  HallUI -> Match -> Training -> Hero Training, match301/mapm1.
- [x] Passively capture StartLocalGame351309359{} and prove no reply is awaited.
- [x] Resolve public hero catalogue/integrity prerequisite using exact installed
  openhero91 bootstrap data, keeping persisted/runtime ownership empty.
- [x] Record only ephemeral local start/leave lifecycle; no DB match state.
- [x] Prove original client-owned hero/bot selection, confirmation, map loading
  and local battle start, with no game-server endpoint or handshake.
- [x] Prove Captain America1001 joystick movement, local bot/minions,155.517s
  sampled PLAYING observation and connected return HallUI/FSM[11,1,16,5].
- [x] Catalog one-way local result/teardown reports without implementing rewards.
- [x] Pass102 tests, all84 historical sources unchanged; preserve guest2/profile.
- [x] Verify113 original document/config/package hashes, remove overrides, stop
  clients/gateway/database, retain SQL data and guest, leave emulator running.

See analysis/phase6c-practice/REPORT.md and five checkpoints. Five attempts,
296 requests/36 methods,30 active sources and both zlib directions verified.
Original visible entry shares the local combat initializer with the historical
revival clue; no hidden-entry bypass or internal flag was forced. No continuous
combat networking appeared. No room allocator/game_server service was needed.

## Phase 7A online match allocation/combat handoff: complete

- [x] Select one visible one-human server-allocated path: HallUI -> MATCH -> PvE Clash -> Easy
  (UI 121, match 6 COM5V0, MatchProto type 3; computer enemy by mode definition).
- [x] Capture/answer the original chain: team_CreateTeam -> team_EnterTeamResult -> RequestMatch
  -> RequestMatchResult -> MatchSuccess -> ConfirmMatch -> ConfirmMatchResult -> CombatGameStart.
- [x] Client opens a new combat gate TCP connection to the allocated endpoint; first plain
  connect_server (NEW_CONNECTION, entityid MSWLOGIN0001, authmsg udid, dstn game_1) captured
  unanswered; hall stays connected.
- [x] Fix proven by one live variable: combat gate_ip must be msgpack bin (Python 2 str); a
  msgpack str (unicode) aborted the native client.
- [x] In-memory team/request/allocation state only; 120/120 tests; DB unchanged.

See analysis/phase7a-match-handoff/REPORT.md. Three live attempts. No combat server, combat
reply, roster/AI, hero select or synchronization implemented.

## Phase 7B combat gate session: complete

- [x] Dedicated combat TCP listener validates PlayerAvatar/game_1 against hall allocation.
- [x] Combat connect_reply CONNECTED 1 accepted as the first compressed server response.
- [x] Independent persistent zlib streams; encryption disabled; hall stays connected.
- [x] Combat-stream ConnectCombatSuccCb (81488578) map/stub/code/time accepted on existing player.
- [x] Plain verification label storage/UDID suffix/reconnect use mapped; no initial-login echo.
- [x] RequestCombatServerTime (339456955) then PlayerLoginCombat (1790729274) captured unanswered.
- [x] Exact ServiceMessage routing and seven-field login data contract captured/redacted.
- [x] 148 tests pass, all 120 historical tests and their source files unchanged; DB unchanged; cleanup/audit verified.

Two live attempts. No login response, roster, hero selection, loading or synchronization.
Original server verification generator/expiry/reconnect validation remain unknown; fresh
login needs none of those. See [Phase 7B report](analysis/phase7b-combat-login/REPORT.md).

## Phase 7C-1 post-login battle bootstrap: complete

- [x] Trace active fresh login and explicitly ordered NotifyPlayerLogin -> NotifyInitCombatGame.
- [x] Passively observe75s after real login with only7B replies, no local battle construction.
- [x] Identify/implement one gate8 NotifyMessage, [game_info,1,[1,2],223], implicit PlayerAvatar.
- [x] Real client builds exact map and existing human CombatGame, LOGIN1 -> INITCOMBAT2.
- [x] Capture automatic voice report1800; stop before roster/NotifyStartHeroSelect1400.
- [x]156 tests pass, all148 historical tests unchanged; DB unchanged; cleanup/audit verified.

Two live attempts. No AI roster, hero selection, loading or continuous synchronization.
Full source/contract/state ownership and limits are in the
[7C-1 report](analysis/phase7c1-battle-bootstrap/REPORT.md).

## Phase 7C-2 roster and hero preparation: complete

- [x] Trace installed is_ai_fill=True/(5,5) core policy and synchronous online unpack.
- [x] Supply one existing human, four allied AI and five enemy ephemeral CombatMembers.
- [x] Preserve human references; use source global positions1..10 and required group_info.
- [x] Derive online aitrain SET availability91/87 without SQL ownership or bot accounts.
- [x] Reconstruct/test gate8 [hero_select_info,1400], BIN keys/strings, NORMAL1/NONE0.
- [x] Real client reaches SELECTHERO3 and original hero catalogue with ten members.
- [x] Capture original Captain America tile -> gate7 NotifyPlayerSelectHero1452 [human,1001,false].
- [x] Stop without ack, lock, loading or sync;169 tests,156 historical unchanged; DB/cleanup verified.

Four live attempts. Initial team UI dependency fixed with source-required group_info;
delayed SDK overlay handled through original UI. Production queue population policy
remains unknown; core AI fill and the live client contract are proven. See the
[7C-2 report](analysis/phase7c2-hero-select/REPORT.md).

## Phase 7C-3 selection period, accepted pick and confirmation capture: complete

- [x] Trace active source state order, timer units, member eligibility and AI timing.
- [x] Gate8 NotifyUpdatePeriod1402: WAITING1/0ms thenSELECT_HERO3/45000ms, active list10 BIN GUIDs.
- [x] Real selectable period/countdown and original Captain America1452[human,1001,false].
- [x] Validate session/human/roster/period/status/deadline/pool/bans/duplicates; temporary hero1001 only.
- [x] Gate8 NotifySelectHero1405 [EXT47(member),{select_hero1001,select_status1,hero_info{}},1405].
- [x] UI plus runtime1001/status1 proven, zero tracebacks,10-member roster and independent hall intact.
- [x] Original Lock Hero1453[human,1001,true] captured and understood, left unanswered.
- [x] Stop before1406,selection completion and225; no loading/map/spawn/synchronization implemented.
- [x]190 tests pass,169 historical tests/15 source files unchanged; DB/hash/cleanup/secret audit verified.

Two live combat attempts. AI picks deferred because they are not prerequisites
for the human confirmation request. Source/bytecode confirms true lock would
setCONFIRM2 and send1406; the UI's optimistic Unlock is not an authoritative lock.
See [7C-3 report](analysis/phase7c3-hero-confirm/REPORT.md).

## Phase 7C-4 selection completion and first loading boundary: complete

- [x] Validate original1453 and send exact EXT47/1406 with human1001/statusCONFIRM2.
- [x] Prove authoritative locked UI and runtime, independent of optimistic controls.
- [x] Deterministic benefitaihero/public pool, lane and duplicate-valid temporary AI picks.
- [x] Individual1405/1406 for all9 AI; all10 members confirmed without SQL changes.
- [x] All-confirmed -> FINAL_PREPARE4/full20s -> END5; source wire order225 then END1402.
- [x] Gate8 NotifyStartLoading225 [BIN map_name,BOOLfalse,INT1] accepted online.
- [x] Real LOADING4/game status3 and VS loading UI; first automatic gate7 opcode486/0 captured unanswered.
- [x] Stop before227 response,409,228,entities or synchronization; source limits documented.
- [x]202 tests pass,190 historical tests/16 sources unchanged; DB/hash/cleanup verified.

Two live attempts. Allied AI heroes1002/1004/1018/1013; enemy1001/1002/1004/1018/1013.
Actual final preparation20.213585s. First486 arrives33.832ms after225. Production
random scheduling/optional forge parity remains unclaimed. Local scene/resource
loading is client-owned; no authoritative map initialization or entities were sent.
See [7C-4 report](analysis/phase7c4-loading-boundary/REPORT.md).

## Phase 7C-5 loading progress/completion and next map boundary: not started

Start at captured486 [human_guid,0], audit/test progress and227 broadcast, then
trace online487 completion and the first required map-init dependency. Reconstruct
exact409 ordering before a separate bounded map-init attempt. Gameplay228,entities
and synchronization remain later work. See
[7C-5 readiness](analysis/phase7c4-loading-boundary/phase7c5_readiness.md).
