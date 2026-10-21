# MSW revival analysis handoff

Updated: 2026-10-21. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**Phase 7J-2: Continuous Minion Waves is independently reviewed and FIXED: READY FOR
OWNER ACCEPTANCE.** Uncommitted.
[Final review](analysis/phase7j2-continuous-waves/FINAL_REVIEW.md),
[report](analysis/phase7j2-continuous-waves/REPORT.md),
[review package](analysis/phase7j2-continuous-waves/REVIEW_PACKAGE.md).
Explicit opt-in `--waves --wave-schedule continuous --stage move`. Default no-wave and
first-wave modes are preserved. First-wave goldens v3/v4 are byte-identical to accepted
v2, and continuous golden v2 is byte-identical to v1. No dedicated-server parity is claimed.

The review fixed one networking defect. Continuous journal compaction dropped rows that a
late-binding paired human lane needed, including live soldiers' creations. Compaction now
waits until every human lane has bound. It also tightened live-evaluator deleted-caster
matching; the verdicts are unchanged.

**983 run / 982 successful / N1 sole expected failure**, zero others
(`tests-opus-review-final-2.json`, real retained PostgreSQL, pins v11). Final-code
30-minute benchmark: mean 7.787 ms, p99 27.122 ms, max 49.581 ms. Original-client
attempt 3 passes LW1-LW8. Re-evaluation is identical, and that evidence remains valid
for the final code because the single-human journal is byte-identical. Paired
late-binding replay is integration tier only.

Baseline is owner commit `213347257fbb61f8634431d24cfa44169bc39489` (7J-1) on `main`.
Index empty. No staging, commit or push. 2,135 historical, 1,886 protected and
154 frozen 7J-0 paths are preserved.

## Next action

The owner reviews FINAL_REVIEW.md and accepts and commits 7J-2. Do not begin 7K, EQ-2,
jungle or matchmaking expansion until it is scoped.

## Retained environment and operations

- ARM64: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Read-only headless arm64-final only; interactive Ghidra is ARMv7.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`.
  All three 7J-2 sessions restored 113 documents/configs and original packages/NPKs
  byte-identically, checked against accepted 7J-1 backup; retained guest unchanged.
  App stopped, overlays removed, videos pulled/hash-verified, temporary copies removed.
- Database account/player/migration fingerprints unchanged: two accounts/two players.
  No reset. Database is stopped; both gateways are stopped (`service-after-opus-review.json`).
- Latest runner, with retained PostgreSQL running and a fresh label:
  `.venv\Scripts\python.exe analysis/phase7j2-continuous-waves/run_tests.py <fresh-label>`.
  Never run an older phase runner. Latest full record: `tests-opus-review-final-2.json`.
  `gameplay_ui.py` needs Pillow (system Python); the venv lacks it.
- Operations: [database](server/persistence/README.md),
  [combat](server/combat_gateway/README.md), [hall](server/dev_gateway/README.md),
  [overlays](dev-overrides/README.md). Raw evidence stays ignored/private.

## Carried gates

- N1, F2 WAN, F4; UDP/KCP, reconnect and external SendGameLoaded parity. Movement is TCP.
- D1-D3/door-68 OBB/fresh registry; inferred bullet/sight/trigger/building-assist edges.
- Full fog/AOI, crowding, natural full-health structure balance, result statistics,
  tower level-up over time, arbitrary effects and concurrent production matches.
- 7H-2 live chase cancellation and 200 ms rocker nuance; stock 180 s capture boundary;
  7G-2B cooldown UI limitation to 7K. Optional fresh 7J-2 native probes were not run.
- 7I-2 F3/default immunities; old economy 255 trailing-default discrepancy; 7G-1 score/P4
  erratum. Equipment-only 255 explicitly includes True.
- EQ-1 cannot identify replay intent in identical 496 messages without an ID; valid
  duplicate buys remain allowed. Phase 8 progression/settlement remains separate.
