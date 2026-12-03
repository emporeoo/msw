# Source roster learning integration

2026-10-23, Sol1. Pending independent review. Zero independently accepted K0.

CONFIRMED source metadata: extract_learning.py reads pinned SpellProto literals and
roster_templates_v2.json, follows next_learn_spell/switch_id, and emits2506 reachable
rows for all91 source slot maps. Recovered Python is parsed, never executed. The public
learning_sol1.json retains source and function hashes; --check reproduces both outputs.

Internal CombatDamage(roster_shells=True) supplies these slot maps to KitCore. The
existing learning service handles decoded124 input, level requirements, points,
notifications, switch upgrades and charge initialization. Ordinary default mode remains
Captain America only. No synthetic recall is added for another hero.

New rows carry __learning_only. Both command and direct _start reject them before cast
mutation. Existing complete rows take precedence. Metadata does not establish passive
activation, attacks, abilities or K1 coverage. No live route or native domain is expanded.

CONFIRMED integration: four additive tests reproduce metadata, source slot membership,
active upgrades through decoded input for every hero at level18, and mutation-free cast
refusals. Roster charge/switch interactions need further focused verification.
Original-client behavior remains UNKNOWN. See the Assignment1 TEST_STATUS.md for runs.

The91-hero K0 requirement, independent review, passives and client tiers remain open.
Yondu's absent ordinary atk1 is preserved.

Followup: learning-services-development-v1.txt preserves88 legacy-table KeyErrors,
four missing auto-slot switch chains and two new-test setup errors (Yondu auto slot,
1094 absent authored cooldown). The original new test source is retained privately.
Selecting an upgradeable source slot and treating absent cooldown as0 corrects those
setup assumptions. Production now initializes internal source switch registries and
uses the actual spell metadata for cd_reduce retiming. Three new service cases pass
across all91, including11 charged initial slots through upgrades. C394 and E22 pass.
No passive/module SpellLearn callback is executed by registry initialization.
Full sol1-roster-services-v1 is running; current prior full is1465/1464/N1.
