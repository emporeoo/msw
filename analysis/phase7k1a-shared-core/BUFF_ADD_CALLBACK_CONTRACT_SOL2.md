# Post-add buff events

2026-10-23, Sol2-authored implementation, pending independent review.

CONFIRMED: buff_add_source_sol2_v2.json pins AddBuffFromProto, _OnAddedBuff and
event_comp.eventPublish plus the Python2 bytecode return/release branches. Supported
new/replaced instances finish attributes, shields, timers and notification, then publish
caster ON_ADD_BUFF(event_spell,event_buff_id,event_target), check release, and publish
target ON_ADDED_BUFF(event_spell,event_buff_id). Without a spell, only target publication
runs. Same-ID refresh/amount branches publish target only and return the original object.
Lower-ranked rejected groups publish neither post-add event. Pre-add/duration/debuff/proxy
hooks remain gated, alongside existing unsupported effects and clocks.

Caster-event deletion returns None and skips target publication. Target-event deletion
returns the source released buff object; that return does not mean the effect is active.
Callback replacement survives the old object's release check without orphaning shields.
Post-add subscriber exceptions log and continue, as source eventPublish does. A snapshot
of keys skips removed subscribers and defers newly added keys to the next event.
Equal-priority ordering remains the existing INFERRED project insertion order, not
Python2 dict-order or original dedicated-server parity. No prioritized/timed hooks added.

Sixteen new cases pass. The original unaccepted deletion-callback suite remains byte-
identical; a v2 successor changes only its obsolete ON_ADDED_BUFF blanket refusal to the
still-gated ON_BEFORE_ADDED_BUFF duration-hook refusal. No accepted test changed.
Initial new-test exception expectations reused the legacy propagating hook API; source
eventPublish inspection corrected those expectations and added logging/continuation/
unsubscribe cases. v1 source evidence remains preserved, with explicit dispatch pin in v2.

The older generic hook publisher still has its previously documented propagation and
snapshot-of-values policy. Generic event error/priority/timing/unsubscribe parity remains
open; this increment implements the source policy only for the newly enabled buff-add
events. Local buff callbacks retain their separately source-pinned direct-call semantics.
This does not enable a new live skill, add a geometry contract or complete checkpoint C.

INFERRED safety boundary: UnsupportedCombat validation/coverage refusals propagate rather
than becoming logged callback success. Prior effects remain, with no rollback claim.
This keeps unapproved geometry and incomplete consumers fail-closed.
