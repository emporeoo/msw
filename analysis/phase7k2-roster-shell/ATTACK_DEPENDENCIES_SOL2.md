# Roster attack dependency reassessment

2026-10-23, Sol2. Source inventory only, not new caster/K0 implementation.

CONFIRMED source: attack_dependencies_sol2.py/json regenerates all91 initial normal
attack variants from the pinned source roster, HeroUnitProto and SpellProto. There are
39 common_close_atk heroes,13 common_ranged_atk,38 coded custom modules and1 absent atk1
(Yondu). Thus the prior52 common/39 non-common split includes an absent ordinary slot;
it does not mean39 custom modules or invent an attack for Yondu.

The ledger records each switch chain's actual IDs, module, distance, animation names,
damage-field sets, missile/shape/buff row counts, model and resource type. Common module
function hashes are pinned without executing recovered Python. Captain is still the
only implemented ordinary-attack caster. That field is a rotation-status annotation,
not recovered-source conformance proof. Common code membership alone cannot establish
source-template compatibility or K0 coverage.

Next E implementation candidates are among the other38 common-close heroes, after
their own animation event/rate/combo, damage flags/effects, range and secondary-selection
contracts are closed. Existing Captain-specific validation, timing and data cannot be
reused merely by changing IDs. Ranged and custom paths additionally need their actual
projectile or module contracts. This is why C source lifecycle and A parent-tile evidence
were pursued during this rotation, instead of manufacturing additional K0 acceptances.

One additive source regeneration/inventory test is included in the latest runner.
Captain1001's sealed incoming K0 integration remains independently verified1/91;
other90 complete K0 scenarios and the unchanged original requirements remain open.
All new Sol2 code/data/tooling requires another reviewer.
