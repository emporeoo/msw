# Assignment 1 progress and rotation handoff

Updated2026-10-22 by Sol1 for the owner's quota handoff. **ACTIVE, INCOMPLETE.**
Authoritative rotation state. Scope A7K-0B/B7J-3/C7K-1A/D7K-1B/E7K-2 remains
under PLAN.md / WORKFLOW_ADDENDUM.md. One modifying agent; no staging/commit/push.

## Current state

A: OD-A1 optionA approved within OWNER_ACCEPTANCE_v11.md only.
B: complete and independently reviewed, default-off tower scaling retained.
C: partial behind --kits; source services expanded below. D/E not started.
HEAD4109ce4871a79ea416a215f3eb068b509876b126; index empty. Existing unfinished work
preserved. Sol1 corrections/extensions require independent review. No Opus audit used.

Latest completed full: tests-sol1-buff-groups-v1.json,
1323 run /1322 successful /N1 sole expected failure, zero other failures/errors/skips/
unexpected successes. Current focused **271/271**, including grouped buff extensions, passed in that full run.
TEST_STATUS.md owns commands/results. No native/device run this rotation.

## Verified work this rotation

- Independently reviewed DeepSeek's pre-edit snapshot, reproduced151 focused passes,
  validated prior1203/1202/N1 production/evidence. Required fixes are in
  ../phase7k1a-shared-core/REVIEW_SOL1_DAMAGE_BUFF_CAST.md and sol1-review-entry.json.
  Fixes authored afterwards are NOT independently reviewed.
- Corrected damage subtype/recall/hit-flash wiring, exact known callback identity,
  fully absorbed recall interruption, pre-shield vampire basis/order/NORMAL_RANGE
  exemption and fatal-interception preflight. Corrected passive metadata and source
  event_spell fields for cast/end/channel callbacks.
- Spell damage integrates registered first/continuous soldiers and attackable buildings:
  category limits/ratios, building scaling/defence/guard, source DirectKill, actual-HP
  statistics/assist windows, once-only rewards/death/base victory. Monsters refused.
- Pinned AoE attenuation and limited-count lifesteal, extra crit/armour penetration.
- Buff amount decrement/zero-delete/once-only extra_value and neutral REFRESH/MULTI/
  DECREMENT_REFRESH/REMAIN/NONE timers, pinned bytecode branch and timer-manager quirks.
- Pinned inherited EffectNameProto flags and immunity templates via a new string-parent
  compressed reader; source attack/cast eligibility preserves unusual exemptions.
- Source charge-amount/resource-cost callbacks, mana-zero/resource-change/max and
  regeneration callbacks. Local failed-start cleanup clears notified cast-owned tokens;
  consumed resources/charges and arbitrary callback side effects are not rewound.
- Buff pre-delete callbacks log exceptions and continue; post-delete callbacks/events
  occur after cleanup/notification and before release. Source level-up publication
  follows growth/NotifyUnitLevel and precedes spell-point grant. Reentry tested.
- Buff-owned forbid_icon tokens now set/cancel in source order and preserve overlaps.
- Group mapping/rank replacement/capped amount carry, combined attribute preflight,
  per-stack/REMAIN inherited expiry. Source sfx tags have no recovered server handler;
  real sfx-only1001117 uses ordinary buff notifications. Current271 focused checks pass.

## Evidence and review entry points

Detailed current C package: ../phase7k1a-shared-core/REVIEW_PACKAGE.md and REPORT.md.
Contracts in that folder: NONHERO_DAMAGE_PLAN.md, BUFF_AMOUNT_CONTRACT_SOL1.md,
CAST_CALLBACK_CONTRACT_SOL1.md, CAST_ELIGIBILITY_PLAN_SOL1.md,
RESOURCE_CALLBACK_CONTRACT_SOL1.md, BUFF_DELETE_CONTRACT_SOL1.md,
BUFF_FORBID_CONTRACT_SOL1.md, SPELL_END_CALLBACK_CONTRACT_SOL1.md,
BUFF_GROUP_CONTRACT_SOL1.md. Source/bytecode JSONs and their verifier scripts are there.

Original tests/goldens/source locks/native predictions remain intact. The latest runner
records7 unaccepted-C test supersessions with original/replacement hashes and reasons,
including obsolete callback refusals. register_c.py updates only scoped production and
current companion input hashes while preserving original expected seals.
Earlier cast-effects FAILED1265/1262/N1+2 startup WinError10048 socket binds remains
preserved; unchanged socket subset passed2/2 and subsequent full runs passed. Exact
conflicting endpoint owner UNKNOWN; transient reservation collision INFERRED. See
account-socket-followup-sol1.json. New-test development corrections are recorded privately.

## OPEN work and owner decisions

- OD-A1a15Hz extension NOT approved; held-out non-flat evidence still required. spl2
  crash path unresolved. No new GM approval;1001 is not K1/K2-ready.
- Flash requires C-TELEPORT; Heal cooldown sharing requires C-SIGHT. Preserve gates.
- C: shield ownership/absorption, remaining add/amount buff hooks, same-ID non-reset
  replacement, cross-caster buffs, scaled clocks, input-charge/PRE_CAST/parallel/immune
  animation lifecycle, break_cd animation-clock reentry and callback-error recovery.
- Shield research is in SHIELD_LIFECYCLE_PLAN_SOL1.md, NOT implemented. Do not remove
  shield gates without owned effects, attributes, break/deletion and attack integration.
- common_lv_up's callback mapping is now pinned in level_up_source_contract.json:
  actual100130 has zero cure, cd5000/max_duration1000, no first tick. Periodic callback
  and passive learning/activation remain unported. Do not invent a useful heal.
  home_speed_refresh additionally needs trigger/combat-status/geometry consumers.
- Monsters lack authoritative entities/death/rewards and remain refused.
- Remaining source packer/RNG consumers/scoped1001 kit, D/E and final integration open.
- All Sol1-authored changes need independent review before final acceptance.

## Exact next action

Read the passed tests-sol1-buff-groups-v1.json and its current production hashes.
Sol2 should independently inspect Sol1-authored C changes,
then continue source shield lifecycle from its plan and remaining dependency-ready C.
Keep geometry-dependent paths fail-closed. Do not redo completed A/B work or stop after
routine subsystem reports. User authorized continuous implementation across C/D/E.

## Environment and preservation

PostgreSQL was stopped at entry, started for regression without reset. Retained row
fingerprints match entry: database-sol1-handoff.json (accounts2/players2/migrations1).
PostgreSQL restored STOPPED after full regression; data retained. Gateways stopped.
No device used; prior run5 learning/recall/rocker proof and113-file restorations retained.
No88/full-kit/summoner/live-damage proof. ARM64 hash/owner geometry decisions unchanged.
Final audit records: secret_audit-sol1-quota-handoff.json and
package_manifest-sol1-quota-handoff.json. Audit result must pass; no credentials printed.

Previous detailed rotation logs: checkpoints/progress-deepseek-sol1-entry.md and
checkpoints/progress-sol1-before-quota-handoff.md. Canonical status is this file.
