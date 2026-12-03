# Independent checkpoint B implementation review

2026-10-22. Separate reviewer agent, independent of the implementation. Scope:
7J-3 tower scaling and its preservation plumbing. Only this file is written.

**Verdict: SOUND WITH REQUIRED VERIFICATION/PRESERVATION FIXES.** No scoped
production behavior defect was found. The standalone B suite passes, but the
first production full suite has two historical golden provenance errors and
does **not** pass. B is not complete until those gates and closure checks pass.
This review grants no geometry approval or whole-assignment completion.

## Required findings

**B1, CONFIRMED, P1: historical golden input guards have not been carried forward.**
`tests-tower-implementation-v1.json` records **1,031 run / 1,028 successful /
N1 expected failure / 2 errors**, zero failures/skips/unexpected successes.
The errors are:

- `test_wave_engagements.NaturalEngagementTests.test_seal_replays_twice_byte_identically`:
  J1 golden_wave.py:88 rejects changed production-input hashes.
- `test_continuous_goldens.ContinuousGoldenTests.test_two_replays_match_seal_and_first_wave_prefix`:
  J2 golden_continuous.py:123 rejects changed production-input hashes.

Both stop before current output is compared with historical seals. Thus no
behavioral mismatch has been established, and historical replay neutrality has
not yet been established either. Do not suppress these errors or count the run
as passing.

Minimal correction: add assignment-owned companion replay metadata containing
the **actual current input hashes**, the original replay/seal hashes and the
explicit authorized successor delta. Validate every unchanged input against its
original digest and every changed/added input against the scoped successor map.
Then bind only J1's replay-metadata path and J2's replay-path component to the
companions, retaining the original expected seal bytes/paths and original
`inputs()`, simulation, encoding and test bodies. Keep helpers isolated to their
correct imported instances. Never return old hashes for new inputs.

This provenance-only successor is within the existing implementation authority
when expected behavioral bytes remain unchanged. If output differs, that is a
real open regression or a concrete owner-approved behavioral successor question;
do not rewrite the accepted seal. Run both accepted two-replay checks on current
production, then the latest full runner under a fresh label.

**B2, CONFIRMED, P3: reconcile current-state documentation.** REPORT.md still
describes active-template reconciliation and scheduler ordering as unfinished,
says no production changed in an unmarked section, and says the full run is
running. Label those paragraphs as historical or rewrite the current summary.
Keep the failed full record, exact pending gates, reviewed guard design and
current implementation truth explicit. Update unresolved/current canonical
documents and the publication audit before declaring this checkpoint handled.

## Independently verified implementation

- Ran `test_tower_levels.py`: **12 run / 12 successful** in 15.452 s, no failure,
  error, skip or expected/unexpected success. It reproduces both source/timing
  preflights and the new opt-in golden. No full suite was run by this reviewer.
- Read the pinned recovered source as text, never as executable game code.
  Source UpdateFrame_UnitLevel supports truncating time arithmetic, increasing
  levels only, monster-before-building order and cap 50. Empty boss iteration
  still emits 267. The active 22 building profiles/base levels reconcile; every
  template is checked through levels 0..50.
- BuildingLevelUp's exact quirks are preserved: skip missing/dead casters at
  iteration, assign level before yield, clamp overflow then skip reinitialization,
  yield before every fifth reinitialization. Initial batch is 4 then batches of
  5. The held caster can die during the yield; reinitialization/queue behavior
  follows source, while the combined flush excludes a dead building.
- Numeric yield branch 318->606 bypasses the None-return artifact in inert
  Python 2 bytecode; the 1 ms continuation resumes at timer phase before building
  combat. TowerLevels shares match time/lock and closes pending generators.
  The sorted integer-GUID traversal is appropriate for the current 21..42
  registration domain with distinct final CPython 2 dictionary slots; this is
  not a generic original dictionary-order implementation.
- Reinitialization sets AttrMod.org without refill, preserves applied modifiers
  and queues the existing combined 261. TowerRow reads applied values, so the
  increasing AD reaches real damage calculations, rather than being only a
  notification. The current armor/resist lambdas are constant; existing cached
  target armor is therefore not a B scaling defect.
- Salary precedes level update and 267, then sync 235 and the frame's combined
  261. Pending level batches resume before building combat in both wave and
  non-wave frame paths. No additional authoritative clock/HP store was added.
- Default-off configuration propagates through CLI, hall/world construction,
  single/shared CombatDamage and objective creation. A paired peer flag mismatch
  is refused. The flag is restricted to movement-stage gateway operation.
- Tests cover no-refill/cap/overflow/death/batch boundaries, all six accepted
  soldier_enhance ratio scenarios with level-10 towers, source constant tower
  reward pools at every level 0..50, paired configuration and teardown.
- The new 340-second continuous opt-in golden is reproducible with stationary
  fixture heroes/natural HP and no client. It supplements rather than replaces
  historical golden replay. No original-client receipt proof is claimed. Scope
  section 7.1's notification preflight is source/data evidence here, not a new
  mandatory live-client gate invented by this review.

## Preservation assessment

Current `run_tests.verify()` passes at owner baseline
4109ce4871a79ea416a215f3eb068b509876b126 with the explicit eight existing-file
successors and one added module. Accepted historical test/tool sources remain
hash-guarded. Previous snapshot alias and discovery-completeness fixes are
present. Current behavior uses real current production; only K0's original pure
byte body uses the declared verified baseline snapshot.

The Windows representation repair is legitimate: original_blob_sha256 verifies
immutable `git show` bytes; original_sha256 verifies the exact entry representation,
using `git cat-file --filters` only when the blob digest differs. Resulting hashes
always hash actual current files. Baseline snapshot recovery similarly verifies
the required digest after blob/filter materialization. No sha shim or accepted
assertion change is introduced.

## Closure gate

Close B1/B2, rerun affected checks and the latest full suite with N1 as the sole
expected failure, then retain final source/production/tool hashes, unchanged
historical seals, retained DB before/after fingerprint and restored stopped state,
and a fresh secret/publication audit. The parent owns those operations. A small
review addendum can record their outcomes without rewriting this failed-run
history. No extra geometry investigation is required for this independent B work.

No DB/device/gateway/native operation, recovered-code execution, accepted file
edit or Git mutation was performed by this reviewer. All geometry and later
ability/roster checkpoints remain outside this verdict.
