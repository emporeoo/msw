# Shield and notify-only amount callbacks

2026-10-23. Sol2-authored continuation, pending independent review.

CONFIRMED source order in shield_amount_source_sol2.json: ModifyBuffAmount sets the
amount, calls on_amount_change_callback with its saved args, checks release, applies
shield/attribute deltas, then publishes ON_BUFF_AMOUNT_MODYFY before client amount
notification and timer/delete work. A cap refresh runs no amount callbacks. Ordinary
amount changes publish even without notify_client; DelBuffShields only publishes its
deferred partial-break amount event for notified buffs. Release_Effect retains scalar
metadata and clears buff/check_func; ShieldEffect now includes the source attr_type.

Implemented for supported shield and notify-only buffs. Local deletion returns before
effect growth and notification. Zero amount events see residual shields already removed.
Attribute buffs still reject amount hook registration/consumption, so no historical
attribute callback acceptance criterion was relaxed. Combined attribute/shield buffs and
conditional shield checks remain gated.

Same-buff nested amount or shield mutation during an amount callback refuses. Event
callbacks replacing/deleting their own buff refuse after those side effects, preserving
the replacement without orphan effects. These are INFERRED replacement-server error
boundaries, not a general source reentry/transaction guarantee. Throwing local callbacks
retain the assigned amount before effects, as source order requires; deletion still
cleans the actual effect list. General callback recovery remains open.

Thirteen new source/integration cases pass; current focused326/326. The unaccepted
shield test suite has a separately recorded v2 successor replacing only its obsolete
amount-hook refusal fixture with the still-required attribute-hook refusal. The original
27-case suite and all accepted historical assertions remain unchanged. No new live
spell, geometry contract, native probe or original-client claim is enabled.
