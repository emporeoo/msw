# Phase7C-9 review package

Read REPORT.md first, then collision_model.md, movement_fidelity.md and replication_model.md. changed_files.json is the exact changed/new publishable file inventory with hashes. Source and raw native/runtime material are private; public artifacts identify their provenance and numerical outcomes.

## Change map

New production modules: collision.py, mapper.py, mapper_data.json, fountain.py, replication.py, paired_match.py, paired_server.py. Movement/gameplay/frame-loop/gateway integrate collision, intro/fountain, idle12, bounded catch-up and pair fanout. Session/actor/roster/selection/loading/pregame/static-world/sync and hall login/player/match callbacks now carry a connection-specific owner. Legacy single-client defaults preserve earlier protocol behavior except intentional idle/scheduler policy changes. Exact filenames and hashes are in changed_files.json; no migrations, native binaries or raw assets are publishable.

## Evidence classification

CONFIRMED: exact matching ARM64 hashes/mapping; native binding/vtable targets; actual map bytes/checksums and static buildings;47 native cases/2670 exact positions; bytecode-correct idle12; intro layer releases; source100025 speed behavior; original two-client callback/ownership/loaded barriers; own main246, both units moving on both clients, peer disconnect isolation;314 passing tests and historical252 file hashes; restored device/retained DB state.

INFERRED: port equivalence outside sampled inputs; center-distance fountain predicate as replacement for the incompletely traced native gadget query;15Hz combined timers as a development host schedule. Small rendered residuals are tolerated by original reconciliation, not zero-error native prediction.

UNKNOWN/UNIMPLEMENTED: original dedicated server binary/scheduler, dynamic collision, layer2/arbitrary radii, live intro steering, native trigger boundary overlap, UDP/KCP loss/reordering/redundancy, authoritative enemy visibility and external SendGameLoaded effects. unresolved.md provides exact gates.

## Highest-risk areas and tests

| Area | Tests / direct evidence |
|---|---|
|Native mapping, masks, float32 and edge search|test_collision9 cases; native_oracle_validation47/2670; collision-02 live paths|
|Fountain/layer order and speed|test_collision layer cases; test_replication fountain; native layer probes; fountain-03 live entry/exit|
|Idle first/move/wall/stop and dropped-time235|test_replication7; updated7C-8 frame/movement/sync assertions; fidelity-04 two actual pauses|
|Identity, canonical two-human roster and cross owner|test_paired_match10; real aid/role2/3, own246 and171/107 live inputs|
|Fanout, delayed peer startup, loading race, queue overflow, disconnect|test_paired_match; paired-08 bidirectional observations and44.6s survivor interval|
|Retained persistence and stream isolation|101 existing dev +19 PostgreSQL tests; historical combat tests; database_integrity and closure artifacts|

All288 accepted tests pass.252 historical cases/22 files are unchanged. Three7C-8 files update explicit always-idle-send/unbounded-catch-up assumptions to the evidence-backed policy; they are listed in tests.json. No test was deleted to make314 pass. Tests do not claim live adversarial packet injection or WAN reliability.

## Timing and reviewer challenges

Check that32-node A* exhaustion, heap tie rules, LOS sampling, float32 casts and parent-tile correction match the listed addresses, especially outside the47 sampled cases. Confirm static masks cannot silently survive building destruction. Challenge the fountain native trigger edge approximation and combined timer phase before claiming broader fidelity.

Check every old hardcoded PlayerAvatar/member GUID was replaced only where ownership demands it. Challenge simultaneous conflicting hero selection and locked send backpressure before generalizing the one-pair coordinator. Loading requires actual487 from both; late227 cannot downgrade100. Peer initial/full snapshots wait until gameplay exists. Local sends and failures must not leak into another connection's state or close hall.

Challenge the accepted TCP boundary before any production/packet-loss claim. Verify all-visible245 masks and804 captures are not described as AOI. Re-open SendGameLoaded before dependent lifecycle work. Check runtime sample cutoffs: primary log contains post-boundary samples with stale pong ages, excluded from active metrics. The second client's unit11 cannot be compared to the primary's later final position.

## Reproduction and cleanup

Use .venv/Scripts/python.exe analysis/phase7c9-collision-replication/run_tests.py with retained project PostgreSQL running. Native comparison: verify_native.py with ignored private assets and oracle present. Public tests reject wrong asset hashes; proprietary data is intentionally not in Git. Live commands and required private assets are described in server/combat_gateway/README.md. A new run needs fresh backups, observers, two independent device credentials and current proof epoch handling.

Eight online attempts are accounted for in attempts.json, including selection timeout, a proof-helper epoch bug and privacy-covered Accept failure. There were eight separate native probe launches. The second emulator initially failed under Vulkan; matching the working DirectX renderer and enabling its standard root ADB access resolved setup without cloning credentials or changing the primary emulator.

Original account/player2 is unchanged; new account/player3 came from the real backend guest flow. Both credentials and DB data are retained. Primary113/secondary20 original documents and both packages/configs are restored; secondary91 original updater assets are retained. Final cleanup and secret-audit machine records must pass before delivery. The new emulator is retained for future independent-client work; the game processes, local gateways and project database are stopped.
