# MSW revival analysis handoff

Updated: 2026-10-21. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**Phase 7J-2 (continuous minion waves) is owner-committed at `94ae3ce`** on `main`, including the
Opus review fixes ([final review](analysis/phase7j2-continuous-waves/FINAL_REVIEW.md),
[report](analysis/phase7j2-continuous-waves/REPORT.md)). Latest full suite:
**983 run / 982 successful / N1 sole expected failure** (`tests-opus-review-final-2.json`, real
retained PostgreSQL, pins v11). Original-client attempt 3 passes LW1-LW8 for the final code.

**Phase 7 master scope v2 is ACCEPTED and published**
([SCOPING_v2.md](analysis/phase7-master-scope/SCOPING_v2.md); acceptance record
[OWNER_ACCEPTANCE.md](analysis/phase7-master-scope-revision-v1/OWNER_ACCEPTANCE.md)). It governs all
remaining Phase 7 work; v1 ([SCOPING.md](analysis/phase7-master-scope/SCOPING.md)) is preserved.
Target: PvE Clash Easy with exactly five humans against five Easy-grade bots, all 91 kits and all
100 buyable items, proven on five genuine original clients. The publication changed documents only;
it is uncommitted.

Engine today (no dedicated-server parity claimed): match runtime, economy, hero lifecycle, organic
basic attacks, towers and structure victory, continuous waves, EQ-1's seven items. Five heroes are
hostable and only 1001 attacks. No skills, bots, jungle, tower levelling or five-human container yet.

## Next action

**7K-0, kit contract and oracle spike** (no production code), scoped and executed by Sol from
[SCOPING_v2.md](analysis/phase7-master-scope/SCOPING_v2.md) §11 and §18 and the accepted
[7K-0 outline](analysis/phase7-master-scope/7K0_OUTLINE_v2.md). Its reversible native probes,
read-only Hero Training trace pilot and passive input capture are authorized.

- 7J-3 (map-unit level timer for towers) may run beside 7K-0 (D-8). Nothing else starts until 7K-0
  is reviewed, owner-accepted and committed.
- 7K-0's proposed GB bounds and any GM classification need owner approval before 7K-1A uses them.
- Five-client provisioning: planning approved; execution must be coordinated with the owner.

## Retained environment and operations

- ARM64: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Read-only headless arm64-final only; interactive Ghidra is ARMv7.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`. Do not alter existing instances
  for five-client work without coordinating with the owner.
- Last device sessions (7J-2) restored 113 documents/configs and original packages/NPKs
  byte-identically; retained guest unchanged.
- Database: two accounts/two players, fingerprints unchanged, never reset. Database and both gateways
  are stopped (`service-after-opus-review.json`).
- Latest runner, with retained PostgreSQL running and a fresh label:
  `.venv\Scripts\python.exe analysis/phase7j2-continuous-waves/run_tests.py <fresh-label>`.
  Never run an older phase runner. `gameplay_ui.py` needs Pillow (system Python); the venv lacks it.
- Operations: [database](server/persistence/README.md), [combat](server/combat_gateway/README.md),
  [hall](server/dev_gateway/README.md), [overlays](dev-overrides/README.md). Raw evidence stays
  ignored/private.

## Carried gates (disposition in SCOPING_v2 §10)

- N1 and F4: required in 7N-1. F2: local backlog bound in 7N-1; WAN only if five-client runs need it.
- UDP/KCP and reconnect: outside P7-COMPLETE (D-7). Disconnect policy: open until 7N.
- D1-D3/door-68 OBB/fresh registry: 7K-5B. Layer 0 only: C-FLY (7K-5A) and C-SPACE (tail).
- Inferred sight/trigger/bullet edges: re-measured in 7K-0. Crowding/pathfinding: C-PATH in 7K-0.
- Tower level-up: 7J-3. Results statistics: M13. Natural structure balance: 7N-3.
- 7G-2B F1 cooldown UI: 7K-1A. 7I-2 F3 immunities and 255 trailing default: generic packer and
  buff service, otherwise listed in 7P. EQ-1 replay-intent ambiguity, SendGameLoaded external
  parity and the stock 180 s capture boundary stay carried.
- Phase 8 (settlement, progression, ownership, talents, Classic PvP) remains separate.
