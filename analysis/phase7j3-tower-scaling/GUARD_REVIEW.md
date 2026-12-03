# Independent preservation plumbing review

2026-10-22. Scope: assignment successor guard/runner before B production changes.
Only this file is written. No DB, device, full suite or production edit performed.

**Verdict: ARCHITECTURE SOUND, SMALL GUARD FIXES REQUIRED BEFORE RELYING ON IT.**
The implementation follows PRESERVATION_REVIEW.md's two-context design without
a sha shim. Existing owner authority covers this scoped transition; no new owner
test-contract decision is needed for the fixes below. No B behavior is approved.

## Required fixes

**G1, CONFIRMED, P2: enforce added-file presence against the manifest.**
`successors.current()` returns an empty mapping immediately when no manifest
exists and only verifies added entries when listed. `run_tests.verify()` walks
assignment-entry tracked files, so an existing unmanifested
`server/combat_gateway/tower_levels.py` is invisible to its byte guard. The same
hole applies if a manifest exists but omits that added path. Before returning,
require every existing B_ADDED production file to have an explicit added record
and matching current hash. Reject unexpected new production files in the scoped
component instead of treating their absence from the baseline as permission.
Add negative tests for no-manifest and omitted-added cases, and a positive mocked
added-path case with wrong-result-hash rejection.

**G2, CONFIRMED, P2: enforce the promised snapshot alias restriction.**
`baseline_byte_guard.prepare()` rejects a symlink/junction only at the snapshot
root, then resolves each child path before inspecting it. Its containment check
rejects an external redirect, but an internal symlink/junction can pass. Check
each existing component and final target for symlink/junction before resolving
or reading/writing; reject aliases rather than following them. Keep the existing
resolved-containment and exact digest checks. This is a requirement of the
reviewed snapshot environment, not a claim that a present snapshot is corrupted.
Verify rejection with isolated mocked paths; do not mutate preserved evidence.

**G3, CONFIRMED, P2: make complete discovery a passing condition.**
`behavioral_runner.py` records `coverage_complete=result.testsRun == count`, but
does not include that equality in `passed`. Require it. Also record/assert the
assignment tooling suite count against tools actually run. Preserve the exact
baseline byte test ID and its wrapper/context relationship in the record so a
missing original body cannot be mistaken for a passing current-tree check.

## Verified design and retained guarantees

- Ran `test_successors.py`: **3 run / 3 successful**, zero failures/errors,
  skips or expected/unexpected successes. These presently cover actual scope,
  rejecting a test-source successor and rejecting an incorrect original hash;
  they do not yet exercise valid/wrong resulting or added successors.
- Called current `run_tests.verify()` read-only: PASS at owner baseline
  `4109ce4871a79ea416a215f3eb068b509876b126`. No production manifest or changed
  production is present. This does not prove the future successor path works.
- Compared behavioral_runner.py against the pinned J2 source. The recorded
  original hash matches. `using_preflight`, `with_path`, `eq1_golden` and
  `i2_golden` have identical ASTs. Full diff inspection confirms original test
  discovery, approved replacements, read guard, per-test clock cleanup, DB
  integration and historical golden replay remain; changes are output location,
  assignment-entry verification and explicit successor-aware pin comparisons.
  No older runner main is invoked.
- `successors.current()` freezes concrete B paths, restricts added tower_levels.py,
  verifies baseline bytes through entry inventory plus Git show, and hashes actual
  current successors normally. Test/evidence paths are excluded from the allowlist.
  `inherited_layer()` retains each J2 manifest's original production relationship
  and operational-document original commit while overlaying the same current
  B hashes into the inherited verification chain. It does not return historical
  digests for changed current files.
- K0's accepted test source/body stays unchanged. Only its pure byte test executes
  in the isolated subprocess; all other tooling and behavioral suites use current
  production. Copying a current file into the snapshot only when its digest
  exactly equals the historical expected digest is valid; Git show handles the
  others, and all snapshot bytes are checked. Reuse of a verified cached snapshot
  is acceptable once alias checks are complete.
- run_tests.py checks current byte successors and accepted test/tool hashes before
  and after, and records snapshot/source/manifest context separately. audit.py
  uses the same successor map for drift checks and scans modified production
  bytes alongside assignment evidence, preserving secret/ignore/index checks.

## Minimal completion and continuation

Apply G1-G3, extend the narrow negative tests and run the fresh latest full runner
as already planned. Record resulting runner/guard/test hashes. The earlier
successor-baseline-v2 **1,018/1,017/N1** result predates subsequent hardening and
must remain labelled as that earlier implementation. Do not claim a final guard
pass from it.

Before the first production-changing B run, create the explicit manifest and
exercise the successor path, including original-commit checks in the nested J2
chain. Confirm any unauthorized production/test mutation fails without a manifest
entry. Preserve N1 as sole expected failure, byte-identical historical goldens,
empty index and retained database integrity. Independent B behavior tests and an
opt-in successor golden still need to be added with implementation.

For clarity, replace the output's inherited `head_adapter` wording that describes
only a HEAD adjustment: the new runner also uses scoped production successors
and an explicit baseline byte-test environment. This is reporting maintenance,
not another acceptance gate.

B remains open: source/timing preflights are evidence for implementation, not
implemented tower scaling. This review does not assess the timing-bytecode
investigation or authorize any historical behavior/golden assertion change.
