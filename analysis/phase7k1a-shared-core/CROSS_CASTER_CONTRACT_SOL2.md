# Explicit buff caster ownership

2026-10-22. Sol2-authored, pending independent review. Bounded shared-service support,
not a new live skill or full buff-engine completion.

CONFIRMED recovered AddBuffFromProto and the bytecode proof in
cross_caster_branches_sol2.json: another caster replaces the old object before ordinary
group-rank/refresh processing. Same ID carries the old amount into the new capped amount;
different IDs do not. Cross-caster replacement inherits neither whole nor per-stack
expiry. Same caster retains the prior rank/refresh/stack behavior.

Spell.caster_guid captures explicit ownership; command starts bind it to the validated
caster. An omitted owner on the offline internal API retains its self-buff convention.
Explicit owners must be registered heroes with unchanged identity/attribute models.
Cross-space spell buff application returns without mutation, as source does.
The target must still be a registered kit hero. Soldier/building/general roster buff
support is not implied. Debuffs/control effects and scaled clocks remain gated.

Owned shields evaluate caster bonuses/heal_shield_enhance against target bonuses/
shield_enhance. Source creation callbacks publish on caster then target using the same
ratio list. Buff notification/release/forbid tokens retain the actual caster identity.
Deletion removes the previous residual shield before the replacement is created.
An explicitly owned spell cannot be used with another damage/cure caster.

Combined removal/addition remains preflighted. A deletion callback installing a
conflicting buff causes a refusal after its side effects, preserving the callback's
new object rather than orphaning its attributes/effects. This extra reentry guard is
an INFERRED replacement-server error policy, not source/dedicated-server parity.

Fifteen integration/source cases pass. The preimplementation eight failures are retained
in private/cross-caster-preimplementation-sol2.txt. No accepted/historical test changed.
The v2 bytecode record additionally proves same-ID single-stack non-reset replacement
and the multi-stack early return before that flag. Non-reset single stacks now remove
old effects/timers/forbids, create a new GUID and start a fresh duration; shields refill
through new owned effects. Multi-stack additions retain the existing object and amount
path even with is_reset_timer=False. test_buff_refresh_v3.py replaces only v2's obsolete
refusal assertion with positive source replacement assertions; original/v2 are preserved
and the runner records both hashes. General add/amount hooks and non-kit targets remain
open. Review all Sol2 changes independently before acceptance.
