# Tower scaling, active checkpoint B

2026-10-22. Assignment1 authorizes implementation under master scope7.1. Native
checkpointA has owner-approved finite fixture criteria, not general live geometry.
This work is independent and proceeds sequentially. Production implementation is now present; see current revision below.

CONFIRMED by source_preflight.py: source timer uses truncation of
(total-start_salary-10000-combat_vx)/30000.0, no-op unless level increases;
monster branch precedes building branch and both caps are50. Empty boss collection
still emits NotifyMonsterLevelUp267. BuildingLevelUp iterates started building
spells, skips missing/dead casters, assigns base+level, caps overflow then continues
without attribute reinitialization. It yields before each fifth reinitialization:
first frame4updates, subsequent batches5. All22 pinned template lambda profiles
are derived for levels0..50 and reconcile with active MapUnitProto profiles.

CONFIRMED: modInitAttrByLambda -> ModUnitSetOrgValue(default notifyTrue, triggerFalse)
-> CombineModifyUnitMod -> NotifyCombineUnitMod261. Health/mana are not refilled
by this path. Map-unit level update occurs after salary and before tick-sync235;
combined261 flush is later that frame. Source preflight pins promoted/P4/base
source using the accepted K0 reader without executing recovered modules.

## Historical preflight question, resolved below

The initial preflight required coroutine scheduler confirmation before integration.
The base both/yield_mgr.py decompilation has an unconditional recursive call/return
before the timer dispatch. Treat that as a recovery artifact to inspect, not
executable behavior or proof that batching is absent. Source scope explicitly
requires yielding across frames. Locate the original timer call ordering and
check available repaired/bytecode data without running recovered code.

Next: scoped preservation strategy below; reconcile active map templates, then
implement timer, applied attributes,261/267, default-off flag and integration.
Run all51levels, cap/skip/death/batch boundaries, levelled soldier_enhance/rewards
and a new continuous golden. Existing accepted goldens remain unchanged.

## Historical preservation design, implemented below

The owner assignment authorizes scoped production changes. Two research-era byte
guards intentionally reject any changed pre-K0 production file: assignment
run_tests.verify and K0 test_historical_bytes_unchanged. Existing J2 production
pins also need explicit scoped successors. This is a guard-versioning issue,
not permission to remove assertions, mask hashes or suppress failures.

Proposed implementation: a new assignment manifest records original HEAD4109ce4
bytes, exact resulting hashes and per-file reasons for only B's changed modules.
The new assignment runner verifies every other tracked historical byte unchanged,
verifies original blobs through git show, and verifies current successor bytes
before/after the suite. Historical test sources/pins/goldens are untouched.
For K0's research-only byte guard, preserve and execute the original body against
a hash-verified ignored baseline snapshot, and add a separate successor assertion
against the actual current tree. Record this distinct environment explicitly in
the suite output. Never return historical hashes for current files.

The inherited behavioral tests still execute current production with the flag
off. The assignment successor runner must carry original test discovery,
owner-authorized historical replacements, clock cleanup, real DB integration
and exact historical golden checks; it must not call an older runner that writes
accepted records. Independent architecture scrutiny is needed before this guard
transition or protected production edits. If the reviewer finds it changes an
accepted test contract beyond the owner's assignment authorization, prepare the
specific test successor and request the owner's decision before using it.

## Historical timing and preservation continuation

CONFIRMED: timing_preflight.py reads normalized Python2bytecode as inert data.
Numeric yield's instruction318 jumps directly to606, bypassing the None branch's
return605. Timer dispatch is reachable; the decompiler artifact is resolved.
NewTimer schedules current_tick+1ms, and CoreGameUpdateFrame runs timers after
bullets and before buildings. Batch resumptions belong there, not after the
1000ms level phase. All22active MapUnitProto lambda/base-level profiles match
pinned templates. No recovered code executed.

PRESERVATION_REVIEW.md permits routine scoped successor plumbing under the owner
assignment, without another permission request. New assignment successors.py,
baseline_byte_guard.py and behavioral_runner.py implement it. The first attempted
runner setup failed on a bare run_tests import collision before test discovery;
log retained. Corrected successor-baseline-v2 ran1018/1017/N1, zero other failures,
errors or skips, before final added-path/symlink/metadata hardening. One original
K0 pure-byte test runs against an explicit verified historical snapshot; all
behavioral tests/goldens use current production. No current production changed.
Exact current guard implementation needs targeted review and fresh runner pass
before production edits. DB fingerprint matches entry and PostgreSQL stopped.

## Current implementation revision

Production now has default-off --tower-levels, constructor propagation for
single/shared worlds, shared clock level updates, source yielding batches,
applied attribute models and combined261, plus267 on the empty boss branch.
Changed existing modules and new tower_levels.py have exact original/blob/result
hashes in assignment production_successors.json. The immutable Git blob and its
checkout-filter representation are distinguished because Windows CRLF entry
hashes differ from stored LF blobs; neither current hashes nor assertions are
masked. README documents operation. No accepted test/golden/source/evidence edited.

Standalone tower suite:12run/12successful, no failures/errors/skips. It checks
22templates at51levels, first4then5frame batches, source cap/overflow quirks,
dead-before/dead-during-yield behavior, no refill,267->235->261 ordering and timer
resumption before combat. It also re-runs all six accepted J2 soldier_enhance
ratio scenarios with level10towers and source constant reward pools at every
level0..50. Paired flag propagation/mismatch refusal and teardown pass.

A new340second continuous golden with levelled towers is recorded and reproduced
in golden_tower_levels_v1.json. Historical golden files are unchanged. This is
integration evidence with stationary fixture heroes/natural HP, not a client run.
Independent FINAL_REVIEW.md found no scoped production defect and independently
passed12/12 targeted tests. First full run tower-implementation-v1 records
1031run/1028successful/N1 and two golden input-provenance errors. This failed
record is preserved. No golden output mismatch was established by that run.

## Current verification revision

Assignment-owned golden_successors.py validates original seal/helper/replay
hashes, unchanged original inputs and every changed/added input against the
explicit production successor map. Companion metadata contains actual current
hashes; only metadata paths are bound in the discovered historical tests.
Original simulation/encoding/assertions and expected seal bytes are unchanged.
Both original wave and continuous outputs match twice on current production;
continuous first-wave prefix also matches. Seven successor guard tests pass,
including rejection of an unapproved change and a removed input.
Latest full run tower-provenance-v2 is in progress. B remains open until this
run, targeted review closure, DB restoration, documentation and audit pass.

## Verified checkpoint closure, 2026-10-22

CONFIRMED: tests-tower-provenance-v2.json passes1034run/1033successful/N1 sole expected failure, zero failures/errors/skips/unexpected successes. Original983 behavioral tests and51 assignment checks all ran. Independent REVIEW_CLOSURE_v2.md accepts B1/B2 correction; no scoped production defect found. Original historical expected outputs remain byte-identical. database-tower-final.json equals entry fingerprints; retained PostgreSQL stopped again. No native/live device run repeated for B. Final audit result is in assignment secret_audit.json/package_manifest.json. B implementation and verification are complete within Assignment1; C/D/E and broader A geometry are still open.
