# Phase 7H-2 independent review package

Implementation and bounded verification are complete. Independent acceptance is
pending. Review this phase, not a later milestone; do not stage, commit or push.

## Read order and authority

1. Top-level agent rules, current HANDOFF and ROADMAP, master Phase 7 scope and the
   accepted 7H-1 addendum/final review.
2. Frozen [SCOPING](SCOPING.md), [scope_freeze](scope_freeze.json), then
   [SCOPING_ADDENDUM](SCOPING_ADDENDUM.md), [REPORT](REPORT.md), [limits](unresolved.md).
3. [Five-case proposal](TEST_SUPERSESSION_PROPOSAL.md), [owner approval](owner_approval.json),
   [pin supersession](pin_supersession.json), [implementation v4 pins](implementation_pins_v4.json).
4. Production diff, 43 new test methods, independent oracle and golden generator.
5. Final suite and live/provenance/integrity records, then the private originals locally.

The baseline is clean `main` at `c0979de702c851aaf5191ad02fd1af5d0c69b30e`.
The freeze predates production changes. Protected history contains 1,542 paths.
Exactly five accepted contracts were owner-approved for versioned replacement.
Original accepted test files, freezes, seals and records remain byte-identical.

## Files and checks

Production: `attack_input.py`, `basic_attack.py`, `combat_damage.py`,
`gameplay_start.py`, `match_runtime.py`, new `hero_combat_data.json` under
`server/combat_gateway/`. Existing `hero_lifecycle.py` is unchanged. No separate
health/reward state, scheduler, packet lane or navigation system was added.

Tests: `server/combat_gateway/tests/test_phase7h2_hero_combat.py` (43 methods).
Oracle: `combat_oracle.py`, using pinned source tables and independent Fraction
arithmetic. Five golden scenarios: `golden_combat.py`, `golden_candidate_v2.json`.

Final [tests-approved-1.json](tests-approved-1.json): **692 / 691 / N1**, zero
failures/errors/skips/unexpected successes/exclusions; real PostgreSQL included.
The five approved assertions run at their historical contract slots and at their
normal new IDs. The record discloses this repetition; there are 43 unique new methods.
`run_tests.py` is the preserved pre-approval diagnostic runner. Active acceptance is
`run_tests_approved.py`, which hashes approval, validates the exact five IDs, swaps
only their method definitions in memory and restores them afterward.

All 15 accepted economy scenarios / 1,427 frames, three accepted hero scenarios and
five new scenarios replay exactly. The report and JSON give complete hashes. Failed
attempts full-1/2/3 are preserved and must not be relabelled.

## Reproduce the regression

Use the project venv and local-only dependencies from the accepted
`analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md`. Recovered source/table
inputs, map cells and original private entry snapshots are required, but recovered
Python must never execute as host game code. Start the retained DB without reset:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7h2-organic-hero-combat/run_tests_approved.py opus-review-1 --pins 4
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Use a fresh label. Stop afterward only if it was stopped initially. Normal elevated
execution was needed here for Windows sockets/processes; sandbox denial is not a
combat defect. Do not loosen pins or acceptance assertions to resolve a failure.
The new runner itself verifies scope/source/historical bytes before execution.

## Inspect/reproduce the live proof

[Attempt 4 verification](live/verified-attempt-4.json),
[production provenance](live/provenance-attempt-4.json),
[visual inspection](live/visual-attempt-4.json), and
[device integrity](live/device_integrity-attempt-4.json) are the final public summaries.
Attempt 1 predates two final production changes and is supplementary only. Attempts
2/3 are selection-timeout setup failures, each independently cleaned up.

Local originals: `private/live/attempt-4/organic-final.json`, `events.jsonl`,
`proof-provenance.json`, `position-fixture.json`; client receiver log
`private/ui/a4-both-reborn-at-well-runtime.txt`; screenshots listed in the visual
record. `private/client0/` retains the final pre-run backup and epoch. Reproduce
correlation with a fresh label, never overwrite the existing verified record:

```powershell
.\.venv\Scripts\python.exe analysis/phase7h2-organic-hero-combat/live/analyze_live.py opus-correlation-1 analysis/phase7h2-organic-hero-combat/private/live/attempt-4 analysis/phase7h2-organic-hero-combat/private/ui/a4-both-reborn-at-well-runtime.txt analysis/phase7h2-organic-hero-combat/private/client0
```

For a new device run, archive an already-cleaned backup safely within private first;
then follow `device_session.py backup`, `observer`, `stage`, launch and UI sequencing.
Start the gateway before launch and retain the accepted guest watcher:

```powershell
.\.venv\Scripts\python.exe analysis/phase7h2-organic-hero-combat/run_live.py --out analysis/phase7h2-organic-hero-combat/private/live/opus-attempt-1 --position-fixture *> analysis/phase7h2-organic-hero-combat/private/live/opus-attempt-1-console.txt
```

Use verified screenshots before meaningful taps. Select and lock Captain America
within the 45-second selection window. Original joystick, then original basic-attack
button, exercise chase and hits. Hold the original minimap near the enemy well to
inspect returns; camera hold ends on release. Always run `device_session.py cleanup
<fresh-label>` and compare all 113 documents/config/packages and retained DB state.
No controlled damage or synthetic command is allowed in the organic proof.

## Native/evidence restrictions

Use only hash-gated ARM64 read-only `arm64-final`; interactive Ghidra is ARMv7.
`native_verified.json` pins seven exports and logs, with findings in
`checkpoints/01-native-selection.md`. Raw static exports remain private. No new
native runtime boundary differential exists. Do not promote static interpretation
or host integration to original-server/runtime parity.

Final environment comparison is `database-final.json`; environment-integrity.json
records the stopped DB, absent proof processes/listeners and unchanged Git HEAD/index.
`publication_audit-final.json` inventories all proposed paths and secret-audit results.
The final audit follows documentation updates. No native/live rerun was needed for
documentation alone. Review output belongs in FINAL_REVIEW.md.
