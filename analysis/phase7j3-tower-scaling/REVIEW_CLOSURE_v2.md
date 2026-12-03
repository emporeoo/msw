# Independent B1/B2 correction review

2026-10-22. Read-only inspection and this new file only. No production changes,
DB/device operation or full-suite execution by this reviewer.

**Verdict: CORRECTION SOUND. B1's provenance defect is fixed; B2 is reconciled
to the pending-verification state.** No further implementation fix is required
by this targeted review. Final assignment-tooling completion, DB restoration
and publication checks remain closure work, not new owner-approval gates.
FINAL_REVIEW.md and its failed first-run record remain preserved.

## Correction verification

- `golden_successors.py` verifies the original helper, replay and expected seal
  against assignment-entry digests before constructing the companion. Current
  inputs come from the unchanged original helper's real `inputs()` function.
  The entire companion is reconstructed and compared with its saved bytes/data.
- Original input deletion is explicitly rejected. Every changed or newly added
  input must match an exact entry in `successors.current()`. Changed inputs must
  have their historical digest in the entry inventory; added inputs must be
  absent from that inventory. An unsupported change/addition cannot acquire
  permission simply by appearing in the companion JSON.
- The companion retains original metadata fields, changes only input provenance
  and records original seal/replay hashes plus authorized deltas. Expected seal
  bytes are untouched. No fake sha result, `inputs()` override, assertion edit,
  simulation change or altered expected output is used.
- J1 binding changes only `REPLAY` after asserting `SEAL` is still the original.
  J2 binding changes only version 2's replay component while returning the original
  seal; other versions use original paths. behavioral_runner binds the actual
  two discovered test modules' helper instances, not a global imported helper
  shared with unrelated tests. Their original test/verify bodies run on current
  production. Process isolation contains the bindings to the behavioral child.
- I independently loaded fresh helper instances and checked companion derivation,
  exact current input equality and unchanged expected-seal paths before/after
  binding for both kinds. Ran `test_successors.py`: **7 run / 7 successful**,
  no failures, errors, skips or expected/unexpected successes. Negative tests
  reject an unapproved input change and an original input deletion.
- The completed behavioral-tower-provenance-v2 log records **983 tests, N1 sole
  expected failure**, no errors; the behavioral record has complete coverage,
  original golden checks and `golden_error=null`. This includes the original
  first-wave and continuous two-replay tests on current production and their
  continuous first-wave-prefix assertion. The parent ran this suite; this
  reviewer inspected its result rather than running it again.

At review time the top-level tests-tower-provenance-v2.json was not yet present.
Do not confuse the completed 983-test behavioral child with the final combined
assignment result. Keep the earlier **1,031/1,028/N1 plus two errors** record as
the failed first implementation run, not a passing result.

## Documentation and closure

B REPORT marks the scheduler question historical, confirms active-template
reconciliation and describes actual production, the failed full run, correction
and pending new run. unresolved.md, assignment PROGRESS/REVIEW_PACKAGE/TEST_STATUS,
HANDOFF and ROADMAP disclose current pending verification rather than claiming
B or Assignment 1 complete. That satisfies B2's correction for the current state.
Earlier passing totals and historical paragraphs should remain clearly labelled
when the next final result replaces the pending status.

Remaining exact actions:

1. Inspect the final top-level tower-provenance-v2 result, require every discovered
   test to run with N1 the sole expected failure, and retain exact totals/hashes.
2. Compare retained DB fingerprints and restore its stopped state, as planned.
3. Update current-state docs once to the actual final outcome, then refresh the
   secret audit and package manifest including the new golden helper/companions
   and this addendum. Preserve accepted historical sources/tests/seals and the
   failed-run history; no extra behavioral replays are needed solely for docs.

No geometry, wider gameplay, original-client or whole-assignment claim is added.
The prior review's source/integration-tier implementation verdict stands.
