# Independent casting corrections review v1

2026-10-22. Stable paused snapshot, reviewer edited only this report. No recovered execution, DB, native probe, device, full phase suite, staging or commit.

**Verdict: prior C1 cooldown-hook reproduction RESOLVED for recall; required charge-start boundary remains before enabling charged callback consumers. Failure cleanup is replacement-server behavior, not reconstructed source exception parity.**

44 focused tests passed: casting11 + corrections5 + core15 + amounts8 + refresh5; zero failures/errors/skips/expected failures,4.608 s with venv unittest. The earlier1139/1138/N1 full run predates this fix; parent must verify the next stable snapshot.

## Correction verified

_start now snapshots prior current spell, hero status and both cooldown dictionaries. It preserves source ordering by making the spell active before StartCD callbacks; after those callbacks it rechecks cost-hook eligibility before consuming charges/resources. Exceptions during that guarded section restore the snapshots and propagate. Tests verify late cost-hook registration, arbitrary callback RuntimeError, a subsequent successful recall after removing hooks, and successful callback visibility of active spell and pre-cost mana followed by post-cost85.

Notify-only buff preflight now examines actual lifecycle hooks rather than all unrelated attribute/CD hooks, allowing a benign CD reducer to coexist with recall's GOHOME buff. Attribute-bearing buffs retain the wider preflight. This resolves the incidental successful-recall blockage without relaxing the source lifecycle subset.

The cleanup does not reverse GUID allocation, callback-owned journal/timers/subscriptions or arbitrary side effects. It restores the entire two cooldown dictionaries, including changes a callback might have made to other cooldown keys. Therefore describe retained side effects as **outside the explicitly restored fields**, not all callback effects without qualification. This is a defensible local failure boundary, not a general transaction or a claim about original server exception recovery.

## Remaining start boundary (P2 before charge exposure)

CONFIRMED independent scratch reproduction after the new try block:

- Add an ON_SPELL_AMOUNT_CHANGE callback that subscribes ON_SPELL_COST_RESOURCE.
- Use a test-local charged recall proto with cooldown_amount2/amount_time1000 and stored amount1. This fixture adds no production row or live ability and exercises the existing public services together.
- command enters _start; the guarded CD section succeeds.
- consume_spell_amount sets amount0, runs the callback, emits91 and starts the recharge timer.
- consume_cost rechecks the now-present unported cost hook and raises UnsupportedCombat outside the cleanup try.
- Current spell10000/statusSPELL, amount0, one recharge timer and two91 notifications remain; no85/recall lifecycle is started.

The current recall proto has no charges, so this does not invalidate its repaired C1 path. It does invalidate a claim that failed starts generally recover across charge callbacks. The earlier C1 review explicitly called out amount processing as a related boundary. Before allowing a charged ability, either constrain/refuse unsupported amount callback interactions before any owned cast mutations, or extend carefully scoped cleanup across the amount/cost phase, including cast-owned amount/timer/journal state. Merely raising from a subscription guard during amount processing is insufficient after the amount has already changed.

Existing callback side effects may be intentionally retained, but the cast must not remain active without its lifecycle. A regression should prove the chosen narrow policy preserves/deals explicitly with cooldowns, amount change events, recharge timers, resources and ability state, and that a later valid command can proceed.

## Evidence scope

Only these local failure cases were examined. Later ON_CAST_SPELL callbacks and actual spell-start code have their own failure/lifecycle boundaries. No source exception-parity claim, geometry approval, full checkpoint completion or live charged ability proof is implied. Keep current live allowlists unchanged.

## Exact reviewed hashes (SHA-256)

```text
8e8ca5040cd96d609a20133a1098581f8e636ffc477e75f8c2e0fd309c97873e  server/combat_gateway/kit_core.py
816893c8f3786e3c6f41a869418f85a4a2c08a36fb5e9a47f82bb8746e018ad9  server/combat_gateway/kit_casting.py
b5a93f92340ad0334660b1a6dd8e8229c374b58ab5491a9eb4e7f782c61037a7  analysis/phase7k1a-shared-core/test_kit_casting.py
7e24c5e996ded8c62c76507c8b71d301e6dbf74061f96e9242bfaeba8ad44366  analysis/phase7k1a-shared-core/test_core_corrections.py
b7413218ecadaf4d9ae1e54ee46ce4ffb4f7bfea5d74d32ae3401da71a164d04  analysis/phase7k1a-shared-core/test_cooldown_amounts.py
```
