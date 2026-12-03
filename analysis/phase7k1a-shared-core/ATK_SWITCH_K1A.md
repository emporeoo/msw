# Ordinary-attack (`atk1`) switching (7K-1A)

> **Corrected 2026-10-25 (REVIEW_DEEPSEEK_K1A.md W1-W3, reviewed in REVIEW_OPUS_CORRECTIONS_K1A.md):** the `_WaitForCancelSwitch` auto-return **is** now started (100102 pins 4000 ms and is on the shield-go path), the switch zeroes the basic-attack combo state, and switch-back follows `_spellSwitchBack`. `KitCore.current_spell_id` was **not** extended for `atk1`; `start_cooldown` still refuses ordinary-attack ids, so an `atk1` `switch_gcd` refuses before any mutation (reviewer N1). The 'Deliberately not modelled' bullets on the reset and cancel timer below are superseded.

2026-10-24. Source/integration tier only. Author work; independent review pending.
No native, device, live or original-client claim.

## Gap

`kit_switching` modelled only the QWER slots. `kit_inborn.SwitchAtkByIndex` therefore
refused with "ordinary attack switching is not ported", which in turn forced
`SetHasShield(hero, False)` (Captain shield-go) to refuse before the weapon change. Two
checklist rows depended on this: the Captain passive ("Passive shield-go needs atk1
switching") and the spell-lifecycle row's broader source branches.

## CONFIRMED source

- `spell_action.py:206` `Action_SwitchSpell(unit, spell_slot, switch_id=None, ...,
  depth=1, is_inherit=False)`: forwards to `spell_system.SwitchSpell`.
- `spell_system.py:164` `SwitchSpell`: for `atk1` it first zeroes `atk_index` and
  `last_normal_attack_time`; then `spellSwitchSlot(slot, switch_id, depth=depth,
  force_reset=force_reset)`; then, when the result is a normal attack,
  `spellResetNormalAttack(switch_spell)`; then the `switch_gcd` /
  `cancel_switch_time` resolution, `NotifyUISwitchSpell`, and
  `spellTouchAmountTimer`.
- `spell_comp.py:1012` `spellSwitchSlot`: with no explicit `switch_id` and `depth > 0`,
  it appends the current slot spell to the record and walks `switch_id` that many steps,
  appending each intermediate id; with `depth < 0` it pops `|depth|` ids off the record
  and switches to the last popped one. When the popped id equals the record's first
  entry, it deletes `spell_switch_record[slot]` entirely. An empty record after the walk
  also leaves no record.
- `spell_comp.py:991` `spellGetSwitchIndex(slot)`: `len(switch_record)`, or 0 when there
  is no record.
- `spell_comp.py:515` `spellGetCurId(id)`: returns the id unchanged when it is already
  loaded, else follows `next_learn_spell`.
- `meiguoduizhang_shield_util.py:24` `SwitchAtkByIndex(caster, atk_index)`: no-op when
  `spellGetSwitchIndex('atk1') == atk_index`, else
  `Action_SwitchSpell(caster, 'atk1', depth=atk_index - switch_index)`.

## Implementation

`KitSwitching.switch_atk(guid, depth)` implements the above on the neutral clock. The
port tracks the ordinary attack on `HeroState.current_atk1` rather than a `kit.slots`
entry (source's `spell_slot_dict['atk1']` is the same slot), so the switch updates that
field and keeps `records[(guid, 'atk1')]` as the source switch record.

`KitSwitching.switch_index(guid, slot)` reports the recorded depth for `atk1` and QWER
alike; `kit_inborn.Inborn.switch_index` delegates to it, and
`kit_inborn.CaptainPassive.SwitchAtkByIndex` now converts an absolute index into the
source `depth` instead of refusing.

`KitCore._cooldown_spell` and `KitCore.current_spell_id` were extended so the ordinary
attack is resolvable there; before this, a cooldown lookup for an `atk1` spell raised
"cooldown for an unlearned spell".

## Deliberately not modelled

- `SwitchSpell`'s `spellResetNormalAttack` and the `atk_index` /
  `last_normal_attack_time` reset are **not** applied here: the port's basic-attack
  driver owns its own cast state (`basic_attack.BasicAttack`), and forcing a reset from
  the switch path would desynchronise it. The switch updates the slot and cooldown only.
  This is a recorded divergence.
- The `is_use_cancel` / `_WaitForCancelSwitch` auto-return timer is not started for
  `atk1`. The QWER path keeps its own cancel timer; no loaded C content switches `atk1`
  with a cancel requirement in 7K-1A.
- `is_inherit`, `switch_gcd` override arguments and `force_reset` are not exposed; no
  loaded C content passes them for `atk1`.

## Test change

`test_inborn_k1a.py`'s
`test_shield_go_refuses_before_weapon_state_for_unported_atk1_switch` asserted the
refusal this batch removes. It is superseded by the guarded successor
`test_inborn_k1a_v2.py`, which keeps every other inherited case byte-identically
(hash-pinned to the original) and replaces only that assertion with the positive source
contract. The runner records the original and successor hashes plus the reason.

## Tests

`test_atk_switch_k1a.py`, 11 cases: one- and two-step forward walks with the recorded
chain; negative-depth walk-back including record deletion on full return; the
`NotifyUISwitchSpell` emission; the `ON_SWITCH_SPELL` publication with slot and target;
the pinned `cancel_switch_time`; refusal of zero/non-integer/`None` depth before any
mutation; refusal of an unregistered hero; `switch_index` tracking; and
`SwitchAtkByIndex` both as a no-op at the current index and as a real switch there and
back.

Focused C 859/859 before the full. Full result is recorded in
`../phase7-autonomous-foundations/TEST_STATUS.md`.

## Boundaries

No module, hero allowlist, geometry contract, native domain or milestone approval
follows. Captain shield-go still needs its spl1 bullet producers and the inborn
activation path, which remain 7K-1B dependencies. Original dedicated-server parity is
UNKNOWN.
