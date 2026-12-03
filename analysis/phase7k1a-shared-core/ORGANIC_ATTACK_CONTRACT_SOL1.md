# Organic normal attacks through source kit damage

2026-10-23, Sol1. PENDING INDEPENDENT REVIEW. C remains incomplete.

CONFIRMED: with kits enabled, Captain100101 organic animation hits now use the existing
KitDamage source pipeline and the actual cast GUID. The accepted primary/secondary
target selection is unchanged. Source critical rolls, resistance, shields, inherent
resource absorption and vampire cure now reach real decoded489 attack hits. NORMAL_RANGE7
secondary hits retain source lifesteal suppression. Wire damage notifications receive
the critical flag. Existing soldier execution, hero/building death/rewards, hit effects
and vision publication retain their owning services. The numeric physical_attack helper
still refuses crit/vamp without a source Spell; soldier/tower callers are not broadened.

All selected targets are checked for supported state, subscribers, shields and wave
rewards before the first damage operation. Source damage-side effects then run in target
order; there is no transactional rollback claim. Damage callback, monster, geometry and
unported hero restrictions remain. Kits-off attacks retain the historical numeric path.
No new live hero/ability, native contract, original-client proof or K0 acceptance follows.

organic_attack_source_sol1.py/json pins100101's damage row and the existing source damage,
critical and vampire consumers. Three initial new decoded-attack cases failed on the
previous explicit refusals, retained in private/organic-attack-development-v1.txt. v2
retains a new-test expectation error: HeroAttributes.effective returns0 for an absent
crit_bonus while the source damage consumer correctly supplies the pinned default2.
The original new test bytes are retained privately. Five current cases pass, including
actual animation critical damage/wire flag, primary lifesteal, no secondary duplicate
heal and retained damage-subscriber refusal. Historical assertions remain unchanged.

Focused C419/E22 passed before adding the source-record case; the current full runner
also includes that additive case. Full/current counts belong in Assignment1 TEST_STATUS.md.
