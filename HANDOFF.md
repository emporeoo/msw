# MSW revival analysis handoff

Updated: 2026-10-20. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**EQ-1 equipment core: independent Opus review SOUND WITH EXPLICIT DEFERRALS; ready
for owner acceptance as a bounded milestone. No code, pin or golden change was needed.**
Review rerun: 814/813/N1 (`tests-opus-independent-review-1.json`), pins v3 unchanged.
[Final review](analysis/phase-eq1-equipment-core/FINAL_REVIEW.md).

Entry was clean main at `85d3942f81d40b368d89e82aa9fdc680f12de4dd`. 7I-2 is committed
by the owner at `b5602c1`, followed by P4 repair at `85d3942`. Earlier uncommitted-state
prose was stale. EQ-1 remains unstaged/uncommitted; this task performed no Git writes.

Exactly 1001,1004,1011,1027,1029,1030,1031 support buy/compose/sell, six slots,
authoritative gold/attack/armor/HP and final result equipment through the existing match
lock, runtime, model and journal. Unsupported equipment fails closed. Dead purchases
follow source; OVER/teardown refuses mutations. No SQL, passives, actives, bots or hall
inventory was added. Master Phase 7 M1-M9 is unchanged.

CONFIRMED original-client staged online proof:

- Authentic 496 before production edits; real 1001 -> 1004 -> sell/497, plus 1029.
- 265/261 stat separation and 255/265/261 HP order; zero Python receiver exceptions.
- Two real 193-damage melee hits at level 3: base attack 113.275 plus item attack 80.
- Real surrender/results show Bloodstone in its slot; LeaveCombatGame releases the
  allocation and returns to the hall team UI. Score remains 2.2.

Initial position/gold and one stationary full-HP 4039 target are explicitly staged.
Levels advance naturally. Four other items, partial-health scaling, dead purchases and
paired gateway delivery remain integration-tier. No dedicated-server parity claim.

Entry baseline: 795/794/N1. Development-2: 812/811/N1, pins v1. All 1,825 historical
analysis/test/tool paths unchanged. Final pins v3 include 19 new tests and five unfiltered
equipment goldens. All fifteen 7I-2 v2 scenarios and inherited component seals reproduce
unchanged. No new historical supersession or exclusion was authorized.

Final full suite: **814 run / 813 successful / N1 sole expected failure**, real
PostgreSQL, zero failures/errors/skips/exclusions/unexpected successes. Record:
`analysis/phase-eq1-equipment-core/tests-final-2.json`.

[Report](analysis/phase-eq1-equipment-core/REPORT.md),
[review entry point](analysis/phase-eq1-equipment-core/REVIEW_PACKAGE.md),
[frozen scope](analysis/phase-eq1-equipment-core/SCOPING.md),
[live proof](analysis/phase-eq1-equipment-core/live-proof.json),
[limits](analysis/phase-eq1-equipment-core/unresolved.md).

## Next action

Owner decision: accept EQ-1 as bounded milestone; separately decide M10. Review
deferrals R1 (untouched results []) and R2 (literal HP expression) are EQ-2 notes.
No EQ-2, 7J or 7K. Owner alone stages/commits/pushes. Protected historical contract
changes require an exact proposal and explicit owner approval.

## Retained environment and operations

- ARM64: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  No native probe required/rerun. Read-only headless arm64-final only; interactive
  Ghidra is ARMv7. Client native is a stand-in, never dedicated-server evidence.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`.
- All three attempts restored 113 documents each, configs, packages and NPKs identically.
  Retained guest unchanged; app stopped; overlays removed. Raw evidence ignored/private.
  Local gateway stopped; combat ports released.
- PostgreSQL was stopped at entry, started without reset and is stopped again with data
  retained. Final fingerprints: 2 accounts / 2 players plus migrations unchanged.
- Latest full runner, with retained PostgreSQL running and a fresh label:
  `.venv\Scripts\python.exe analysis/phase-eq1-equipment-core/run_tests.py <fresh-label>`.
  Never run an older phase runner for this candidate.
- Original venv repair retained. Operations: [database](server/persistence/README.md),
  [combat](server/combat_gateway/README.md), [hall](server/dev_gateway/README.md),
  [overlays](dev-overrides/README.md).

## Carried gates

- N1, F2 WAN, F4; UDP/KCP, reconnect and external SendGameLoaded parity. Movement is TCP.
- D1-D3/door-68 OBB/fresh registry; inferred bullet/sight/trigger/building-assist edges.
- Natural full-health structure balance, accurate result statistics, tower level-up over
  time, arbitrary effects, full fog/AOI and concurrent production matches.
- 7H-2 live chase cancellation and 200 ms rocker nuance; stock capture boundary 180 s;
  7G-2B cooldown UI limitation to 7K.
- 7I-2 F3/default immunities; old economy 255 trailing-default discrepancy; 7G-1 score/P4
  erratum. New equipment-only 255 explicitly includes True.
- EQ-1 cannot identify replay intent in identical 496 messages without an ID. Valid
  duplicate buys remain allowed. Broader equipment and other limits are in unresolved.
  Phase 8 progression/settlement remains separate.
