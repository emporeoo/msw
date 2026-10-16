# Phase 7D-1 review package

Bounded milestone complete. Start with [REPORT](REPORT.md), then inspect production
changes, exact native result JSON and accepted live summaries. No damage engine or
original destruction lifecycle is claimed.

## Files and behavior

- `gameplay_start.py`: skip locally fabricated peer-human intro tile positions.
- `paired_match.py`: fan out only the owner's NotifySetParentTile, keeping AI local.
- `collision.py`: three native precision/correction fixes; grid revision and shared
  lock support; clear cached steering on mutation before movement.
- New `dynamic_obstacles.py` and `dynamic_mapper_data.json`: hash-pinned radius2
  placement catalog, immutable bases, counted overlap and atomic add/remove/replace.
- `paired_server.py`: allow a fresh private7D-1 evidence root as well as7C-9.
- Three new test files,17 focused cases. Existing29 accepted files unchanged.
- This phase folder contains native/source provenance, generators/verifiers,
  analysis-only dev runner/observer/control/input helpers, all six checkpoints,
  eight-attempt summaries, DB/cleanup/audit evidence and reviewer-facing notes.
- HANDOFF, ROADMAP and combat README point to this completed bounded milestone.
  [changed_files.json](changed_files.json) is the complete hash inventory.

## Native provenance and results

Installed arm64-v8a version3.23.0/code164 hash:
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Read-only Ghidra AARCH64 mapped image hash:
cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c.
Fresh device hashes match; ARM32 excluded. Exact addresses and source/bytecode
provenance are indexed in arm64_dynamic_obstacle_target.json, source_evidence.json
and bytecode_audit.json. Recovered source was inspected, not executed.

438 cases/26,640 movement points and168 recorded mutation cases/10,800 points match
exactly, zero tolerance. The 168 mutation cases are 120 distinct native setups: the
48 present/restored pairs are natively identical, and the 24 mid-run cases (building
27, layer 0, frames 20/45) all call InitUnitTrace explicitly. Mutation without an
explicit trace reset remains unproven.42 isolated shapes/13,336,428 cells compose the accepted masks;
6 replacement/overlap/door states/1,905,204 cells match exactly. Initial22 oracle
failures were fixed by tracing, not hidden. Prior47/2670 output is unchanged.

F1 early peer movement passes with current coordinates at the7s transition,
20 unique layer packets per client and no duplicate AI. One05 and pair08 cross
the full removed footprint and block after restore. Both native states and shared
revisions agree. The obstacle is building 27 / unit 4054, `BUILDING_BASE` sub_type 61
(the faction-1 base), so this is a mechanism proof on a footprint ordinary gameplay is
not proven to remove. Maximum stopped own/peer residual0.096931 world units. Ownership,
peer rendering and survivor movement after closure pass. See accepted JSON files
and message_order.json; raw captures remain private.

## Model and deliberate deviations

The port stores counted exact cell footprints for known placements instead of
reimplementing arbitrary native circle/OBB rasterization. It is radius2 and map-data
specific. Replacement is remove/add atomically under the match grid lock. Terrain
and overlapping shapes survive removal. Revision checks invalidate cached traces.

Native mutation comparisons explicitly call InitUnitTrace. Automatic native global
trace invalidation is not established. The replacement conservatively resets each
mapper lazily before its next substep. It does not rebuild every mask each frame.

Live mutation uses private dev commands plus original native RemoveBuilding/
AddBuilding and a visibility change. The native binding needs byte-string keys.
A native obstacle assertion rejects incorrect restore, as seen in rejected one03.
Original NotifySetParentTile provides explicit test positioning, excluded from
movement counts. Every moving segment uses genuine original joystick489.
The standard server CLI remains static; the analysis runner opts into one shared
DynamicMapperAssets per process. Accepted runs served one match per process, so
cross-match leakage is not exercised; a fresh per-match registry is required before
non-analysis or reusable server wiring. No new gameplay opcode, SQL obstacle persistence or binary patch.

CONFIRMED: scoped native mutation/movement, faction/layer/overlap rules, F1 and
bounded one/two-client before/after coherence. INFERRED: generalization beyond
sampled states and existing fountain/timer details. UNKNOWN: ordinary destruction
timing/replication, original dedicated server, arbitrary shapes/radii, loss/WAN,
enemy visibility and native automatic global trace invalidation.

## Risks, tests and reviewer challenges

The largest risk is confusing visual/query state with actual obstacle state.
Recovered Python source indicates tower/base release does not call RemoveBuilding;
its only call is gated to subtypes 68/35/74/73. Challenge the native boundary, exact
object identity and source subtype before adding gameplay.

The10 dynamic tests cover add/remove/restore/idempotence, counted overlap, terrain
retention, faction doors/layers, atomic verified replacement/fail-before-mutation,
cached trace invalidation, restoration around a player, shared state/disconnect,
no SQL/profile writes and exact startup bytes with private assets. Three F1 tests
cover early moved/stopped peers, idle12 and deadline order/no duplicate AI. Four
precision tests cover newly traced numeric/correction boundaries. The review added
`test_phase7d1_review.py`, one expected failure for the early-disconnect F1 boundary.
Closure rerun: 332 run, 331 pass plus that 1 expected failure, including 19 real
PostgreSQL cases; no skips. Historical314/252 fixtures unchanged.

Questions to challenge:

1. Does each claimed destruction event actually remove a native building shape?
2. Are both server connections using the identical match registry and lock?
3. Can removing one overlapping identity accidentally clear terrain/another shape?
4. Is a native trace reset included when comparing changed worlds?
5. Are crossing paths separated from planned relocation packets, and do they exit
   the complete cell footprint rather than merely enter its first cells?
6. Do both clients render the peer at the peer owner's authoritative stopped point?
7. Are bounded samples being oversold as per-frame/WAN/stress/dedicated-server proof?

F2 remains before WAN/backpressure/>2 clients: lock held during socket sends.
F4 remains before arbitrary simultaneous selection: duplicate-hero reservation.
UDP/KCP lost-stop remains before transport changes. SendGameLoaded external callback,
authoritative fog/AOI, general multi-match and reconnect remain unresolved. A peer
that disconnects before the 1 s/7 s intro deadline may leave the survivor without that
peer unit's later layer transition (N1); fix before reconnect or early-disconnect
correctness claims.

DB2/2 and all profile/timestamp/migration values are unchanged. Both guests and
224 original document hashes/configs/packages are restored. Services stop and all
nine bind checks pass; ignored private evidence and older backups are preserved.
The final secret audit scans publishable files against both guests, DB secrets,
SDK values, device identities and session codes decoded from complete nested captures.

Exact next task (re-scoped by review): cross-reference all native callers of the
remove path/destructor, settle whether any catalogued tower/base/static footprint is
removed in normal play, and record persistence if none is. Only then, if still needed,
trace an actually removable runtime subtype (68/35/73) through spawn, AddBuilding,
release, RemoveBuilding and any InitUnitTrace, without damage. Do not assume "tower
death -> RemoveBuilding". See phase7d2_readiness.md and CLOSURE.md.
