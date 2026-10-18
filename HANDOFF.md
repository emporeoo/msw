# MSW revival analysis handoff

Updated: 2026-10-18. Workspace: `D:\projects\superwar`.

Current state and immediate next action only. Rules: [CLAUDE.md](CLAUDE.md).
Milestones: [ROADMAP.md](ROADMAP.md). Detailed evidence stays in each phase folder.

## Current state

**Phase 7H-2 organic hero combat is CLOSED.** It was independently reviewed (SOUND WITH
REQUIRED FIXES), and all four repairs are applied. The owner accepted the verdict and
approved the two-enemy positioning fixture strictly as a bounded mechanism proof. No v5
device run is required ([decision](analysis/phase7h2-organic-hero-combat/owner_closure_decision.json)).
The owner handles Git; no staging, commit or push was performed. Baseline HEAD remains
`c0979de702c851aaf5191ad02fd1af5d0c69b30e`, branch `main`.
[Final review](analysis/phase7h2-organic-hero-combat/FINAL_REVIEW.md),
[report](analysis/phase7h2-organic-hero-combat/REPORT.md),
[limits](analysis/phase7h2-organic-hero-combat/unresolved.md).

CONFIRMED source/integration: owned human Captain America 1001/current 100101 can
attack genuine enemy heroes in either registered faction. The existing match runtime
owns chase/collision movement, animation-timed primary/secondary physical damage,
repeat/combo/streak/bounty settlement, damage assists versus proximity shares and
human death/reborn intent/lane reset. No general navigation, other caster kits,
shields/buffs/interceptors, tower attacks or bot AI was added.

Review repair R1: an original rocker press or release more than 200 ms after a hero chase
starts now breaks the chase, as in the source. Previously the joystick was ignored during
a chase.

CONFIRMED original client, on the pre-repair v4 bytes (the repaired paths were not
exercised in that run): normal joystick then attack UI,
16 authentic 489 commands, short chase, 27 animation-hit callbacks, secondary damage,
two distinct enemy kills, +260 then +200 killer gold, four proximity reward recipients,
161/161 tracked receiver completions and zero errors. Full-HP source-well returns
were received. Original minimap camera shows Iron Man's returned model and Captain
America's label/full bar and partly occluded model. The complete spawn animation
was not captured. Initial x/z overrides for two existing full-health enemies are
disclosed in the [fixture design](analysis/phase7h2-organic-hero-combat/FIXTURE_DESIGN.md);
this does not prove natural traversal between bases. Damaging assists, same-victim
repeat cycles, third+ kills and human attack-death recovery remain source/integration
tier. [Final live record](analysis/phase7h2-organic-hero-combat/live/verified-attempt-4.json).

Current full suite after the review repairs: **697 run / 696 successful / N1 only**, with
zero failures, errors, skips, unexpected successes or exclusions; real PostgreSQL included.
[tests-opus-review-1.json](analysis/phase7h2-organic-hero-combat/tests-opus-review-1.json).
The owner approved exactly five versioned contract replacements. Original test files,
freezes and evidence remain byte-identical; the runner records each replacement and
restores its in-memory method afterward. There are 48 unique new methods, with five
also invoked at their historical contract slots. All 1,542 protected historical paths,
15 accepted 7G-2B scenarios/1,427 frames and three accepted 7H-1 scenarios are unchanged.
Five new scenarios repeat byte-identically.

7H-1 remains the independently reviewed, owner-approved controlled-trigger,
first-kill/no-assist milestone. Its 649/648/N1 record is historical, not the active
7H-2 contract. Earlier milestone status and detailed findings belong in ROADMAP and
their reports. No original dedicated-server parity is claimed.

## Next action

The owner commits 7H-2. The next milestone has not been scoped; wait for the owner to
scope it. Do not start a later milestone or stage, commit or push without the owner
asking.

## Retained environment and operations

- Client ARM64 SHA-256:
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Read-only headless `arm64-final` only; interactive Ghidra is ARMv7. This is client
  native used as a stand-in, not the original dedicated server. New selection work
  is static-instruction evidence; no new runtime native boundary differential.
- MuMu primary `adb connect 127.0.0.1:16384`, secondary `16416`. All four live-attempt
  cleanups verified 113 documents, config and package/NPK bytes restored, retained
  guest unchanged, generated overlay removed and app stopped.
- PostgreSQL retained **2 accounts /2 players**, public schema/migration and retained
  rows equal accepted closure. Initially stopped and stopped again. No reset. Owned
  proof/gateway/watcher processes stopped; 22104/22105/22114/22115/55432 free. See
  [environment integrity](analysis/phase7h2-organic-hero-combat/environment-integrity.json).
- Current full runner, with PostgreSQL started:
  `.venv\Scripts\python.exe analysis/phase7h2-organic-hero-combat/run_tests_approved.py <fresh-label> --pins 5`.
  Stop DB afterward if initially stopped. Every older phase runner and the pre-approval
  7H-2 diagnostic runner is historical; do not use them for current acceptance.
- [Database operations](server/persistence/README.md),
  [combat operations](server/combat_gateway/README.md),
  [hall operations](server/dev_gateway/README.md), [device overlays](dev-overrides/README.md).
  Local-only prerequisites remain in
  [DEPENDENCIES](analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md).

## Carried gates

- N1: peer leaves before intro transitions, intentional expected failure.
- 7H-2 carry-forward to future movement integration: original-client verification of
  joystick chase cancellation (repaired after the live run), and the unmodelled source
  `_moveCheckRocker` early clear of the 200 ms rocker cooldown.
- F2: WAN backpressure/queue policy before WAN or more than two peers. Match-lock
  socket I/O and cross-thread ending issues were repaired in 7G-2A.
- F4: simultaneous duplicate hero selection before arbitrary selection.
- UDP/KCP loss/reorder/redundancy; current movement remains TCP.
- Reconnect/state reconstruction and external SendGameLoaded parity UNKNOWN.
- D1-D3 trace reset, push-out timing and target-bound movement, Door-68 OBB parity
  and fresh dynamic-registry ownership before authentic collision mutation.
- Stock `entry`/`sync`/`move` gateway's 180 s capture boundary remains. Longer prior
  proof runs use phase-local drivers; no production duration change in 7H-2.
- 7G-2B F1 attack-speed cooldown UI rescale omission remains owner-accepted to 7K.
- Full fog/AOI, arbitrary geometry/effects and concurrent production matches remain
  unproved. NB-1 is resolved in 7F-2; 7G-1 review repairs remain applied.
