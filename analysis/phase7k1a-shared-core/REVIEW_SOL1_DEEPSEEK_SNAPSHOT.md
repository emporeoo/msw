# Independent incoming DeepSeek review

2026-10-23, Sol1. **SOUND WITH REQUIRED FIXES R1-R3** for the reviewed
increment, not milestone acceptance. Pre-edit seal:
`../phase7-autonomous-foundations/sol1-closure-entry-v1.json` (1005 files,
HEAD4109ce4, empty index). Every production hash in DeepSeek's final1565/1564/N1
record matches. Independent full `sol1-closure-incoming-v1` reproduces
**1565 run /1564 successful /N1 sole expected failure**,476 C/35 E,
zero other failures, errors, skips or unexpected successes.

## Confirmed findings before production edits

Source `gcore/systems/damage_system.py::DoModifyHealth/_OnDamage` was read
through the historical hash-gated source view, never executed. It publishes
attacker then victim after health modification, before statistics and death
queueing. `real_damage` is distinct from `health_reduce` and actual HP lost.

- **R1:** `combat_damage._apply_health` calls `take_damage` only while a hero
  victim's HP remains positive. A lethal10-damage hit against1HP emits no
  observer, although source publishes it before death processing.
- **R2:** the same call forwards `real_reduce` as `event_real_damage`. A100-damage
  hit against a hero1HP above its immune floor reports1, whereas source reports100.
  This silently gives damage-driven passives the wrong argument.
- **R3:** observer publication is inside the hero-victim branch. A kit hero's
 10-damage hit against a registered wave soldier emits no `ON_MAKE_DAMAGE`.
  Source attacker publication is independent of victim type.

All three reproduce on unchanged incoming production in
`test_post_damage_review_sol1.py`. Private log:
`../phase7-autonomous-foundations/private/post-damage-review-sol1-before.txt`.
The initial invocation ran17 imported fixture cases plus3 probes:17 pass,
3 fail. Fixture imports will be isolated before registering the probes.
Fix these before building passive consumers on this dispatch.

## Other reviewed bounds

CONFIRMED: the BIND_UNIT list path preserves scaled-delay calculation,
registration, wake callback ordering and refusal cleanup. Real buff consumers
still require neutral clocks. The global binding map and cancellation cleanup
are documented replacement-server choices, not source unit-clock parity.
Live wait rebasing and general scaled-clock behavior remain open.

CONFIRMED: the attack-row extractor regenerates16 common-close rows from
existing pinned kit data and leaves runtime attacks unchanged. Missing runtime
prototypes and the other-hero geometry approval remain actual blockers, not
proof of K0 support. No fabricated ordinary attack is introduced.

CONFIRMED: the five test successors preserve incoming original files and
replace obsolete blanket refusals within the unaccepted C checkpoint. Source
pins, native evidence and accepted historical tests remain untouched.
The repaired HANDOFF is valid UTF-8. Several secondary REPORT/review-package
headings still contain stale current-state claims; reconcile those during closure.

UNKNOWN: dedicated-server behavior, general callback recovery, unported passive
consumers and gameplay outside the documented source/native domain.

Later Sol1 corrections are authored work and require a different reviewer.
No new GX consumer, GB/GM approval, live allowlist or milestone completion follows.
