# Checkpoint C incremental review package

2026-10-22, Sol1 continuation. INCOMPLETE, independent review of authored changes pending.

Governing scope: Assignment1 PLAN/WORKFLOW_ADDENDUM and master SCOPING_v2.
Existing accepted geometry restrictions and default-off --kits remain unchanged.

## Review boundary

REVIEW_SOL1_DAMAGE_BUFF_CAST.md independently reviews the pre-edit DeepSeek snapshot
recorded in sol1-review-entry.json. Its required fixes and all later Sol1 extensions are
authored changes, not independently reviewed results. Prior reviews remain preserved.
No final Phase7P/Opus review was invoked.

## Current authored implementation

- Damage event subtype/recall wiring, hit-flash suppression, exact implemented callback
  identity, zero-HP-reduction callback delivery and fatal interception preflight.
- Source vamp ordering, pre-shield basis, NORMAL_RANGE/building exemptions, AoE attenuation
  from newly hash-pinned UserdefinedProto and limited-count attack vamp.
- Registered first/continuous wave soldier spell damage, category limits/ratios, actual
  source100121 bonus rows, DirectKill, existing once-only rewards/death cleanup.
- Attackable tower/base spell damage, scaling, defence/guard, protected chain and source
  statistics, building assists and existing destruction/base-victory integration.
- Extra critical bonus and original/extra armour penetration; source passive flag.
- Neutral per-amount MULTI/DECREMENT_REFRESH/REMAIN/NONE timer shapes and retained metadata.
- Inherited source effect eligibility and explicit immunity-template cast checks.
- Amount/resource-cost and mana/resource-modifier callbacks, bounded failed-start cleanup.
- Local pre/post-delete callbacks, ON_DELETED_BUFF and source ON_UNIT_LV_UP order.
- Buff-owned forbid tokens, group/rank replacement and inherited neutral timer shapes.
- Source sfx tags use ordinary buff notification; server registry has no sfx handler.
- Fresh stack cap, REFRESH_TIMER decrement/zero-delete, once-only extra_value, scaled
  attribute preflight, amount-hook refusal and source forbid cancellation order.

Production: kit_damage.py, kit_core.py, kit_casting.py, kit_core_data.json, match_economy.py, combat_damage.py,
tower_combat.py and operational README. Register with the existing register_c.py;
production_successors_c.json and golden companions retain historical expected seals.

## Verification and reproduction

Current full tests-sol1-buff-groups-v1.json:1323 run /1322 successful /N1 only,
including all271 focused C cases. Earlier failed socket-bind record remains preserved.
`focused.py` reads the exact C suite list from the current runner.
Source evidence: NONHERO_DAMAGE_PLAN.md, nonhero_source_preflight.json,
BUFF_AMOUNT_CONTRACT_SOL1.md, buff_timer_branches.json and the pinned data derivation.
New source/bytecode tools never execute recovered Python.

Original vampire tests and v2 remain unchanged; v3 supersedes the obsolete AoE refusal
after the source table was pinned. The runner records the complete reason/hash chain.
No accepted historical assertions, goldens, native predictions or bounds changed.

## Open work

Monsters have no authoritative lifecycle/rewards and remain refused. Remaining buff lifecycle
callbacks, same-ID non-reset/cross-caster/scaled-clock buffs, input-charge/PRE_CAST
animation, callback-error recovery, passive/hero consumers,
geometry-dependent actions and D/E remain incomplete. Per-amount timer evidence is in buff_timer_branches.json/buff_timer_runtime.json. OD-A1a, spl2 crash and sight/teleport gates remain open.
No new live/native proof or original dedicated-server parity is claimed.

Source/lifecycle contracts: RESOURCE_CALLBACK_CONTRACT_SOL1.md,
BUFF_DELETE_CONTRACT_SOL1.md, BUFF_FORBID_CONTRACT_SOL1.md,
SPELL_END_CALLBACK_CONTRACT_SOL1.md and BUFF_GROUP_CONTRACT_SOL1.md.
Shield work is research only (SHIELD_LIFECYCLE_PLAN_SOL1.md); common_lv_up data/mapping
is pinned in level_up_source_contract.json but its passive/tick consumer is unported.
Final retained DB matches entry and PostgreSQL is stopped. No device/native rerun.
