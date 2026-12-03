# Independent review of the incoming Sol2 snapshot

2026-10-23, Sol1. **SOUND WITH REQUIRED FIX: R1** for the bounded implemented
domain. Assignment 1 and C/D/E remain incomplete. This is not the Phase 7P audit.

## Snapshot and evidence

`sol1-sol2-review-entry.json` seals production hashes and incoming tests before
production edits, matching `tests-sol2-buff-add-events-v1.json`: 1445 run / 1444
successful / N1 sole expected failure, including 384 C and 9 E tests. The handoff's
383/pending callback count was stale. Independent focused rerun: 384/384, no
failures/errors/skips. Fresh full rerun `sol1-sol2-review-v1` passed1445/1444/N1 with zero other
failures/errors/skips/unexpected successes.

Read the source-pinned shield, cross-caster, amount, animation, coroutine and
post-add contracts, their bytecode verifiers, production implementations and tests.
Compared recovered buff_system, damage_system, anim_control, anim_comp, yield_mgr
and event_comp as source text only. The source/bytecode regeneration tests pass.
Reviewed roster extraction, protected-resource birth, offline construction and
runtime tests. `extract_roster.py --check` reproduces all91 templates and all1638
level models byte-identically. No recovered code was executed.

## Findings

- CONFIRMED: typed shields absorb newest first, then ALL and SHUIJING; NO_AGAINST
  is retained, not consumed. Stack-tail removal, partial/final break ordering,
  release skips, expiry/death cleanup and existing attack consumers match the
  represented source branches. Conditional and combined attribute/shield buffs
  are refused. Creation callbacks retain preceding side effects on failure.
- CONFIRMED: caster identity controls bonus evaluation, callbacks and notification.
  Cross-caster replacement does not inherit duration; same-ID carries amount.
  Same-caster single-stack non-reset replacement and multi-stack early return
  agree with the pinned bytecode. Conflicting deletion reentry refuses explicitly.
- CONFIRMED: local amount callbacks run after amount assignment, before effect
  deltas, event and notification. Owner-changing reentry refuses. Post-add events
  use source caster/target order, refresh distinctions and release return branches.
  Their ordinary subscriber errors log/continue and removed keys are skipped.
- CONFIRMED: main/parallel clock arithmetic, integer step, range-rate and event
  timing match the represented source. Early break cooldown uses the matching
  animation and source missing-event zero. Neutral nested waits, stop/pause/send,
  completion and source unfinished zero/error states are represented accurately.
- CONFIRMED: roster data preserves91/32 membership,52 common/39 custom attack
  classifications, types0-6, PROTECT_LIST birth and ENERGY respawn semantics.
  Yondu has no invented atk1. The flag remains internal/default-off. These are
  pre-passive models and partial lifecycle tests, not K0 acceptance.

### R1: coverage refusals swallowed by animation/coroutine exception handling

CONFIRMED on the sealed production: five new regressions in
`test_callback_refusals_sol1.py` all fail before correction. Private output:
`private/callback-refusals-preedit-sol1.txt`. An animation action raising
UnsupportedCombat, an unsupported scaled yield through the animation bridge,
and immediate/delayed generator-body refusals are caught as ordinary callback
errors. Animation processing can continue to later events without exposing the
coverage failure. This violates the assignment's fail-closed boundary and the
policy already implemented for post-add events.

Required correction: propagate UnsupportedCombat through both dispatch layers;
clean the failed generator's timer/active registry without marking it completed
or resuming its waiting parent. Retain source logging/continuation for ordinary
runtime exceptions. This is an INFERRED replacement-server coverage policy,
not a change to a claimed recovered-source exception contract.

## Limits and review debt

UNKNOWN: dedicated-server parity, arbitrary callback recovery, source Python2
equal-priority order and complete gameplay outside the documented domain. Existing
insertion/GUID/timer ordering inferences remain labelled. Conditional/combined
shields, pre-add/periodic consumers, passive activation, charged/parallel/immune
casting, complete roster attacks and replication remain open.

Shield-throw branching is supported by bytecode, but projectile/guided/acceleration/
collision and default dispatch remain absent. No genuine client combat cast or K0
acceptance follows. Native approvals are unchanged. No device/native probe was
rerun. Historical tests/pins/goldens remain preserved; fresh entry audit checked
566 files and100 incoming tests with no drift or secret hits.

Any correction or extension Sol1 authors after the sealed snapshot requires the
next qualified implementer's independent review. This review cannot approve it.
