# Spell amount and resource callbacks

2026-10-22, C source integration implemented offline; independent review pending.

CONFIRMED recovered-source contracts, read via unchanged K0 hash-gated source.text:

- spell_system.StartCastSpell sets current cast/status, starts cooldown, calls
  CalcSpellAmount, SpellCostResource, then ON_CAST_SPELL with event_spell. Only then does
  it publish85 and execute the spell module. A dead caster returns before85/module.
- CalcSpellAmount stores the reduced amount through spellSetSpellAmount/spellSetAmount;
  ON_SPELL_AMOUNT_CHANGE receives event_spell_slot/event_amount before91 and recharge.
- SpellCostResource subtracts the resource, then publishes ON_SPELL_COST_RESOURCE.
  MANA uses event_cost_spell/event_cost_value; HEALTH/ENERGY use cost_spell/cost_value.
  WTF/non-cost/debug exemptions bypass both subtraction and callback.
- A cost hook registered during amount/CD handling is a legitimate source subscriber.
  The previous blanket gate was needed only while cost callbacks were unported.

Implementation boundary: non-throwing supported callbacks may update state in source
order; no generic transaction is promised. If a callback throws after consumption, the
replacement server propagates the exception and clears its local current/status/CD
start state. Already-consumed amounts/resources and arbitrary callback effects are not
rewound. Cancelling notified cast-owned forbid tokens prevents stuck client icons.
This cleanup policy is INFERRED replacement-server error handling, not proof of original
dedicated-server exception behavior. Failed amount callbacks may leave spent charges
without a recharge timer because the source callback precedes recharge creation.
That is an explicit error-state limitation, not completed recovery functionality.

Actual input-charge/PRE_CAST animation callbacks remain a distinct unimplemented path.
The amount integration does not enable an additional live spell or full hero kit.
