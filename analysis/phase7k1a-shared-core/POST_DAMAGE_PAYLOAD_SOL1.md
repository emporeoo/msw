# Current incoming review disposition, 2026-10-23

The sealed incoming13-field spell/organic payload mapping was independently
verified within bounds in REVIEW_IMPLEMENTER2_SOL1.md. That review also found
R1 observer timing/self-damage defects outside the argument mapping. Authored
corrections remain pending another reviewer. Historical author record follows.

# Source spell post-damage argument closure

2026-10-23, Sol1-authored. **IMPLEMENTED, AWAITING INDEPENDENT REVIEW.** This
closes the omitted-argument gap for supported KitDamage spell hits and organic
Captain100101 kit attacks. It does not complete C's full damage pipeline or a
hero passive.

## Requirement and source evidence

Master v2 sections5.1/11 require the shared damage pipeline and hook service.
The incoming seven-argument event could not supply even event_spell to a real
passive handler. `post_damage_source_sol1.py/json` fingerprint Action_DealDamage,
DealDamage, DoModifyHealth and _OnDamage through the historical pinned source
view, without executing recovered code or changing its pins.

CONFIRMED source distinguishes four amounts:

| Argument | Meaning |
|---|---|
| event_origin_damage | Damage before critical multiplication |
| event_damage_without_shield | After mitigation, before shield absorption |
| event_real_damage | After shields and direct-kill, before HP floors/overkill clamping |
| event_health_reduce | Requested HP reduction after the immune floor, not actual HP lost |

The real Spell object is now forwarded as event_spell, including the original
cast GUID for decoded ordinary attacks. Default supported actions also supply
event_is_debuff=False, weather_dot=False and extra_info=None, matching the
actual source defaults. Non-default debuff/DOT/context actions remain unported,
not silently modelled by these defaults. Both parties receive all13 source
names in attacker-first order. ADDITION remains exclusive, including lethal hits.

CONFIRMED followup: source Action_DealDamage defaults sub_type toNone and passes
it explicitly to DealDamage/DoModifyHealth. The incoming observer normalized
it to0. Actual source spell paths now preserveNone; numeric legacy paths retain
their old0 normalization. The guarded v3 successor inherits every incoming
damage-review case and changes only that obsolete0 expectation. Both original
and DeepSeek v2 test files remain byte-identical. The source fingerprint helper
checks the default through AST, not recovered-code execution.

Implementation carries the existing pre-shield calculation from _deal_one to
the authoritative health application instead of reconstructing it from HP or
remaining shields. Missing, nonfinite, negative or mismatched source event
context is refused before HP/event mutation. No new geometry or module/cast
allowlist is involved.

## Validation and limits

Before implementation, five focused cases produced1 pass,2 failures and2 errors:
missing fields in spell/organic paths and the0-versus-None mismatch. Private
`post-damage-payload-sol1-before.txt` preserves that result. Six current cases
pass, covering all13 names/both parties, simultaneous shield+HP-floor distinction,
overkill, real decoded cast identity, source regeneration and invalid-context
refusal. Focused C487/487 passed before the sixth case. Final full sol1-source-payload-v1
passes1577/1576/N1,488 C/35 E, zero other regressions. Exact commands/restoration
are in Assignment1 TEST_STATUS.md.

Numeric legacy tower/soldier/controlled-hit paths have no actual source Spell or
pre-shield record and still publish only their documented seven arguments. The
six missing values are not fabricated for them. Migrating those producers remains
open C work. Pre/during-calculation subscriptions, general hook priority/expiry/
error behavior, DOT/debuff actions and passive activation also remain open.

No K0/K1/K2 promotion, genuine client-driven damaging skill, native contract or
original dedicated-server parity is claimed. Authored work requires another reviewer.
