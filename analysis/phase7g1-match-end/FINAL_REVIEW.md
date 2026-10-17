# Phase 7G-1 independent review

Reviewer: independent adversarial review, 2026-10-17. Workspace `D:\projects\superwar`.
No 7G-2 work, no production/test edit, no stage/commit/push. No new live or native run.

## 1. Verdict

**SOUND WITH REQUIRED FIXES.**

The bounded one-client claim stands. The original client's real surrender UI sent one
authentic 511. The server produced 236/237/230 on the source schedule, SURRENDER 5,
OVER 5 and one shutdown. Results rendered directly from 230, Leave returned to the
real hall queue UI and released the allocation, and a fresh second combat ran in the
same gateway process.

One **production defect** exists in the paired (source/tests-tier) teardown path, and
several evidence labels overstate what the live run shows. 7G-1 should not close until
R1 is repaired (owner authorization required) and R2–R5 are applied with a reseal.

## 2. Executive conclusion

| Area | Outcome |
|---|---|
| Authentic surrender | Survives. ADB tap on original control/confirmation → one wire 511 (tick 478200, hero 11, faction 1). The observer only wraps functions. |
| 236/237/230 timing | Survives. Logical +1000/+5000/+3000 exact; wall deltas within one 66.7 ms frame. |
| Direct-230 results | Survives. Re-derived from `game_notify.NotifyGameOver` / `CombatVisual.ProcessGameOver`. 0 natural `GetCombatGameOverInfo` on the wire. |
| GameOverInfo truthfulness | Survives. Actual match-local gold/damage/kills/level. No rank, MMR, settlement or MVP. 46.73% is the client's random fallback. |
| OVER/freeze/shutdown | Survives, but labels need narrowing (R2). |
| Hall return / release | Survives. Original Leave → `LeaveCombatGame` → RELEASED → real 5VAI queue UI. |
| Second-match freshness | Survives. Generation 2; new combat/GUID/match-end objects; old ones closed; cursors [0,0,0]; initial snapshots byte-identical except generation/map GUID. |
| Paired teardown/ownership | **Fails one adversarial case** (R1): peer hall loop gone at match end. |
| Suite rerun | 495 run / 494 pass / 1 N1 expected failure (370/106/19). |

## 3. Critical findings

**C1 (production, paired, source/tests tier): paired match end crashes and never tears
down after one peer's hall loop has ended.** `CombatGateway.report_match_end` and
`finish_match_end` index `shared_match.halls[peer.hall.player_entity_id]` for every
active and retired gateway. `dev_gateway.server` calls `PairedMatch.disconnect_hall` in
its `finally` when a player's hall loop exits (app exit or hall TCP loss).

If the surviving peer's faction then surrenders, the review probe
(`review_probe_paired_hall_loss.py` → `.json`) shows:

- `KeyError: b'MSWLOGIN0001'` raised from `report_match_end`. `KeyError` is neither
  `ValueError` nor `OSError`, so it escapes `CombatGateway.poll` and also escapes
  `server.run`'s `except (ValueError, OSError, zlib.error)`. The survivor's hall/combat
  thread terminates.
- The survivor's hall is left in BILLING. The shutdown step raises again.
  `shutdown_peers` stays empty, `shared.combat` is not released, and the survivor's
  combat session is not closed.
- Even without the `KeyError`, `peer_shutdown` waits for a shutdown callback posted to a
  dead thread's inbox, so the teardown barrier can never complete.

This falsifies the documented paired claims "disconnected gateways are included in
final teardown" and "both peers ... before shared state is released" for this case.
The one-client live claim is not affected.

No other critical finding. Surrender was not injected, results needed no fabricated
data, game over cannot duplicate, simulation does not advance after OVER, and the
second match does not leak old state.

## 4. Required fixes

| ID | Class | Fix |
|---|---|---|
| R1 | **Production + test** (owner authorization required) | Make paired match end tolerate a peer whose hall/owner thread is gone. Skip or synchronously finalize peers without a registered hall. Let the barrier count only peers that can still run callbacks, or release the retired peer directly. Contain the error class. Add a regression in which the hall loop exits (`disconnect_hall` plus an undrained inbox) before vote and before shutdown. Rerun the full suite and reseal. |
| R2 | Evidence label | Post-OVER live evidence is narrower than stated. The client closed combat TCP **48.6 ms** after 230 (`combat_disconnected client_closed, state OVER` at 13:46:20.163606). "No post-OVER combat output" therefore covers a 48.6 ms connected window. The one "rejected input" was opcode **1800** (voice-state notify, gate 7), not a movement/attack command. Restate it as: one non-gameplay notify recorded OVER/applied=False; rejection of gameplay input after OVER is **source/test tier**. Add the positive fact that shutdown ran through the socket-closed pending timer (`CombatGateway.poll`) at 487200, which is live evidence for that path. |
| R3 | Doc correction | Coin Collector comes from `game_over_award_new.SetBattleAch` (ranks gold against an average of 7301.5 with other contribution ratios; 300 gold is the only nonzero value). It does not come from "`SetAchievement`", which does not exist in the pinned source. Fix REPORT.md and the `cosmetic_badge` string from `close_continuation.py` in `live_proof.json` (regenerate, do not hand-edit). The cosmetic/non-authoritative conclusion stands. |
| R4 | Visual label | `continuation4-second-loading.png` was captured at 13:49:59.7, **about 7.8 s after the proof gateway stopped** (13:49:51.9). The timer is frozen at 00:05 and ping shows 458 ms. It shows second-combat entry only. The six-second server-side health comes from `second-match-healthy.json` (total_tick 6000), not from the screenshot. Fix `visual_qa.json`/REPORT wording. |
| R5 | Doc correction | The 180 s `move`/`sync`/`entry` boundary (`gateway.py:344`) is a **production** gateway boundary, not only a "proof cutoff". It is unchanged, so the stock CLI closes combat before surrender enables at 428 s. Live match end is reachable only through the phase-local driver. Say so in HANDOFF §4 (and keep the combat README sentence). |

R2–R5 touch files pinned by the sealed `final_manifest.json` (REPORT, HANDOFF,
live_proof, visual_qa and others). They were **not** edited in place by this review. Apply
them in the R1 repair pass and reseal.

## 5. Non-blocking findings

- **N1 Hall result RPCs are strict outside an ended match.** `MatchResults.request` raises
  `ValueError` (which ends the hall connection) for `LeaveCombatGame` or
  `GetCombatGameOverInfo` when no result exists. The client sends `LeaveCombatGame` from
  other `visual_main.CombatGameOver` callers, for example reconnect failure in
  `player_reconnect_combat_logic`, the watch logic and card modes. Out of scope
  (reconnect is carried), but an inert reply would be safer.
- **N2 Score is hard-coded at 2.2.** Correct now: in source `CalcHeroScore`, k=d=a=0 with
  no resources always floors to 2.2. It must become computed once hero kills/assists or
  resources exist.
- **N3 Stricter than source, harmless.** Source `OnDecideSurrender` does not check voter
  eligibility, and source sends a second `NotifyAll(230)` if game over happened by another
  path during the 5 s wait (only `ServerGameOver` is guarded). The implementation rejects
  ineligible deciders and never emits a second 230. Both are INFERRED policy.
- **N4 Unlocked cross-thread write.** `report_match_end` assigns `peer.ending` on another
  gateway from the reporting thread. This is GIL-atomic and benign today; posting it via
  the owner inbox would be cleaner.
- **N5 Reconnect during the 3 s window.** `poll` advances a pending `ending` only when
  `sessions.current is None`. A new combat session in that window would stall the timer.
  Reconnect is excluded.
- **N6 Weak freshness unit test.** `test_fresh_objects_after_teardown` builds the second
  session from an independent fixture, not through the same gateway. Live evidence covers
  same-process freshness.
- **N7 Wording.** "Enabled at client tick 453339" is the tick at which the settings
  SurrenderOrExit wrapper fired with `enabled=True`, not the first enable tick.

## 6. Preflight / diff audit

- HEAD = origin/main = `9ee3b3430dca3b349f6b2b2e48a699117e3c89b4`, branch `main`. Nothing
  staged. 7G-1 is uncommitted.
- Tracked diff before review: ARCHITECTURE, HANDOFF, README, ROADMAP, combat and dev
  READMEs, `combat_damage.py`, `gameplay_start.py`, `gateway.py`, `paired_match.py`,
  `match_experiment.py` (11 files, +301/−34).
- Untracked: `analysis/phase7-master-scope/`, `analysis/phase7g1-match-end/`,
  `match_end.py`, `match_end_data.json`, `match_results.py` and three test files. This
  matches `changed_files.json`. There are no unexplained edits.
- The runner's pins verified on the review rerun: 27 source, 56 inherited-test, **51
  accepted 7F-2 evidence** and **5 master-scope** files.
- `final_manifest.json` (84), `implementation_hashes.json` (11), `data_hashes.json` and
  `tool_hashes.json` all verify.
- Production and server-test bytes equal `checkpoints/continuation-preflight.json`. Since
  then only `run_live.py`, records and docs changed.
- `private/` and `__pycache__` are ignored. No PNG/APK/OBB/NPK/private path appears
  untracked or staged.

## 7. Independent surrender-path derivation (recovered source read as text)

- `setting_02.Panel.SurrenderOrExit` → `NotifyServer('NotifySuggestSurrender', guid,
  faction)`. Opcodes are 511/512/236/237/230 (`both/opcode.py`).
- `SurrenderSystem.OnSuggestSurrender` checks `now < surrender_enable_time` (no fast
  surrender for match 6). If `_surrender_checking_flags` is set, it calls
  `OnDecideSurrender(..., True)`. Otherwise it checks cooldown and calls
  `NormalSuggestSurrender` (not FULI 1v9).
- `NormalSuggestSurrender` snapshots online heroes' `player_guid` with
  `IsPlayerOffline`, sends `NotifySomeoneSurrender(guid, True, onlines)` to those players
  (faction-scoped), sets decided=1 and starts `_CheckSurrender`.
- `_CheckSurrender` loops `SURRENDER_TIME`=15 × `yield 1000` and breaks when all have
  decided. Then `SURRENDER_SUC_NUMS {5:4,4:3,3:2,2:2,1:1}`.
  - On success: `yield 1000` → `NotifyAll NotifyTeamSurrender(f, True)` → `yield 5000` →
    `_BuildGameOverInfo` → `NotifyAll NotifyGameOver(SURRENDER=5, None, base, [f], info)`
    → `ServerGameOver` if not already over.
  - On failure: `NotifyFaction NotifyTeamSurrender(f, False)` and reset; the last
    suggestion time is kept for cooldown.
- `CombatSystem.ServerGameOver` sets `is_gameover`, status `EGameStatus.OVER`=5,
  `shutdown_battle_tick = cur_tick_time + 3000` and `CombatGameOver(...)` (hall).
  `combat_update` shuts down when OVER and `cur_tick_time >= shutdown_battle_tick`.
- Enable time is `MapInfo.get('surrender_enable_time', SURRENDER_ENABLE_TIME=420)*1000 +
  combat_vx_time`. `pvp_5v5_match_pre_com` has no override, so the result is
  **428000 ms**. Cooldown is `SURRENDER_CD=120` → **120000 ms**. Timeout is 15000 ms.
  The live client observer independently reported 428000/120000.

CONFIRMED source: shapes, opcodes, thresholds, delays, reason 5, OVER 5,
`>=`-deadline shutdown and faction scoping. Reconstruction (INFERRED): human-only
eligibility, the timer model on the 15 Hz loop, and tie and catch-up ordering. The
implementation matches the source behaviour in every confirmed element. N3 lists where
it is stricter.

## 8. Authentic-input audit

- `ui-actions.jsonl`: ADB `input tap` on the settings surrender control (13:45:49.2), then
  on the confirmation (13:46:13.898). The server's single `NotifySuggestSurrender`
  arrived at 13:46:14.124 (`events.jsonl`). Across the run, gameplay requests were 4300
  NotifyPing, 8 BattleSettingChange, 2 RecommendEquipments, 2 SetRedundancyCnt, **one
  511, zero 512**, and one post-OVER opcode-1800 notify.
- `client_observer.py` wraps `NotifyServer`, `RecvNotifyMessage` and `SurrenderOrExit`.
  It prints and then calls the originals; it never calls surrender itself. The two
  control prints are wrapper logs; there was one wire input.
- `run_live.py` only snapshots and extends `stop_at`. It injects no gameplay, no GM
  command and no handler call. Clock is monotonic wall time; there is no acceleration.
- Ownership: hero 11 and faction 1 matched the bound movement owner. Policy prompts
  were handled by the owner (`live_proof.manually_accepted_by_owner`,
  `visual_qa.agent_clicked_policy_accept=false`). This review cannot independently
  observe who tapped them.

## 9. Voter / eligibility review

One bound online human; nine computer heroes are excluded. One voter needs one yes, so
the vote resolves immediately. Tests cover two-voter yes/yes (resolved at the next
1000 ms poll, then +1000), yes/no failure and reset, cooldown boundaries
547999/548000, offline exclusion at suggestion, the frozen electorate after a
disconnect (fails at the 15000 ms timeout), duplicate or foreign decisions, and
suggest-as-yes during an open vote.

`IsPlayerOffline` is unrecovered. If it treated computer heroes as online, a solo
player in a vs-computer match would face 5 voters needing 4 yes. Computer heroes vote
only in `AIMapSuggestSurrender` (FULI 1v9), so surrender would always fail even though
the rule exposes the control. Human-only eligibility is therefore a **safe bounded
reconstruction (INFERRED)**, not a material mismatch, and not CONFIRMED parity.

## 10. Timing review

Server trace: 236@478200, 237@479200, 230/OVER@484200, shutdown@487200. These are exact
logical deltas, and 478200 is frame-aligned (frame 7173 at 15 Hz). Wall deltas:

- 236→237: 984.524 ms. The 236 is sent on receive between frames; the 237 on a frame
  boundary.
- 237→230: 5004.139 ms.
- OVER→shutdown: 2992.520 ms. Shutdown ran on the `poll` path against `loop.start_ms`.

All three are within one 66.7 ms frame and consistent with source plus quantization.
Client receive ticks are 478136/479170/484169.

Unit tests cover the exact `x-1`/`x` boundaries, equal or lagging polls, large-delta
catch-up with no duplicate timers, and concurrent advancement. Scheduler frequency, tie
order and large-delta semantics remain **UNKNOWN/INFERRED**, as the report says.

## 11. 230 / results-flow review

CONFIRMED source:

- `game_notify.NotifyGameOver.RunNotify` sets `is_gameover` and status OVER, stores
  `combat_visual.game_over_args`, moves the player to `IN_BILLING`, and calls
  `combat_visual.ProcessGameOver` → `PVPGameOver`. None of this needs a hall query.
- `GetPlayerCombatGameOverInfo` (`GetCombatGameOverInfo`) has exactly one caller,
  `player_hall_logic.ActionStep_GameOverUi`, gated by `need_show_game_over_ui`. That
  flag is set only in `player_reconnect_combat_logic`, so it is a recovery/detail path.
- `CombatServiceCombatGameOver` clears combat data (and only forces UI outside
  PLAYING). `LeaveGameOverUI` → `ReturnToHall` → `LeaveCombatGame(is_play_again)`.

Live: the wire carried 0 requests at `rpc_index('GetCombatGameOverInfo')=118705971`.
The implementation provides the handler and does not inject a request. No stale
"results require GetCombatGameOverInfo" assumption remains in the 7G-1 docs.

## 12. GameOverInfo truthfulness

- The schema comes from source-extracted `match_end_data.json`. `test_pinned_derivation`
  re-derives it with the AST reader; no recovered code is imported.
- Values come from shared combat state: gold, damage made, soldier kills, level, unit,
  summoner spells, faction and win. Rank/MMR/settlement keys are removed. MVP is empty
  and `is_max_g` is false when the maximum is not unique.
- The overview shows ten heroes at level 1 with 300 gold, 0/0/0 and 2.2. 07:56 equals
  484 s minus the 8 s intro.
- **46.73%**: `game_over_award_new.SetBattleInfo` takes `real_value` from the payload
  (absent here), then uses `MVPFakeProto` base plus `random.uniform(-diff, diff)`. This
  is cosmetic and correctly labelled as such.
- **Coin Collector**: cosmetic, produced by `SetBattleAch` (R3 corrects the function
  name).

## 13. OVER / freeze review

`MatchEnd._game_over` is guarded, and the `advance` loop stops once game over is set.
`CombatDamage.advance` returns early at game over. In OVER, `GameplayStart._update`
`continue`s before movement, lifecycle, attack and sync, freezes `total_tick`, and only
drains journals already queued. Gateway receive skips pregame dispatch, and
`gameplay.receive` returns `OVER/applied=False`. Tests cover all of these.

Live: one OVER and one shutdown. No combat output in the 48.6 ms before the client
closed the socket. The only post-OVER input was a non-gameplay opcode 1800 (R2). The
internal guards are **source/test tier**. No live memory-by-memory comparison exists or
is claimed.

## 14. Shutdown / teardown review

Single mode works:

- `CombatDamage.close` detaches but keeps the match-end object while OVER is pending.
- `gateway.ending` survives the socket close, and the timer fires once
  (`shutdown_claimed`).
- `shutdown_ended_match` drains the cursor, disconnects, reports `combat_shutdown`, and
  closes the match end. The hall releases only after both shutdown and leave.
- Repeated leave is inert, and a newer allocation is protected.
- Live: old combat closed with no heroes, events, scheduled work or deaths; old match
  end closed with no events or votes.

Paired fix review:

- Result metadata now lives in the `ResultContext` captured at bind time; it is not
  destroyed when the first session closes.
- Mutable stats stay in shared combat. The other peer drains at shutdown.
- `release_ended_match` runs once, after every peer has shut down.

All of this holds while every peer's hall loop is alive. It fails when one is gone (C1).

## 15. Hall-return review

Original Continue (13:47:14) and Leave (13:47:38) taps led to `LeaveCombatGame
{is_play_again:false}` at 13:47:40.056 and a `match_end_request` with state RELEASED.
`continuation4-hall-queue.png` shows the real 5VAI group/queue UI, and a normal queue
tap followed. There is one `listeners_bound` event and no gateway restart. This is more
than a socket close.

## 16. Second-match freshness review

- Generation 2; map GUID `…32`.
- `match-2-fresh.json` differs from `match-1-fresh.json` only in generation and map
  GUID: combat and lifecycle snapshots are identical and the match end is empty.
- The identity checks in `run_live.py` show the combat engine, GUID allocator and match
  end are new objects, and the old ones are closed and empty.
- Cursors are [0,0,0]. No votes, OVER or shutdown state.
- `second-match-healthy.json`: total_tick 6000, match end with no trace and
  `event_count` 0. No old result notifications.

Process-global state: module `DATA` is read-only and copied before mutation. The hall's
`MatchResults` keeps one frozen result copy, which `loaded()` resets. No leak was found.

## 17. Paired / concurrency review

The single `MatchEnd` is shared through `combat.match_end` under the combat lock.
`shared.lock` makes update plus the OVER decision atomic; the threaded test shows no
lifecycle advance at or after OVER. Sends happen outside locks, and callbacks are posted
to each owner's inbox.

Adversarial cases:

- Disconnect during vote: the electorate stays frozen, as in source.
- Disconnect after game over: the timer survives.
- Lagging cursor: drained at shutdown.
- Repeated shutdown: claimed once.
- Stale peer input after OVER: rejected.
- **Hall-loop loss: fails (C1).**

Paired evidence remains **source/tests only**; there is no two-client live run.

## 18. Test review and rerun

Rerun: `analysis/phase7g1-match-end/run_tests.py review` produced **495 run, 494
pass, 1 expected failure** (N1:
`test_phase7d1_review…reparents_peer_unit`). Suites: 370 combat, 106 dev gateway, 19
real PostgreSQL. Zero failures, errors, skips or unexpected successes. Records are
`tests-review.json` and `private/tests-review.txt`. Accepted `tests.json`,
`tests-closure.json` and `tests-continuation.json` were not touched.

PostgreSQL was **stopped** initially. It was started (2 accounts/2 players), used, and
stopped again with data retained. It was never reset.

Quality:

- Timing constants come from source-derived `DATA`, which is pinned by re-derivation;
  they are not mirrored by hand.
- Boundaries are tested at x−1/x.
- There are duplicate-game-over, concurrency and freeze tests that use real runtime
  objects.
- Gaps: the paired harness never models hall-loop loss (R1 escaped). The freshness unit
  test is weak (N6). The 2.2 score assertion relies on the source floor (N2).

## 19. Proof-driver correction review

Attempt 3 closed at the inherited 180 s `move` boundary, before 428 s
(`capture_boundary_regression.json`). The fix exists only in `run_live.py`
(`stop_at = now + 1800` per generation). `test_live_driver.py` polls beyond 428 s.
Production and server tests are byte-identical to the continuation preflight. Earlier
attempts 1–3 and the sealed 66-file checkpoint are preserved. No accepted evidence was
rewritten. See R5 for the wording.

## 20. Live / visual audit

Viewed directly:

- `continuation4-end-presentation.png`: original LOSE.
- `continuation4-results-1.png`: 2.2, 0/0/0, 0.0%, 46.73%, Coin Collector, +0 rewards,
  Continue.
- `continuation4-results-overview-2.png`: LOSE, PvE Clash 07:56, 0 vs 0, ten level-1
  heroes, 300 gold, 2.2, Fight Again/Leave. The human shows the existing "(Bot)"
  display fallback.
- `continuation4-hall-queue.png`: 5VAI queue.
- `continuation4-second-loading.png`: second combat at 00:05; see R4.

The screenshots support the report except for R4. Client tracebacks are 0 per records;
the review did not re-scan the device logs.

## 21. Integrity audit (records verified; device not re-run)

- `device_integrity-continuation-2.json`: 113 documents identical; APK/OBB/native
  identical (`63a1f6e4…914e9f`); NPK identical; guest unchanged; overlay removed;
  client stopped.
- `db_integrity-continuation.json`: 2 accounts and 2 players unchanged, no reset. The
  review status read also showed 2/2.
- `environment-continuation.json`: ports 22104/22105/22114/22115/55432 had 0 listeners;
  owned helpers stopped. At review end, project PostgreSQL is stopped and port 55432 is
  free. Port 5432 belongs to an unrelated system postgres service.
- `secret_audit.json`: 1418 files, 0 matches, private evidence ignored. Not rerun, since
  rerunning would overwrite it. Nothing staged, committed or pushed.

## 22. Documentation review

Checked HANDOFF, ROADMAP, README, the combat and dev READMEs, and ARCHITECTURE. None
claims base-kill victory, ALL_FLEE, persistent settlement, original hall or
dedicated-server parity, a two-client live match end, a full 7G-2 scheduler, or a
natural `GetCombatGameOverInfo`. Corrections needed:

- R2: post-OVER labels in REPORT, HANDOFF §4, notification_order, unresolved and
  live_proof.
- R3: the `SetAchievement` name.
- R4: the screenshot label.
- R5: the production 180 s boundary.
- ARCHITECTURE "each connection drains … on its owner thread": qualify it, or keep it
  once R1 lands.

When status changes, HANDOFF and ROADMAP must show "review: SOUND WITH REQUIRED FIXES,
R1 pending" in the repair pass. They are sealed, so they were left untouched here.

## 23. CONFIRMED / INFERRED / UNKNOWN corrections

**CONFIRMED live (one client, attempt 4):**

- The owner handled the policy prompts (recorded; not independently observable).
- The original surrender control and confirmation were used, producing one authentic
  511 from hero 11, faction 1.
- 236/237/230 at 478200/479200/484200. SURRENDER 5, failed faction 1, base 27.
- One OVER 5 and one shutdown at 487200. Wall deltas as in §10.
- Shutdown executed after the client closed combat TCP, via the surviving timer.
- No combat output during the 48.6 ms of connected OVER time. One non-gameplay
  (opcode 1800) notify was recorded unapplied.
- Results rendered directly from 230. No natural `GetCombatGameOverInfo`.
- Hall return to the real queue UI. `LeaveCombatGame` → RELEASED.
- Re-queue into generation 2 with fresh objects and initial state, and six
  server-side seconds without old notifications.
- No client traceback or protocol error (per records).

**CONFIRMED source/tests:**

- Enable 428000, cooldown 120000, timeout 15000, thresholds, delays, reason and status
  constants.
- Paired two-voter vote and shared end state while all hall loops live.
- Internal freeze guards, including gameplay-input rejection after OVER.
- Deadline edge cases.
- Recovery/detail handler and callback echo.
- Paired update exclusion.
- Paired teardown **when every peer's hall loop is alive**. With hall-loop loss it is
  defective (C1).

**INFERRED:**

- Hall loaded/billing/finished/release ownership (project reconstruction).
- Human-only voter policy.
- Large-delta catch-up and simultaneous-faction tie order.
- Stricter-than-source decision eligibility and the duplicate-230 guard (N3).

**UNKNOWN:** original dedicated-server parity; original hall-service implementation;
external scheduler frequency and ties; original `IsPlayerOffline` semantics.

## 24. Carried gates

N1, F2, F4, UDP/KCP, reconnect (including N1/N5 above), D1–D3/door-68/fresh dynamic
registry, full fog/AOI, concurrent production matches, the original `SendGameLoaded`
external callback, two-client live match end, and the production 180 s combat capture
boundary.

## 25. Closure requirements

1. The owner authorizes R1. Implement the paired hall-loss fix plus a regression test.
   Make no other production change.
2. Apply R2–R5 (and the ARCHITECTURE qualification). Regenerate `live_proof.json` and
   `visual_qa.json` through the phase tooling. Do not hand-edit them.
3. Rerun the full suite with a new label. Expect 495 plus the new tests, N1 as the only
   expected failure. Re-seal `final_manifest`, rerun the secret audit, and update
   HANDOFF and ROADMAP.
4. No new live run is required. R1 is in the source/tests-tier paired path, and the
   one-client live evidence is unaffected.

## 26. Recommended next action

The owner decides whether to authorize the bounded R1 repair (paired match end with a
lost peer hall loop) together with the R2–R5 documentation and evidence-label
corrections. After that rerun and reseal, 7G-1 can close as "independently reviewed,
SOUND WITH REQUIRED FIXES, applied". Do not start 7G-2.

### Review helpers (labelled; not accepted evidence)

- `review_probe_paired_hall_loss.py`: synthetic paired harness probe for C1. Output is
  `review_probe_paired_hall_loss.json`.
- `tests-review.json` and `private/tests-review.txt`: the labelled suite rerun.

---

## Closure addendum: R1-R5 applied (2026-10-17, owner-authorized repair pass)

The review text above is preserved unchanged. The verdict remains **SOUND WITH REQUIRED
FIXES**; this addendum records that every required fix was applied.

| ID | Status |
|---|---|
| R1 | **Fixed.** `PairedMatch` records departed hall loops, `PairedMatch.post` refuses a dead inbox, the barrier waits only on live owner threads, `disconnect_hall` re-checks a pending barrier, and release (exactly once) drops departed gateways. `gateway.py` changes only its shared-match branches. Four regressions in `test_phase7g1_paired_hall_loss.py` fail on the sealed pre-repair bytes and pass now. `closure_probe_paired_hall_loss.json` passes the review scenario; `review_probe_paired_hall_loss.json` is kept as the failing baseline. |
| R2 | **Applied.** 48.641 ms connected OVER window (50.507 ms from the 230 send), opcode 1800 non-gameplay input, gameplay-input rejection source/test tier, live socket-closed shutdown path. |
| R3 | **Applied.** `game_over_award_new.SetBattleAch`. |
| R4 | **Applied.** Screenshot proves second-combat entry only (captured 7.777 s after the gateway stopped); server health from `second-match-healthy.json`. |
| R5 | **Applied.** The 180 s `entry`/`sync`/`move` boundary is production and carried; the live proof used the phase-local driver. |

`live_proof.json` and `visual_qa.json` were regenerated by `close_continuation.py`;
pre-closure copies are in `checkpoints/r1-closure-before/`. Full suite
`tests-r1-closure.json`: 499 run, 498 pass, one N1 expected failure (374/106/19); no
other failure, error, skip or unexpected success. No new live or native run was needed.
Manifests were resealed after a clean secret audit (`integrity-r1-closure.json`).
Nothing was staged, committed or pushed.

**Phase 7G-1 independently reviewed — SOUND WITH REQUIRED FIXES, all required fixes
applied. BOUNDED-COMPLETE and ready to close.**
