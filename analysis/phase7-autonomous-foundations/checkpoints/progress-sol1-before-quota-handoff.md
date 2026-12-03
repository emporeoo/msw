# Assignment 1 progress

Updated 2026-10-22 by Sol 1. **ACTIVE, INCOMPLETE.**
Scope remains A 7K-0B, B 7J-3, C 7K-1A, D 7K-1B, E 7K-2 under
WORKFLOW_ADDENDUM.md. Only one modifying agent. No staging/commit/push.

## Current checkpoint and active task

A: OD-A1 option A approved within OWNER_ACCEPTANCE_v11.md only.
B: complete and independently reviewed, default-off tower scaling preserved.
C: partial, default-off --kits. D/E: not started.
ACTIVE: grouped buff replacement/inherited timers and sfx regression, then source shield lifecycle.

## This rotation

CONFIRMED entry: HEAD4109ce4871a79ea416a215f3eb068b509876b126, empty index,
prior unfinished changes preserved. Production hashes matched the prior full record.
151/151 focused C tests reproduced; prior full1203/1202/N1 evidence is valid.
PostgreSQL stopped at entry; started for regression without reset. Entry row
fingerprints match database-sol-final.json (database-sol1-entry.json).

Independent review of DeepSeek's latest increment found required fixes. See
../phase7k1a-shared-core/REVIEW_SOL1_DAMAGE_BUFF_CAST.md and sol1-review-entry.json.
Seven new review tests reproduced five failures/one error. Sol 1 corrected subtype
forwarding/recall, hit-flash suppression, lifesteal subtype/ordering/pre-shield basis,
unknown damage subscriber refusal, initial stack cap, zero-duration stack refresh and
forbid cancellation order. Corrections are authored work, NOT independently reviewed.
Original test_damage_immunity_vamp.py is preserved; v2 corrects its erroneous ADDITION
exemption to source NORMAL_RANGE. The runner records the successor explicitly.

Non-hero spell damage now integrates registered wave soldiers and attackable buildings
with category limits/ratios, building scaling, real defence, guard reduction, statistics,
existing death/reward/structure lifecycle and base victory. Seventeen integration tests
pass. Soldier direct execution uses the source pre-hit low-HP threshold, including
fractional remaining HP. Building statistics use actual HP removed, not overkill.
Spell.is_passive now uses the source active flag; its old nonexistent enum key raised
when the newly correct damage context first consumed it.
Source/scenarios: ../phase7k1a-shared-core/NONHERO_DAMAGE_PLAN.md and
nonhero_source_preflight.json. No new live ability enabled; no new geometry introduced.
Monsters remain OPEN and refused because they have no authoritative lifecycle/rewards.

## Further verified shared consumers

CONFIRMED offline: first/continuous wave source spl2 damage, multi-target once-only
settlement, building assists and correct spell context. Non-hero integration17/17.
AoE lifesteal is now source-pinned through UserdefinedProto SHA256
76ab93a9b38b0b87615fd34f4d72618546675b460e441cf7dde98e82108d38a4 using the
existing C EXTRA_SOURCES procedure. No historical source lock changed. AoE attenuation,
limited-count lifesteal, extra critical bonus and spell extra-armour penetration work.

REFRESH_TIMER buffs now support bounded decrement/zero-delete and source once-only
extra_value. Seven new tests pass. Negative amounts/lifecycle subscribers remain refused.
Source and current consumer tests distinguish
these implementations from the pending independent review of Sol 1-authored changes.
Fully absorbed hits now reach recall interruption; fatal proxy refusal precedes shield
spending/lifesteal. Spell callback identity is checked, not just its token.

## Timer extension

CONFIRMED: pinned Python2 bytecode proves per-amount branches bypass ordinary expiry.
Pinned timer-manager source explains integer duration/minimum/reset and retained expired
metadata. Neutral MULTI_LOOP_TIMER/AMOUNT_LOOP_DECREMENT_REFRESH/REMAIN_TIMER/NONE are now
implemented with14 timer tests. Current C focused204/204 passes. Source quirks are retained
and labelled; creation-order ties remain INFERRED. Original buff-refresh module preserved;
v2 replaces only obsolete refusals for newly implemented known timer shapes.

## Cast eligibility extension

Pinned EffectNameProto, ImmuneTmplProto and InitBuffEffect source. A separate compressed
literal reader preserves string parents, empty/alias rows and false overrides, without
changing accepted tooling. Named effect flags now feed spellCheckBuff, source attack/
cast restrictions, active-taunt/no_attack precedence and explicit cast-immunity checks.
Nine new source/eligibility tests pass. No control-buff lifecycle or new ability exposed;
opaque/unknown effects, parent-tile exemption and unknown templates remain refused.

## Spell amount/resource callbacks

CONFIRMED: source cost callbacks run after subtraction with field-specific argument names;
amount callbacks can register cost hooks before85, and recharge publishes source amount
arguments. ON_CAST_SPELL now uses event_spell. Failed starts clear current/status/CD and
cancel already-notified cast-owned forbid icons. Consumed charge/resource and arbitrary
callback effects are not rewound; failure recovery remains an explicit OPEN limitation.
Actual input-charge/PRE_CAST animation support is separate and still unimplemented.
Original casting tests preserved; v2 supersedes four obsolete callback-refusal assertions.

## Resource modifier callbacks

CONFIRMED offline: mana-zero and resource-change/max events run in source order,
including signed mana cures, regeneration, ignore_die resource cures and reentrant
snapshot return/notification semantics. Eight new tests pass; current focused228/228.
Original resource-cure/reduction tests preserved via explicit v2 successors.
RESOURCE_CALLBACK_CONTRACT_SOL1.md / resource_modifier_source.json own the source and
error-state limits. common_lv_up investigation confirms100130 zero-heal/five-second
callback vs one-second expiry; callback-code mapping/lifecycle remain unported.

## Buff deletion and level-up publication

Local on_del_callback and ON_DELETED_BUFF now follow supported buff removal, attribute
reversal and notification, before release. Same-ID replacement survives old-object
release; callbacks cover expiry/zero-amount/death/reservation. Nine integration tests.
ON_UNIT_LV_UP now follows growth/NotifyUnitLevel and precedes spell-point publication.
Four new integration tests cover ordering, multi-level awards and callback failures.
BUFF_DELETE_CONTRACT_SOL1.md owns the bounded lifecycle/error-state limits.
Other lifecycle events and common_lv_up remain unported.

## Forbid and lifecycle callback corrections

Supported buffs now own forbid_icon tokens, preserving overlapping tokens and source
set/cancel order; previously that accepted field was silently ignored. Seven new tests.
Pre-delete callbacks now receive buff/saved args, log exceptions and continue cleanup;
five new tests. SpellEnd/BreakChannel now publish source event_spell instead of spell;
five explicit-signature reproductions originally errored and now pass, including reentry.
One combined source-record test regenerates modifier/buff/spell/level-up evidence.
Current focused259/259. Contracts: BUFF_FORBID_CONTRACT_SOL1.md,
BUFF_DELETE_CONTRACT_SOL1.md and SPELL_END_CALLBACK_CONTRACT_SOL1.md in the C folder.

## Grouped replacement and source sfx dispatch

Neutral group mapping, higher-ID replacement/capped amount carry, lower-ID ignore,
combined attribute preflight, matching-count per-stack inheritance and REMAIN expiry
inheritance are implemented. Source sfx tags have no server dispatcher handler; real
sfx-only1001117 now uses ordinary buff notifications. Eleven integration tests plus
source-registry regeneration check added. BUFF_GROUP_CONTRACT_SOL1.md owns the bounds.
Same-ID non-reset replacement/cross-caster/scaled-clock paths remain open. Shield
lifecycle was investigated in SHIELD_LIFECYCLE_PLAN_SOL1.md and remains unimplemented.

## Verification

Latest CLEAN full suite tests-sol1-buff-forbid-end-v1.json:
1311 run /1310 successful /N1 sole expected failure. All983 inherited cases and all
259 focused C checks passed, with zero failures/errors/skips/unexpected successes.
New grouped replacement/inheritance and sfx extension is under focused verification.
Earlier cast-effects full FAILED:1265 run /1262 successful /N1 plus2 account-socket
bind failures (WinError10048, before handshake). Unchanged socket tests then passed2/2.
The failed record and followup remain preserved in account-socket-followup-sol1.json.
Exact conflicting endpoint owner UNKNOWN; transient reservation collision INFERRED.
Native/device runs were not repeated. TEST_STATUS.md owns verification details.

## Live and native evidence retained

CONFIRMED original-client run5: opcode124 learning, recall channel/well teleport,
visible cleanup, genuine rocker interruption, required receiver completion and zero
runtime tracebacks. Damage/death interruptions are offline only. No88/full-kit/summoner
proof. Runs3/4/5 each restored113 documents/config/packages byte-identically, retained
guest unchanged. Records: ../phase7k1a-shared-core/live/. No device used this rotation.
Native v14 full-field validator supports16 flat cases only, not whole-domain15Hz.
Original native predictions, historical tests and golden expected bytes are preserved.

## OPEN work and owner decisions

- OD-A1a15Hz extension unapproved; held-out non-flat evidence required. spl2 crash path
  unresolved. No new GM approval. Keep dependent consumers fail-closed;1001 is not K1/K2.
- Flash arbitrary obstacle/snap requires C-TELEPORT; Heal cooldown sharing needs C-SIGHT.
- C: buff hooks/shields/scaled clocks/inherited-duration replacement, input-charge/PRE_CAST animation and callback-error recovery, full cast
  validation/interruption, RNG consumers/notifications, scoped1001 kit and source packer.
- Monsters: no authoritative entities/death/rewards yet. Not completed functionality.
- common_lv_up/home_speed_refresh: buff rows100130/100014/100002 and trigger/combat-status
  integration unported; home speed additionally needs geometry. Investigate/pin through
  established source-lock tooling, without modifying accepted historical locks.
- Negative resulting buff amounts, scaled clocks and inherited-duration replacement remain refused.
- Sol 1 corrections and non-hero production need independent review.
- D/E and final integrated acceptance remain open.

## Exact next action and environment

Full buff-forbid/pre-delete/end regression passed. Finish the new grouped-buff
regression, then implement source shield lifecycle and remaining C consumers. First-wave/building-assist/source
pin tests are already implemented. Retain all unapproved geometry gates. Register production with register_c.py before
full runs. Use fresh runner labels. Re-fingerprint retained DB and restore its initial
stopped state after testing. Gateways remain stopped. Do not reset retained data.

Prior detailed rotation log preserved at checkpoints/progress-deepseek-sol1-entry.md;
phase reports/reviews own detailed findings. Do not repeat completed A/B research.
