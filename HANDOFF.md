# MSW revival analysis handoff

Updated: 2026-10-18. Workspace: `D:\projects\superwar`.

Current technical state and immediate next action only. Rules: [CLAUDE.md](CLAUDE.md).
Milestones: [ROADMAP.md](ROADMAP.md). Detailed evidence belongs in `analysis/<phase>/`.

## 1. Current status

**Phase 7F-2 is complete and independently reviewed (SOUND WITH REQUIRED FIXES,
documentation-only, applied; [FINAL_REVIEW](analysis/phase7f2-organic-basic-attack/FINAL_REVIEW.md)).** The
original attack UI selects one stationary enemy 4039 and sends genuine 489 for the
retained level-1 Captain America 1001/current 100101. Source-timed physical attacks,
repeat, real movement/297 stop and resume, ten 100 hits plus 226 execution, one death,
+38 gold/+52 EXP and three later reward-retaining 235s are confirmed in one client.
[REPORT](analysis/phase7f2-organic-basic-attack/REPORT.md),
[REVIEW_PACKAGE](analysis/phase7f2-organic-basic-attack/REVIEW_PACKAGE.md),
[limits](analysis/phase7f2-organic-basic-attack/unresolved.md).

7F-2 is committed and pushed at `9ee3b34`.

**Phase 7G-1 is independently reviewed: SOUND WITH REQUIRED FIXES, all required fixes
(R1-R5) applied; BOUNDED-COMPLETE and ready to close**
([FINAL_REVIEW](analysis/phase7g1-match-end/FINAL_REVIEW.md)). One original client
confirms authentic surrender, 236/237/230, OVER/shutdown, direct-230 results,
normal hall return and fresh second combat without gateway restart. The owner
manually accepted the policy prompts. See the
[7G-1 report](analysis/phase7g1-match-end/REPORT.md). The accepted master roadmap is
[SCOPING](analysis/phase7-master-scope/SCOPING.md); D-1 is the future bounded bot
subset. R1 repaired paired match-end teardown when one peer's hall loop has exited
(source/tests tier).

7G-1 is committed and pushed at `4e78ff3`.

**Phase 7G-2A is complete, independently reviewed and committed at `3b92fbd`.** Each
match owns a single `MatchRuntime` clock, GUID-keyed lanes and an ordered journal;
sessions only drive and drain, and the S1-S6 send/lock violations are repaired
([FINAL_REVIEW](analysis/phase7g2a-match-runtime/FINAL_REVIEW.md)). F1/F2/F6 were fixed by
the review; F5 remains an accepted historical-seal exception.

**Phase 7G-2B is independently reviewed: SOUND WITH REQUIRED FIXES
([FINAL_REVIEW](analysis/phase7g2b-economy-leveling/FINAL_REVIEW.md)).** The 15-scenario
/ 1,427-frame candidate is accepted as the 7G-2B seal. The documentation/evidence
fixes are applied. **BOUNDED-COMPLETE after the closure pass (FINAL_REVIEW Part C).**
The owner accepted F1 (the omitted source owner-only `NotifyUISpellCooldown` on an
attack-speed rescale) as a documented limitation, carried to 7K, and approved the F8
redaction of `supersession_proposal.md`; its original is private and never read by the
active runner. The active runner `run_tests_closure.py` passed **610/609/N1** twice,
with all 15 goldens candidate-identical. The retained DB is unchanged and stopped.

The owner approved RESCOPE section 10 decisions 1-3 in this
conversation. [CONTINUATION](analysis/phase7g2b-economy-leveling/CONTINUATION.md)
owns the detailed current evidence and authorship. DeepSeek authored the six
production/data files and 46 original tests; Codex left those bytes unchanged,
revised only the approved C1-C3 assertions, and added the exact economy oracle,
28 continuation/tooling cases and versioned runner. Preserved test originals,
entry snapshots, historical seals and failed attempts remain intact.

**CONFIRMED source/test:** normal salary starts at 39 s, level 2 at 89 s and
level 3 at 161 s; owner-only 92, higher-level attributes/attacks and regen have
coverage. Approved catch-up retains pending phase time; approved legacy combat
ordering is reconstruction policy, not source phase-order equivalence. The new
15-scenario / 1,427-frame candidate is independently checked field by field and
repeats byte-identically. It awaits Opus review before final seal acceptance.

Latest full suite: [tests-codex-live-fix-1.json](analysis/phase7g2b-economy-leveling/continuation/tests-codex-live-fix-1.json),
**605 run / 604 pass / N1 only**, no other failures, errors, skips or unexpected
successes: 106 dev, 19 real PostgreSQL and 480 combat. Earlier two frozen runs
passed 603/602/N1 before two watcher regression cases were added. The continuation
socket errors were traced to inherited concurrent mock-clock leakage; the new
runner contains only the specifically observed test-boundary mutation.

**CONFIRMED live L0/L1:** the owner approved one extra guest rehearsal after the
original two-attempt limit exposed a Codex watcher class-filter defect. That
rehearsal reached fresh proofs, original retained-guest login/ONLINE/hall, then
restored. A separate fresh economy run reached exact 38/39/89/161 s captures:
300/303/453/669 gold, levels 1/1/2/3 and EXP 0/3/2/0. Original handlers match 346
independently derived economy packets and two growth flushes; the entire 1,556-send
prefix through 161 s matches receiver output. All 1,736 tracked handlers completed
without receiver/observer/protocol/reference errors. Owner confirmed level 2 and
its effect; level 3/effect are captured. Exact EXP comes from receiver state; the
HUD has a small ring, not a numeric counter. No attack/grant/time jump or cutoff
extension; 180,000 ms / 2,700 frames, zero drops. Regen remains source/test-only.

All four device sessions restored 113 documents, config/packages/native/NPK and
retained guest byte-identically. Retained DB rows/profiles/timestamps/migrations
match, two accounts/two players; DB initially stopped and now stopped with data
retained. Raw `hall_exit=1` is preserved: the old runner's success whitelist omits
the actual planned guest/gameplay stop reasons; detailed checks establish the
bounded result. No production whitelist was changed.

**Phase 7H-1 (hero death, hero-kill rewards and respawn) is BOUNDED-COMPLETE after
independent review and an owner re-scope; it awaits the owner's commit.** Evidence:
[SCOPING](analysis/phase7h1-hero-death-respawn/SCOPING.md) +
[addendum](analysis/phase7h1-hero-death-respawn/SCOPING_ADDENDUM.md),
[REPORT](analysis/phase7h1-hero-death-respawn/REPORT.md),
[limits](analysis/phase7h1-hero-death-respawn/unresolved.md),
[FINAL_REVIEW](analysis/phase7h1-hero-death-respawn/FINAL_REVIEW.md).

**CONFIRMED source/test/live:** a real enemy computer hero is killed by a controlled type-7
event through the authoritative damage path (fail-closed matrix; one solo first-blood kill
per match; no assists). The original client received 253 → 258 → 461 → 248 → 251 → 249 →
247 with zero errors: kill banner `[FIRST_BLOOD, SINGLE_KILL, FACTION_FIRST_BLOOD]`, +260
gold, kill EXP from the victim's level at death, source countdown (10 000 ms at level 2),
and reborn at the well with full health. A kill in a salary frame settles before
salary/235 (approved 7G-2B policy). The 15 sealed 7G-2B scenarios are byte-identical. Full
suite `tests-review-closure.json`: 649 run / 648 pass / N1 only, no exclusions. Device
restored byte-identically; retained database unchanged.

**Limits:** the visual proof is partial (banner/score/countdown on screen, victim model
off-screen). Organic hero attack, assists, repeat kills and the organic visual proof are
the proposed 7H-2.

**Immediate next action: owner commit of 7H-1** using
[COMMIT.md](analysis/phase7h1-hero-death-respawn/COMMIT.md). No agent stage, commit or push.

## 2. What works in the bounded development flow

- Original compatible Android client: login, retained project guest/account/player,
  minimal HallUI, Hero Training, online PvE allocation and combat login.
- Roster, original hero selection/lock, loading, map startup, gameplay entry and
  bounded 15 Hz clock/TCP owned movement with native-exact catalogued static collision.
- Two real clients in one bounded PvE match, including isolated peer disconnect.
- **7E-1 entity lifecycle in the move path:** all 36 delay-show placements, six tier-1
  cure spawns, conditional cure clear and sight-only static building release.
- Development-only dynamic-obstacle mechanism from 7D-1 remains separate.
- **7F-1 controlled direct damage:** match-owned `CombatDamage` and one shared runtime GUID
  allocator (cures 66–71, then the target). Source-backed type-7 actions with fail-closed
  guards, signed overkill, 252/253 flush, one 258/248, a next-tick 249, and rewards read
  by 235. Only the opt-in analysis driver creates the fixture.

- **7F-2 organic melee:** match-owned cast/repeat state, original 489/297, source
  animation crossings, physical type 1 and shared HP/death/rewards. NB-1 now retains
  blocked death candidates and retries without partial payout/release or lost work.

7G-1 adds live-confirmed one-client surrender/OVER/shutdown and transient hall results,
normal hall return and a fresh second match. Paired voting remains source/test tier.
There is no general skill, healing, minion
AI/wave, chase, tower targeting, hero death/respawn or objective engine.

## 3. Current lifecycle contract

- **36 delay-show placements:** 18 towers and 18 pedestals. Autocard skips construction
  and this path. 350 carries metadata to all. **351 is per faction**: early hostile hero
  informs only its faction; timer informs remaining factions plus the owner.
- **Six cures only:** towers 23/24/30/31/37/38, subtype 631, create 4999 / MAP_CURE 73,
  radius 0, via ordinary 245. Position uses tower direction, 20 units behind. Source
  orientation-zero fallback affects cure facing; runtime rejects it without a
  source-backed visual hero orientation. All six current orientations are nonzero.
- **Clear is conditional:** tower-spell entry exists, then nested cure release/248,
  362, tower release/248; 249s follow next tick. No spell means the cure remains.
  INFERRED: in source the tower's started attack spell normally holds that entry, so the
  no-spell branch is an edge case. A future damage caller must populate the hook.
  No ClearAllTowerCure runtime call is invented.
- **Static release is sight-only at mapper level.** SetDisableQuery is called in Python
  but is a native building no-op. Targetability is unit state. No mapper query-disabled
  building field exists. All 42 static registrations/footprints persist until teardown.
- Cure add/remove affects entity/mapper registration, **zero collision cells**.
  `release()` reports the real remove result separately from call intent and collision.
- Lifecycle is match-owned, including the bounded paired match. It does not use or
  revise the process-scoped development dynamic-obstacle registry. No transient SQL.
- The normal `sync` diagnostic remains clock-only. The opt-in analysis
  `run_live.py --prove-lifecycle` is a mechanism trigger, not authentic damage gameplay.

## 4. Evidence limits and latest live result

**7G-1 CONFIRMED live:** attempt 4, authentic original surrender control, one 511,
one bound human voter, enable 428000/cooldown 120000. Logical 236 at 478200,
237 at 479200, 230/OVER at 484200, one shutdown at 487200. Wall deltas are
984.524/5004.139/2992.520 ms. Original LOSE/award/overview rendered, then Leave
returned to hall queue UI and released the old allocation. Fresh generation 2
ran with new combat/end/GUID objects, closed old state and empty initial transients.
No natural GetCombatGameOverInfo query, client traceback or protocol error occurred.

The client closed combat TCP 48.6 ms after the OVER report; no combat output was sent
in that window, and the only post-OVER input was a non-gameplay opcode 1800 notify
(recorded unapplied). Gameplay-input rejection after OVER and the freeze guards are
source/test tier. Shutdown completed live through the socket-closed pending timer.
The second-match screenshot proves combat entry only; server health is the recorded
6000 ms. The award UI's randomized percentile and `SetBattleAch` badge are legacy
cosmetics, not authoritative rank, progression or settlement. The live proof used
the phase-local 1800 s driver because the production gateway closes combat at 180 s
(carried below). Prior Terms/setup failures remain documented in the phase.

**7F-2 CONFIRMED:** final attempt 4, one original retained client, real attack/joystick
UI gestures. Hero GUID11, target 72, casts 73..93 at odd GUIDs are observed runtime
values. Actual 489: `[EXT43(11),3,[1,72],false,null,true,null,489]`.
Installed animation rows/stats match pinned source; first hit crosses at 267ms on
this 15 Hz frame sequence, full rate 0.9099172802472503, cooldown 999, wire rate 90.
No damage precedes the hit. Real 297 stops repeats at 826 HP, movement resumes and a
later attack press completes the source execution sequence. No 516 was sent. Live, rocker-downs followed the 297 and also stop repeats; a
pending hit surviving 297 is source/test-confirmed only.

Eleven 85/183/84 and hit FX 58, ten 252, one 253/258/248/249; one 38/52 settlement.
Client HP 1226..226..0, visible airborne swing/100, final 226/death/+38/HUD338.
Three later 235s retain 338 gold and 52 EXP. Final client receiver/observer/protocol/
reference errors are zero. Six cures and all four server masks remain; client
361-cell/98-blocked window is unchanged. Previous tower-release live evidence is
reused. Paired/concurrent attacks are server-tested, not a new two-client live run.

**Capture limit:** after those checks the private writer failed with WinError 5
replacing gameplay.json; its optional six-second aggregate is absent. Raw journal,
immutable state files and client log prove the minimum checks. A held-reader probe
reproduces this failure mode; collision with the poller in the original run is
INFERRED. See `capture_fault.json`. Attempts 1/3 are setup-only; attempt 2's broken
level observer is excluded from installed-state claims.

**UNKNOWN:** original dedicated-server parity, external scheduler ties, native
radius 3 input versus observed 4, full fog/AOI and moving-minion geometry. Immediate
target HUD briefly showed 1000/1000 before refresh; initial 1226 is observer-confirmed.
Detailed limits stay in the phase report and unresolved.md. No new native probe.

## 5. Retained environment and operations

- **Client ARM 64:** `libclient.so`
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Native evidence is this client in RUN_ENV_SERVER, not the original dedicated server.
  ARM 64 analysis uses read-only headless `arm64-final`; interactive Ghidra holds ARMv 7.
- **MuMu:** primary `adb connect 127.0.0.1:16384`, secondary `16416`. Reversible
  [overrides](dev-overrides/README.md) only. Latest cleanup: 113 documents, neox and
  package/NPK hashes identical, guest unchanged, generated staging removed, client stopped.
- **PostgreSQL 18:** project cluster 127.0.0.1:55432, `msw_development`, retained
  **2 accounts / 2 players**. Profiles/timestamps/migrations unchanged. Stopped with
  data retained. Never reset. [Operations](server/persistence/README.md).
- **Gateways:** hall 22104, combat 22105. Client/proof/gateway processes stopped;
  22104/22105/22114/22115/55432 free. The publication audit covers every proposed
  commit path, including the redacted proposal. Masters unmodified.
- **Tests:** `.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/run_tests.py <label>`.
  Start PostgreSQL first, retain its initial running/stopped state afterwards. Use a
  fresh label for reruns. The 7G-2B closure runner and every older phase runner are
  superseded for acceptance but stay byte-identical as historical records; do not run
  them. Local-only prerequisites: [DEPENDENCIES](analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md).
- [Hall operations](server/dev_gateway/README.md), [combat operations](server/combat_gateway/README.md).

## 6. Carried gates

- **N1:** peer leaves before 1 s/7 s intro transitions, intentional expected failure.
- **F2:** 7G-2A removed socket I/O from the paired and match locks and quarantined the
  cross-thread `ending` write. The remaining F2 item is WAN send backpressure/queue policy,
  still required before WAN or more than two peers.
- **F4:** simultaneous duplicate hero selection, before arbitrary selection.
- **UDP/KCP:** lost-stop/redundancy/loss/reorder; current movement remains TCP.
- **Reconnect:** dead-building footprint rebuild and state reconstruction UNKNOWN.
- **SendGameLoaded:** the original external callback remains unrecovered. The project
  callback and results/return state machine have bounded one-client live closure
  in 7G-1; original external-service parity is unknown. Reconnect is deferred.
- **D1/D2/D3:** trace reset, push-out timing and target-bound movement before authentic
  collision mutation. Door-68 OBB parity and fresh per-match dynamic-registry ownership
  are also required then. No such object is introduced in 7E-1.
- **Production capture boundary:** the stock gateway closes `entry`/`sync`/`move` combat
  after 180 s, before surrender unlocks at 428 s; 7G-1's live proof used its phase-local
  driver. Unchanged.
- Full fog/AOI, arbitrary geometry/radii and concurrent production matches remain unproven.

NB-1 is resolved in 7F-2 (review-confirmed). 7G-1 review fixes R1-R5 are applied.
Detailed evidence stays in each phase folder.
