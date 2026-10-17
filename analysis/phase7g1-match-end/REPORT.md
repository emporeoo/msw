# Phase 7G-1: match-end skeleton

## Status

**Independently reviewed: SOUND WITH REQUIRED FIXES, all required fixes applied.
BOUNDED-COMPLETE and ready to close.** Attempt 4 confirms original-client surrender,
direct-230 results, normal hall return and a fresh second combat in the same gateway
process. The owner manually accepted the policy prompts. No production code changed
during the live continuation; the later R1 closure pass changed only the paired
lost-hall teardown path (see "Independent review and R1 closure pass"). This is
client-derived reconstruction, not original dedicated-server or hall-service parity.

Only 7G-1 is in scope. The owner accepted the Phase 7 master roadmap and D-1's future
bounded computer-hero subset. No 7G-2 economy/scheduler, bots, objectives, skills,
respawn, reconnect, UDP/KCP, progression or settlement was implemented.

## Preflight

HEAD and origin/main are `9ee3b3430dca3b349f6b2b2e48a699117e3c89b4`, branch `main`.
That accepted 7F-2 commit is in history. No unexplained production edits existed.
The pre-existing master-scope files are hash-locked and unchanged. HANDOFF had an
expected planning correction. All 51 tracked 7F-2 evidence/tool files match the
accepted commit, and its source/data/tool/implementation/test/evidence manifests
verified before production changes. No historical evidence or test was edited.
See `prerequisites.json`, `planning_hashes.json`, `baseline_evidence_hashes.json`.

## Implemented, source/test tier

- One match-owned surrender state with bound online human eligibility, ownership
  checks, source threshold voting, reset/cooldown and polling deadlines.
- Source 511/512 input shapes; 236, 237 and 230 notifications; SURRENDER 5 and OVER 5.
- Enable 428000 ms; cooldown 120000 ms; timeout 15000 ms; successful vote +1000 ms
  to team surrender, +5000 ms to game over, +3000 ms to shutdown.
- One authoritative game-over flag, frozen simulation, independently drainable end
  journal, and a small shutdown timer surviving socket close.
- Transient hall loaded/billing/finished/leave state, once-only hall callback,
  source-shaped results query/callback echo, allocation release and fresh re-queue.
- Current match stats in source-shaped result structures. No rank/MMR or persistent
  settlement fields are invented. The bounded idle-match rendering is now live-confirmed.
- Shared paired end state, owner-thread callbacks and teardown barrier. Both peers
  drain end notifications before shared state is released; sends occur outside
  match/combat locks.

`notification_order.md` contains the re-derived source paths and timing limits.
Source was read only as text/AST data; recovered Python was never imported or
executed. No Ghidra or native probe was needed.

## Correction to master-scope assumptions

CONFIRMED source: ordinary results consume the `GameOverInfo` in 230 directly.
`GetCombatGameOverInfo` is a separate reconnect recovery/detail flow. The normal
surrender run issued no such query. The implementation supplies the handler but
does not inject a client request or force recovery state. The continuation prompt
explicitly corrected acceptance to the normal direct-230 path.

Original external `IsPlayerOffline` semantics are UNKNOWN. Human-only voting is the
authorized reconstructed eligibility policy. Large-delta deadline catch-up and
simultaneous-faction tie order are development policies, not original scheduler proof.

## Original-client continuation

CONFIRMED live, one client, match 6, Captain America 1001: the owner handled Terms
and the additional Privacy Policy panel manually, then helped navigate the clean
repeat into combat. The agent used the original enabled surrender control and its
Surrender confirmation. The observer records enable 428000, cooldown 120000,
and the settings control pressed while enabled at client tick 453339; the real 511 arrived once at server tick 478200,
hero 11/faction 1, accepted. One online bound human voter satisfies the threshold.
The control wrapper printed twice, but there was exactly one input and one wire
suggestion. No gameplay was injected or clock accelerated.

| Event | Logical combat ms | UTC timestamp |
|---|---:|---|
| Accepted suggestion / 236 | 478200 | 13:46:14.124252 / 13:46:14.124436 |
| 237, success | 479200 | 13:46:15.108960 |
| 230, SURRENDER 5, failed faction 1/base 27 | 484200 | 13:46:20.113099 |
| OVER 5 | 484200 | 13:46:20.114965 |
| One shutdown | 487200 | 13:46:23.107485 |

Logical delays are exactly +1000, +5000, +3000 ms. Actual wire deltas are
984.524 ms from 236 to 237 and 5004.139 ms from 237 to 230; OVER-report to shutdown
is 2992.520 ms. These observations fit the existing 15 Hz frame quantization.
Client-received ticks are 478136/479170/484169. See `live_proof.json`.
The client closed combat TCP (state OVER) **48.641 ms** after the OVER report
(50.507 ms after the 230 send). No combat notification was sent in that connected
OVER window. The only post-OVER input was opcode **1800**, a non-gameplay
voice-state notify, recorded OVER/applied=False; no movement or attack input
arrived after OVER, so rejection of gameplay input after OVER is **source/test
tier**, not live-isolated. Shutdown at 487200 completed through the socket-closed
pending match-end timer (`CombatGateway.poll` with no current session), which is
live evidence for that path. Periodic full combat snapshots require output, so none
were emitted; do not claim a live memory-by-memory state comparison. The internal
freeze guards are source/test evidence.

The original LOSE presentation, award panel and ten-hero overview visibly rendered.
The received result equals the wire payload after Python 2 byte-string/JSON
normalization. Actual authoritative gold/damage/soldier kills/level match every
hero's result. All heroes show level 1, 300 gold, 0/0/0 and 2.2, with zero account
reward increments, no MVP and no unique maximum-gold flag. Wire score is the exact
binary32 representation 2.200000047683716. Overview duration 07:56 excludes the
eight-second introduction from the 484-second total.

The award panel's **46.73% comparison is cosmetic, not measured rank**. Pinned
`game_over_award_new.SetBattleInfo` falls back to `MVPFakeProto` plus
`random.uniform` when `real_value` is absent/zero. `game_over_award_new.SetBattleAch`
chooses Coin Collector because gold (300 against its 7301.5 average) is the only
nonzero contribution in its ranking, independently of `is_max_g`. Neither is an authoritative award, progression, ranking or settlement
claim. The human's displayed Bot suffix is the existing roster display-name
fallback; runtime ownership/human eligibility is separately verified.

Original Continue and Leave controls returned to the hall group/queue UI.
`LeaveCombatGame` reached RELEASED. No `GetCombatGameOverInfo` was naturally sent.
Normal re-queue and original selection/loading produced allocation generation 2
without gateway restart. It had new combat/end/GUID allocator objects, closed old
objects, cursors [0,0,0], and initial combat/lifecycle snapshots identical to the
first fresh baseline. Votes, OVER/shutdown state, attack/repeat/cast work, deaths,
results and journals were empty. Six server-side seconds of new gameplay
(`second-match-healthy.json`, total tick 6000) ran without old result
notifications. `continuation4-second-loading.png` shows the original second combat
UI at 00:05 but was captured 7.777 s after the proof gateway stopped; it proves
second-combat entry only, not server health.

Client tracebacks and transport/protocol errors were zero. Paired behavior remains
CONFIRMED source/tests only. No new native probe or two-client run was performed.

Earlier evidence is retained: attempt 1 stopped at Terms before login; attempt 2
was a pre-login connection retry; attempt 3 reached combat but the proof driver
inherited the **production** gateway's 180 s `entry`/`sync`/`move` capture boundary
(`gateway.py`), which closed it before surrender eligibility. The stock gateway
still closes combat before surrender unlocks at 428 s; this is a carried production
limitation and is unchanged. Only the phase-local driver was changed, to use the
bounded 1800-second proof duration, so live match end is reachable only through it. Its regression checks a delayed poll beyond
surrender eligibility. Attempt 3 was restored before the clean successful repeat.
See `capture_boundary_regression.json`, `checkpoints/continuation-setup.json` and
`visual_qa.json`. The original sealed 66-file checkpoint and test bytes were
preserved before continuation changes.

## Validation

The final full result is **495 run, 494 pass, one intentional N1 expected failure**:
370 combat, 106 dev gateway and 19 real PostgreSQL. Zero failures, errors, skips or
unexpected successes. The production bytes were unchanged after this full run.
See `tests-continuation.json`; the earlier `tests-closure.json` (495) and
`tests.json` (493) are retained unchanged. Post-live focused checks pass 30 match-end
tests plus one separate proof-duration regression. This tool-only continuation
did not change production or server tests.
Earlier development runs:
484 run / 483 pass / one N1 expected failure, then 492 / 491 / one N1. No failure,
error, skip or unexpected success occurred in those full runs. The final run adds
an unbound participant exclusion check. Focused combat tests also passed.

Windows sandbox-only hall test cleanup failed with WinError 5; the same focused
tests passed outside the sandbox. This is recorded separately from the full host
suite, whose real PostgreSQL/socket tests passed. No accepted criterion was weakened.

The final teardown audit also fixed a concrete paired disconnect bug: result
metadata now survives the originating session closing, while mutable stats remain
in the shared combat object. Disconnected gateways whose hall loop is still alive are
included in final teardown and become reusable listeners; a peer whose hall loop has
exited is handled by the R1 repair below. A shared update exclusion prevents a peer from
advancing any simulation phase while another peer enters OVER. Both regressions
are covered by the final suite's two additional tests.

The database still matches the retained two accounts/two players (`after-continuation-db.json`). PostgreSQL was
returned to stopped with data retained. All 113 device documents, configuration,
APK/OBB/NPK/native hashes were restored or verified byte-identically; the retained
guest is unchanged. The app and owned proof processes were stopped and staging
was removed. See `db_integrity.json`, `device_integrity.json`, `environment_integrity.json`
and `secret_audit.json`; the continuation records are `db_integrity-continuation.json`,
`device_integrity-continuation-2.json` and `environment-continuation.json`.
Earlier restoration records are preserved. No commit, stage or push was performed.

## Independent review and R1 closure pass

`FINAL_REVIEW.md` returned **SOUND WITH REQUIRED FIXES**: the one-client claim stood,
with one paired production defect (R1) and four label corrections (R2-R5). The owner
authorized this bounded repair. The verdict is preserved; it is not upgraded to SOUND.

**R1 (production + tests).** When one paired peer's hall loop had exited
(`PairedMatch.disconnect_hall`), the survivor's game over raised an uncaught
`KeyError` on `shared_match.halls[...]`, and the teardown barrier waited on a dead
owner thread. Now:

- `disconnect_hall` records the entity as departed and re-checks the barrier, so a
  shutdown callback lost in the departed inbox no longer blocks release;
- `PairedMatch.post` posts only to a live owner thread and reports a departed peer;
  `report_match_end`/`finish_match_end` use it, so departed peers get no callbacks
  and active peers keep owner-thread callbacks;
- the barrier waits only on non-departed peers, release happens exactly once, and
  departed gateways are dropped (their pending queue and stale `ending` cleared)
  instead of being recycled as listeners.

Changed: `server/combat_gateway/paired_match.py`, `server/combat_gateway/gateway.py`
(shared-match branches only; the one-client branches are byte-for-byte unchanged in
behavior). New `server/combat_gateway/tests/test_phase7g1_paired_hall_loss.py` (four
tests): hall lost before vote; hall lost after game over before shutdown; shutdown
callback lost in the departed inbox; posting to a departed hall refused. They also
check no survivor exception, survivor FINISHED, one release, departed peer removed,
idempotent repeat cleanup and stale departed input rejected by the closed match end.
All four fail on the sealed pre-repair bytes (reconstructed and hash-matched to the
previous `implementation_hashes.json`). `closure_probe_paired_hall_loss.json` reruns
the review scenario cleanly; the failing `review_probe_paired_hall_loss.json` is kept.

**R2-R5.** Applied in this report, `unresolved.md`, `notification_order.md`,
`REVIEW_PACKAGE.md`, HANDOFF, ROADMAP, ARCHITECTURE and READMEs. `live_proof.json`
and `visual_qa.json` were regenerated by `close_continuation.py` (now deriving the
connected OVER window, opcode 1800, shutdown path, `SetBattleAch` source, screenshot
timing and the production 180 s boundary from private evidence); they were not
hand-edited. Pre-closure copies are in `checkpoints/r1-closure-before/`.

**Validation.** Full suite `tests-r1-closure.json`: **499 run, 498 pass, one
intentional N1 expected failure**; 374 combat, 106 dev gateway, 19 real PostgreSQL;
zero failures, errors, skips or unexpected successes (495 + 4 new). PostgreSQL was
started from stopped and returned to stopped, data retained (2 accounts/2 players).
No new live or native run was needed: the repair touches only the paired
source/tests-tier path. See `integrity-r1-closure.json`; earlier test, integrity and
live records are preserved.

## Next action

Owner decision on committing and pushing 7G-1, then 7G-2 scoping and implementation
as a new milestone. No 7G-2 work has started.
