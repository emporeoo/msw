# Independent attribute corrections review v1

2026-10-22. Stable paused production snapshot. Reviewer changed only this report. No recovered source execution, DB, device, native probe, full runner, staging or commit.

**Verdict: A1 and A3 resolved for the implemented subset; A2's demonstrated late-hook case resolved, but general buff mutation atomicity still has a concrete trigger-domain hole. Keep live attribute-buff paths gated pending the next integration.**

41 focused tests passed: attributes13 + amounts8 + recall/core15 + corrections5; zero failures/errors/skips/expected failures, 4.373 s using the venv and unittest. The prior full1099/1098/N1 predates these fixes; it does not verify this snapshot.

## Corrections verified

- A1: core.died preflights ordinary removals, ends the active spell, removes non-reserved buffs and cancels their expiry timers. Explicit force_reserve_on_died buffs remain. Added test verifies ordinary damage_reduce removal, reserved retention and eventual expiry. Effects precede attribute removal, which precedes NotifyDelBuff, matching the source removal order for the supported buff subset. Full original death packet order remains an integration concern: existing death call sites invoke core.died before setting victim.is_dead; this review does not claim byte parity for arbitrary max-health/mana buff removal during death.
- A2 late-hook case: BUFF_HOOKS now covers modification/lifecycle and direct attribute-trigger callbacks. subscribe rejects those callbacks while an attribute buff is active. Both add/remove call _prepare_buff_changes before GUID/membership/effect/timer mutation; each repeated modification of the same attribute is staged against the prior staged model. The injected-hook removal test verifies refusal preserves the buff record, modifier state, events and pending timer. This resolves the prior exact reproduction.
- A3: _trigger(cd_reduce) now calls the same max_cooldown helper as StartCD, so can_cd_reduce=False affects both sides consistently. Added regression verifies the expected3200 ms remainder. The numeric helper remains bounded to current supported source maxima, not every future NORMAL/equipment override.

## Remaining A2 finding (P2): numeric trigger preflight is incomplete

CONFIRMED independent offline reproduction, with a synthetic buff fixture referencing **real extracted AttrProto1084** (atk_speed, lock, py_arg1), rather than changing production data:

1. Set the fixture hero's existing basic-attack cooldown deadline to1000 ms at tick0.
2. Patch only test-local 100161 attr rows to `[{'id':1084,'value':0}]` and call add_buff.
3. _prepare_buff_changes accepts lock0. add_buff allocates/registers the buff and attributes.modify commits effective attack_speed=0.
4. The enabled atk_speed trigger calls economy._rescale_attack_cooldown, which divides1000 by new_speed0 and raises ZeroDivisionError.
5. The buff record remains, attack_speed is0, attr_changes is still empty and no expiry timer was installed. Removing that record cannot undo the unrecorded lock.

No live ability can currently provide this fixture; the current 100161/100162 damage_reduce path does not hit it. Nevertheless the public generic attribute-buff service accepts the extracted lock operation and claims to preflight updates. This is a concrete supported-input hole in that claim, not an arbitrary callback exception.

Smallest safe correction: validate the numeric preconditions of supported triggers against staged model results before any commit, or fail closed on atk_speed buffs until their active-cooldown consumer handles the source domain. Test both addition and removal transitions, including existing locks and multiple attr rows. Similar source-trigger failure possibilities should be checked when broadening the permitted domain. Do not silently clamp to an invented minimum or weaken the source criteria.

Preflight also does not dispatch arbitrary triggers transactionally, and should not be described as a general transaction implementation. A clear permitted trigger domain plus precommit validation is sufficient for the bounded current service.

## Next integration limits

Legacy basic/tower/wave damage still lacks all new general attribute handling. No live allowlist change is supported by this review. Preserve flag-off byte behavior and complete common effective-attribute reads, cleanup coverage and independent review before exposing mitigation/attribute abilities. The modifier bytecode arithmetic limitations recorded in REVIEW_ATTRIBUTES_v1 remain unchanged; this correction pass does not add a bytecode proof or native geometry approval.

## Exact reviewed hashes (SHA-256)

```text
5d178bb8f6c65543ae2593662fa21094fe46d7967d60eab5d558f55d8d1f01b2  server/combat_gateway/kit_core.py
e4734413874320e7acf99e6391ceaa7c288f03843109503b4db10f14388c371c  server/combat_gateway/kit_attributes.py
e9ad40945161becf6981ea7568a5ea9c309f8d7b26eb4febf712d2f7e19f6d09  server/combat_gateway/kit_core_data.json
436cd3ce227c5e7841e7ccea08981901727bb03bcea35681c2bce926f2d7e064  server/combat_gateway/match_economy.py
cb092972548ed3d4e3f1c5068f0088d83a618c12c9f560c7c99e8712ee33c6f0  server/combat_gateway/combat_damage.py
d617b2669f93ca37faf8d9a6aaa869f05d04ecdc9d6a5c24e4ef7725361734d2  analysis/phase7k1a-shared-core/test_kit_attributes.py
```
