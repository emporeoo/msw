# EQ-1 independent Opus review entry point

**READY FOR OPUS REVIEW.** Active pins v3; final full suite `tests-final-2.json`:
814 run / 813 successful / N1 sole expected failure, no skips or exclusions. Source
projection, inherited/new goldens, original-client proof and all environment checks pass.
PostgreSQL is restored to stopped; device restored and app stopped. No Git writes.

Review this candidate, decide findings, make bounded repairs/deferrals, retest and write
`FINAL_REVIEW.md` in this conversation. Do not self-accept for the owner. Routine
within-scope bug fixes and immaterial documented deferrals are authorized by the owner
prompt. Material scope expansion or any owner-protected historical contract change
requires an exact conflict proposal and explicit owner approval before proceeding.
Do not stage, commit, push, run EQ-2/7J/7K, or amend the frozen master acceptance gate.

## Start

Read CLAUDE, HANDOFF, ROADMAP, this phase's SCOPING/scope_freeze, REPORT, unresolved,
entry, source hashes, implementation pins and live proof. Verify live Git rather than
stale historical prose. `preflight.verify()` checks 1,825 protected historical paths,
source/frozen scope and the empty index. Latest full runner:

```powershell
.\.venv\Scripts\python.exe analysis/phase-eq1-equipment-core/run_tests.py opus-review-1
```

Use a fresh label; start retained PostgreSQL first if stopped, never reset it, record
fingerprints, and restore its initial service state. The runner includes real SQL tests,
the unchanged fourteen approved historical successors, inherited current-world/component
goldens and the new unfiltered equipment seal. No additional supersession is authorized.
Read the highest-numbered `implementation_pins_v*.json`; do not overwrite prior versions.
After a repair, create a new pin version using `pin_candidate.py <fresh-version>`.

Safe reproductions:

```powershell
.\.venv\Scripts\python.exe analysis/phase-eq1-equipment-core/extract_equipment.py --check
.\.venv\Scripts\python.exe analysis/phase-eq1-equipment-core/golden_equipment.py
.\.venv\Scripts\python.exe analysis/phase-eq1-equipment-core/analyze_live.py
```

The live analyzer verifies retained private captures without rerunning the device.
New original-client runs are not required for documentation-only changes. If needed,
use fresh phase-local evidence labels and the same verified restore procedure.

## Challenge these points

1. **Active/P4 source:** base plus installed updater, not a base-only catalogue.
   SHA-check the corrected overlay via the P4 manifest, especially the [1..6] eligible
   types and modifier notification names. Regenerate missing overlays safely or inspect
   bytecode. Never execute recovered Python as host gameplay code or alter masters.
2. **Atomic ownership/guards:** malformed/null/stale/foreign refs, binding and lane,
   bans, forbid buy, capacity, gold, OVER and teardown. Source allows dead purchases.
   Reject unsupported items/effects before gameplay mutation. Distinguish added safety
   policy from original rules. Check the lack of a replay nonce rather than demanding
   deduplication of legitimate identical buys.
3. **Composition/value:** consume each slot once in source order, including full bags,
   cost credit once, first free slot reuse, duplicate items, HP changes per removal/add,
   armor and attack in real damage, source EXP/level growth and 60% sell without changing
   total earnings. This subset needs only positive equipment val, not a general mod engine.
4. **Wire receiver:** authentic 496/497 method 7. 265 unit is ExtType 43, compose/sell
   slots iterable, final argument [], int buy gold and uncast sell gold. 261 rows use
   integer GUID/code and org/calc x1000. New equipment 255 includes explicit True before
   265, then the existing once-per-frame 261. Historical economy 255 is untouched.
   Do not mistake the old stat at 265 DONE for a failure: original 261 supplies it next.
5. **Journal/results/lifetime:** ALL delivery, independent cursors, actual paired gateways,
   shared clock/lock and cleanup. Untouched result inventories preserve [] while activated
   ones copy six slots. Assess that disclosed historical compatibility choice explicitly.
6. **Independent evidence:** self-generated seals are insufficient alone. Check the
   receiver AST oracle, pinned source projection, numeric assertions, genuine 193-damage
   client hits, actual sell and results icon. Four items and partial-health scaling are
   integration-tier; no two-client live or dedicated-server parity claim is made.
7. **Integrity:** all three device restorations, 113 documents each, packages/config/NPK,
   guest and retained DB fingerprints. Review the publication audit and clean index.
   Keep all raw runtime/auth/device/IP material private; no proprietary tables in public.

## Required finish

Write findings with CONFIRMED/INFERRED/UNKNOWN labels and concrete file/line evidence.
Repair routine in-scope bugs or justify deferral, preserve diagnostics, create fresh pins,
run the complete latest suite after code changes and report exact counts with N1 alone.
Recheck affected docs and publication/environment integrity. Write one final independent
verdict in FINAL_REVIEW.md; do not substitute that for owner acceptance or Git authority.
