# Source damage/cure callback and action continuation

2026-10-23. CONFIRMED source reconstruction, authored by continuation3 and pending
another reviewer. This does not close the full damage/cure pipeline or 7K-1A.

callback_stages_c3.json, action_options_c3.json and addition_source_c3.json retain
source/function hashes. Their tools regenerate using literal/AST reads only.
No recovered Python is executed as host game code. Earlier evidence is unchanged.

## Implemented source contracts

- Critical attacker/victim callbacks follow before-make/take and precede defense.
  Attack callbacks reset extra_damage_list, distinguish primary/NORMAL_RANGE,
  preserve ori_event_spell and merge additions after shields. ADDITION bypasses
  these callbacks. Non-triggering QWER publishes ON_SPL_EFFECT_DAMAGE instead.
- ON_CAL_HEALTH sees resolved damage, requested reduction and actual HP lost after
  mutation, before wire packing and post observers. Zero reduction skips it.
  Missing-context numeric producers still refuse these subscriptions.
- Before-cure ratios add to caster enhancement, then multiply by victim heal_factor,
  retaining the source minimum-one floor. Critical cure callback precedes the
  multiplier. Make/take cure and vampire observers run after HP, before wire.
  Source shared critical roll, clamping and event argument names are retained.
- Direct damage skips calculation/crit/defense/shields and uses ADDITION observers,
  while retaining health/fatal hooks and caller context/options. Repeated GUID lists
  and sets register before invincibility/death filtering. Noncritical extra damage
  receives source ratios and contributes to origin without critical multiplication.
- Action_AdditionDamage either merges limited resolved damage into its parent attack
  or applies an independent ADDITION hit. Source intentionally omits extra_info from
  its calculation call but forwards it to health observers; the port preserves that.
- Ordinary100101 AP magic addition runs for buildings and super/tank soldiers through
  the same calculated ADDITION path, including a decoded tower-attack integration.
  Ordinary close/ranged soldiers and hero targets do not receive this addition.

Invalid nonfinite callback amounts refuse at their source stage. This does not promise
rollback of earlier callbacks, RNG draws, shield spending or health mutation. Existing
raw-state, ownership, native/geometry and unsupported monster/dodge guards remain.

## Verification and limits

18 callback cases,10 action option cases and9 addition/producer cases pass, in addition
to20 context/review/victim cases in DAMAGE_CONTEXT_C3.md. Focused699/699 passed before
the final two addition cases; the current selection is701 C/35 E. Changed-production
full is pending. Initial failures and source callback exception logs remain private.

Five guarded unaccepted-test successors preserve every incoming test byte and all
other assertions. They replace only blanket refusals of newly implemented stages
with retained dodge/calculation refusal checks. Positive contracts are tested by the
new cases. callback_successors_c3.py --check verifies each exact generated successor;
the current full runner records their original/successor hashes and reasons.

Open requirements include generic nonhero callback ownership/ON_CALC_DAMAGE_REDUCE,
monster lifecycle, complete producer/FX/statistics bookkeeping, actual DOT/debuff buff
modules, stacked/conditional buff interactions and source ability activation. Source
mechanism/integration cases are not native or original-client proof. All original
content checklists, native approvals and independent-review requirements remain.
