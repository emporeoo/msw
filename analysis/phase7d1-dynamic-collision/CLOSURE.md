# Phase 7D-1 closure

Closure pass, 2026-10-16. Documentation and scope corrections only. No production
collision, movement or network code changed, no native-oracle result was regenerated,
and no tolerance changed. Phase 7D-2 was not started.

## 1. Review verdict consumed

[OPUS_REVIEW.md](OPUS_REVIEW.md): **SOUND WITH REQUIRED FIXES**. The production code is
correct for the bounded 7D-1 claim. The required fixes were documentation and scope
corrections:

- C1: building 27's identity, and the 7D-2 framing.
- C2: registry lifetime.
- N1–N3: the early-disconnect F1 boundary and mutation-oracle coverage.

The review added one expected-failure regression test for N1.

## 2. Documentation corrections made

- Building 27 is now identified as the base, and its dev removal is described as a
  mechanism proof.
- "Match-local" registry wording is replaced with the actual process-scoped lifetime.
- The mutation oracle is described as 168 recorded cases and 120 distinct setups,
  with narrow mid-run coverage that relies on an explicit `InitUnitTrace`.
- The N1 boundary is recorded wherever survivor or peer-closure evidence is cited.
- 7D-2 is re-scoped so that it no longer assumes towers are removed.
- Test totals are updated to the closure rerun.

## 3. Building 27 corrected identity

- Building 27 / unit 4054 is `BUILDING_BASE`, sub_type 61: the faction-1 base, not a
  tower. Sources: `phase7c9-collision-replication/mapper_buildings.json` and recovered
  `d52f40e4.py:1057`. Both were re-checked in this pass.
- The accepted dev-controlled remove/restore proof used this faction-1 base footprint.
  It is a **mechanism proof**. Ordinary gameplay is not proven to remove this
  footprint: base death ends the match.
- In recovered Python, `unitReleaseForMapper` (`61300108.py:415-427`) is the only
  caller of `RemoveBuilding`. It calls it only for subtypes 68, 35, 74 and 73. The 42
  catalogued placements use 61, 631/632/633, 64, 65 and 66. Recovered source therefore
  indicates that tower and base release does not call `RemoveBuilding`.
- Native-only callers have not been cross-referenced yet.

## 4. Registry-lifetime correction

- `DynamicMapperAssets` owns one `DynamicObstacles` instance, and it has no reset hook.
- The analysis runner (`run_dynamic.py`) creates one dynamic registry per process.
- Each accepted 7D-1 run served one match per process, so the accepted proof does not
  exercise cross-match leakage.
- A fresh per-match registry is required before any non-analysis or reusable server
  wiring.
- That redesign is not implemented here. No existing document requires code changes
  for the bounded analysis claim.

## 5. Mutation-oracle coverage correction

The oracle recorded 168 cases and 10,800 positions at error 0 and tolerance 0. This
pass re-checked the coverage from `mutation_oracle_inputs.json` and
`native_mutation_movement_validation.json`.

- The 168 cases are **120 distinct native setups**: 48 re-added, 48 removed and 24
  mid-run.
- The 48 present/restored pairs are natively identical setups. Both run
  RemoveBuilding(27) and then AddBuilding before any movement. All 48 final positions
  match pairwise, and 47 of 48 differ from the removed twin.
- Mid-run coverage is narrow:
  - 24 cases, all on building 27.
  - Layer 0 only.
  - Mutations at frames 20 and 45.
  - Every mutation is followed by an explicit `InitUnitTrace(900001)`.
- Mutation without an explicit trace reset is unproven. So are restore around a stopped
  unit and non-moving observers.
- The existing evidence is retained unchanged.

## 6. Early-disconnect F1 boundary

- If a peer disconnects before the 1 s or 7 s intro layer deadline, the survivor may
  not receive that peer unit's later layer transition.
- F1 remains correct for peers that stay connected. In pair08, the peer was closed
  after both deadlines.
- `server/combat_gateway/tests/test_phase7d1_review.py` demonstrates the boundary. It
  is kept as an expected failure, and it ran as one in the closure suite.
- This is non-blocking for 7D-1. It must be fixed before reconnect or any explicit
  early-disconnect correctness claim.

## 7. Re-scoped 7D-2

See [phase7d2_readiness.md](phase7d2_readiness.md). Do not assume "tower death →
RemoveBuilding".

1. Cross-reference all native callers of the remove path (0xa26340/0xa6fc20) and the
   destructor 0xa36aac, beyond the Python binding.
2. Determine whether any catalogued tower, base or static footprint is removed during
   normal gameplay.
3. If none are, record that their collision persists after death or release.
4. Only if dynamic removal is still needed, choose a removable runtime subtype: summon
   door 68, summon building 35 or map cure 73.
5. Trace that subtype's spawn, AddBuilding, lifetime, release and RemoveBuilding.
6. Determine whether native `InitUnitTrace`, or an equivalent path reset, follows.
7. Stay without damage, unless lifecycle tracing itself requires a minimal
   source-backed trigger.

## 8. Full test totals

`run_tests.py` was rerun on 2026-10-16 at 14:10:58 UTC. See [tests.json](tests.json).

| Suite | Cases |
|---|---:|
| combat_gateway | 212 |
| dev_gateway | 101 |
| persistence (real PostgreSQL) | 19 |
| **Total run** | **332** |

- Passed: 331.
- Expected failures: 1 (`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`).
- Skips, failures, errors and unexpected successes: 0 each.
- The source-hash guards passed. The 29 accepted files (314 cases) and the 22
  historical files (252 cases) are byte-identical.
- `run_tests.py` now also records expected failures and unexpected successes.

## 9. Persistence test result

- The project PostgreSQL 18.1 cluster on 127.0.0.1:55432 was started normally with
  `python -m server.persistence.dev_db start`.
- All 19 persistence tests passed against it.
- The database was not reset.
- After the checks it was stopped again with `dev_db stop`, with its data retained.
  This matches the accepted cleanup state.

## 10. DB integrity

A fresh snapshot after the full suite was compared with the accepted
`before-db.json`. The result is recorded in
[closure_db_integrity.json](closure_db_integrity.json).

- There are exactly 2 accounts and 2 players. Accounts, profiles, creation/update
  timestamps and migrations are identical.
- No new persistent runtime rows were written.
- Both independent guest credentials are intact. Their hashes match the client
  `documents-before.json` baselines, and both account guest hashes are unchanged.
- The accepted `before-db.json`, `after-db.json` and `db_integrity.json` were left
  untouched.

## 11. Files changed

Documentation:

- `REPORT.md`
- `REVIEW_PACKAGE.md`
- `unresolved.md`
- `native_oracle_expansion.md`
- `dynamic_collision_model.md`
- `building_obstacle_contract.md`
- `movement_after_mutation.md`
- `phase7d2_readiness.md`
- `architecture.md`
- `two_client_dynamic_collision.md`
- `HANDOFF.md`
- `ROADMAP.md`
- `server/combat_gateway/README.md`

Metadata and helpers:

- `tests.json`, regenerated.
- `run_tests.py`, which now records expected failures.
- `publish_inventory.py`, which now asserts 332 cases with exactly one expected
  failure.
- `changed_files.json`, regenerated.
- `secret_audit.json`, regenerated.
- New: `closure_db_integrity.json` and this file.

The review's `test_phase7d1_review.py` and `OPUS_REVIEW.md` are kept.

Not changed:

- Production code.
- Accepted evidence JSON: native validations, live proofs, attempts, message order,
  cleanup and DB snapshots. They were re-hashed against the prior inventory.
- 7C-9 files and backups. The folder is clean in git and has no file newer than the
  review.

No stray test or debug files remain.

## 12. Secret audit result

`secret_audit.py` was rerun after this file was written. It scanned 1,124 publishable files and found 0 raw secret matches. The
scan covered:

- Both guest credentials.
- The project DB credentials.
- 14 SDK values.
- 18 device identity forms.
- 2 combat session code forms.

Private evidence remains ignored. See [secret_audit.json](secret_audit.json).

## 13. Final closure decision

The full suite passes with only the intentional expected failure. The pass found no
new correctness problems.

**Bounded Phase 7D-1 is CLOSED.**

## 14. Exact next step

**Commit and push 7D-1 before starting Phase 7D-2.** Then begin re-scoped 7D-2 at step
1: cross-reference the native callers of the remove path and the destructor.
