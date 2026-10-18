# Phase 7H-2 independent review (Opus)

Reviewer: Claude Opus 5.5 (independent of the Codex implementer). Date: 2026-10-18.
Baseline `c0979de702c851aaf5191ad02fd1af5d0c69b30e`, branch `main`, working tree as
handed over. No staging, commit or push. Part A was written and frozen before any
repair; Part B records repairs and reruns. Part A is not edited after freezing.

## Part A: original findings (frozen before repairs)

### A.1 Method

Read in the prescribed order: CLAUDE, HANDOFF, ROADMAP, frozen SCOPING/scope_freeze,
SCOPING_ADDENDUM, REPORT, unresolved, FIXTURE_DESIGN, TEST_SUPERSESSION_PROPOSAL,
owner_approval, pin_supersession/v4 pins, both runners, the full production diff, all
43 new tests, the oracle and golden generator, then the live/provenance/integrity records
and private originals. Every source claim below was checked against
`recovered-client/original/py/` read as text only. No recovered Python was executed.

Independent native work: hash-gated the installed ELF
(`63a1f6e4…914e9f`), then ran my own read-only/noanalysis headless exports of
`arm64-final` (the mapped-image gate `cc69ceb7…16b6c` passed in each). Logs confirm
"Discarding changes" for each run. Raw output is in `private/opus-review/` only.
Interactive Ghidra (ARMv7) was not used.

### A.2 Defects

**R1 (HIGH): the original joystick cannot break a hero chase; rocker input is erased.**
`BasicAttack.update_movement` overwrites `movement.direction` with the chase heading and
then sets it to `None` in `finally`. The joystick `move` command cancels intent only
when `entered` is set, and `entered` is only set when a cast starts. A pure chase
therefore ignores the joystick indefinitely, and the player's direction is discarded
every frame. Source: chase start sets a 200 ms rocker cooldown (`6618fc92.py` 551–552,
`moveRockerCooldown`). After it expires, `moveSetRockerO` (`835127e4.py` 252–264) clears
`move_unit` and `chase_info` (breaking the chase callback) and applies the rocker. A
rocker release does the same. Reproduction (host, scratch script):
`organic(target_position=(200,-10))`, attack, advance to 1000 ms, receive original
action-1 rocker `[31416, 0]` (directly away) and enqueue `move`. Advance to 3000 ms.
Observed: the hero moved **+72 units toward the target**, chase still active, and
`direction=None`. Because chase has no navigation by design, an obstructed chase traps
the player until the target dies or a 297 arrives. CONFIRMED by code and reproduction.
Live impact: attempt-4 `events.jsonl` has rocker inputs only at 352.5–353.3 s (release
at 353.3 s) and attack commands from 368.5 s. No rocker input occurred during any chase,
so the defective path was not exercised live (CONFIRMED from the private log).

**R2 (LOW): rear-extension victims are ordered by distance from the hero, not from the
query centre.** The ARM64 aggregate core `0xa31eac` sorts by squared distance from its
query centre (my export). For the rear rectangle that centre is
`pos - direction*length*0.5` (`8abb5d16.py` SelectByRectangle). `secondary_targets` sorts
extension hits by hero-centre distance. Only the order of two or more rear victims
(damage/settlement/packet order) is affected; membership is unaffected. CONFIRMED static.

**R3 (LOW): stale production docstring.** `MatchRuntime._phases` still says the reserved
500_2 slot "runs no hero combat-status work". It now calls `combat_status_phase()`.

**R4 (LOW, test evidence): three approved replacement slots assert less than the approved
proposal text.** The approval maps five historical IDs to new methods, and the proposal
describes each assertion. Gaps in the slot itself:
- *Scheduled repeat*: the proposal says "a unique scheduled second event settles once,
  and duplicate event identity remains inert". The slot asserts the duplicate identity
  and late-damage inertness, but not that a unique second scheduled event settles.
  This is compensated elsewhere: `test_repeated_kills…` settles four unique scheduled events.
- *Nearby ally*: the proposal says "outside 103 does not". The slot omits it. This is
  compensated by `test_exact_proximity_boundary…` (103.00001), but the historical slot
  originally carried that 130-unit negative case itself.
- *Secondary*: the proposal says "outside, allied, dead and building units are excluded".
  The slot covers outside and allied. Dead is covered by another test. Building exclusion
  is asserted by no test; it holds structurally because buildings are never candidates.
The other two slots match their proposal text. None of the five weakens a historical
standard: each historical assertion was a deliberate refusal of behaviour that the
frozen scope now requires, and each new behaviour is source-backed (below).

### A.3 Scope challenges (decisions)

**S1 Positioning fixture: ACCEPTED with a disclosure correction.** The frozen scope allows
"one existing idle enemy's source-backed positioning fixture", with owner approval for
any material change of proof meaning. The fixture moved *two* existing enemies, and the
second is what enables the live secondary hit and the second kill. FIXTURE_DESIGN states
the owner "explicitly permits" source-justified fixtures, but the repository has no
recorded approval text for the two-enemy variant (owner_approval.json covers only the
five tests). The fixture changes only initial x/z through ordinary construction;
identity, HP, armor, combat input and well respawn stay genuine. Gate 8 does not require
natural traversal. I accept it as satisfying gate 8's mechanism proof, but the two-enemy
deviation from the frozen wording should be acknowledged by the owner. It does not need
re-scoping.

**S2 Live assist coverage: ACCEPTED.** Gate 5 requires distinct, tested damaging-assist
and proximity semantics. Gate 8 requires live death/reward/respawn, not live damaging
assists. Damaging assists need a second damaging participant. Bots and synthetic players
are excluded and the scope forbids inventing a bot dependency. Live proximity shares
(four recipients, +25/+9, no KDA) are genuine. Damaging assists, same-victim repeat cycles
and third+ kills remain host-integration tier, and the report labels them correctly.

**S3 Respawn animation: ACCEPTED as visual-partial.** Gate 8 requires completed receivers
and visual inspection, not a complete spawn animation. Both 247 handlers completed;
the authoritative state shows full-HP well returns. My inspection of
`a4-both-reborn-at-well.png` shows Iron Man clear at the enemy well, with the Captain
America label overlapping Iron Man's and the model occluded. That screenshot was taken
after the gateway proof ended, as disclosed. The visual tier is partial, as reported.

**S4 Human death/reborn: integration tier only.** The human never died live, which the
report discloses. Gate 6 is satisfiable at host-integration tier. Not a gate failure.

### A.4 Verified (CONFIRMED unless marked)

- *Command and target integrity*: two-item 489 decode and ownership; registry identity,
  faction, dead, space and selection checks at acceptance; identity, space and immunity
  rechecked at hit, while selection is not rechecked (source `SpellHit` checks only
  dead and distance). Detached deepcopy references are rejected. The soldier-only
  execution rule (`977033b8`) is gated on `unit_type == 4`.
  The start range equals `_IsDistanceOk`/`_GetChaseDistance` (`6618fc92.py` 358–375):
  edge distance `> d+5` refuses, then a strict snapshot test `< d + target.model_radius`
  applies. `GetDistanceUnitToUnit(..., False)` subtracts the target radius only
  (`7d81771c.py` 77–85). The hit bound `> 2d` matches `7640e35a.py` SpellHit. The chase
  goal `0.7*d + radius` matches `6618fc92.py` 547–557. The snapshot deque is
  per-frame, maxlen 3, cleared on death (`d05580fa.py`, `61300108.py` 440).
- *Secondary*: fan first, then rear 10×15 rectangle (`2be7295f.py` DEFAULT_EXTEND_ARGS,
  EXTEND_SHAPE_TYPES, union-then-ignore). Primary and buildings are excluded
  (`unable_type 6`, `ignore_list`). My ARM64 exports confirm: circle `0xa3266c`
  `(Δx²+Δz²) <= (r + unit[+0x34])²` in float32, `cset le`; fan `0xa324a0` atan2f, +2π
  (double) when negative, ±10π sanity clamp, normalisation to (−π, π],
  `|diff| <= half` with no radius expansion; rectangle `0xa318d0`
  `|d·a1| <= r1 + radius` and `|d·a2| <= r2 + radius`.
  **New independent result**: the axis alignment of the rear rectangle, previously
  unverified because the tests use orientation 0 only, is CONFIRMED. `vector_to_euler`
  (`0xca2848`) stores yaw = `atan2f(-z, x)`. Python passes `-yaw` and the core calls
  `0xa767e8(-param)`, which stores `(cos φ, −sin φ, sin φ, cos φ)`. Hence axis 1 is
  ±facing paired with half-length 5, and axis 2 is perpendicular with half-width 7.5,
  as implemented. Residual: atan2f/sincosf versus double atan2 can differ by one ulp
  at exact boundaries. Unsupported secondary branches raise before any HP mutation
  (preflight includes lethal-victim settlement checks).
- *Chase and lifecycle*: one RLock is shared by runtime and combat, and 500_2 runs under
  it. Death cancels cast, repeat, chase and queue, stops the lane and clears snapshots.
  Reborn resets the same lane and mapper position and trace and clears intent. Dead
  movement is inert while ping still replies. Disconnect, OVER and close clear chase.
  No socket I/O under the lock was added.
- *Repeated settlement*: `_kill_hero_event` matches `RecordKillHeroCount`
  (`7d99c710.py` 214–284) line for line: combo increment before the first-blood branch,
  interval chosen before the increment, COMBAT_LIST index, streak suppression via
  `enter_combat_first_kill`, SEVENTH-per-three, END only when `add_shot_down`, wipe-out,
  SINGLE_KILL only without damage assists, faction first blood. Bounty is computed
  before `statisticBeKilled` resets counters. Combat-status expiry matches `6832c884.py`
  1605–1615 (strict, dead skipped). `be_attacked` is cleared on reborn
  (`statisticOnReborn`).
- *Assists*: `ExtractAssistsInfo` (`7d99c710.py` 120–186): inclusive window, reverse
  tick order, dead eligible, same-faction and killer removed. `_CalcGoldAndExp_Hero`
  (`6832c884.py` 1163–1205): proximity is added only to the local reward list, with
  centre distance `<= 103` and dead allies included (`GetHerosByFaction` includes the
  reborn dict); assists precede the killer; gold precedes EXP; `int(assist_gold/n)`;
  weight `ExpKillWeightProto[n+1]`. The KDA assist list is the damage list only, so
  proximity gives no KDA. Source proximity order is a Python-2 set (UNKNOWN); the
  project uses registry order. 286 matches the client handler (`01913d0a.py` 1787,
  one unit argument).
- *Oracle*: `combat_oracle.py` recomputes with Fraction over the 7H-1 extracted tables
  without importing production helpers. It is independent arithmetic over shared data.
- *Provenance*: the six production hashes in `provenance-attempt-4.json` equal the
  current files and the v4 pins.
- *Publication*: `private/` and `__pycache__/` are ignored; the final audit has zero
  findings, an unchanged HEAD and an unstaged index.

### A.5 Acceptable limitations (not defects)

No native runtime boundary differential; one-ulp trig at exact boundaries; proximity and
assist tie order; fail-closed whole-hit rejection if a secondary candidate is in grass,
invisible or a non-target soldier (the project never sets these); no navigation around
obstacles; carried N1, F2, F4, UDP/KCP, reconnect and D1–D3 gates unchanged.

### A.6 Original verdict (frozen)

**SOUND WITH REQUIRED FIXES.** R1 must be fixed before closure because it is a real
loss-of-control defect in the scoped chase deliverable (gate 2: "stop … cancel chase").
R2–R4 are small and should be fixed in the same pass. S1 needs an owner acknowledgement,
not a re-scope. No further accepted-test supersession is needed.

<!-- PART A FROZEN -->

## Part B: repairs, reruns and closure

Part A SHA-256 at freeze: `cec8a42230240ed24ef82d6e2a6dd6b43f4c050b73342a1c7a72c6f5b59409dc`.
A private copy is kept at `private/opus-review/FINAL_REVIEW-part-a-frozen.md`.

### B.1 Repairs (bounded to 7H-2; no re-scope; no additional supersession)

| ID | Change | File |
|---|---|---|
| R1 | A new chase records its start tick and clears the rocker, as source `MoveToUnit` does. A `move` or new chase-only `release` command at or after start + 200 ms breaks the chase (`moveSetRockerO`); before that the rocker is ignored. The chase step restores, rather than erases, rocker input received since the last frame. An applied action-2 release queues `release`, which never affects auto-attack repeats. | `basic_attack.py`, `gameplay_start.py` |
| R2 | Extension victims sort by distance from the rear rectangle centre. | `basic_attack.py` |
| R3 | `_phases` docstring corrected. | `match_runtime.py` |
| R4 | The replacement definitions now also assert a unique second scheduled event settling once after respawn, a 130-unit ally outside the share radius, and dead and building exclusion. Five R1/R2 detection tests were added. | `test_phase7h2_hero_combat.py` |

The README documents the rocker rule and the `--pins 5` runner. Exact v4→repaired hashes
and reasons are in `review_repairs.json`. The new pins are `implementation_pins_v5.json`
(`ffc8311a…1f37`); v1–v4 are untouched.

Detection: against a scratch copy with only R1/R2 reverted, four new tests fail:
- `[16, 17, 18] != [16, 18, 17]`;
- the chase stays active after a rocker press;
- the chase stays active after a rocker release;
- the release is not queued.
The inside-cooldown guard passes both ways by design. The INFERRED simplification is
that the source's early cooldown clear on a large direction change (`_moveCheckRocker`)
is not modelled; input inside 200 ms is simply ignored.

### B.2 Reruns (exact)

- **Full regression**: `run_tests_approved.py opus-review-1 --pins 5`.
  - Result: **697 discovered / 697 run / 696 successful**. The only expected failure
    is N1 (`test_phase7d1_review…reparents_peer_unit`). There were zero failures,
    errors, skips and unexpected successes, no exclusions, coverage was complete,
    real PostgreSQL was verified, and there were no clock cleanups.
  - Composition: 649 historical slots, with exactly five running the approved
    definitions and logged as such; plus 48 new methods, which are the previous 43
    plus 5 R1/R2 tests.
  - The runner re-verified 1,542 protected historical paths, the scope freeze and the
    87 source hashes before and after. Record: `tests-opus-review-1.json`.
  - No older runner was run; `tests-approved-1.json` and all earlier records are
    unchanged.
- **Goldens (same run)**:
  - 15 sealed 7G-2B scenarios / 1,427 frames:
    `2df0c2db…7497689`, seal `a7b6c4e0…218c` unchanged.
  - 3 7H-1 scenarios: `09e26578…4f4b`.
  - 5 7H-2 scenarios: `6a16aa90…3022`, byte-identical to `golden_candidate_v2.json`.
  - The repairs do not touch any golden scenario path. The 7H-2 candidate asserts
    oracle numbers before serialization. The assist and proximity scenarios use
    controlled events and remain mechanism tier.
- **PostgreSQL**:
  - Initially stopped: `dev_db status` failed and no listener was on 55432.
  - Started without reset; healthy at 2 accounts / 2 players with migration
    `001_guest.sql` `a684c5e5…71d5`.
  - Stopped again after the run: `dev_db stop` reported data retained and no listener
    remained on 55432. The other `postgres.exe` processes on port 5432 are a separate
    system install.
- **Live correlation**: `analyze_live.py opus-correlation-1` over the attempt-4 private
  originals. All of these are equal to `verified-attempt-4.json`:
  - the passed flag and all 17 checks;
  - the 16 authentic commands (unit 43/"11", slot 1, targets 17×9 then 16×7, auto false);
  - 27 hits;
  - 161/161 receivers;
  - the lifecycle;
  - zero errors;
  - the evidence hashes.
  I independently decoded the 489 timeline from `events.jsonl`, and the driver contains
  no input or damage injection: it asserts `not scheduled and not results` every frame.
- **Native**: four of my own read-only/noanalysis `arm64-final` exports (circle, fan,
  rectangle, core, `vector_to_euler`, sincos). Each log shows "Discarding changes".
- **Not rerun**:
  - No device run: the live tier remains attempt 4 on v4 bytes.
  - No native runtime boundary differential: none exists.
  - Device restoration records for attempts 1–4 were inspected, not repeated.
    All restored 113 documents, config, APK/OBB/native/NPK and the guest, removed the
    overlay and stopped the client.

### B.3 Publication safety

The audit ran after all documentation edits, first as `publication_audit.py opus-review`
and then as `opus-review-final` after this sentence was added.

- Result: every proposed non-ignored path was checked, with **zero findings** in both
  runs. The second run also covers the first run's record.
- All 1,542 protected historical paths were verified.
- The index was unstaged, HEAD was unchanged, and private evidence remains ignored.
- The proposed paths contain no credentials, device identifiers, proprietary source or
  assets, or raw captures.

Raw native exports, logs, screenshots and backups stay in the ignored `private/`.

### B.4 Closure verdict

**ACCEPT 7H-2 for closure within its frozen bounds**, conditional on the owner
acknowledging S1 (the two-enemy positioning fixture). All eight gates are met at their
stated evidence tiers:
- gates 1–7 at source, static ARM64 and integration tier, with the full suite green
  after repair;
- gate 8 from attempt 4: genuine original 489 input, physical hits, two deaths, rewards
  and respawn receivers, visual inspection, and restoration.

One residual applies to gate 8. Attempt 4 ran on v4 bytes, and its exercised path is
unaffected by R1/R2. It contains no rocker input during a chase and at most one secondary
victim per hit. This conclusion is INFERRED by code-path analysis; a v5 device run would
make it CONFIRMED. The owner may request one; it is not required by the gate text.

Not claimed: dedicated-server parity, general navigation, arbitrary kits, two-client
damaging-assist proof, complete spawn animation, natural cross-map traversal, or a
native runtime boundary differential. Carried unchanged: N1, F2, F4, UDP/KCP, reconnect,
D1–D3, the 180 s capture boundary, and 7G-2B F1.

## Part C: owner closure decision

The owner gave the following decision in a direct reply, recorded in
`owner_closure_decision.json`:
- The two-enemy positioning fixture is approved strictly as a bounded organic-combat
  mechanism proof, not as proof of natural cross-map navigation. This resolves S1.
- The closure verdict and disclosed limitations are accepted.
- A fresh v5 device run is not required.
- Two items are carried forward to future movement integration: original-client
  verification of the repaired joystick chase cancellation, and the unmodelled 200 ms
  rocker-cooldown nuance.

**7H-2 is CLOSED.** Git is left to the owner.
