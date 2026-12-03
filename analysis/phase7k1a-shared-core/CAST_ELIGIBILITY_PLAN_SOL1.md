# Source buff-effect eligibility plan

2026-10-22, source eligibility implementation verified offline, independent review pending.

CONFIRMED from hash-gated spell_comp/spell_system/buff_comp references:
spellIsForbid checks global forbid, cannot_forbid parent-tile exemption,
cannot_forbid2 presence, slot-group/slot/id forbids, then spellCheckBuff.
spellCheckBuff allows same-spell charge immunity and cannot_forbid, otherwise normal
attacks use buffCanNormalAttack and spells use buffCanCastSpell. With the explicit
is_spell_check_immune flag, it checks CHECK_IMMUNE_EFFECT_LIST against the selected
ImmuneTmplProto keys; no template means that branch returns True, even with effects.
Do not replace that asymmetry with a generic immunity rule.

buffCanNormalAttack first rejects no_attack, then permits active taunt, then checks
cannot_normal_attack flags. buffCanCastSpell checks cannot_cast_spell flags.
Source InitBuffEffect takes only inherited EffectNameProto fields whose flag_ value
is exactly True. Full effects/lifecycle/movement are separate unimplemented consumers.

## Inputs pinned through C EXTRA_SOURCES

- game_data/EffectNameProto.py, base, SHA256
  3c153b2920c0b3806752d6d711449dcfd5f028bbe8aae64ea3ce2cf5e287dfee
- both/data/data_components/init_comp.py, base, SHA256
  3c294ea0b4cc5e5fd916256508bd33ed86f8607de175b7201d60d6592d031ed7
- game_data/ImmuneTmplProto.py, base, SHA256
  f9bf74310b484a38d29a80a24c314e61a8fa7cea16af9df2d816d97549ff0584

Use the established C extra-source procedure; retain the historical K0 lock unchanged.

## Reader pitfall and required tests

The historical source.view.table delegates compressed tuples to the tower literal
reader, which accepts integer parents. EffectNameProto uses string parents. A three-
element row can silently lose inherited flags: its returned stun row has only two
local flags, although the source inherits fear and therefore taunt's cast/attack flags.
That reader must not be used to generate new effect flags. Do not edit accepted tooling.
Use a separately hash-gated string-parent decoder, also handling empty rows and aliases.
The 7J1 extractor documents string-parent tuples but its recursive empty-row handling
must be checked before reuse for this table. Preserve false child overrides exactly.

Nine passing source/eligibility tests cover: inherited stun/frozen/charm flags; empty/alias rows; false flag override;
no_attack before active-taunt exemption; ordinary control flags; charge/cannot_forbid
exceptions; is_spell_check_immune with/without a template and unhandled listed effect;
cannot_forbid2/global/slot precedence; opaque active-effect state remains refused.

Only eligibility is implemented. Do not enable control buffs, movement, immunity lifecycle,
new spells or hero readiness by passing these offline checks.
