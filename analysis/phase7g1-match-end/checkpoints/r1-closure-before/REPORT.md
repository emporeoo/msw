# Phase 7G-1: match-end skeleton

## Status

**BOUNDED-COMPLETE, independent review pending.** Attempt 4 confirms original-client
surrender, direct-230 results, normal hall return and a fresh second combat in the
same gateway process. The owner manually accepted the policy prompts. No production
code changed during this continuation. This is client-derived reconstruction, not
original dedicated-server or hall-service parity.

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
enabled at client tick 453339; the real 511 arrived once at server tick 478200,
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
No combat notification was sent after OVER before shutdown. One subsequent input
was recorded as OVER/applied=False. Periodic full combat snapshots require output,
so none were emitted during that interval; do not claim a live memory-by-memory
state comparison. The internal freeze guards also have source/test evidence.

The original LOSE presentation, award panel and ten-hero overview visibly rendered.
The received result equals the wire payload after Python 2 byte-string/JSON
normalization. Actual authoritative gold/damage/soldier kills/level match every
hero's result. All heroes show level 1, 300 gold, 0/0/0 and 2.2, with zero account
reward increments, no MVP and no unique maximum-gold flag. Wire score is the exact
binary32 representation 2.200000047683716. Overview duration 07:56 excludes the
eight-second introduction from the 484-second total.

The award panel's **46.73% comparison is cosmetic, not measured rank**. Pinned
`game_over_award_new.SetBattleInfo` falls back to `MVPFakeProto` plus
`random.uniform` when `real_value` is absent/zero. `SetAchievement` chooses Coin
Collector because gold is the only nonzero contribution, independently of
`is_max_g`. Neither is an authoritative award, progression, ranking or settlement
claim. The human's displayed Bot suffix is the existing roster display-name
fallback; runtime ownership/human eligibility is separately verified.

Original Continue and Leave controls returned to the hall group/queue UI.
`LeaveCombatGame` reached RELEASED. No `GetCombatGameOverInfo` was naturally sent.
Normal re-queue and original selection/loading produced allocation generation 2
without gateway restart. It had new combat/end/GUID allocator objects, closed old
objects, cursors [0,0,0], and initial combat/lifecycle snapshots identical to the
first fresh baseline. Votes, OVER/shutdown state, attack/repeat/cast work, deaths,
results and journals were empty. Six seconds of new gameplay ran without old
result notifications; the original second combat UI is captured at 00:05.

Client tracebacks and transport/protocol errors were zero. Paired behavior remains
CONFIRMED source/tests only. No new native probe or two-client run was performed.

Earlier evidence is retained: attempt 1 stopped at Terms before login; attempt 2
was a pre-login connection retry; attempt 3 reached combat but the proof driver
inherited the prior three-minute capture boundary. That tooling error closed it
before surrender eligibility. Only the phase-local driver was corrected to use
the bounded 1800-second proof duration. Its regression checks a delayed poll beyond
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
in the shared combat object. Disconnected gateways are included in final teardown
and become reusable listeners. A shared update exclusion prevents a peer from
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

## Next action

Independent review of 7G-1. No 7G-2 work is authorized by this closure.
