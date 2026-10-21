# MSW revival analysis handoff

Updated: 2026-10-21. Workspace: `D:\projects\superwar`.
Rules: [CLAUDE.md](CLAUDE.md). Milestones: [ROADMAP.md](ROADMAP.md).

## Current state

**Phase 7K-0 is Opus-reviewed: READY FOR OWNER CONTRACT DECISIONS**, research only, uncommitted
([final review](analysis/phase7k0-kit-contract/FINAL_REVIEW.md),
[report](analysis/phase7k0-kit-contract/REPORT.md),
[contract proposals](analysis/phase7k0-kit-contract/CONTRACT.md)). Latest full suite:
**997 run / 996 successful / N1 sole expected failure** (`tests-review-final.json`, real retained PostgreSQL): all 983 inherited tests plus 14
research-tool tests. Production remains owner-committed 7J-2 at `94ae3ce`.

7K-0 derives 32 pool kits, 13 exhaustive checklists, typed notification inventory and 43 matrix rows.
149 ARM64 native cases repeat exactly. After review they classify as **38 GX / 50 GB / 61 GM-candidate
case projections**: about eleven API slices on a narrow measured domain (±x headings at speed 100,
orientation-0 shapes, x-axis motion). Seven GM candidate groups stay open. No bound or GM exception is
owner-approved. Training pilots 1001/1014 are **NO-GO for an unconditional tier-T oracle**.

**Phase 7 master scope v2 is ACCEPTED and published**
([SCOPING_v2.md](analysis/phase7-master-scope/SCOPING_v2.md); acceptance record
[OWNER_ACCEPTANCE.md](analysis/phase7-master-scope-revision-v1/OWNER_ACCEPTANCE.md)). It governs all
remaining Phase 7 work; v1 ([SCOPING.md](analysis/phase7-master-scope/SCOPING.md)) is preserved.
Target: PvE Clash Easy with exactly five humans against five Easy-grade bots, all 91 kits and all
100 buyable items, proven on five genuine original clients. The publication changed documents only;
it is owner-committed at `d13025f` (the verified 7K-0 entry HEAD).

Engine today (no dedicated-server parity claimed): match runtime, economy, hero lifecycle, organic
basic attacks, towers and structure victory, continuous waves, EQ-1's seven items. Five heroes are
hostable and only 1001 attacks. No skills, bots, jungle, tower levelling or five-human container yet.

## Next action

**Owner decides FINAL_REVIEW §8 (O1-O13)**, then accepts and commits 7K-0. The exception register
is open work, not completed heroes. **7K-1A is blocked** until C-SHAPE (rotation, ties, `IS_SIGHT`)
and the 1001 spl2 non-penetrate LEAP landing are resolved. The review recommends a targeted 7K-0
continuation (FINAL_REVIEW §9) over GM for those slices.

- 7J-3 (map-unit level timer for towers) may run beside 7K-0 and its continuation (D-8). Nothing
  else starts until 7K-0 is owner-accepted and committed.
- 7K-0's proposed GB bounds and any GM classification need owner approval before 7K-1A uses them.
- Five-client provisioning: planning approved; execution must be coordinated with the owner.

## Retained environment and operations

- ARM64: `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Read-only headless arm64-final only; interactive Ghidra is ARMv7.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`. Do not alter existing instances
  for five-client work without coordinating with the owner.
- All nine 7K-0 device sessions restored 113 documents/configs and original packages/NPKs
  byte-identically; retained guest unchanged. Raw captures and backups remain private.
- Database: two accounts/two players, fingerprints unchanged, never reset. Database and both gateways
  are stopped (`analysis/phase7k0-kit-contract/service-after.json`).
- Latest runner, with retained PostgreSQL running and a fresh label:
  `.venv\Scripts\python.exe -X utf8 analysis/phase7k0-kit-contract/run_tests.py <fresh-label>`.
  Never run an older phase runner. `gameplay_ui.py` needs Pillow (system Python); the venv lacks it.
- Operations: [database](server/persistence/README.md), [combat](server/combat_gateway/README.md),
  [hall](server/dev_gateway/README.md), [overlays](dev-overrides/README.md). Raw evidence stays
  ignored/private.

## Carried gates (disposition in SCOPING_v2 §10)

- N1 and F4: required in 7N-1. F2: local backlog bound in 7N-1; WAN only if five-client runs need it.
- UDP/KCP and reconnect: outside P7-COMPLETE (D-7). Disconnect policy: open until 7N.
- D1-D3/door-68 OBB/fresh registry: 7K-5B. Layer 0 only: C-FLY (7K-5A) and C-SPACE (tail).
- Inferred sight/trigger/bullet edges: re-measured in 7K-0 on a narrow domain. Crowding stayed
  unmeasured (7K-0 fixture defect); general pathfinding is a C-PATH GM candidate.
- Tower level-up: 7J-3. Results statistics: M13. Natural structure balance: 7N-3.
- 7G-2B F1 cooldown UI: 7K-1A. 7I-2 F3 immunities and 255 trailing default: generic packer and
  buff service, otherwise listed in 7P. EQ-1 replay-intent ambiguity, SendGameLoaded external
  parity and the stock 180 s capture boundary stay carried.
- Phase 8 (settlement, progression, ownership, talents, Classic PvP) remains separate.
