# Independent charged-callback gate review v1

2026-10-22. Stable paused snapshot, only this report edited. No recovered execution, DB, native probe, device, full phase runner, staging or commit.

**Verdict: SOUND bounded fail-closed correction. The previously demonstrated charged callback start failure is prevented. Charged callback consumer support remains OPEN WORK.**

36 focused tests passed: casting13 + amounts8 + core15, zero failures/errors/skips/expected failures,5.654 s with venv unittest. Parent owns the fresh full phase run;1139/1138/N1 predates this correction.

## Independent reproductions

Re-ran the previous source-shaped charged recall fixture using only a test-local proto patch (max2, amount_time1000, stored amount1). No production row/allowlist change:

| Hook case | Outcome |
|---|---|
| Existing ON_SPELL_AMOUNT_CHANGE would register unsupported cost hook | UnsupportedCombat before GUID allocation; no current spell/status/amount/resource/timer/event/CD mutation |
| ON_SPELL_ENTER_CD registers the amount hook during start | UnsupportedCombat after one monotonic GUID allocation; current/status/CD snapshots restored; amount1 retained; no recharge timer or91/85 |

Both exactly reproduce the prior problematic interaction at the new refusal boundary. The second case retains the subscribed hook, as an explicitly callback-owned side effect, so it remains refused until the unsupported hook is removed. This is deliberate and does not leave a ghost current spell.

A no-subscriber charged fixture still starts: stored amount1 becomes0, mana100 becomes75, two source amount91 events precede85, then recall animation183. Three timers are present (recharge and the existing recall buff/completion timers). This matches the current shared service's source order and demonstrates the new gate did not disable ordinary charge consumption.

## Implementation and limits

KitCasting.prepare_cost now refuses ON_SPELL_AMOUNT_CHANGE only for truthy cooldown_amount rows. All recovered charged rows in the earlier source inventory have nonzero maxima. It runs at command entry and again after StartCD callbacks while still inside the existing local cleanup guard, before consume_spell_amount. It does not change the direct charge-service callback API or pretend to implement source callback parameters/interactions.

The explicit refusal is an implementation boundary, not evidence that the original source forbids charge callbacks. It does not reduce assignment coverage: support remains open and must be implemented/reviewed before a dependent ability is exposed. No charged ability is live allowlisted by this correction.

Local cleanup restores only current spell/status/CD dictionaries; GUIDs and callback-owned effects outside those fields are retained. It is not a generic callback transaction and does not establish original dedicated-server exception behavior. Later cast hooks/spell bodies still need their own bounded lifecycle policy as consumers are added. Keep that distinction in reports and do not mark generic callback rollback complete.

No new blocking defect found in this narrow gate. Continue source-guided shared-core work and run the latest phase suite on the stable snapshot.

## Exact reviewed hashes (SHA-256)

```text
d01a632603b8bf996faf6ad5113a09b1b42b9df5ed9855a298fc2ee9283247fd  server/combat_gateway/kit_casting.py
8e8ca5040cd96d609a20133a1098581f8e636ffc477e75f8c2e0fd309c97873e  server/combat_gateway/kit_core.py
7f28b61b9952bfb94dc4d4689164f5181e10cf88e34497ca182b23d5339011ee  analysis/phase7k1a-shared-core/test_kit_casting.py
b7413218ecadaf4d9ae1e54ee46ce4ffb4f7bfea5d74d32ae3401da71a164d04  analysis/phase7k1a-shared-core/test_cooldown_amounts.py
```
