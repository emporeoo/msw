# Post-damage event observers (source `_OnDamage`)

2026-10-23, DeepSeek-authored, independently reviewed by Sol1 with required corrections.
Sol1's corrections are **PENDING another review**. Checkpoint C remains incomplete.
See REVIEW_SOL1_DEEPSEEK_SNAPSHOT.md for the sealed incoming findings.

## Why this matters

The recovered source publishes post-damage events on essentially every hit. Counting
`ECbEvent` references across `recovered-client/original/py`: `ON_MAKE_DAMAGE` 282,
`ON_TAKE_DAMAGE` 194, `ON_TAKE_ADDITION_DAMAGE` 15, `ON_MAKE_ADDITION_DAMAGE` 7 — 498 call
sites. Hero passives, buff callbacks and `common_lv_up`'s own damage subscription are
expressed through them, so this was the single largest shared dependency still refused in
checkpoint C.

## CONFIRMED source contract

`gcore/systems/damage_system.py::_OnDamage` builds **one** params dict and publishes it
twice, attacker first:

```python
params = dict(event_caster=attacker, event_target=victim, event_real_damage=real_damage,
              event_spell=spell, event_dmg_type=dmg_type, event_sub_type=sub_type,
              event_is_crit=is_crit, event_origin_damage=origin_damage,
              event_damage_without_shield=damage_without_shield,
              event_health_reduce=health_reduce, event_is_debuff=is_debuff,
              weather_dot=is_dot, extra_info=extra_info)
if sub_type == EDamageSubType.ADDITION:
    attacker.eventPublish(ON_MAKE_ADDITION_DAMAGE, **params)
    victim.eventPublish(ON_TAKE_ADDITION_DAMAGE, **params)
else:
    attacker.eventPublish(ON_MAKE_DAMAGE, **params)
    victim.eventPublish(ON_TAKE_DAMAGE, **params)
```

`_OnDamage` is called at the **end** of `DoModifyHealth`, after the health reduction and
after `ON_CAL_HEALTH`/`PackDamageData`. The four events are therefore post-resolution
observers of a hit that has already landed: a subscriber cannot change this hit.

## What the port now does

`kit_core.take_damage` publishes to the attacker's `ON_MAKE_*` first, then the victim's
`ON_TAKE_*`, using the identical dict, and uses the ADDITION pair exclusively for
`EDamageSubType.ADDITION` rows. Actual spell/organic kit paths now receive all13 source
names (POST_DAMAGE_PAYLOAD_SOL1.md). Numeric legacy paths retain the seven-name
subset: `event_caster`, `event_target`, `event_real_damage`, `event_dmg_type`,
`event_sub_type`, `event_is_crit`, `event_origin_damage`.

`event_origin_damage` is the **pre-crit** amount, threaded from `_deal_one`'s `origin`
through `_modify_health` and `_apply_health`, matching source
`origin_damage = damage + dont_crit_extra_damage`. An earlier revision of this increment
passed the post-shield value instead; that was caught while reviewing the mapping and
corrected, and `test_origin_damage_is_pre_crit_and_real_damage_is_post_mitigation` pins
the distinction.

`kit_damage._refuse_subscribers` now refuses only `PRE_DAMAGE_EVENTS` — the events that
run before or during the calculation. Post-damage observers are admitted.

## Supported and refused boundaries

Supported: post-resolution hero-hit observation and attacker observation of nonhero
hits, including lethal hits, both registered parties, and ADDITION/plain exclusivity.
Actual spell paths have13 arguments; numeric legacy paths retain seven.

Refused, unchanged: every pre/during-calculation event (`ON_CAL_HEALTH`,
`ON_CALC_DAMAGE_REDUCE`, `ON_CURE_CRIT`, `ON_BEFORE_TAKE_DAMAGE`, `ON_TAKE_CRIT`,
`ON_TAKE_ATK_DAMAGE`, …) still raises `UnsupportedCombat` **before any mutation**.

Also refused, and caught during development rather than by the original suite: a
subscriber must not occupy the **recall channel-break handler's own key** while the recall
channel is active. The first version of this increment admitted every post-damage
subscriber, which let `subscribe(kit, 'ON_TAKE_DAMAGE', spell.guid, ...)` silently
displace `common_town_portal`'s callback and leave the channel unbroken — a real
behavioural regression against the incoming contract, found by a direct probe. The guard
now verifies that the recall key still holds the expected callback when the channel is
active and refuses otherwise; `test_replacing_the_recall_handler_itself_still_refuses`
pins it.

On numeric legacy paths only, six values remain **omitted, not fabricated**:
`event_spell`, `event_damage_without_shield`, `event_health_reduce`, `event_is_debuff`,
`weather_dot`, `extra_info`. Actual spell paths now provide their real values/defaults,
including the real Spell and pre-shield amount. Numeric producers still need migration.

Not claimed: any particular hero passive now works. This is the shared dispatch only.
`common_lv_up` still needs its parent-tile-gated inborn `FastCastSpell` route before its
`OnTakeDamage` buff deletion can be exercised end to end.

Dispatch is reachable in both directions, verified directly: with the kit hero as attacker
`ON_MAKE_DAMAGE` fires, and with the kit hero as victim `ON_TAKE_DAMAGE` fires, each with
the same seven argument names. Only heroes registered in `KitCore.heroes` have a hook
surface at all, which is why a non-kit attacker produces no event — that is the existing
registered-hero boundary, not a new restriction.

Pinned source modules that subscribe these events and are now dispatch-compatible in
principle (each still needs its own activation path and consumer work): 9 for the
take-damage pair — `baofengnv_passive`, `common_lv_up`, `common_town_portal` (already
done), `ganglishi_passive`, `heibao_passive`, `heiyaobawang_passive`, `mds_spl2`,
`return_end`, `wangrenheiya_passive` — and 19 for `ON_MAKE_DAMAGE`, including
`baofengnv_spl4`, `feihongnvwu_passive`, `ganglishi_spl3`, `heibao_spl2`, `shamo_passive`,
`shitouren_passive`, `tianshi_spl1`, `wangrenheiya_atk`, `wcw_passive`, `xifu_passive`,
`yeshou_passive` and `zhanzhengjiqi_passive`.

## Superseded tests

Two original cases asserted that *any* `ON_TAKE_DAMAGE` subscriber must refuse before
mutation. Those assertions are obsolete under the contract above. The successor
`test_damage_review_sol3_v2.py` **inherits all ten** original cases and overrides only
those two, adding an ADDITION-exclusivity case and a fail-closed case for six still-
unported pre-calculation events. `test_core_corrections_v2.py` drops `ON_MAKE_DAMAGE`
from its fail-closed loop and replaces it with still-unported events. Both originals
remain byte-identical on disk and the runner records original/successor hashes with
reasons. No other assertion changed and no tolerance was touched.

## Verification

Sol1 incoming review reproduced1565/1564/N1 but found three missing source boundaries:
lethal hero hits, attacker events against nonhero victims, and resolved damage before
HP-floor clamping. All three failed independent probes on the incoming production.
The correction publishes outside the hero/survivor branch and forwards the resolved
amount, not actual HP lost. Six additive tests also cover buildings, critical origin
versus resolved damage, and lethal ADDITION exclusivity. Existing476 C and35 E pass.
Fresh full `sol1-review-corrections-v1` passes1571/1570/N1; the later full payload
run passes1577/1576/N1. The authored correction is not self-approved.

The later Sol1 payload increment in POST_DAMAGE_PAYLOAD_SOL1.md supplies all13 arguments
for supported actual spell paths and organic kit attacks. Its changes await another
reviewer. Numeric legacy producers retain the seven-argument boundary. Source callback
expiry/priority/error semantics, all pre-calculation hooks and automatic passive
activation remain open. These fixes alone do not complete C's damage pipeline.

Historical DeepSeek result:

Focused C 476/476 (up from 472: net +2 while preserving every original assertion). Full
`deepseek-final-integration-v1` passes **1565 run / 1564 successful / N1 sole expected
failure**, 476 C and 35 E, zero other failures/errors/skips/unexpected successes.
