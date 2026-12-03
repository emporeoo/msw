# Neutral coroutine waits and animation actions

2026-10-23, Sol2-authored implementation, pending independent review.

CONFIRMED: both/yield_mgr.py is pinned separately, and yield_branches_sol2.json verifies
the corrupted RunGenerator decompilation against the exact Python2 bytecode image.
Recognized yields jump to dispatch; only None/unknown values take immediate recursive
continuation. No recovered source is imported/executed as host code or modified.
coroutine_source_sol2.json pins source functions, timer semantics and animation actions.

kit_coroutines.py ports regular function return/exception behavior, generator creation,
neutral numeric/TIME waits, nested raw generators and existing handles, completion,
pause/resume/send, immediate continuation, cancellation and close. Timers truncate to
integer milliseconds with a1ms minimum, then resume on the existing match timer phase.
Equal-deadline creation order is the existing INFERRED project policy. Late resumes start
the next delay at actual resume time. No source30Hz timer-phase parity is claimed.

Source quirks retained: zero waits log and leave an unfinished handle without a timer;
generator exceptions log/remove the active child without setting is_stop or resuming its
waiting parent. Stopping a child normally resumes its parent; stopping a parent cascades
to children and suppresses its own resumed work. run_callback=False removes the binding
and leaves the parent unfinished. These states are open recovery work, not successful
gameplay completion. Normal function exceptions propagate. Finally blocks run on close.

KitAnimations.register_action implements Action_RegisterAnimEvent's argument wrapper
through the coroutine service, ignoring the native event parameter as source does.
unregister removes event lookup/ordered entries; an absent authored event returns False.
The raw animation registration API remains available for source event internals.
CombatDamage.close now closes its kit service before clearing heroes, fixing retained
animation/timer callbacks at teardown. No gameplay event is fabricated during cleanup.

INFERRED bounded implementation choices: immediate None/unknown chains use a loop rather
than recursive Python calls; foreign-match handles, malformed/nonfinite delays and
unsupported yield modes refuse. They do not become no-op success.
Caller side effects before a refusal remain; this is not transactional rollback.

## Unit-bound (BIND_UNIT) waits: R1 correction, DeepSeek

The original version of this contract claimed the neutral integer wait was the source
behaviour for every supported consumer and refused `BIND_UNIT` list yields. That was
incomplete. `RunGenerator` dispatches a `types.ListType` yield to
`EYieldType.BIND_UNIT`, and `unit.YieldTime(interval)` returns
`[interval * time_scaling, onAddYieldTimer, onRemoveYieldTimer]`. The periodic tick in
`_Yield_BuffCbEvent_TICK` selects that branch whenever the proto's `regionslow_effect` is
not `NO_SLOW`, and source100130 has no such row, so its waits are unit-bound.

kit_coroutines.unit_wait now reproduces the source triple: the scaled delay, a start
callback that records the timer in the unit's binding map, and an end callback that
clears it. The wait clears the handle and runs the end callback before resuming, matching
`_YieldTimerUnitCallback`; `ClearGeneratorTimer` drops the binding with the timer, and
teardown clears the map. `kit_buff_callbacks.apply` uses it for source100130.

Refused: a list yield whose length is not exactly3, a non-finite or non-numeric delay, a
non-callable start/end callback, and a non-positive/non-finite `time_scaling`. A
zero-length unit-bound wait logs and leaves the unfinished handle without a timer, which
is the source's own branch. Because the port still requires the neutral clock, the
scaled-delay arithmetic is only exercised with `time_scaling == 1` on real consumers;
`test_unit_bound_wait_honours_unit_time_scaling` pins the arithmetic itself, and
`_buff_clock` continues to refuse a non-neutral `time_rate`/`time_scaling`/
`buff_update_scale` for buff mutation. Broad multi-rate unit behaviour remains open, not
approved.

INFERRED, stated explicitly: source `ClearGeneratorTimer` only removes the timer; it does
not touch `bind_yields_dict`. This port also drops the binding there, because the source's
own `onRemoveYieldTimer` is only invoked by `_YieldTimerUnitCallback` on a normal wake, so
a cancelled wait would otherwise leave a stale entry. Which of the two the source's
`UpdateAllYieldTimer`/`SetTimeRate` paths rely on is not established here, and no
`SetTimeRate` rebasing of live waits is implemented. This is a replacement-server cleanup
choice, not recovered behaviour, and it becomes relevant only once multi-rate waits are
supported. A unit-bound wait's start callback receives `(task guid, timer id)` exactly as
source `yield_start_cb(generator.guid, timer)` does.

Superseded test sources (originals preserved byte-identically):
test_kit_coroutines_sol2.py, test_coroutine_refusal_lifecycle_sol2.py and
test_callback_refusals_sol1.py each asserted that a well-formed `[10, None, None]` yield
must refuse. Those three assertions are now obsolete by the source contract above; the
v2 successors replace only those cases with positive source-yield assertions and with
malformed-yield refusals. No other assertion in those files changed.

Nineteen focused cases pass, including the actual Captain America201ms missile animation
event launching a project-owned coroutine action. This proves callback plumbing only,
not a shield projectile, damage, completed skill or original-client input. PORTED_CODES
and all live allowlists are unchanged. Default module event dispatch, immune/parallel/
charged casts, buff callback consumers and genuine combat-skill proof remain open.
