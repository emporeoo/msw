# Phase 7D-1: bounded dynamic building collision complete

Completed2026-10-16. F1 is fixed and live-rechecked, F3 is widened without tolerance,
matching ARM64 add/remove/replace is reconstructed, and one/two real humans pass
present -> removed -> restored movement. No broad combat or real building-destruction
gameplay was added. This milestone uses the prompt's permitted dev mapper
transition on building 27 / unit 4054, which is `BUILDING_BASE` (sub_type 61), the
faction-1 base. It is a **mechanism proof** only: ordinary gameplay is not proven to
remove this footprint, and recovered Python source indicates tower/base release does
not call RemoveBuilding (corrected after [independent review](OPUS_REVIEW.md); see
[closure](CLOSURE.md)).

## Implementation and native proof

The owner now supplies its current authoritative layer coordinates to its peer.
AI layer packets remain local, single-client behavior is preserved, idle12 remains
suppressed and early movement stays enabled. Live human12 moved2140 ms after228;
its7000 ms tile packet used its moved point. No duplicate AI or stale spawn teleport.
See [F1 evidence](f1_peer_layer_fix.md).

The exact installed ARM64 library hash is
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Both devices were freshly checked. Ghidra analysis was read-only and ARM32 excluded.
AddBuilding0xa129b4 ->0xa26330 ->0xa37580 and RemoveBuilding0xa1454c ->0xa26340
->0xa6fc20 reach shape registration/removal. Constructor/destructor0xa367bc/0xa36aac
and InitUnitTrace0xa17d40 ->0xa28e7c establish the bounded mutation boundary.
SetDisableQuery0xa6afa4 changes unit query flag0x200 and does not remove these shapes.
See [native/source contract](building_obstacle_contract.md).

| Differential | Coverage | Result |
|---|---|---|
| Expanded movement |438 cases,26,640 positions; factions1/2, speeds36/34.5/56.6, turns, release/re-press, blocked starts, layers|exact0, tolerance0|
| Mutation movement |168 recorded cases (120 distinct native setups),10,800 positions; eight approaches, present/removed/restored/mid-run change|exact0, tolerance0|
| Isolated shapes |42 actual placements,13,336,428 cells, both factions/layers|all removals restore base; union equals accepted masks|
| Replace/overlap/doors |6 states,1,905,204 cells|zero mismatches|

The initial22 expanded-oracle failures were traced and fixed, including short parent
search behavior, tiny waypoint consumption and matching ARM64 float trig rounding.
No fixtures or tolerances were weakened. The previous47/2670 proof still matches
exactly and its accepted output is unchanged. Branch counts are in
[oracle expansion](native_oracle_expansion.md).

Mutation-oracle coverage is narrower than its headline. The 48 `present` and 48
`restored` cases are natively identical setups (both run RemoveBuilding(27) then
AddBuilding before movement), so the 168 recorded cases are 120 distinct setups:
48 re-added, 48 removed and 24 mid-run. The 24 mid-run cases use building 27 only,
layer 0, fixed frames 20/45, and explicitly call `InitUnitTrace` after each mutation.
Mutation without an explicit trace reset remains unproven.

The new registry overlays immutable terrain with counted native-derived footprints.
Add/remove/replace touches only affected cells under one world-shared lock. Removal
preserves terrain and overlapping obstacles. Revision changes invalidate cached
steering before the next substep. Unknown placements fail closed. Door43/class12
passes faction1 and door44/class13 passes faction2. All42 current shapes are circles;
radius2/factions1-2/layers0-3 are the supported catalog. Runtime state stays in memory.
The registry is process-scoped, not match-scoped: the analysis runner creates one
dynamic registry per process, and each accepted run served one match per process, so
cross-match leakage is not exercised. A fresh per-match registry is required before
any non-analysis or reusable server wiring.
See [model](dynamic_collision_model.md) and [architecture](architecture.md).

## Live acceptance

Eight online attempts: three accepted proofs, one rejected restore, one partial
crossing and three rejected setups. All are recorded in [attempts.json](attempts.json).
The accepted proofs are f1-pair-02, dynamic-one-05 and dynamic-pair-08.

Building 27 / unit 4054 is `BUILDING_BASE` (sub_type 61), the faction-1 base, not a
tower. At (-384.4,-384.4), radius 32, it blocks before removal.
Explicit native/server RemoveBuilding opens it and original joystick input crosses
the full native cell footprint. AddBuilding restores blocking. Both clients agree
on world revisions42/43/44 and native obstacle true/false/true. Planned original tile
repositions are excluded from traversal. Normal death/damage was not simulated.
This proves the native/server mapper mechanism on a state ordinary play is not shown
to produce: base death ends the match, and its source release path does not remove
the footprint. The live restore check is a single `IsObstacle2` point at the centre;
full-footprint equality after AddBuilding rests on the native oracle.

| Proof/player | Present native residual | Removed | Restored |
|---|---:|---:|---:|
| One human11 |0.054688|0.034729|0.054688|
| Paired human11 |0.054688|0.034760|0.096930|
| Paired human12 |0.066639|0.085358|0.066639|

Units are world-distance server/native differences at stopped samples. Rendered
own and peer residuals are also below0.097. Both humans render and receive each
other's movement. Ownership is isolated. No receiver tracebacks/control errors or
repeated snap-back are observed. This is bounded sample/progress evidence, not an
exhaustive per-render-frame reset count. After peer closure, the survivor continues
with new input,11 positions,60 pongs and7 clocks while collision remains restored.
The peer closed after both intro deadlines. If a peer disconnects before the 1 s or
7 s intro layer deadline, the survivor may not receive that peer unit's later layer
transition (N1). F1 remains correct for peers that stay connected; an expected-failure
test demonstrates the boundary.
See [movement](movement_after_mutation.md), [two-client proof](two_client_dynamic_collision.md)
and [message order](message_order.json).

## Regression, integrity and closure

Closure rerun: 332 tests run, 331 pass plus 1 intentional expected failure:
212 combat (including the review's N1 expected-failure test), 101 dev gateway and
19 real PostgreSQL. Seventeen focused tests were added by the implementation and one
expected-failure regression by the review. All29 accepted test source files for314
cases remain byte-identical; all22 historical files for252 cases remain
byte-identical. No skips, failures, errors or unexpected successes.
Exact source-hash guards run in the full-suite helper. See [tests.json](tests.json).

Before/after PostgreSQL snapshots retain exactly two accounts/two players, unchanged
profiles, creation/update timestamps and migrations. No reset or runtime match SQL.
Both independent guest credentials remain intact. Fresh cleanup verifies113 primary
and111 secondary original document hashes plus config/package/native hashes.
Temporary overlays and this session's generated files are removed; preexisting
engine.xml is retained. Both clients/task helpers/project PostgreSQL are stopped,
nine TCP/UDP binds are free, secondary VM is stopped and primary VM remains running.
Accepted7C-9 backups were not overwritten. Raw/native/capture evidence stays ignored.
See [DB integrity](db_integrity.json), [cleanup](cleanup.json),
[secret audit](secret_audit.json) and [file inventory](changed_files.json).

## Evidence limits and exact stop boundary

CONFIRMED: exact client ARM64 native differentials, actual placement footprints,
overlap/faction/layer masks, explicit trace-reset mutation, F1 owner fanout, original
one/two-human joystick crossing/restoration and bounded healthy TCP reconciliation.

INFERRED: portability beyond sampled headings/states, and the existing fountain-edge
geometry/host timer phase. The declared15Hz replacement schedule is not original-host
timing proof. No repeated snap-back is a bounded observed conclusion.

UNKNOWN: whether any catalogued tower/base/static footprint is ever removed in
ordinary play (the only recovered Python RemoveBuilding call is gated to subtypes
68/35/74/73, none in the catalog; native-only callers are not cross-referenced),
mutation without explicit InitUnitTrace, cross-match registry lifetime, original
dedicated server, automatic native global trace invalidation, arbitrary geometry/radii,
WAN/loss transport and enemy fog/AOI. Standard CLI still loads static assets; the
analysis dev runner explicitly wires the shared dynamic model. No binary patch.

The highest-risk assumption for future work is equating visual death or query-disable
with obstacle removal. Do not do that. F2 socket-send locking remains before
WAN/backpressure/>2 clients; F4 duplicate picks before general matchmaking; UDP/KCP
lost-stop before transport changes. SendGameLoaded external callback remains absent.
See [remaining boundaries](unresolved.md).

Stop here, before damage or lifecycle expansion. 7D-2 must not assume "tower death ->
RemoveBuilding". It first cross-references all native callers of the remove path and
building destructor beyond the Python binding, then determines whether any catalogued
tower/base/static footprint is removed in normal play. If none is, it records that
those footprints persist after death/release. Only if dynamic removal is still needed
does it trace an actually removable runtime subtype (summon door 68, summon building
35 or map cure 73) through spawn, AddBuilding, lifetime, release, RemoveBuilding and
any native InitUnitTrace/path reset, still without damage.
See [7D-2 readiness](phase7d2_readiness.md), [review package](REVIEW_PACKAGE.md) and
[closure](CLOSURE.md).
