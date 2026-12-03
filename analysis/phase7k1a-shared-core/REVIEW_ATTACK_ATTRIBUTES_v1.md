# Independent attack-attribute integration review v1

2026-10-22. Paused snapshot; reviewer wrote only this report. No recovered source execution, device, DB, native probe, full runner, staging or commit.

**Verdict: SOUND arithmetic for the exercised bounded NORMAL physical branch, WITH REQUIRED CORRECTION for unsupported shield attributes being silently ignored. No live attribute-ability exposure is approved by this review.**

## Checks

40 focused tests passed: attack_attributes6 + kit_damage5 + kit_attributes14 + kit_core_v2 15; zero failures/errors/skips/expected failures, 2.837 s, venv unittest. Parent owns fresh full regression; no result from that concurrent run is asserted here.

Compared physical_attack with recovered damage_system DealDamage as text: all_damage_ratio, special_damage_ratio, normal atk_damage_ratio, physical ratio, nonbuilding defensive multipliers, armor penetration, integer/minimum placement and post-armor physical/all enhancement follow the source order for the represented inputs. NORMAL correctly uses atk_block/atk_damage_reduce rather than spell phy_block; building attackers bypass those defensive multipliers. Extra-armor penetration subtracts only the bonus above org before flat/percent penetration. Tower and hero-building adapters pass unmitigated damage into this branch and avoid applying armor twice. Building protection is supplied once as defense, followed by existing guard share. The new integration tests cover these distinctions and neutral arithmetic.

The new numeric preflight rejects nonfinite results and unsafe max-health/max-mana/attack-speed values before commitment. The real1084 attack-speed lock0 test now verifies refusal before GUID/buff/event/modifier/timer changes. This resolves the exact residual atomicity reproduction from REVIEW_ATTRIBUTES_CORRECTIONS_v1 for that domain. It does not establish transactions across arbitrary future trigger services.

## Required correction (P2): effective shield modifiers bypass unsupported-shield guards

CONFIRMED independent offline reproduction:

1. In the ordinary match fixture, KitDamage.physical_attack(hero11,hero16,100) yields86 damage.
2. core.attributes.modify(hero16, 'shield', 'val',100,notify=False) succeeds. The effective attribute is100 while HeroState.shield remains0.
3. The same physical_attack still yields86, without absorbing or refusing.

physical_attack checks getattr(victim,'shield',0), whereas the new generic attribute service writes hero.attributes.mods. _deal_one for spell damage has the same raw-field shield guard. Therefore a supported public attribute mutation introduces an unported shield that these damage paths silently ignore. Existing direct-health guards also use the legacy raw field. The tests exercise hooks/vamp refusal but miss this mismatch.

Smallest safe correction: reject shield attribute changes before mutation until the shield lifecycle/absorption service exists, and defensively refuse nonzero effective shield in both numeric damage branches. Preserve the existing raw-field check for legacy fixtures. Do not mark shields implemented or invent absorption semantics. Add a test proving the refused input causes no attribute/health/event/buff/timer changes, plus a defensive guard test for pre-existing effective shield state.

This issue does not demonstrate a failure in current recall-only live gameplay, since no shield-producing ability is allowlisted. It blocks a broad claim that the new attribute consumers fail closed on unsupported shields.

## Remaining evidence boundaries

- Normal critical rolls, vampire healing, shields and arbitrary damage subscribers are intentionally unsupported. The helper refuses modeled attacker crit/vamp and audited subscriber sets. Crit against building victims is skipped as in source; the building-attacker shortcut currently relies on unchanged tower attribute defaults. This is not a general tower-attribute service.
- Physical immunity is gated by callers or yields zero main damage. Tower REAL max-health addition remains the accepted separate source path; it is not proven by the NORMAL helper and must not be labelled a general real-damage service.
- apply_physical_damage retains historical cast-consumption/planning behavior. Its early hit_consumed mutation means a numeric refusal does not preserve all cast internals, even when health/events remain unchanged. This review makes no general transaction claim for an entire attack attempt.
- Buff cleanup and reserved retention remain as reviewed. Source ordering during complete death/rebirth, including arbitrary max-health/mana or shield producers, needs consumer-specific integration evidence before enabling such abilities. Unit arithmetic tests are not original-client proof.
- Generic direct damage, passive effects, nonphysical attacks and unmodeled per-victim state are not completed by routing the current basic/soldier/tower physical producers through this helper. Geometry permissions and live allowlists remain unchanged.

Recommended next step: close the shield mismatch, rerun relevant focused checks and the fresh full suite, then continue bounded shared ability work while retaining geometry fail-closed gates. Independently review any new shield or attribute-producing ability before live exposure.

## Exact reviewed hashes (SHA-256)

```text
e9317294101ef0c65172c0f81e65d3c665c8d92bff0b648aa8eb5328de6bea01  server/combat_gateway/kit_damage.py
5b25d6a8a55a13e1a33ea9a27c760cddca6b5873540e78fc049fad45144a89eb  server/combat_gateway/kit_attributes.py
5d178bb8f6c65543ae2593662fa21094fe46d7967d60eab5d558f55d8d1f01b2  server/combat_gateway/kit_core.py
346991ec89831aa770e25ea913c4d7c467c0aedbd3180f9bf920ac4401ba824d  server/combat_gateway/combat_damage.py
a411d72af0a8c90f125e0a808ae46731ffcbe8ca34bc1e0be80b01b80c118144  server/combat_gateway/tower_combat.py
436cd3ce227c5e7841e7ccea08981901727bb03bcea35681c2bce926f2d7e064  server/combat_gateway/match_economy.py
d743cb934461ce511a5fa30e3774d8aa357e0a7507ba08897bf62109d9a4ec84  analysis/phase7k1a-shared-core/test_attack_attributes.py
b5f49f32db655b89a6a0a01ecbbe834380fc2e4f5f9d9bc2c5966a425e71d58f  analysis/phase7k1a-shared-core/test_kit_attributes.py
321c30c164515eed9151ac9c823e07fe28fdcee4523c358dd153d2ceca4e08f4  analysis/phase7k1a-shared-core/test_kit_damage.py
185e86cf7df2ab8507fc0e0802e5d74aa3f3cb9ed7b7173a71b628de7a04917a  recovered-client/original/py/977033b8.py
```
