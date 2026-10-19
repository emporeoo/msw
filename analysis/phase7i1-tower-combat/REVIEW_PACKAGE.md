# Phase 7I-1 closure review package

Status: **READY FOR OPUS REVIEW**, not owner-accepted or committed. The previous
[FINAL_REVIEW.md](FINAL_REVIEW.md) is an unchanged historical independent review.
This package covers the owner-authorized closure continuation over those repaired bytes.

Read [CLOSURE_REPORT.md](CLOSURE_REPORT.md), [CLOSURE_SCOPE_ADDENDUM.md](CLOSURE_SCOPE_ADDENDUM.md),
[unresolved.md](unresolved.md), then the frozen scope and FINAL_REVIEW B.2-B.7.
The master scope remains `analysis/phase7-master-scope/SCOPING.md` section 12.

## What the reviewer must verify

1. Derive `_CalcGoldAndExp_Building`, `KillTower` and the 462 receiver contract directly
   from the eight hash-pinned recovered sources. Check separately truncated pools,
   recipients including dead heroes, centre-distance 80, zero EXP, current-EXP infos,
   numeric faction counts and `gold_obtain_info`. Do not confuse destruction with the
   source-correct tower-as-killer 461 branch, which remains intact.
2. Follow actual production input through attack/chase, `_apply_health`, `after_tower_hit`,
   settlement and building lifecycle. Check the once-only dead guard under the combat lock,
   duplicate terminal events, deferred deletion, rewards on tower 248 only, and one 462 to
   both factions through the existing match journal. No second clock, HP store or socket
   delivery path was added.
3. Challenge the INFERRED centre-distance native Aggregate proxy for nearby building
   assist statistics. Its exact edge is UNKNOWN. Confirm it cannot change the source
   gold recipients. Check recent-damage window inclusivity and killer exclusion.
4. Verify A2 is supported by the owner's explicit authorization and does not rewrite the
   frozen master scope/A1, absorb 7I-2, add a low-HP live fixture or imply new live proof.
   Watcher/MVP/achievement services and future non-hero destroyers are not claimed.
5. Verify the prior repairs still hold: production hero-to-tower attack, damage in both
   directions, penetration, armor, protection/guard, stack cap/expiry, hate/warm-up/frame
   order, smart-guided payload, 461/recent-hero credit, death and respawn.
6. Audit historical protection: 1,622 paths; five approved 7H-2 replacements; existing
   reviewed tower test module; golden_tower_v2.json; implementation_pins_v3.json. V4 must
   extend these without editing historical evidence or loosening an assertion. Review
   the new runner's explicit v2 golden byte comparison and four-scenario count.
7. Inspect the HANDOFF reconstruction audit against HEAD and canonical phase records.
   Confirm active gates survived, one dropped prerequisites reference was restored, and
   owner decisions/current test totals were updated without importing historical detail.
8. Inspect the publication and environment records: exact HEAD/index, source integrity,
   UTF-8 proposed files, no raw/proprietary/secret material, retained DB snapshots and
   initial stopped state restored. The 113-device-document set was not newly rehashed.
9. Treat the existing skeletal match-end objective summaries as an explicit future
   integration gap, not a claim that this pass delivers objective result-summary parity.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe -m unittest server.combat_gateway.tests.test_phase7i1_rewards_v1 -v
.\.venv\Scripts\python.exe analysis/phase7i1-tower-combat/extract_tower_rewards.py
.\.venv\Scripts\python.exe analysis/phase7i1-tower-combat/run_tests.py <fresh-label>
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Restore the database's actual initial state. Never reset. All runners before 7I-1 are
historical; do not invoke them. Local-only prerequisites are in
`analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md`.

## Evidence

| Artifact | What to inspect |
|---|---|
| tests-closure-1.json | 755/754/N1, real PostgreSQL, protected paths and goldens |
| private/tests-closure-1.txt | Detailed full-suite output, ignored |
| implementation_pins_v4.json | Active production, verification and preserved-entry digests |
| closure_entry.json | Actual entry HEAD/branch/index and phase-file hashes |
| tower_reward_data.json (production folder) | 18 rows and eight recovered source hashes |
| test_phase7i1_rewards_v1.py (test folder) | 17 new contracts, including production two-hit destruction |
| closure_integrity.json | Publication, Git and protected-file audit |
| HANDOFF_COMPLETENESS_AUDIT.md | Content-based reconstruction audit |
| environment-record-closure.json; database-closure-before/after.json | Retained database/environment cleanup |
| FINAL_REVIEW.md; live/device_integrity-review-1/2/3.json | Prior unchanged source/live review, not new closure live proof |

No new device or native probe was run. Prior original-client tower damage/461/respawn
and hero-to-tower reception remain valid at their original evidence tier. Full-chain live
destruction and the new rewards/banner are not claimed. Owner decision A accepts this
boundary. Review readiness does not accept the phase on the owner's behalf.

**Review outcome (appended):** [CLOSURE_REVIEW_v1.md](CLOSURE_REVIEW_v1.md). SOUND WITH
REQUIRED FIXES — FIXES APPLIED, READY FOR OWNER ACCEPTANCE. 759/758/N1, active pins v5.
