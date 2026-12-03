# Supported buff pre-add events and duration adjustments

2026-10-23, Sol2-authored. PENDING INDEPENDENT REVIEW. C remains incomplete.

CONFIRMED recovered source: AddBuffFromProto publishes ON_BEFORE_BUFF before eligibility,
then ON_BEFORE_ADDED_BUFF after CheckCanAddBuff and before existing-buff lookup. The latter
receives event_spell, event_buff_id, left_duration, max_duration and a mutable
extra_duration_list. Extras change lifetime; new Buff display maximum is max(adjusted
lifetime, original proto/caller duration). Refresh retains the original creation display
maximum through ResetBuffDuration. Zero adjusted creation installs no timer; zero
refresh retains its old timer. No useful healing is inferred from this mechanism.

The shared supported non-debuff hero-buff path now dispatches both events using the
existing source event policy: ordinary errors log/continue, UnsupportedCombat propagates,
removed subscriptions are skipped and new subscriptions wait for the next publication.
Duration adjustments support single-amount buffs on the neutral clock. Stacked duration
adjustments, negative adjusted lifetimes, debuffs, control reduction and periodic callback
modules remain explicitly refused. Plain pre-add publication with no duration extras does
not broaden the existing stacking/timer contracts. Callback effects are not rolled back.

Source/constructor ordering and hashes: preadd_source_sol2.py/json. Class-qualified
Buff.__init__ is pinned rather than the unrelated VisualBuff constructor. The first new
extractor attempt missed class methods; its failed development output is retained, then
the corrected extractor reproduced the pinned functions. Recovered code is parsed/read,
never run. No native contract, GM primitive or live cast is added.

Twelve additive cases cover source regeneration, ordering/arguments, positive/negative
extras, notification lifetime versus display maximum, refresh/zero cases, dead eligibility,
ordinary errors, refusals, invalid duration and the retained stacked gate. Existing focused
refresh9, dead-eligibility5, shield27 and cross-caster15 cases also pass. New-test development
logs preserve the initial missing-method extractor and pre-implementation failures. A new
notification test explicitly enables its fixture's notify_client flag;100161 does not have
that source flag by default.

test_buff_delete_callbacks_v3.py preserves v2 and the original unchanged, replacing only
the now-obsolete blanket pre-add refusal case with the positive source contract. The
latest runner records original/intermediate/successor hashes; this is an unaccepted test
successor, not an accepted-test or acceptance-criteria change. common_lv_up still needs
periodic callback and passive activation support and is not implemented by this increment.
Full verification belongs in Assignment1 TEST_STATUS.md. All Sol2 modifications need a
different qualified reviewer; this contract does not self-approve them.
