# Roster ordinary-attack source rows and the missing runtime protos

2026-10-23, DeepSeek-authored. **PENDING INDEPENDENT REVIEW.** Evidence only; no attack
consumer, caster enablement or K0 acceptance follows.

## What was extracted

`extract_roster_attacks.py` reads the already-promoted pinned
`analysis/phase7k0-kit-contract/kit_data/<hero>.json` files plus the source roster and the
Sol2 attack ledger, and emits `roster_attack_data.json`. It executes no recovered Python
and modifies no proprietary asset. `test_roster_attack_data_sol3.py` regenerates the
record and checks every row against its own pinned kit data.

Result: **16** of the 39 `common_close_atk` heroes have pinned kit data, and all 16
yield a complete ordinary-attack row — model id, `atk1` prototype, distance, animation
names, per-animation length and `start/hit/turn/pturn/break/end` timings, damage rows,
source base attributes, attack-speed percentage, growth and model radius.

The rows are genuinely distinct, which is exactly why they cannot be derived from
Captain's template:

| Field | Observed values across the 16 heroes |
|---|---|
| `distance` | 25.0 (10 heroes), 27.5 (3), 30.0 (2), 28.0 (1) |
| `attack1.hit` | several distinct timings |
| `res_type` | 0, 1 and 2 |

Captain America's own values (25.0, hit 201, res_type 0) are therefore one point in the
space, not the shape of the space.

## The blocking dependency this exposes

Apart from Captain America, none of these heroes' `atk1` prototypes exist in the runtime
spell table. `kit_core_data.json` holds 35 spells — only `100101`/`100102`/`100103` for
1001 — and `roster_learning_data.json` carries no row for e.g. `100701`, `100601`,
`107501` or `105801`. `test_other_hero_attack_protos_are_absent_from_the_runtime_table`
pins that gap explicitly.

So a generic `common_close_atk` consumer is **not** blocked on animation or range
evidence, which is now available; it is blocked on the per-hero spell prototypes and on
the selection/geometry consumer that `basic_attack.py` currently scopes to
`(1001, 100101)`. Widening `BasicAttack.validate` without those would enable a caster
whose prototype does not exist, which is the failure mode the assignment forbids. No
production change was made, and no allowlist moved.

## Still required for a real second-hero ordinary attack

1. Promote the per-hero `atk1` spell prototype (and its switch chain) into the runtime
   table with the same explicit hash gates used for the existing extra sources.
2. Define the secondary-selection consumer for that template. `common_close_atk.SpellHit`
   selects a 180-degree fan of radius `spl_dist` and excludes buildings; the ported
   Captain path additionally models a rear rectangle that the source template above does
   not contain, so the two are not interchangeable.
3. Confirm target-selection eligibility inside OD-A1's asserted domain for the hero's
   real radius and any per-hero exclusions.
4. Then, and only then, an attack consumer with its own tests.

None of this is approved by this evidence, and OD-A1 does not extend to other heroes'
kits. Assignment 1 remains incomplete.
