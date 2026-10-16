# Phase 7C-9: bounded collision and two-client replication complete

The exact installed ARM64 mapper now backs server-authoritative movement on the original PvE Easy map. Original clients live-prove free movement, terrain-edge deflection, a held wall stop, fountain exit/reentry, idle position suppression, bounded catch-up, two distinct human owners and bidirectional movement fanout. No broad combat systems were added.

## Evidence and scope

Native target: `com.netease.g104na.gb`, versionName3.23.0/versionCode164, resources3.23.1327, AArch64. SHA256 `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`. Both installed packages match. Headless Ghidra used the matching ARM64 mapped image at base0, read only. The open ARM32 program was excluded. Both devices' installed script.npk/res.npk match as well.

`native_oracle_validation.json`: 47 deterministic cases, 2670 positions, maximum sampled error0.0, with all42 actual static startup buildings loaded. This invokes the exact client's mapper in RUN_ENV_SERVER. It does not prove parity with an unavailable original dedicated-server binary or every possible path. Maps and derived obstacle masks are private, pinned by hashes in mapper_data.json. No guessed terrain rectangles are used.

## Accepted live results

| Attempt | Result |
|---|---|
| collision-02 |180000ms,375 real inputs,2700 snapshots under the then-current always-send policy. Free motion, terrain-edge deflection and40 held stationary moving snapshots at the map boundary. All168 root progress samples walkable; no receiver tracebacks.|
| fountain-03 |180000ms,270 inputs,135 snapshots after idle suppression. Exit, speed decay to36, return and renewed fountain boost. Final position residual0.371; no receiver tracebacks.|
| fidelity-04 |180000ms,161 inputs,59 snapshots. Two actual worker pauses skipped15 frames/1000ms each, total30 frames/2000ms. End frame2700, monotonic timestamps, final residual0.0477. No receiver tracebacks.|
| paired-08 |Two real guests aid/role2 and3, same map, human actors1/2 and units11/12, eight ephemeral AI. Captain1001 and IronMan1002,171/107 genuine owned inputs. Both original clients receive and render both humans moving. Primary180133ms, second135466ms before deliberate closure. Final residuals0.108/0.044; pong-age p95135ms on both. No drops or receiver tracebacks.|

After the second client closed, the first continued44635.5ms, producing35 position updates,402 pongs and45 clock syncs. Its own joystick moved unit11 again. Cross-unit rejection is covered by focused tests, not a forged live client packet. Full numerical evidence and hashes are in paired-08.json. Runtime samples are filtered to each active connection interval, excluding post-boundary stale pong ages.

Eight online attempts total: five passed their stated scope and three failed before movement evidence. Eight separate native probe launches include exploratory failures. attempts.json distinguishes every attempt and rejects two ineffective early pause experiments. The second effective pause's exact duration measurement included a gesture wait; the server's15 dropped frames remain directly recorded.

## Verified behavior and limits

Original intro buffs100044/100045 cause mapper layer0 ->3 at1s ->0 at7s. Release removes the layer key; it does not select flying layer2. Neither buff forbids movement. Live clients accept20 layer notifications; an attempted intro gesture produced no489, so layer3 steering is native-probe evidence only.

Actual PvE fountain trigger uses buff100025, not the commonly assumed100002. Entry/exit408 and speed261 are implemented narrowly, including refresh/damping and the speed soft cap. Exact native trigger-edge overlap geometry and original host timer scheduling remain unproven. The replacement uses source center/radius tests sampled by the15Hz loop.

Original opcode12 sends the first full snapshot, always while moving (including blocked movement), once on stop, then suppresses stopped snapshots even if position changes. Catch-up executes at most five recent steps, drops older movement time, advances logical clock and emits at most one overdue235. This scheduler is a documented development choice, not recovered host cadence.

Original NotifyManager sets use_udp only for NotifyPosToAllList. This implementation retains ordered compressed TCP for the bounded healthy two-client proof. Packet loss, reordering, UDP/KCP redundancy and production latency require a new transport gate. Visibility remains the earlier all-visible constructor behavior. Both humans are allies; this proves replication and rendering, not enemy fog/AOI parity.

## Validation and retention

314/314 tests pass:194 combat,101 dev gateway,19 real PostgreSQL tests. All252 historical cases and22 files remain byte-identical. All288 accepted tests still pass; three7C-8 files deliberately update scheduler/idle expectations. There are26 new focused tests across collision, replication and paired-match modules. No historical252 test was weakened.

The original account/player2, profile, timestamps and migrations are unchanged. A proper independent backend-created guest/player3 is the only added account/player; database now2/2. No transient movement/match/AI SQL rows were added. No reset occurred. Primary113 and secondary20 original document hashes, original configs, APK/OBB/native hashes and both guest credentials are restored/retained. Secondary91 original updater assets are retained. See cleanup.json, closure_integrity.json and secret_audit.json for final machine checks.

Recommended next milestone: Phase7D-1, dynamic building collision parity. Trace native building add/remove/update queries, compare collision before/after removal against the exact native oracle, and validate the change on both original clients without adding a damage engine. Static startup masks cannot follow destroyed buildings. Competitive visibility, packet-loss transport and external SendGameLoaded effects remain separate gates before dependent features.
