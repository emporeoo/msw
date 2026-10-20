# MSW revival analysis handoff

Updated: 2026-10-20. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**Phase 7J-0: independent Opus review ACCEPTED (no fixes needed); ready for owner final
acceptance.** [Final review](analysis/phase7j0-native-movement/FINAL_REVIEW.md); rerun
826/825/N1 (`tests-opus-review-1.json`), replay 11/11 exact, pins v9 unchanged.
One server-controlled scripted 4039 soldier
visibly walks three segments and stops in the original Android client. Owner addendum
v2 resolves the acceptance/sight conflict while preserving all frozen originals.
[Completion report](analysis/phase7j0-native-movement/COMPLETION_REPORT_2026-10-20.md),
[review entry point](analysis/phase7j0-native-movement/COMPLETION_REVIEW_PACKAGE.md),
[approved addendum](analysis/phase7j0-native-movement/OWNER_DECISIONS_ADDENDUM_v2.md).

All 11 captured native trajectories and all 34 soldier-own WALK/STOP records are exact.
This does not claim full native faction-record or sight parity. The fixture uses the
source-supported explicit visibility entitlement, faction-1 143 and ordered opcode-6
AOI-entry/current-state refresh. Native sight eligibility, full C8 near/far observer
parity, complete AOI/general visibility, minion AI and waves are deferred explicitly.

CONFIRMED original-client proof: 32 distinct intermediate moving positions over
3.401 s, three segments, run then idle animation, final error 0.6603 units and zero
receiver/HandleAIMovement exceptions. One server path command; no client movement input.
Initial hero/fixture positions and the scripted path are disclosed test staging.
No original dedicated-server parity claim.

Full suite: **826 run / 825 successful / N1 sole expected failure**, real retained
PostgreSQL, zero failures/errors/skips/new exclusions/unexpected successes.
`analysis/phase7j0-native-movement/tests-completion-final-2.json` verifies all inherited
seals/goldens and 1,886 protected historical paths. All 96 prior public phase files
remain unchanged. Only existing `combat_damage.py` and `match_runtime.py` have authorized
production successors; `ai_movement.py` is new. No Git staging, commit or push.

Entry/current HEAD is owner commit `e4279e4` on main, containing the independently
reviewed EQ-1 equipment core. The 7J-0 candidate is uncommitted and independently
reviewed. Master Phase 7 M1-M9/M10 policy remains unchanged.

## Next action

Owner final acceptance of 7J-0, then owner Git actions.
Do not start 7J-1, EQ-2, 7K or another milestone without owner scope.

## Retained environment and operations

- ARM64: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Existing Stage A native evidence retained; no additional native differential.
  Read-only headless arm64-final only. Interactive Ghidra is ARMv7.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`.
  Five completion sessions each restored 113 documents, configs, packages and NPKs
  byte-identically; retained guest unchanged, app stopped and overlays removed.
  The temporary video was verified/pulled/removed. Raw evidence stays ignored/private.
- PostgreSQL was stopped at entry, started without reset, and is stopped again with
  data retained. Two accounts/two players and migration fingerprints match entry.
  Gateway processes exited. See completion environment/integrity records.
- Latest full runner, with retained PostgreSQL running and a fresh label:
  `.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py <fresh-label>`.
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
