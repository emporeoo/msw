# Independent damage boundaries review v1

2026-10-22. Paused snapshot; only this report edited by reviewer. No recovered code execution, DB, native probe, device/client, full phase runner, staging or commit.

**Verdict: SOUND for the bounded registered-hero spell/cure path and building-attacker immunity correction. No new blocking defect found.**

42 focused tests passed: damage_boundaries5 + attack7 + kit_damage5 + limits5 + resource5 + core15, zero failures/errors/skips/expected failures,2.570 s using venv unittest. Parent owns the fresh full sol-shared-systems-v1 result; earlier1144/1143/N1 predates the reviewed changes.

## Source comparison

Read pinned recovered damage_system._CheckCanImmune/DoModifyHealth and damage_action.Action_DealDamage as text only.

CONFIRMED:

- DoModifyHealth returns for a nonbuilding attacker when in_different_space differs, before health changes, damage records, callbacks, death registration and vision exposure. The added early return in KitDamage._modify_health is before its context insertion/GUID/HP/death/vision work, matching that boundary for the registered-hero-only path.
- Action_DealDamage still accumulates the already computed real/origin values after DoModifyHealth returns. Thus the new cross-space test's returned100/100 with no HP/vision/context/death state change is faithful to action-level arithmetic, not evidence of actual damage dealt. Keep that distinction in downstream diagnostics.
- Source compares in_different_space values, not equality of structural layer IDs. The same nonzero space/different layer test rightly applies damage; no new geometry or cross-layer sight behavior is proven.
- _CheckCanImmune checks global invincible/immune_damage first. For a building attacker it then checks only TOWER_DAMAGE and returns, bypassing ordinary PHY_DAMAGE immunity. The kits physical helper now ignores immune_physical when building=True and explicitly refuses the unported immune_tower lifecycle instead of pretending to implement it. Caller/global target eligibility remains owned by the existing tower path.

The changed expectation in the newly added unaccepted attack test corrects its own source mistake. It does not edit accepted historical assertions or weaken a tolerance. Source remains the authority, and normal tower main damage under physical immunity must not be described as ignoring all immunity.

## Registration and attribute guard

_hero requires exact object identity in combat.heroes, HeroState/type1/non-tower, stored unit/actor/faction identity, an attribute model, and its cached-derived-values match. Cure action validates every participant before its shared critical draw; new tests reject dataclass copies and identity/cached-attack drift without health/events/RNG changes. Spell damage validates the attacker before calculating and each eligible victim before applying its damage.

This is a stricter replacement-server input boundary, not a claim that original native APIs validate Python object identity. Non-hero spell/cure targets remain unimplemented and fail closed. The helper does not validate ownership/lifetime of every passed Spell object or all arbitrary numeric fields; callers still own source spell/caster authorization and lifecycle.

Spell damage iterates victims sequentially, so registration refusal on a later victim is not a transaction over earlier valid victims. Cure prevalidates registration for its whole target list, but malformed bonus arithmetic can still fail after a roll as previously documented. Do not claim generalized multi-target atomicity.

## Flag-off and remaining gates

The production correction is in KitDamage paths used only by default-off kits; the existing flags and ordinary non-kits attack producers remain structurally unchanged. The focused core suite covers inertness, but byte-identical historical goldens and full counts require the latest phase runner, not this review alone.

No new live ability/hero allowlist, geometry bound, sight permission or dedicated-server parity is approved. General magic/true/tower immunity lifecycle and passive callback support remain separate service work. The corrected arithmetic tests establish a bounded source reconstruction, not full gameplay completion.

## Exact reviewed hashes (SHA-256)

```text
4512a486be9e60f93a48d6c57b1d2bed5341fcc25e246b09faf25ddbeec2e11e  server/combat_gateway/kit_damage.py
eb6f1ec5172d544cbca7b46b29811ba6b28eceb055699912f400c7c185741bd3  analysis/phase7k1a-shared-core/test_damage_boundaries.py
f1f61fee87fb5fbde846408079101cefeb503c44173889b1806711c0bbe2a2b4  analysis/phase7k1a-shared-core/test_attack_attributes.py
f0f3b216acbf8677479f66cbd2ded3a40edaa7c867470a6a5e358cd035854dd0  server/combat_gateway/hero_attributes.py
185e86cf7df2ab8507fc0e0802e5d74aa3f3cb9ed7b7173a71b628de7a04917a  recovered-client/original/py/977033b8.py
f1ac1fddfff92a87ff62f5af28f7c914ea53b16a1315c97635ae920c730a989c  recovered-client/original/py/0e910edd.py
```
