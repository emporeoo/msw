# MSW revival analysis handoff

Updated: 2026-10-19. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**Phase 7I-2 is independently reviewed, with the owner-authorized F1/F2 correction
applied; it awaits owner acceptance.**

- Final review: [SOUND](analysis/phase7i2-structure-victory/FINAL_REVIEW.md) as a bounded
  mechanism milestone.
- 7I-1 was explicitly owner-accepted in this chat and is committed at
  `3b47b2a0936a527c448855bd562278973ee9361b`, branch main.
- The 7I-2 candidate is unstaged and uncommitted. No commit, push or later phase was
  authorized or performed.

The candidate adds source-derived structure protection/unlocks, well attacks/healing,
base damage/regeneration and KILL_BASE through the existing match runtime and results
path. Spell 10016 is confirmed: permanent .2 faction-1 building damage reduction.
One dead same-lane tier-3 tower unlocks its base; all three lanes are not required.

The correction does two things
([addendum](analysis/phase7i2-structure-victory/SCOPING_ADDENDUM_v1.md)):

- It protects the 12 BUILDING_FLAG pedestals that have a predecessor.
- It sends the protection buff's 661/662 notices.

Full suite: **795 run / 794 successful / N1 sole expected failure**, real PostgreSQL, no
exclusions ([record](analysis/phase7i2-structure-victory/tests-correction-final.json)).

- Active pins: v7. All 1,700 historical analysis/test paths are unchanged.
- The nine owner-authorized 7I-2 slots now run the v2 successor bodies, and the five
  7H-2 slots are unchanged.
- The current-world seal is v2; v1 is preserved.
- The old stream seal reproduces only under explicitly disclosed component isolation.

CONFIRMED original-client staged proof: real client attacks killed 24 -> 25 -> 26 ->
base 34, original protection/462/230 receivers completed, WIN and results rendered,
hall return and a fresh entered allocation worked on one gateway. Well attack/heal
receivers passed. A protected tower refused client selection. HP 1 was staged immediately
before actual objective hits; no prerequisite deaths or victory outcome were injected.
Natural full-health match balance and skeletal result-statistics parity are unproved.

The correction live run (`correction-1`) confirmed:

- the original receivers completed all 669/661;
- the client `buff_info_dict` and immunity state were correct;
- the unlock order 670/662 for tower 25 and pedestal 49 on tower 24's death.

F3 (no default immunities on the client) stays excluded and carried.

[Report](analysis/phase7i2-structure-victory/REPORT.md),
[final review](analysis/phase7i2-structure-victory/FINAL_REVIEW.md),
[live proof](analysis/phase7i2-structure-victory/live-proof.json),
[correction live proof](analysis/phase7i2-structure-victory/live-proof-correction-1.json),
[limits](analysis/phase7i2-structure-victory/unresolved.md).

## Next action

Owner acceptance decision on the corrected 7I-2 candidate. Then the owner performs any Git
staging, commit or push. Do not start 7J. Unrelated untracked `analysis/research/` is
outside this candidate.

## Retained environment and operations

- Exact ARM64 image: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  No new native probe was needed. Headless read-only arm64-final only; interactive
  Ghidra is ARMv7. Client native is a stand-in, not original dedicated-server evidence.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`.
  - All nine attempts and the correction run restored everything byte-identically: 113
    document hashes, config, packages and NPK checks.
  - The retained guest is unchanged, the overlay is removed and the app is stopped.
  - Raw evidence is ignored/private.
- PostgreSQL was running at entry and is left healthy/running: **2 accounts / 2 players**,
  schema/migrations and full retained row fingerprints unchanged. No reset or SQL
  settlement. Test gateway stopped; combat ports are no longer held by this task.
- Latest full runner, using a fresh label and real retained PostgreSQL:
  `.venv\Scripts\python.exe analysis/phase7i2-structure-victory/run_tests.py <fresh-label>`.
  Never run an older phase runner against this candidate.
- The original venv interpreter repair remains in place. See
  [dependencies](analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md),
  [database operations](server/persistence/README.md),
  [combat operations](server/combat_gateway/README.md),
  [hall operations](server/dev_gateway/README.md) and
  [device overlays](dev-overrides/README.md).

## Carried gates

- N1 intro-disconnect expected failure; F2 WAN backpressure; F4 simultaneous selection.
- UDP/KCP loss/reorder/redundancy, reconnect/state reconstruction and external
  SendGameLoaded parity. Movement remains TCP.
- D1-D3 trace reset/push-out/target-bound movement, door-68 OBB parity and fresh
  dynamic registry ownership before authentic collision mutation.
- INFERRED bullet flight, sight, polled native triggers and building-assist boundary.
- Accurate result KDA/objective statistics, tower level-up over time, natural full-health
  structure chains, arbitrary geometry/effects, full fog/AOI and concurrent production matches.
- 7H-2 dedicated live chase-cancellation check and source 200 ms rocker early-clear nuance.
- Stock capture boundary remains 180 s; only phase-local observation windows changed.
- 7G-2B F1 cooldown UI rescale omission remains owner-accepted to 7K.

Detailed qualifications and evidence tiers belong in the phase report and unresolved file.
