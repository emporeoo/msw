# Current E review package, Sol1 closure-first continuation

Incoming source attack-row evidence was independently checked without enabling a caster.
K0_CAPTAIN_CURRENT_SOL1.md revalidates the unchanged source actor/world scenario on the
sealed DeepSeek incoming tree. Independently verified1/91; finally owner-accepted0/91
recorded. All other90 remain open. Current authored damage dispatch/payload changes
are in C's POST_DAMAGE_PAYLOAD_SOL1.md and require another reviewer, including their
all91 integration and source default-subtype behavior. No native contract or live
allowlist is implied. Current full results are in Assignment1 TEST_STATUS.md.

## Historical E review packages

# Checkpoint E review package — DeepSeek rotation, 2026-10-23

Assignment1 ACTIVE, incomplete. Every DeepSeek-authored item here is **PENDING another
agent's independent review**; nothing is self-approved.

## New in this rotation: ordinary-attack source rows

`ROSTER_ATTACK_ROWS_SOL3.md` owns the finding. `extract_roster_attacks.py` derives
`roster_attack_data.json` from the already-pinned `kit_data/<hero>.json` files plus the
source roster and Sol2's attack ledger, executing no recovered Python and touching no
proprietary asset. 16 of the 39 `common_close_atk` heroes have pinned kit data and all 16
produce a complete ordinary-attack row: model id, `atk1` prototype, distance, animation
names, per-animation length and `start/hit/turn/pturn/break/end` timings, damage rows,
source base attributes, attack-speed percentage, growth and model radius.

The rows are genuinely distinct (distances 25.0/27.5/28.0/30.0, different `attack1.hit`
timings, res_types 0/1/2), so they cannot be derived from Captain's template. They are
**inert evidence**: no consumer, no caster enablement, no K0 acceptance.

The increment also pins the real blocker. Apart from Captain America, these heroes' `atk1`
prototypes are absent from the runtime spell table (`kit_core_data.json` holds 35 spells,
`roster_learning_data.json` has no row for `100701`, `100601`, `107501`, `105801`, …), and
`basic_attack.py` scopes its caster validation to `(1001, 100101)`. Widening it without
those prototypes would enable a caster whose proto does not exist. No production change
was made and no allowlist moved. `test_roster_attack_data_sol3.py` adds 6 cases, including
one that asserts the absence explicitly.

## Inherited E evidence (reviewed by this rotation only within its documented bounds)

`DAMAGE_LIFECYCLE_SOL2.md` and `test_roster_damage_lifecycle_sol2.py` cover all 91
registered victims through real kit damage, shield/attribute cleanup, death rewards and
runtime-scheduled well rebirth in an isolated two-hero match. This is partial lifecycle
integration, not new K0 acceptance. `ATTACK_DEPENDENCIES_SOL2.md` records 39 common-close,
13 common-ranged, 38 coded custom and 1 absent ordinary attack slot. `K0_CAPTAIN_INDEPENDENT_SOL2.md`
remains the only independently verified K0 integration (1/91), on its unchanged incoming
snapshot, with final owner acceptance still pending.

DeepSeek independently reviewed the whole incoming Sol2 snapshot as SOUND WITH REQUIRED
FIXES R1-R2; see `../phase7k1a-shared-core/REVIEW_DEEPSEEK_SOL2_SNAPSHOT.md`. R1 (source
`BIND_UNIT` unit-bound coroutine waits) and R2 (invalid `HANDOFF.md` encoding plus stale
RUNNING claims) are corrected there. Neither changes any E disposition.

## Verification

Latest completed full `deepseek-attack-rows-v1` PASSES **1560 run / 1559 successful / N1 sole expected failure**, 472 C and 34 E, zero other failures/errors/skips/unexpected
successes. Focused E 35/35.

## Still open

Other 90 complete K0 scenarios; per-hero ordinary attacks (needs the prototype promotion
and secondary-selection consumer above, plus OD-A1 domain confirmation per hero); all
passives including common_lv_up's parent-tile-gated inborn route; 13 common-ranged and 38
custom modules needing their real projectile/module contracts; native geometry for any
non-Captain hero. No new native contract, GB/GM bound, live allowlist or coverage
reduction was adopted.

## Historical records, superseded only within the bounds above

# Current witness and shared-combat continuation

2026-10-23, Sol1. Zero independently accepted K0. The current world-backed Captain
witness captain-world-sol1-organic-attributes-v1.json passes against the later source
QWER/range/organic damage production. Actual actor/selection245 birth, growth/learning,
EQ1, ordinary attack, regeneration, tower-caused death and scheduler reborn remain one
offline candidate, pending another qualified reviewer. Death19466/reborn59266ms.
All91 birth/active learning and current shared consumers retain review debt. Full QWER
1489/1488/N1 passed,415 C/22 E. Organic full is running; see Assignment1 TEST_STATUS.md.
No original-client proof, passives/K1/K2, live expansion or scope reduction follows.

# Current Sol1 birth and learning increment

2026-10-23. PENDING INDEPENDENT REVIEW. Zero accepted K0.

Review BIRTH_CONTRACT_SOL1.md, LEARNING_CONTRACT_SOL1.md, the new extract_birth_packets.py/
extract_learning.py source pins, production roster_birth.py/data and learning data,
StaticWorld's internal roster mode and KitCore slot/learning-only boundaries. Review
new test_roster_birth_packets.py, test_roster_learning.py and test_roster_captain_world.py.
World-backed Captain now exercises actor/selection245/246 creation and actual lifecycle.
This supersedes the old direct-constructor-only spawn evidence gap at integration tier.
It does not establish passive activation, client evidence or independent acceptance.

All91 pre-passive birth packets and active learning chains are integrated internally.
Five legacy birth packets retain exact wire bytes. New metadata cannot authorize casts.
No live path enables the flag. Other90 complete K0 scenarios, passives and attack consumers
remain open. See Assignment1 TEST_STATUS.md for current totals: full learning-v1
1465/1464/N1, C394 and E19; no other regression. Witness regeneration after final production
edits and another qualified review remain required. Historical findings follow.

# Current roster review package

2026-10-23. Incoming Sol2 extraction/pre-passive construction independently reviewed in
../phase7k1a-shared-core/REVIEW_SOL1_SOL2_SNAPSHOT.md. The following Sol1-authored increment
is **PENDING INDEPENDENT REVIEW**, with zero accepted K0.

Review test_roster_captain_k0.py, record_captain_k0_sol1.py,
K0_CAPTAIN_CANDIDATE_SOL1.md and captain-k0-sol1-v1.json. Reproduce the complete source
roster construction, growth, learning, buy/sell, input attack, regen, actual death and
scheduler respawn scenario. Specifically assess whether authoritative pre-passive
creation/registration suffices for the spawn clause; creation replication is not re-proven.
No acceptance criterion is reduced. No other hero, passive/full-kit or live proof follows.

Focused E10/10 and full sol1-callback-k0-v1,1451/1450/N1 pass. Retain all earlier tests,
source models and evidence. Current publication/environment state is in Assignment1 docs.

## Earlier snapshot and retained findings

# 7K-2 source/data increment review package

2026-10-23, Sol2-authored. Pending independent review; no K0 completion claim.

Review SCOPING.md, extract_roster.py, roster_templates_v2.json, birth_source_sol2.py/json,
test_roster_data.py and test_roster_runtime.py. Original roster_templates.json is preserved.
Verify exact91/32 scope membership,52 common attacks, source resources, growth-parser
hash gate and every-level numeric equivalence. Confirm the missing Yondu atk1 is retained
and no source fallback/live exposure is introduced. Other custom attack paths remain open.

Run `.venv/Scripts/python.exe -X utf8 analysis/phase7k2-roster-shell/extract_roster.py --check`
for byte regeneration and all model checks. The latest Assignment1 runner remains the
full suite. No prior phase runner or accepted record should be overwritten.

Production roster_data.json and CombatDamage(roster_shells=True) provide an internal,
default-off offline construction path. No live route passes the option. All91 pre-passive
states pass max-level growth, regen and respawn-reset checks,9/9 focused cases. This is
partial lifecycle/model evidence, not complete K0 scenarios. Existing attacks still refuse
unported casters/targets, including a clean refusal rather than a missing-radius KeyError.
Verify source PROTECT_LIST birth resource behavior and ENERGY-only respawn fill.
Passives/talents, complete learning, attacks, death/equipment scenarios and live tiers remain
open. No new native/device work. Latest full Assignment runner now includes the E suite.
Full sol2-roster-offline-v2 passed1410/1409/N1 with9 E cases. v1's sandbox execution failure
is preserved separately; no test was changed to obtain v2's pass.
