# Owner scope proposal: bounded fixture visibility, v1

2026-10-20. **PROPOSED ONLY. No owner approval recorded.**
Finding: `SIGHT_FINDINGS_2026-10-20.md`. Evidence: `sight-evidence-final-2.json`.
No frozen file is changed by this proposal. Approval would require a new owner-decision
addendum, preserving the original contracts and evidence.

## Decision requested

Approve the following four bounded clarifications together, or retain the current
STOP and defer 7J-0. This proposal does not request permission to begin Stage B/C or
to run a device probe. It requests a concrete scope boundary for the remaining gate.

### S1: Define the exact observable target

Frozen B1 says: "The server mover reproduces Stage A per-frame positions and the record
sequence exactly ... for every in-scope case." A1 preserves all native records; §4
lists WALK/STOP; §3 defers full AOI/sight. Those statements do not clearly distinguish
native allocator residue from behavior exposed by the recovered sender.

**Proposed binding clarification:**

> B1 retains all 11 captured cases and tolerance zero. Compare every recorded mover
> position, including float32 x/y/z/o and presence after removal, unchanged. For each
> player faction, compare the complete ordered sequence of source-visible records,
> including AOI, observer snapshots and visibility-entry WALK/STOP. Require exact id,
> type, speed/flag and every raw float32 coordinate used by that record's source packing,
> as well as exact packed integers. Do not compare only faction 2 or only the mover.
> Preserve all original raw records. Unused AOI/STOP path fields remain diagnostic
> native pool data, not production emulation requirements. Verify that all ordinary
> neutral records are discarded before transmission; emit no neutral notification.

For this oracle the target is all 54 player-faction records plus the exact discard of
13 neutral faction-list records. This is not acceptance of the existing projection
as a predictive model. It excludes no case, recipient, AOI record, observer record or
source-used coordinate and invents no tolerance. It explicitly clarifies the raw-field
boundary; it must not be represented as approval already present in the frozen text.
B2 still independently checks complete opcode-6 frame bytes.

### S2: Allow only the necessary fixture visibility subset

**Proposed production-scope boundary, contingent on later Stage B approval:**

> Allow per-unit previous/current faction masks, own-faction retention, visibility
> entry/leave and current-state movement refresh for the single scripted 4039 fixture
> and one stationary, registered observer used by this proof. The observer may produce
> an idle STOP to the opposite faction on visibility entry; this is not a command to
> the human rocker path. Route via the existing journal and recipient cursors.
> Restrict eligibility to source-proven conditions for the bounded clear-ground setup.
> Unsupported sight conditions fail closed. No global sight service or default-gameplay
> behavior changes are authorized.

The exact entry operation is AOI-enter followed by a current-position WALK while
moving, or STOP while idle. A leave sends AOI-leave; ordinary movement is suppressed
for unseen factions. Stable own visibility and cleanup on death/OVER/teardown remain
required. A second scheduler, packet spoofing and human-path changes remain forbidden.

Before requesting Stage B authorization, an analysis-only candidate must derive the
eligibility conditions from source/native semantics and pinned map data, and match
S1 completely. A visibility certificate must express verifiable map/range/state
conditions, not case names, coordinates copied into branches, frame-number triggers,
record lookup tables or masks copied from expected output. A Euclidean radius test
alone is not established by the current evidence. If this proof needs the general
height/grass/fog/AOI rasterizer, STOP and return to the owner.

Full AOI/sight remains deferred: arbitrary viewers/targets, moving observers, grass,
fog rendering, general occlusion/height queries, sight spots/sharing/true sight,
arbitrary entry/exit geometry and general `IsInSightOfByFaction` behavior. Source fade
retention is relevant to a leave; this capture has no measured post-entry exit, so
general fade/leave parity cannot be claimed from it. Unsupported live changes in this
fixture's visibility assumptions must stop the scripted proof, not broadcast anyway.

**Configuration boundary:** keep the frozen native oracle's 200/400/800 ms profile
as the explicitly labeled laboratory reference for replay. Do not overwrite it with
the recovered server's 100/100/350 ms settings. The original-client fixture proof may
use the measured laboratory profile as a disclosed staged mechanism. This does not
claim original server configuration parity. Supporting the other profile requires
separate evidence; the static prediction is not an accepted native oracle.

This authorizes no general runtime configuration framework and changes nothing when
no fixture is commanded. Existing goldens, seals, tests and pins remain protected.

### S3: Preserve source/native list order

Frozen §4 Emit says "records in GUID order." C8 frame 0 returns observer 900002 before
mover 900001 to faction 2, and recovered source retains that order.

**Proposed narrow supersession:**

> Preserve source/native emission order within each faction's complete record list.
> Do not globally sort records by GUID. Preserve AOI-enter before its movement refresh.

This corrects a concrete contract contradiction rather than changing oracle data.
The original §4 text and its hash stay preserved in every historical record.

### S4: Keep the authorization gates separate

Approval of S1-S3 would resolve the scope ambiguity only. It does not assert that an
eligibility model exists or that B1/B2/B3/B4 have passed. The next deliverable would be
analysis-only complete S1 replay with explicit limitations and preservation checks.
Stage B and Stage C still require the owner's separate authorization. A new device
probe, if needed, must be proposed with a precise question and reversible procedure,
and must receive permission before execution.

## Minimum original-client proof this enables

Existing source-backed creation registers the fixture. Its faction-1 recipient must
receive the correct visibility state, the entry current-state WALK if entry occurs
mid-path, both later waypoint WALKs and the final STOP. AOI-enter alone leaves the
client in a stationary movement state; it cannot replace the WALK refresh. The default
oracle provides a 3.2-second entry-to-STOP window across the remaining segments, but
visible rendering, ten intermediate client positions and receiver health remain unproven
until the separately authorized original-client run.

No ordinary far-faction broadcast is necessary. No minion AI, wave, attack, forced
teleport, new human movement behavior or complete AOI engine is needed for that proof.

The recovered explicit-entitlement path (SetInSightFaction / NotifyUnitSight 143)
is a possible different scoped experiment, not a shortcut approved here. Choosing
injected entitlement masks instead of calculating native eligibility changes B1's
input boundary. That would require a different explicit owner proposal and evidence;
it cannot be called complete end-to-end reproduction of these captured cases.

## Recommendation and fallback

**Recommend S1-S4:** preserve all meaningful captured behavior and exactness while
limiting the new behavior to the fixture proof. Keep the general sight engine deferred.
Do not start production work until the bounded eligibility/replay gate actually passes.

If the owner does not accept that boundary, retain B1 as unresolved and defer 7J-0.
Do not reduce the gate to the four formerly exact cases, omit C8-far, ignore AOI,
sort away the ordering discrepancy, or relabel supplied visibility masks as native sight.

**Status: READY FOR OWNER SCOPE DECISION. No approval, full parity or Stage B readiness claimed.**
