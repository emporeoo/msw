# Independent clock mapping and audit review

2026-10-22. Review only; production and tooling were paused at the snapshot below. No accepted tests, cleanup allowlists, tolerances, production or tooling edited by reviewer. This report is the only public edit. No device, DB or full-suite run. Parent owns the concurrent full-suite/live runs.

**Verdict: SOUND. The narrow runner mapping correction addresses a demonstrated fixture race without relaxing gameplay acceptance. The audit C extension preserves the existing audit checks.**

## Confirmed cause of the failed record

`tests-sol-core-corrections-v1.json` remains a failed full-suite record. Its cleanup error must not be relabelled as a pass. All scenario assertions in the affected test passed; the extra error arose at `Result.stopTest` because time.monotonic_ns remained a Mock.

The displayed historical test ID is dynamically bound to the owner-approved I2 `test_single_stream_successor_and_isolated_history_v2` callable. That successor calls `successor_streams`, which runs `golden_structures_v2.encoded()`, which invokes all 15 runtime scenarios. They include `paired_concurrent_drivers`, whose two worker threads use unittest.mock.patch on the same process-global time module attribute.

The interleaving enter A, enter B, exit A, exit B restores A's Mock after the real clock has already been restored by A. All workers may be finished while the clock is still mocked. This is an inherited fixture lifecycle issue, not a demonstrated kits-disabled gameplay regression.

Independent reproduction:

- Eight ordinary focused invocations of the actual I2 single-stream successor passed with no leaked clock.
- A scratch wrapper around unittest.mock._patch scheduled only those worker enter/exit operations into the problematic interleaving. The actual successor test, including all golden-byte assertions, passed: 1 run, zero assertion failures/errors. It left time.monotonic_ns as MagicMock; 60 worker patch contexts were recorded, with only one active thread after completion.
- Private evidence: `private/review-clock-leak-forced-schedule.json`. Its first pair records A saving the builtin, B saving A's Mock, A restoring the builtin, then B restoring A's Mock. The instrumentation restored the original builtin and patch implementation on exit. It made no production or accepted source changes.

## Runner patch review and focused validation

The original node ID survives apply_replacements, so checking only that ID against `wrapper_clocks` missed the effective approved successor. The patch resolves `replacements.get(test.id(), test.id())`, checks the existing two-member wrapper set, resolves the successor callable, and requires identity with the actual installed type(test) method. It retains Mock-only restoration, original reported IDs, normal cleanup for every other test, and errors on a callable mismatch or non-Mock mutation. The inherited KNOWN_CLOCK_LEAKS set is unchanged.

I executed the exact Result class extracted via AST from the reviewed file, with controlled fake test nodes and the real inherited cleanup function. Four checks passed:

| Situation | Result |
|---|---|
| Original historical ID executing the approved successor callable, leaked Mock | Clock restored, zero errors |
| Same mapping but different installed callable | One cleanup error, clock restored for process hygiene |
| Approved callable but non-Mock clock mutation | One cleanup error, clock restored for process hygiene |
| Unknown ID with a leaked Mock | One cleanup error, clock restored for process hygiene |

This changes only attribution to the already approved fixture cleanup path. It does not suppress arbitrary clock mutations, replace tests, change wire goldens, modify gameplay assertions or grant a new leak-allowlist entry. A fresh complete regression is still required and the failed v1 artifact remains preserved.

## Audit C extension

Static comparison with `audit.py` confirms the new successor adds the shared-core phase folder to publication scanning and checks that a representative C private path is ignored. Existing known-secret matching, secret patterns, binary detection, historical hash checks and empty-index checks remain. Original audit.py is retained. New output basenames avoid overwriting its historical `secret_audit.json` and `package_manifest.json`.

The provenance dictionary now excludes all secret_audit/package_manifest filename prefixes to avoid recursive manifest growth. Those files are still scanned for secrets and binary content before that dictionary is built; this does not exclude them from the actual secret check. Output paths are fixed rather than user-controlled.

Read-only invocation of audit_c.audit() on this snapshot passed: 313 scanned file entries, 3 known secret values, zero secret hits, zero binary files, zero historical drift, ignore protection verified, empty index. The returned publication dictionary included 27 C phase files and no C private files. This invocation wrote no audit artifacts and printed no secret values. The count predates this review file and must be refreshed for final publication.

## Exact reviewed hashes (SHA-256)

```text
ee9602e2a68e3cc02497fa972de126c1088881f59d6c517ff95152983811197f  analysis/phase7-autonomous-foundations/behavioral_runner.py
b6825aa3737595a952a580ece68c882f2fcd2f244004b59fa3b1a16316bf69ca  analysis/phase7-autonomous-foundations/audit.py
7ef97a07c1d214b5e1f7910b1e704f5c3efcdeb9cf87ced5060d69197ac428ef  analysis/phase7-autonomous-foundations/audit_c.py
d93f865b12493d741d018024ba8f60fcdd92d7deb69a465727976028f8948174  analysis/phase7-autonomous-foundations/private/review-clock-leak-forced-schedule.json
2d6004d7a9f87938477c3d3c794547cae350fe0207563cb210adc110f727c231  analysis/phase7g2b-economy-leveling/run_tests_rescoped.py
7baa72e171ac76a1ebc882ae130678d485815f93017d52d0d5bde86b9386ce09  analysis/phase7i2-structure-victory/run_tests.py
bff12e1c9bc0487c7048b6eed8f7f12c570c77d70a46ab06df52b1b0dc870434  analysis/phase7i2-structure-victory/golden_structures_v2.py
28fe7ca17f978c890df3568af45ff0367967f0e2ba1d85ac60ef90c307922cef  server/combat_gateway/tests/test_phase7i2_contracts_v2.py
c76d6701a68c2e66cab193c411d54512ac55e143e1cec5ce884850b67841f758  analysis/phase7g2a-match-runtime/golden_replay.py
```
