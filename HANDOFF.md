# MSW revival analysis handoff

Updated: 2026-10-19. Workspace: `D:\projects\superwar`.

Current state and immediate next action only. Rules: [CLAUDE.md](CLAUDE.md).
Milestones: [ROADMAP.md](ROADMAP.md). Detailed evidence stays in each phase folder.

## Current state

**Phase 7I-1 is READY FOR OWNER ACCEPTANCE.** The independent closure review of the
owner-authorized reward/banner addendum is SOUND WITH REQUIRED FIXES, and the fixes are
applied ([closure review](analysis/phase7i1-tower-combat/CLOSURE_REVIEW_v1.md)). Repair R1:
462 now sends attacker/victim as ExtType 43 unit refs, as the source does; raw ints would
have raised in the original client's kill panel. The earlier
[review](analysis/phase7i1-tower-combat/FINAL_REVIEW.md) (SOUND WITH REQUIRED FIXES, applied)
is unchanged history. Nothing is committed, staged or pushed; the owner handles Git.
Baseline HEAD is still `c2978b733756be38444f50cc135b680f6fcaeb47`, branch `main`.
[Report](analysis/phase7i1-tower-combat/REPORT.md),
[limits](analysis/phase7i1-tower-combat/unresolved.md).

The review repaired a production path that could not receive hero→tower attacks and a
damage model misread in both directions. It also fixed the source tower-kill record (461,
recent-hero credit), the client bullet contract (every bullet had raised `KeyError: 21` in
the original client) and the warm-up, hate and frame order.

CONFIRMED in the original client (review-1/3, positioning-only spawn fixture):
- **Tower→hero:** hits 412/577/744/909, death, 461 naming the tower, and the well respawn,
  with the tower bullet now rendered.
- **Hero→tower:** the server chases into melee and lands hits of 8. The client's own tower
  HP read 5000 → 4992 → 4984 → 4976.

Tower destruction is CONFIRMED at integration tier through the production path; 7E-1
already proved the lifecycle live. The owner accepts the lack of one full-health live
destruction chain. New rewards and 462 are source/integration tier only: tier-1 pays
250 nearby gold plus 150 team gold, separately divided/truncated; no EXP formula is
present. Both factions receive 462, then the existing cure/tower death lifecycle with
the reward infos on the tower's 248. Exactly-once settlement is tested.
[Closure addendum](analysis/phase7i1-tower-combat/CLOSURE_SCOPE_ADDENDUM.md).

Current full suite: **759 run / 758 successful / N1 only**, real PostgreSQL, zero new
supersession ([tests-opus-closure-review-1.json](analysis/phase7i1-tower-combat/tests-opus-closure-review-1.json)).
All 1,622 protected paths and the 7H-1, 7G-2B and 7H-2 goldens are unchanged. The 7I-1
golden is `golden_tower_v2.json`; active pins are `implementation_pins_v5.json`, with v3/v4
preserved byte-identically. No dedicated-server parity is claimed.

7H-2 remains CLOSED at 697/696/N1 with its five owner-approved contract replacements. 7H-1
remains the reviewed 649/648/N1 controlled-trigger milestone.

## Next action

Owner acceptance of 7I-1 and its commit. Do not start 7I-2, or stage, commit or push,
without the owner asking.

## Retained environment and operations

- Client ARM64 SHA-256:
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Read-only headless `arm64-final` only; interactive Ghidra is ARMv7. This is client
  native used as a stand-in, not the original dedicated server. The 7I-1 review added one
  read-only lookup (`BULLET_TYPE_SMART_GUIDED = 3`,
  `analysis/phase7i1-tower-combat/native_bullet_types.json`).
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`. All 7I-1 cleanups,
  including review-1/2/3 (`live/device_integrity-review-*.json`), verified 113 documents,
  config and package/NPK bytes restored, retained guest unchanged, generated overlay removed
  and app stopped. See
  [environment record](analysis/phase7i1-tower-combat/environment-record.json).
- PostgreSQL retained **2 accounts / 2 players**, schema and migration set equal to entry.
  It was running when the closure review started and was left running, so 55432 is in use.
  No reset. No gateway or device processes run; 22104/22105/22114/22115 are free.
- The venv base interpreter `C:\laragon\bin\python\python-3.13` had been deleted. Its
  missing base files and stdlib were restored from a matching CPython 3.13.16 while keeping
  the existing `site-packages`; `.venv` works unchanged.
- Current full runner, with PostgreSQL started:
  `.venv\Scripts\python.exe analysis/phase7i1-tower-combat/run_tests.py <fresh-label>`.
  Stop DB afterward if it was initially stopped. Every older phase runner is historical; do
  not use them for current acceptance.
- [Database operations](server/persistence/README.md),
  [combat operations](server/combat_gateway/README.md),
  [hall operations](server/dev_gateway/README.md), [device overlays](dev-overrides/README.md).
- Local-only verification prerequisites:
  [DEPENDENCIES](analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md).

## Carried gates

- N1: peer leaves before intro transitions, intentional expected failure.
- 7H-2 carry-forward to future movement integration: original-client verification of
  joystick chase cancellation (repaired after the live run), and the unmodelled source
  `_moveCheckRocker` early clear of the 200 ms rocker cooldown. Neither was needed in 7I-1.
- 7I-1 carry-forward:
  - INFERRED bullet flight, sight model and polled trigger edges;
  - INFERRED native building-assist circle edge (radius value and gold range are
    source-confirmed);
  - no live observation of the 462 banner or reward popups; cure 248 info shape UNKNOWN;
  - match-end objective statistics do not yet include tower counts;
  - tower level-up over time not modelled
  (`analysis/phase7i1-tower-combat/unresolved.md`).
- F2: WAN backpressure/queue policy before WAN or more than two peers.
- F4: simultaneous duplicate hero selection before arbitrary selection.
- UDP/KCP loss/reorder/redundancy; current movement remains TCP.
- Reconnect/state reconstruction and external SendGameLoaded parity UNKNOWN.
- D1-D3 trace reset, push-out timing and target-bound movement, Door-68 OBB parity and fresh
  dynamic-registry ownership before authentic collision mutation.
- Stock `entry`/`sync`/`move` gateway's 180 s capture boundary remains; phase-local drivers
  extend it for bounded proofs. No production duration change in 7I-1.
- 7G-2B F1 attack-speed cooldown UI rescale omission remains owner-accepted to 7K.
- Full fog/AOI, arbitrary geometry/effects and concurrent production matches remain unproved.
