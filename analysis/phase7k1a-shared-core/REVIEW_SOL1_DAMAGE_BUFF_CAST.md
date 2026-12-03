# Independent review of the DeepSeek increment

2026-10-22, Sol 1. Verdict: REQUIRED FIXES. Assignment 1 remains incomplete.

## Reviewed snapshot and evidence

`sol1-review-entry.json` records HEAD, empty index, the pre-edit production hashes,
151/151 focused passes and the new seven-case reproduction (five failures, one error).
The prior full record `tests-sol-immune-floor-v1.json` is valid for that snapshot:
1203 run / 1202 successful / N1 only. Current successor verification and generated-data
derivation passed. PostgreSQL was stopped at entry. No history/index changes.

Source read through the hash-gated K0 `source.text` view, never executed: damage_action,
damage_system, cure_system, buff_system, entities/buff, spell_system, spell_comp,
statistic_comp and common_town_portal. Exact source hashes remain in K0 source_lock.json.
Private function extracts are in private/sol1-source-review.txt.

## Findings

- CONFIRMED: ADDITION recall worked only through direct `_apply_health` tests. The
  spell path refused the recall ADDITION subscriber and dropped `sub_type` before health.
  It also always set hit_flash, contrary to ADDITION/BUFF suppression in DoModifyHealth.
- CONFIRMED: lifesteal skips NORMAL_RANGE (7), not ADDITION (5). DealDamage uses damage
  before shield absorption and calls CalcAttackerVamp before DoModifyHealth. The old
  implementation instead healed after victim HP, using post-shield real damage.
- CONFIRMED: unknown ON_TAKE_DAMAGE subscribers were silently called without the source
  event arguments. Only the implemented recall subscription may bypass refusal.
- CONFIRMED: a fresh stacked buff failed to clamp add_amount to max_amount. Its later
  stack increments did clamp. Changed REFRESH_TIMER amounts also skipped refresh when
  the requested duration was zero, contrary to ModifyBuffAmount.
- CONFIRMED: SpellEnd cancels forbid_icon before channel/module cleanup; the port did
  that afterwards. The casting start and supported index mapping are otherwise sound
  within the documented restricted casting subset. break_event remains refused.
- CONFIRMED: immunity type branches, inherent resource absorption, critical flag
  plumbing, ReduceResource and the health-floor expression match the represented source
  branches. The src_source guard applies to both bonus lists, contrary to the review
  request's prose; the implementation is correct on this point.
- OPEN: stack decrement/zero-delete is refused, despite the review request saying it
  is implemented. No public decrement consumer exists. Buff hooks and additional timer
  shapes remain unimplemented. Spell detail/statistic packing is incomplete.

## Corrections authored after the independent review

Sol 1 authored the fixes in kit_damage.py and kit_core.py. These changes are NOT
independently reviewed. `test_sol1_damage_review.py` pins the reported integration
defects; `test_damage_immunity_vamp_v2.py` replaces only the unaccepted erroneous vamp
exemption assertion and preserves the original module. Focused corrected suite: 158/158.
The full regression still needs a fresh completed record for the changed production.

The existing critical-roll reset is faithful to the source's reset to None. It does
not guarantee one roll for a multi-victim action. No original dedicated-server parity,
new geometry acceptance or live ability claim follows from this review.

Later authored extensions: non-hero lifecycle/rewards/statistics, fully absorbed recall
damage, exact recall callback identity, fatal preflight before shield/vamp mutation,
source-pinned AoE and limited-count vamp, extra crit/armour penetration, and bounded
buff decrement/zero-delete/extra_value. These are NOT independent-review conclusions.
The initial non-hero full regression passed1221/1220/N1; current focused suite190/190
includes the later consumers. See NONHERO_DAMAGE_PLAN.md and BUFF_AMOUNT_CONTRACT_SOL1.md.
