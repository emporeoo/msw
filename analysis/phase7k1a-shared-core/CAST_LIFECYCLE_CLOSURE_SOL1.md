# Next coherent C outcome: cast lifecycle and eligibility

2026-10-23, Sol1. **SOURCE INVENTORY COMPLETE; IMPLEMENTATION OPEN.** Selected
after the post-damage actual-spell payload group. This is an original C requirement,
not a new milestone or an expansion into another hero's K1 kit.

The existing cast entry only starts a noncharge/nonparallel spell and owns a
single cur_spell. The animation service already separates NONE/SWITCH and NORMAL
control keys, but cast ownership and promotion are not wired. Merely relaxing the
cast refusal would be wrong.
The group must be implemented together with its input, ownership and cleanup paths.

## Confirmed source closure

`inspect_cast_parallel_sol1.py --check` verifies13 pinned source functions and
the normalized Python2 bytecode without executing recovered code. Record:
`cast_lifecycle_inventory_sol1.json`.

One concrete decompiler blocker is resolved: _ProcCastParallelSpell's recovered
ternary is malformed. Bytecode branches at80/95/107 prove
`SWITCH if spell.is_exchange_parallel else NORMAL`. A failed SWITCH cast restores
the exchange toNONE; ordinary NORMAL parallel casts do not perform that exchange.
Do not port the recovered false ternary literally.

| Requirement | Needed consumer / acceptance |
|---|---|
| PRE_CAST and charge input | _ConvertChargeSpell, _ProcCastChargeSpell; source slot/ID checks, pre/main/cancel, cache behavior |
| Charge lifetime | StartCastSpell -> _StartSpellCharge; offset notification, optional guide buff, timeout charge_time+300 |
| Cancel / release | CancelPreCast, EndPreCast, StartMainCast; exact refund/cooldown ratios, status guards, main callback and notifications |
| Parallel ownership | NORMAL/SWITCH/FAST owners, exchange/restore, independent animation, promotion and end/death/teardown |
| Casting immunity | Add/delete source template at pre/main/end transitions, including default QWER template and lifetime |
| Module dispatch | Real ported SpellStart/SpellMainCast/SpellEnd callbacks; retain refusal for every unported module |

Required integration is one complete lifecycle scenario per applicable branch,
with actual source timing/resource/cooldown/notification expectations and clean
teardown. Synthetic lifecycle fixtures remain mechanism evidence, not new K0
heroes or fabricated ordinary attacks. All current recall and historical wire
contracts must remain valid. Independent review remains mandatory.

## Dependencies that cannot be bypassed

- Charge speed modifiers invoke the still-gated native variable-speed path.
- Release target adjustment and facing invoke geometry. Existing OD-A1 is narrow;
  this inventory does not approve new target/movement domains.
- Parent-tile cannot_forbid still needs independent scrutiny of the root metadata
  candidate before inborn FastCastSpell can consume it.
- Immunity and parallel animation ownership are implementation work, not facts
  established by the currently supported check_buff eligibility helper.

## Source-ready immunity dependency

CONFIRMED from pinned immune_system, immune_comp and buff_notify source:
NotifyAddImmune/NotifyDelImmune PreNotify perform the server-side membership change;
membership by template key recomputes maximum effect levels. AddImmune/DelImmune
also own buff, selection, speed and control-effect transitions. A membership-only
implementation must not claim the whole system.

ImmuneTmplProto is already an EXTRA_SOURCES pin, SHA256
f9bf74310b484a38d29a80a24c314e61a8fa7cea16af9df2d816d97549ff0584.
Read it as data through the existing source view, not recovered-code execution.
Default casting template1 has only level1 control flags and no associated buff.
The duration argument controls the associated buff when one exists; it does not
invent an expiry for membership. StartCastSpell installs the default for QWER,
then SpellEnd removes the spell's template. Charge can select another template.
Other templates need genuine effect/buff/speed consumers and remain gated where
those consumers are unported or native-unapproved.

The generic wire service and source hook registry now remove two dependencies.
They do not widen PORTED_CODES. Implement pre/main/end/cancel/death cleanup together
before claiming casting immunity or relaxing the entry refusal.

## Threshold and effect integration closure

`inspect_cast_immunity_sol1.py --check` now verifies24 pinned source functions,
the default template literals and the AST grouping of ApplyBuffEffects. Evidence:
cast_immunity_inventory_sol1.json. This is source dependency evidence only.

CONFIRMED level1 protects the control-effect spell-interruption branch; an explicit
StatePriorityProto `break_spell` can still interrupt. It does not mean all control
buffs are rejected. Level2 suppresses DoAddEffectAction and publishes immunity;
level3 participates in dispellable buff rejection, effective-effect visibility and
transition dispels. Non-dispellable effects retain their distinct source behavior.

Current Core.add_buff only admits notify-only effect names and refuses control
effects/debuffs. Consequently, storing template1 and sending its packet alone would
not close casting immunity. The next implementation must connect actual effect
membership/priority/interruption to pre/main/end/cancel/death ownership, preserving
these threshold distinctions. Synthetic active_combat_effects fixtures cannot replace
the required source buff integration or live ability tier. Optional speed, knockup,
and other native consumers stay refused until their contracts are approved.

Port dependency-ready source branches as one bounded group, then exercise actual
source consumers. If a required native path is blocked, identify it explicitly;
do not mark the group complete or widen PORTED_CODES to a partial ability.
