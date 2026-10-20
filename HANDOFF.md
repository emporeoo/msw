# MSW revival analysis handoff

Updated: 2026-10-20. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**Phase 7J-1: independently reviewed — FIXED, READY FOR OWNER FINAL ACCEPTANCE.**
[Final review](analysis/phase7j1-first-wave/FINAL_REVIEW.md),
[report](analysis/phase7j1-first-wave/REPORT.md). Full source first wave of **24 soldiers**,
all lanes and both factions, measured mid detours; default-off `--waves --stage move`,
`max_waves=1`. The review corrected non-source 128 packets and a lost cooldown retick on
soldier death, plus three node-level AI deviations, in `soldier_combat.py`/`soldier_ai.py`
only (pins v7/v8; candidate golden v1 kept, successor `golden_wave_v2.json`).

**926 run / 925 successful / N1 sole expected failure** (`tests-opus-review-2.json`), real
retained PostgreSQL. Historical seals/goldens, 1,886 protected paths and the 154 frozen
7J-0 files are preserved; 7J-0 replay 11/11 exact (34 records); new oracle 6/10 exact with
labelled ULP/chase residuals.

Original client: attempt 7 (pre-fix) passes L1-L6. Review attempt 8 on final production
passes L2-L6 (exact 38/52 and 33/39 last hits, live +24/+21 nearby shares, zero post-wave
errors); its strict L1 misses only one mid soldier's 105.6 ms delivery delay, and spawn and
movement bytes are unchanged from attempt 7. All eight device sessions restored, DB rows
identical. Sight, trigger edges, chase and bullet flight are INFERRED; no dedicated-server
parity is claimed.

HEAD is owner commit `7810efd` on main (7J-0). The 7J-1 candidate and review are
uncommitted. No staging, commit or push.

## Next action

Owner final acceptance and Git actions for 7J-1. Do not start 7J-2, EQ-2, 7K or another
milestone without owner scope.

## Retained environment and operations

- ARM64: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Read-only headless arm64-final only; interactive Ghidra is ARMv7.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`.
  Eight gameplay and two native sessions restored 113 documents/configs and original
  packages/NPKs byte-identically. All ten backup inventories agree; guest unchanged.
  App stopped, overlays removed, videos verified/pulled and temporary device copies removed.
- Retained database rows and migration fingerprints match entry: two accounts/two players.
  No reset. Database is stopped; both gateways are stopped.
- Latest runner, with retained PostgreSQL running and a fresh label:
  `.venv\Scripts\python.exe analysis/phase7j1-first-wave/run_tests.py <fresh-label>`.
  Never run an older runner for this candidate. Latest full suite: `tests-opus-review-3.json`.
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
  7G-2B cooldown UI limitation to 7K. Continuous/scaled/special waves remain 7J-2.
- 7I-2 F3/default immunities; old economy 255 trailing-default discrepancy; 7G-1 score/P4
  erratum. Equipment-only 255 explicitly includes True.
- EQ-1 cannot identify replay intent in identical 496 messages without an ID; valid
  duplicate buys remain allowed. Phase 8 progression/settlement remains separate.
