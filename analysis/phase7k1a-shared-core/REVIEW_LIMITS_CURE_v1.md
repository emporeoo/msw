# Independent limits, health-cure and RNG-correction review v1

2026-10-22. Paused snapshot. Only this report edited by reviewer. No recovered code execution, DB, native probe, device/client run, full phase runner, staging or commit.

**Verdict: SOUND for the bounded represented health-cure and hero spell-limit branches. No new blocking defect found. Malformed-row refusal is not RNG-atomic, as detailed below.**

## Verification

64 focused tests passed: core15 + attributes14 + attack7 + damage5 + amounts8 + RNG5 + damage_limits_cure5 + corrections5; zero failures/errors/skips/expected failures, 5.978 s with venv unittest. Parent owns the fresh full-suite run and its result is not asserted here.

Compared the actual recovered damage_system.LimitDamage, damage_action.Action_DealCure and cure_system.DealHealthCure text. Independently checked math_util.CalcValueFromLambda: it calls a callable with unit.lv, confirming the existing arithmetic-only lambda parameter. math_util SHA256 matches the supplied20dcd3ee5829d4c183b062b31a12d0adb1f20901f89517cabfe77d20e1a4bf4f.

CONFIRMED source correspondence within implemented scope:

- Hero spell damage adds target bonus, then applies max, min, max_hero, min_hero in that order, ignoring damage limits <=0. Limits precede extra/base ratio/all ratio. Both PHYSIC and REAL arithmetic are covered. This does not implement soldier/monster cap branches or building-ratio behavior.
- Health cure evaluates max once using caster level, applies a truthy cap before extra/pct, and accumulates origin before final healing. Negative truthy cure maxima retain source behavior; they are not automatically converted into positive limits.
- One critical roll belongs to the whole Action_DealCure call and is shared by all targets. Empty targets consume no draw. Critical multiplier uses caster.crit_bonus before heal_shield_enhance/heal_factor, and NotifyUnitCure reports the critical flag. The show_text threshold uses the post-critical cure value as in source.
- Dead targets, nonpositive cure and different-space targets receive no healing/259 while the action still retains origin arithmetic. Source cure events remain refused when subscribed; no callback implementation or statistic service is implied.
- Only CURE_HEALTH is enabled. MANA/RESOURCE, extra_info.extra_crit, alternate calc_unit and hit-FX handling are outside this helper's exposed implemented signature, not silently accepted features. Damage critical rolls remain unsupported.

## RNG corrections

CONFIRMED: explicit seeds are now validated before both first and repeated attachment, so True/1.0 cannot bypass the unsigned-integer rule. Uniform checks finite span and RollChance checks finite scaled odds before drawing. Existing tests verify invalid finite-span/scaled inputs preserve draw count. Local stream isolation and source truncation/equality/always-draw boundary behavior remain intact. Very large Python integers may still yield OverflowError from math.isfinite rather than ValueError, but they consume no draw; no broader exception-normalization guarantee is made.

## Malformed row and evidence limits

The arithmetic evaluator permits only its defined numeric/lambda AST subset and refuses unsupported nodes. It does not execute recovered source or arbitrary code. Inputs still need source-data validation; finite/lambda/result/schema validation is not a general row transaction service.

CONFIRMED direct edge probe: a health-cure proto with cure_can_crit=True and an unsupported base lambda `lambda level: level.x` raises UnsupportedCombat **after consuming one RNG draw**, with no health/event change. The roll intentionally precedes per-target total-bonus calculation in source, so matching that order and guaranteeing fully atomic malformed-row refusal are different contracts. Do not claim malformed-row/RNG atomicity based on the current hook-refusal test. If future callers accept rows outside the pinned generated data, validate their entire arithmetic/schema before entering the action or explicitly document this failure state. No current live ability exposes that malformed fixture.

This pass supports the tested bounded mechanism only. Original-client healing visuals/critical text, five-player replication, full ability resource/cooldown lifecycle and dedicated-server parity are not proven by these tests. No new geometry decision or live allowlist approval is granted.

## Exact reviewed hashes (SHA-256)

```text
83a654b905f6717c603370ed91742e29b2d16e6cc55cb5a0bb23076887715ecd  server/combat_gateway/kit_damage.py
49a22bf7b52ed3349255b045931344955dbc68372291fabed9b5aa90dfc368d7  server/combat_gateway/kit_random.py
01bfb8272ffb823b958bf2f379b3ba2a05c369302a5ab67c28bf45735da40b5b  server/combat_gateway/combat_damage.py
9e02fe6048ffb326b7e767ad65a56542662651c9a8d93af2c9ca4564ba73123b  analysis/phase7k1a-shared-core/test_damage_limits_cure.py
cb58ad5de54f1440fb284e2aef140d88bd6c344e6413f94a09efdb7e67223fb1  analysis/phase7k1a-shared-core/test_kit_random.py
185e86cf7df2ab8507fc0e0802e5d74aa3f3cb9ed7b7173a71b628de7a04917a  recovered-client/original/py/977033b8.py
f1ac1fddfff92a87ff62f5af28f7c914ea53b16a1315c97635ae920c730a989c  recovered-client/original/py/0e910edd.py
8b53558f5faadbdea459c311bc1e2ced70c76216a0c372e39a3d71a8abeafb4f  recovered-client/original/py/2c24cb1b.py
20dcd3ee5829d4c183b062b31a12d0adb1f20901f89517cabfe77d20e1a4bf4f  recovered-client/original/py/cab394bb.py
```
