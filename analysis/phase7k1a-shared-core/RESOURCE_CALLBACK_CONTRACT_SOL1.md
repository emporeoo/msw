# Mana and resource modifier callbacks

2026-10-22. Implemented offline, independent review pending.

CONFIRMED recovered-source semantics, resource_modifier_source.json fingerprints:

- ModifyUnitMana clamps first, publishes ON_MANA_ZERO whenever the result is at or
  below zero (including unchanged zero), then notifies using the current mana.
  Dead/absent units return before mutation. notify=False still delivers callbacks.
- ModifyUnitResource captures old/new values after clamping. Changed values publish
  ON_RESOURCE_CHANGE(old_value, new_value), then ON_MAX_RESOURCE if the captured new
  value equals the current maximum. Unchanged full resource still publishes max.
  Notification uses current resource, while return delta uses captured old/new values.
  Callback reentry therefore can alter notification without changing outer delta.
- Resource cure keeps ignore_die=True; ordinary resource modifiers retain dead gates.
  Regeneration delivers callbacks without individual resource notifications.

No generic callback transaction is claimed. A throwing callback retains preceding
mutation and prevents later callbacks/notification. This is an explicit error-state
limitation, not original dedicated-server exception proof. Arbitrary subscriber logic
is not itself a newly ported spell. No additional live ability is enabled.

Eight new integration cases and source-positive test_resource_cure_v2 /
test_reduce_resource_v2 replace three obsolete refusal assertions. Original test modules
remain unchanged. One new expected signed cure was corrected during development:
adding-2 to default mana_heal_factor1 gives-1, so the cure is-10, not-20.

## Level-up dependency investigation

CONFIRMED UnitLvlUp publishes ON_UNIT_LV_UP after NotifyUnitLevel and before spell
points. common_lv_up subscribes except for learned XF/BMXF, ignores force upgrades and
levels above6, creates100130, and removes it on non-soldier damage. That consumer still
requires buff callback/lifecycle support and is NOT implemented by this resource port.
The promoted merged100130 row has zero heal lambdas, max_duration1000 and callback
cd5000. Preserve these odd source values; no useful heal can be guessed from the name.
Callback code cb_buff_tick_no_first is a data code, not a standalone recovered module;
its mapping is now pinned in level_up_source_contract.json. Periodic callback and
passive activation remain open. Home speed also needs
trigger/combat-status support and approved geometry. No historical source lock changed.
