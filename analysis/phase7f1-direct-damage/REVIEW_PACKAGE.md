# 7F-1 independent review package

Status: **BOUNDED-COMPLETE, awaiting independent review**. Baseline `20fa26e`.
No commit or push. Read `REPORT.md`, `notification_order.md` and `unresolved.md`.

## Review boundaries

This is one controlled source-backed direct-damage slice, not a working organic
attack button, configured skill, lane wave, AI fight or dedicated-server parity claim.
One 4039/level-0 soldier starts at HP 1226 and pays 38 gold/52 EXP to one level-1 hero.

The owner waived only the clean tracked-tree precondition for the existing factual
HANDOFF correction. Verify `prerequisites.json`, `preexisting_handoff.diff` and its
recorded SHA-256. HANDOFF remains byte-identical. The pre-existing untracked scoping
package is also outside the implementation diff. `changed_files.json` separates them.

## Suggested review order

1. Verify all source/test/data/tool manifests. Independently derive Action_DealDamage,
   DoModifyHealth, ModifyUnitHealth, packing/flush, death drain/generator, soldier
   attribution, reward selection and scaling before reading implementation assertions.
2. Re-derive 4039's level-0 HP/base/mod data, reward tables, share ratios and threshold
   using `extract_damage_data.py`. Check source spell IDs/flags against the four
   additional spell tables and HeroUnitProto. The actual configured damage types are
   physical; the explicit proof action is separately labelled type 7.
3. Read the eight production files listed in REPORT. Attack detached/mutated actor
   identities, active guards, unsupported callbacks/proxies, multi-recipient state,
   exact-zero/overkill and additional lethal hits before drain. Death must not run
   from the analysis trigger or use building release.
4. Verify exact packet flags/reference types/maps, the placeholder in 252, absolute
   HP versus constructor scaling, 258 before 248, scheduler-deferred 249, and later
   235 gold plus both bounty counters. Verify no SQL calls in combat.
5. Exercise registered paired peers, diverged/delayed cursors, peer positions, first
   disconnect survival and final teardown. Check one allocator across cures/target,
   no rewind/reuse, and sends after lock release. F2 remains carried.
6. Inspect ignored attempt-3 screenshots and raw runtime/packets. The target stays
   visible, bars shrink twice, +38/338 is visible, and EXP reads 52/52. Attempt 1 is a
   setup failure; attempt 2 proves state/packets but not visible bar reduction.
7. Inspect the reported native radius-4/input-radius-3 and creation-position
   discrepancy. Moving minion geometry is explicitly UNKNOWN and out of scope.
8. Recheck device/database integrity, process/port cleanup and secret audit. Confirm
   inherited accepted evidence/tests have not changed.

## Validation

`tests.json`: **418 run, 417 pass, one intentional N1 expected failure**, 298 combat,
101 dev, 19 PostgreSQL. 44 new tests. No failures/errors/skips/unexpected successes.
`tests-initial.json` preserves the initial static-world diagnostic regression.

For an independent rerun, start the retained PostgreSQL cluster normally, never reset,
then use `.venv\Scripts\python.exe analysis/phase7f1-direct-damage/run_tests.py review`.
Restore its prior running/stopped state. Do not run an older runner or overwrite
accepted evidence. Native probes are not part of that test tier.

`source_hashes.json`: 54 recovered-source locks, including all accepted 7E-1 sources.
`inherited_test_hashes.json`: 53 inherited test/fixture/manifest locks.
`data_hashes.json`: minimal extracted data and restricted readers.
`tool_hashes.json` / `implementation_hashes.json`: phase tooling and final code/tests.
`live_proof.json`, `visual_qa.json`, `device_integrity.json`, `db_integrity.json`,
`integrity.json`, `secret_audit.json`: sanitized acceptance and restoration records.

The final attacker identity guard and root-only fixture guard were hardened after
live proof and validated by the final full suite. Their positive path is the same
stable identity and root-layer placement exercised live.
No fresh native probe, two-client live run, organic attack, tower death, cure traversal
or independent review is represented as completed in this package.
