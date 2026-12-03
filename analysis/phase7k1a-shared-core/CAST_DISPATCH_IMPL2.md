# Bound source-module dispatch and damage observation order

2026-10-23. **IMPLEMENTED, PENDING ANOTHER REVIEWER.** This is a bounded
7K-1A continuation, not lifecycle or milestone completion.

## Cast lifecycle

CONFIRMED source Spell retains its spell_module. StartCastSpell, SpellEnd,
SpellChannelEnd and BreakChannel dispatch the named callbacks on that module;
the first three use YieldFunction, while SpellChannelBreak is synchronous.
Recall SpellStart yields channel_time. `inspect_dispatch_order_impl2.py --check`
reproduces pinned function hashes and the source yield/check/order assertions.

The existing bounded recall port now lives in kit_recall.py as a match-owned
module. Each started Spell captures that object. Missing SpellStart is refused
before GUID/resource/journal/movement mutation at command entry. Replacing the
lookup table after a cast starts cannot redirect its cleanup. Optional callbacks
remain optional for manually constructed lifecycle fixtures. No unported module
can enter through the command or start path.

Actual recall now runs its six-second source generator through the shared
neutral TIME coroutine service. Buff expiry remains scheduled before continuation
at an equal deadline. Interruption preserves the source's sleeping continuation;
it later observes the ended cast and finishes without teleporting. Match close
clears tasks and timers. The existing callback adapter's empty-event dictionaries
are retained for historical compatibility, with no callback entries remaining.

SpellCheck now implements recall's source drive_move/server_model_height refusal
and ON_SPELL_CHECK_FAILED publication. Ordinary SpellEnd callback failures log
and continue to the source end event. UnsupportedCombat still propagates under
the documented replacement-server coverage policy. ON_SPELL_END direct adapter
exceptions keep their existing behavior.

INFERRED: allocation order relative to the original runtime remains unproved.
The generator introduces its match-owned task GUID; wire assertions derive GUIDs
from their actual owners. This does not claim dedicated-server allocation parity.
No accepted golden or incoming test was changed.

Ten additive dispatch cases exercise actual recall completion, interruption,
module capture, missing-module preflight, source checks, callback failure policy,
death/teardown, unchanged ability allowlist and source evidence regeneration.
A follow-up ownership probe reproduced a foreign-match module escaping start
validation. The dispatcher now refuses it before either match mutates; the
failure log is retained. Full v1 passed1613/1612/N1 before this guard; v2
PASSES1614/1613/N1 with525 C/35 E and38 matching production hashes.

The first focused512 run exposed eight errors when optional cleanup required a
startable module for historical manually constructed animation fixtures. The
dispatcher was corrected to keep start validation separate from optional end
callbacks. A new empty-registry assertion and a trial source-only unsubscribe
then exposed the existing empty-dictionary adapter contract. The compatibility
adapter was retained; the new assertion now checks callback absence. Failed logs
are preserved. No original assertion was changed.

## Reviewed damage defect R1

Three independent probes reproduced observer timing and self-damage defects
on the sealed incoming tree (REVIEW_IMPLEMENTER2_SOL1.md). Actual source-spell
bookkeeping now follows both post-damage publications. Enemy damage statistics
are omitted for self hits. Numeric legacy paths retain their prior ordering.
The three probes pass after correction. This authored fix awaits another reviewer.

## Open acceptance work

PRE_CAST/charge input, main/cancel/refunds, parallel ownership/promotion and actual
control-effect/immunity integration remain open as one coherent group. This
dispatch increment supplies a required dependency and actual coroutine consumer;
it does not implement those branches or widen PORTED_CODES. Recall summons and
return_end, common_lv_up membership/FastCastSpell, native speed/geometry and all
required live-client proof retain their original gates. No new geometry consumer,
GB/GM bound, hero/skill allowlist, K0/K1/K2 disposition or owner approval follows.

Verification counts and retained environment state: Assignment1 TEST_STATUS.md.
