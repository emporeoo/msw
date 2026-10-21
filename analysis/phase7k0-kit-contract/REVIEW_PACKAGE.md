# Phase 7K-0 review package

**Opus-reviewed: READY FOR OWNER CONTRACT DECISIONS.** Read [FINAL_REVIEW.md](FINAL_REVIEW.md) first;
its owner-decision table (§8) is the decision surface. No owner acceptance or geometry approval is implied.

Start with `REPORT.md`, then `CONTRACT.md`, `unresolved.md` and
`coverage_exception_register.json`. They separate measured API projections from full source
primitives that still require reproduction or an explicit owner GM decision.

## Reproduce offline

From `D:\projects\superwar`, use `.venv\Scripts\python.exe -X utf8` for:

1. `analysis/phase7k0-kit-contract/extract.py --check`
2. `analysis/phase7k0-kit-contract/compare_accepted.py --check`
3. `analysis/phase7k0-kit-contract/analyze_inputs.py --check`
4. `analysis/phase7k0-kit-contract/analyze_traces.py --check`
5. `analysis/phase7k0-kit-contract/notify_schema.py --check`
6. `analysis/phase7k0-kit-contract/evaluate_contracts.py --check`
7. `analysis/phase7k0-kit-contract/review_checks.py --check` (Opus review; run after step 6)

The first five require preserved recovered source or private original-client captures. The native
evaluator uses the four sealed private captures and verified accepted map assets. It does not contact
the device or regenerate the accepted evidence.

For the complete suite, start the retained PostgreSQL without reset, then run:
`.venv\Scripts\python.exe -X utf8 analysis/phase7k0-kit-contract/run_tests.py <fresh-label>`.
Stop PostgreSQL afterwards if it was stopped before. The runner preserves the inherited suite's
Windows codepage, pins 126 historical test sources, checks phase tool pins, runs 983 inherited plus
14 new tests, and writes a new phase record. It also writes a labelled inherited record in 7J-2;
it never overwrites an accepted test result.

## Priority review questions

- Are the GX/GB projection limits stated tightly enough to prevent an API slice becoming a false
  whole-kit claim? Inspect Bezier building tangency and all seven family-level GM entries.
- Are source/native missile types and Action_* overrides correctly distinguished? Numeric case
  coverage is inventory, not automatic native binding.
- Inspect the signed source-extreme shape cases, large-query membership gaps and ordered heap ties.
  Negative/near-zero source rectangles are guarded, rather than converted to positive dimensions.
- Confirm authored force/knock expression tests are not mistaken for the complete recovered action.
- Confirm the packer correction using normalized bytecode, installed dummy probe and actual 489 frames.
- Validate input not-emitted evidence and the successful final type-1 summoner receipt.
- Check the NO-GO trace verdict against unfiltered same-level event differences and changing state.
- Verify historical bytes, original device restoration, retained DB fingerprints and clean index.

## Evidence map

| Evidence | Files |
|---|---|
| Baseline / preservation | implementation-entry.json, tests-final-windows.json, preservation.json, service-after.json |
| Source pipeline | source.py, source_lock.json, source_hashes.json, extraction_hashes.json, kit_data/, checklists/ |
| Types and cases | notify_schema_typed.json, cases.json, case_coverage.json |
| Wire inputs | input_contract.md, input_oracle.json, private/live/live4 and input-final |
| Training pilot | trace_pilot.md, trace_pilot.json, private/session3 and session4 |
| Native oracle/models | native_kit_oracle.json, native_model_comparison.json, reference_models.py, evaluate_contracts.py |
| Native probes | native_probe.py, geometry_probe.py, extreme_probe.py, grazing_probe.py and their specs/build records |
| Read-only native analysis | sight-export-geometry-*.json, sight-export-bullet-*.json, private/native/ |
| Original-state proofs | live/device_integrity-*.json; private/session0 through session8 backups |
| Publication | secret_audit.json, package_manifest.json |

Fresh device reruns are optional independent research, not required to run these offline checks.
If rerun, take a new session-number backup, hash-gate the installed ARM64 image, build/stage the
phase-authored probe with `build_probe.py`, capture its completion marker/raw output, and restore
using `live/device_session.py cleanup <fresh-label>`. Never overwrite the existing raw captures.

No commit, staging or push was performed. The next action is Opus review and fixes, then owner
acceptance and explicit geometry decisions. Do not start kit implementation from an unapproved bound.
