# Bounded buff amount and timer consumers

2026-10-22, Sol1-authored extension, independent review pending.

CONFIRMED source references: source-lock-gated buff_system.ModifyBuffAmount,
ModifyBuffAttr, AddBuffFromProto, DelBuffFromUnit and entities/buff.Buff.__init__.
No recovered code was executed. No native/geometry contract is added.

Supported REFRESH_TIMER domain: positive integral initial adds (clamped to maximum),
integral amount assignment or delta yielding a nonnegative result, optional suppression
of refresh after a changed amount, decrement and zero-delete. Zero sends amount before
deletion and removes the expiry timer. Attributes change by the absolute amount delta
with the source is_add flag. Remaining stacks retain the source maximum duration.

ModifyBuffAttr applies extra_value once on the first addition and final removal, rather
than multiplying it by every stack. The port stores base and extra changes separately.
Initial changes, deltas and deletion are preflighted at their actual scaled values.
ON_BUFF_AMOUNT_MODYFY remains refused, including late registration on attribute buffs.

Tests: test_buff_amount_consumers.py (seven cases), plus retained buff-refresh tests.
Current API is KitCore.modify_buff_amount(hero, buff_id, ...). It is not a live spell
allowlist expansion. Negative resulting amounts, lifecycle callbacks, nonneutral unit
time scaling remain open/refused.

## Per-amount timer extension

CONFIRMED bytecode: ResetBuffDuration jumps289/352 to666, bypassing ordinary expiry
creation block391. verify_buff_timer_branches.py hash-gates normalized Python2 bytecode
and verifies those exits without execution; record: buff_timer_branches.json.
The decompiler's apparent fallthrough is incorrect.

MULTI_LOOP_TIMER creates one timer per stack, adds timers for new amounts, removes oldest
metadata on decrement and refreshes oldest timers when re-added at cap.
AMOUNT_LOOP_DECREMENT_REFRESH uses one reset that removes one stack per period.
REMAIN_TIMER/NONE retain their whole-buff expiry during changes. Death/deletion cancels
every active callback. Neutral clock only; no geometry added.

verify_buff_timer_runtime.py separately pins both/timer_mgr.py. NewTimer truncates
durations and has a1ms minimum; Reset preserves GUID and does not clamp. Nonfuture reset
deadlines become inactive. Release clears callbacks but retains GUID/expire metadata.
A zero-duration added MULTI stack can therefore outlive active callbacks while its buff
retains expired timer metadata. The implementation and test retain this source behavior.
Equal-deadline order retains the existing creation-order INFERENCE, not dedicated-server
parity. The initial new untimed-stack test incorrectly expected metadata removal; it was
corrected against this newly pinned source, not against an acceptance relaxation.

Fourteen timer tests pass: source/bytecode regeneration, staggered expiry, cap refresh,
manual decrement, period resets, death cancellation, clock/identity refusals,
sub-millisecond semantics and expired metadata. Inherited-duration replacement, negative
amounts, scaled clocks, lifecycle hooks, damping/auto-increase and shields remain OPEN.
No new live kit enabled; authored timer changes still need independent review.
