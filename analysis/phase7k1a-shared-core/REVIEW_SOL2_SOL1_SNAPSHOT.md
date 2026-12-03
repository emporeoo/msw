# Independent review of Sol1's incoming snapshot

2026-10-22, Sol2. Verdict: **SOUND WITHIN THE DOCUMENTED IMPLEMENTED DOMAIN**.
Checkpoint C and Assignment 1 remain incomplete. This is a targeted continuation
review, not the final Phase 7P audit.

## Boundary and verification

`sol2-review-entry.json` seals the incoming production and public C evidence before
Sol2 production edits. HEAD is 4109ce4 and the index is empty. The focused suite
reproduced **271/271**, zero failures/errors/skips. Full regression label:
`sol2-review-entry-v1` (completion recorded in TEST_STATUS.md).

Read the Sol1 contracts and actual implementation for damage, non-hero rewards,
buff amount/timers/groups/delete/forbids, cast eligibility/costs and resource events.
Compared source through the hash-gated K0 source view, including DealDamage,
DoModifyHealth, DirectKill, _CalcBuildingRatio, AddBuffFromProto, ModifyBuffAmount,
DelBuffFromUnit, CalcSpellAmount, StartCastSpell and SpellCostResource. The focused
suite also regenerates the promoted tables and source/bytecode records.
`review_source_sol2.py` reads function ASTs as text; it never executes recovered code.

## Conclusions

- CONFIRMED: Sol1 corrected the previous review's subtype/recall, vampire timing and
  exemption, crit reset/flags and forbid cancellation findings. Vamp uses pre-shield
  damage before victim HP; NORMAL_RANGE skips vamp and ADDITION does not.
- CONFIRMED: registered wave and structure victims use existing reward/death owners.
  Damage statistics use HP actually removed; category limits, building ratios,
  defence/guard and repeat death drains have integration coverage. Unsupported
  monsters, forged identities and fatal proxies retain refusal paths.
- CONFIRMED: represented neutral timers, grouped rank replacement, attribute stack
  deltas and one-time extra values follow the pinned source branches. Timer-manager
  quirks and zero-duration metadata are preserved rather than regularized.
- CONFIRMED: delete notification, forbid cancellation, local callback, deleted event
  and release order match the source. Resource callbacks retain captured deltas and
  current notification values under reentry. Level-up publishes before spell points.
- CONFIRMED: source effect inheritance and cast-immunity asymmetry are reflected in
  eligibility. Amount/cost/end/channel callbacks use the source argument names/order.
- UNKNOWN: original dedicated-server behavior, broad arbitrary callback recovery and
  the unported lifecycle branches. Failed callbacks can retain consumed resources or
  skip recharge/release; the package labels this accurately as open work.

No new required correction was found in these represented branches. This verdict
does not approve shields, cross-caster/scaled-clock buffs, charge animation, geometry
extensions, a complete kit or live damaging ability. Unit/source evidence cannot
substitute for those missing tiers. All code Sol2 authors after this snapshot needs
another implementer to review it independently.
