# Current remaining work, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Original requirements: ACCEPTANCE_CHECKLIST.md.
OD-A1a optionA is approved only within native_c3/OWNER_ACCEPTANCE_OD_A1A.md.
Speed consumer and speed-DOT/slow-count groups are independently sound within
bounds, latest preceding full1869/1868/N1. Held-out stop/snap diagnostic now
independently sound, but crash contract approval remains open. Native limits
are explicit in stop_k1a/REPORT.md, including query residual and negative-x-only
snaps. No native or client approval is inferred.

Source hit accounting now independently sound (793 focused+8 probes), fresh full
hit-statistics-v1 PASS1882/1881/N1. Full damage pipeline still needs producer FX/
selection bookkeeping and remaining source branches/consumers. Other open C
engine requirements include AI speed, scaled clocks, conditional shields,
attribute hooks and lifecycle interactions. Literal inventory contains no
combined attr+shield+stack row; script combinations remain unaudited. No scope
or acceptance waiver follows from absence in a literal inventory.

All actual required content still needs checklist/integration/client closure.
Captain spl2 needs accepted crash semantics; passive shield events need bullets;
home_speed_refresh needs trigger/animation/SFX support; Flash/Heal need teleport/
sight. Actual map row10018 has radius0 and7200000ms delay; this is source data,
not permission to skip its trigger path. common_lv_up cannot gain live activation
through a partial inborn allowlist. Recall/return_end still need full source
summon/animation lifecycle. No1B/2 completion, coverage reduction or partial live
allowlist is authorized by these notes.

## CONFIRMED: the two remaining refused rows are unreachable

`census_fx_statistics.refused_loaded_buffs()` reports exactly two loaded buff rows that
still trip an `add_buff` refusal: 100111 (`immune_effect`) and 100114 (`is_damping`).
An exact-match reachability probe (``_base_id``/`buff_id`/`damage[].buff_id`, not
substring) finds **no loaded spell and no loaded buff that applies either row**. They
are present in the pinned `BuffProto` extraction because the extractor selects rows by
id range, not because any accepted C content casts them.

So neither refusal blocks an acceptance requirement today. They become actionable only
when a content consumer arrives, and each needs a contract this milestone does not have:

- 100111 `immune_effect: 11` needs `immune_system.AddImmune` with template 11. The
  ported `kit_effects.add_immune` supports templates 1/21/56 only, and template 11 is
  not in the loaded immune-template data.
- 100114 `is_damping` needs the `YieldUpdateBuffAttrRatio` coroutine that re-applies
  `ModifyBuffAttr` every 100 ms with a ramping ratio. That is a scaled-clock consumer,
  which the neutral-clock coroutine contract does not cover.

Both stay refused rather than approximated. This is recorded as a scope finding, not a
completed feature.

## Source-ready 7K-1A work exhausted: explicit blockers, 2026-10-24

This rotation closed the source-ready items that had loaded content behind them. What
remains in the checklist is now blocked on contracts this milestone cannot grant. Each
blocker below was **measured**, not assumed.

### Closed this rotation (with evidence)

- Source assist resolver and enhance-map integration (ASSIST_RESOLVER_K1A.md).
- Ordinary-attack `atk1` switching (ATK_SWITCH_K1A.md).
- Combined hit-FX producer at all four reachable sites (HIT_FX_K1A.md).
- Damage/cure/buff/assist statistics bookkeeping (DAMAGE_CURE_STATISTICS_K1A.md).
- RNG review corrections R1/R2 (REVIEW_RNG_ACCEPTANCE_K1A.md).

### Blockers, each with the measurement that establishes it

| Requirement | Blocker | Measurement |
|---|---|---|
| Stacked combined buffs/attr | No loaded row reaches it | `census_fx_statistics.attr_amount_hook_rows()` = 0; no loaded buff has `attr` **and** `max_amount > 1` |
| Conditional shields | No loaded row reaches it | `refused_loaded_buffs()` shows only 100111/100114; no loaded shield row has `check_func` |
| `atk1`/passive switching beyond the chain | No loaded buff has a switch target | probe: 0 loaded buffs with `change_spell_id`/`switch_spell` |
| `return_end` summon lifecycle | **No summon entity subsystem exists** | no loaded spell has a `summon` row; 10041 has no `summon`/animation key; `Action_CreateSummon`/`KillSummon` are unported and there is no `SummonState` |
| Pre-calculation hook stages | No source content subscribes them | `ON_CALC_DAMAGE_REDUCE` and `ON_DAMAGE_DODGE` have **zero** `eventSubscribe` call sites in the recovered tree; `_CheckCanDodge` is defined but never called |
| `home_speed_refresh` | C-TRIGGER (7K-1B) | 10018 needs `Action_AddTriggerUnit`. 2026-10-25: static chain bound (`trigger_k1a/STATIC_BINDING_K1B.md`, independent scrutiny pending); unwired model `kit_triggers.py` and a 32-case oracle prepared (`EXPERIMENT_K1B.md`); no capture, contract or consumer yet |
| Flash | C-TELEPORT (7K-1B) | SCOPING_v2 §5.2 schedules the native contract for 7K-1B |
| Heal | C-SIGHT (7K-1B) | same |
| Captain passive shield-go | spl1 bullets (7K-1B) | its shield events are published only by spl1 projectiles |
| Captain spl2 / common_lv_up | spl2 crash acceptance + 10018 | inborn activation refuses while 10018 is unported |
| RANDOM / full `SelectOneTarget` | C-SIGHT via `SelectByCircle` | `SelectByCircle` sets `mapper.AGGREGATE_IS_SIGHT` when `is_sight`, so the selector needs the sight contract; 31 loaded spells carry a `select` proto but none can be resolved without it |
| Scaled clocks / coroutine rebasing | Needs a non-neutral clock contract | `_buff_clock` refuses any `time_rate`/`time_scaling`/`buff_update_scale` != 1 |
| Original-client/live tiers | Needs the device and a real client | out of source scope; MuMu is running but the tier is separate evidence |
| Native geometry/trigger/teleport/sight contracts | Needs measured native evidence, independent review **and**, for GB/GM, owner approval | **Corrected 2026-10-25:** the ARM64 oracle *does* run here. Ghidra 12.1.4 is installed at `tools/ghidra_12.1.4_PUBLIC` (the earlier check looked only at PATH/`GHIDRA_HOME`); a fresh headless export reproduced a preserved export byte-identically (`../phase7k0b-native-contracts/trigger_k1a/GHIDRA_ACCESS_K1B.md`). The device tier (MuMu) is also available. The remaining blocker is the per-contract freeze/capture/review cycle, not tooling |

### Independent review of the DeepSeek batches, 2026-10-25

REVIEW_DEEPSEEK_K1A.md: hit-FX, statistics, assist and `atk1` batches reviewed. Nine
CONFIRMED findings were corrected (F1, S1-S3, A1, W1-W3, K1). W1 is on the shield-go path:
100102's 4000 ms `atk1` auto-return was never started. Fresh full `opus-review-k1a-v2`
PASS 1963/1962/N1. The corrections are reviewer-authored and await their own
independent review (REVIEW_OPUS_CORRECTIONS_K1A.md).

### Consequence

Per the owner's sequential policy, with no dependency-ready 7K-1A source work left, this
rotation moves to **7K-1B** under the established workflow. No 7K-1A requirement is
reduced, waived or marked complete; the checklist keeps every row.

## Historical gap records

# Implementer 2 current open work

7K-1A remains incomplete. Incoming Sol1 reviewed with R1; correction plus bound
recall dispatch/source TIME coroutine and SpellCheck are implemented, pending
a different reviewer. PRE_CAST/charge/main/cancel/refunds, parallel promotion
and actual control-buff/immunity integration remain the next coherent group.
Root candidate has independent static scrutiny; production bound membership
and consumer approval still block common_lv_up. No native or live gate changed.
ACCEPTANCE_CHECKLIST.md owns the complete original-scope matrix.

## Prior open-work records

# Current open work, 2026-10-23 (Sol1)

Sequential owner policy: finish7K-1A first. ACCEPTANCE_CHECKLIST.md is the current
original-scope matrix. Generic wire packing and source hook registry semantics are
implemented pending independent review, superseding those implementation gaps below.
Arbitrary entity lifecycle, pre-calculation stages and actual unsupported consumers
remain open. SOURCE_SERVICES_SOL1.md states the exact bounds. Review unavailability
blocks acceptance; source-ready cast lifecycle work can continue.

Checkpoint C is incomplete. Incoming DeepSeek work is reviewed within
REVIEW_SOL1_DEEPSEEK_SNAPSHOT.md with required corrections. Sol1-authored corrections
and source-payload work remain PENDING another independent reviewer.

## Corrected this rotation

Source `BIND_UNIT` (`unit.YieldTime`) coroutine waits are now ported with their scaled
delay and `onAddYieldTimer`/`onRemoveYieldTimer` registration, and the periodic source
100130 tick uses them because its proto has no `regionslow_effect` row. Malformed,
non-finite, non-callable and non-neutral-scaling variants still refuse. See
COROUTINE_CONTRACT_SOL2.md. Three obsolete "scaled waits must refuse" assertions are
superseded by guarded v2 successors; originals are preserved.

Source-payload closure for actual spell paths is in POST_DAMAGE_PAYLOAD_SOL1.md.
Numeric legacy events remain seven-argument; hook priority/expiry/error behavior and
pre-calculation hooks remain open. The new registered-root chain is a candidate in
../phase7k0b-native-contracts/ROOT_METADATA_CANDIDATE_SOL1.md, pending scrutiny and not consumed.

## Open checkpoint C work

- Scaled multi-rate unit behaviour beyond the neutral clock: `_buff_clock` and the
  cast path still refuse a non-neutral `time_rate`/`time_scaling`/`buff_update_scale`,
  and `SetTimeRate`/`UpdateAllYieldTimer` rebasing of live waits is unported.
- Live combat ability: real client-driven damage/effects and cooldown receivers absent.
  LIVE_COMBAT_ROUTE_SOL2.md records the current source dependencies. Recall/learning
  run5 remains the only accepted C original-client tier.
- Conditional shield checks (`check_func`), attribute amount hooks, general buff add
  hooks, non-kit targets and broader shield consumers remain refused.
- Combined single-amount attribute/shield buffs work; stacked combined buffs remain
  refused pending separate partial-stack attribute accounting.
- PRE_CAST/input charge, parallel cast eligibility, immune animation, default skill
  dispatch and general callback/recharge recovery remain open.
- common_lv_up needs its normal inborn FastCastSpell registration/lifecycle, which
  depends on the still-unaccepted parent-tile contract. Its `OnTakeDamage` buff-deletion
  callback is now *dispatchable* (post-damage observers work, see
  POST_DAMAGE_EVENTS_CONTRACT_SOL3.md) but cannot be exercised end to end until that
  activation path exists. `common_lv_up` (10013) is not in any extracted hero slot set,
  which is exactly why inborn registration is the missing piece. Do not substitute
  FastCastPassiveSpell and do not infer healing from its zero data.
- Nine pinned hero spell modules subscribe the post-damage events and are now
  dispatch-compatible in principle, but each still needs its own activation path and
  consumer work: `baofengnv_passive`, `common_lv_up`, `common_town_portal` (done),
  `ganglishi_passive`, `heibao_passive`, `heiyaobawang_passive`, `mds_spl2`,
  `return_end` and `wangrenheiya_passive`. `return_end` additionally needs summon, skin
  and native animation consumers, so it is not dependency-ready.
- Monster entities/death/rewards are absent; monster damage remains refused.
- Generic packer/RNG consumer closure, the full Captain America kit, Flash/Heal and all
  91 K0 scenarios remain open.

## Gated, do not infer approval

OD-A1 optionA is the only live native approval and applies strictly inside its asserted
domain. OD-A1a 15 Hz is unapproved. The spl2 crash path has no capture. C-SIGHT and
C-TELEPORT remain gated. Parent-tile results are a finite-fixture GX candidate only, with
no consumer contract. Projectile, guided/accelerated movement, displacement,
variable-speed movement and knock consumers need their own approved contracts. No
additional GM primitive is approved.

Sol2's own later code was reviewed by this rotation only within the documented bounds;
original dedicated-server behaviour remains UNKNOWN.
