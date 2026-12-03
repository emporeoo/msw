# Independent resource cure and buff refresh review v1

2026-10-22. Paused snapshot; reviewer edited only this report. No recovered code execution, DB, native probe, device/client, full suite, staging or commit.

**Verdict: REQUIRED CORRECTIONS for effect-duration refresh routing and an omitted mana callback gate. Represented mana/resource arithmetic and single-amount timer retention otherwise follow the inspected source.**

73 focused tests passed: resource_cure4, buff_refresh5, limits5, damage5, core15, attributes14, attack7, amounts8, RNG5, corrections5; zero failures/errors/skips/expected failures,6.215 s using venv unittest. Parent owns the current full regression. The prior1121/1120/N1 predates this snapshot.

## Confirmed narrow behavior

Compared recovered Action_DealCure, DealManaCure, ModifyUnitResource, buff_system AddBuffFromProto/ResetBuffDuration/OnResetBuffDuration/ModifyEffectDuration and entities.buff text.

- Action cap/extra/pct and one action-wide critical draw precede type dispatch. MANA receives no critical multiplier, uses mana_heal_factor, caps at max_mana, and respects dead/nonpositive-input gates. Full mana emits no256 because the adjusted cure is0.
- RESOURCE uses signed values, source clamp, ignore_die=True and260 notification. Existing modify_resource callers retain ignore_die=False by default. Registered resource callbacks refuse before draw/mutation in the action entry.
- Single-amount refresh keeps the buff GUID/modifiers, cancels the old timer, sets a new expiry and preserves the original display maximum through the source max_duration_origin behavior. Zero effective duration does nothing. Stacked/replacement/callback/shield/damping/autoincrease/region-slow branches remain unsupported and tested refusal paths preserve current state.

## R1 (P2): GOHOME refresh sends an effect-duration packet the source suppresses

CONFIRMED source mismatch: `_refresh_buff` emits NotifyModifyEffectDuration for every buff effect. Source `ModifyEffectDuration` first returns when effect_name != unit.active_effect_name. That field is set by server StatePriority arbitration, not by the client's separate cur_show_effect_name used for the overhead label.

Source StatePriorityProto has no `gohome` entry. In source DoAddEffectAction, EffectHasPriority(gohome) therefore does not set active_effect_name; the default effect notification still creates the client label. Consequently resetting a plain GOHOME buff sends NotifyModifyBuffDuration but the source suppresses its NotifyModifyEffectDuration. The new test expecting both packets conflates client displayed-effect state with server active-priority-effect state.

I read StatePriorityProto through the source-view resolver as text; it is not in the earlier K0 source_lock. Its exact resolved file/hash is recorded below, so the observation is reproducible rather than silently presented as pre-existing locked evidence.

Correction: model/assert the server active-effect predicate before sending this packet, or keep the narrow GOHOME refresh path to its buff-duration packet only and refuse unimplemented priority-effect refresh. Update the new unaccepted refresh test to the source predicate. Do not add an unsolicited effect-duration packet merely to repair a hypothetical UI issue; genuine original-client behavior is still a separate gate.

## R2 (P2): mana-zero callbacks are silently skipped

CONFIRMED independent reproduction with supported attributes/hooks:

- Set hero mana=5 and modify mana_heal_factor by val=-2, yielding effective factor=-1.
- Subscribe ON_MANA_ZERO through KitCore.subscribe.
- Call mana cure with positive base10.
- Result is source-style adjusted cure=-10 and clamped mana0, but callback is neither run nor refused.

Recovered mod_system.ModifyUnitMana publishes ON_MANA_ZERO when final mana<=0. The local ModifyUnitMana omits it, while the new cure entry guards resource callbacks only. Generic arithmetic allows this factor; no source minimum is imposed by this service. Therefore the new branch can reach an unsupported subscribed callback and silently ignore it. The normal positive-heal tests do not discriminate this path.

Correction: implement the bounded callback contract or preflight/refuse the relevant callback before mutation and, for action-level all-target atomic refusal, before the shared critical draw. Keep signed/factor source behavior; do not invent a factor clamp. Include a test that reaches mana0 and verifies refusal preserves mana/events/draws. The same guard should cover direct kits-enabled modify_mana callers.

## Scope and verification limits

No mana/resource ability or priority-effect ability becomes live-complete from these unit tests. Attribute buffs, different caster replacement/cross-space eligibility, source callback parameters and full death/rebirth ordering still require consumer-specific integration before live exposure. No geometry approval, GM, dedicated-server parity or reduced assignment coverage follows.

The four direct legacy regen failures mentioned in the parent brief came from bypassing owner-approved I2 isolated_regen replacements; this review did not rerun that obsolete direct module or relabel its failed record. The latest phase runner remains the required integrated acceptance path.

## Exact reviewed hashes (SHA-256)

```text
6e044e19ff710d10958f1ea7a64ed2c7a2880e72ff47c14b2f22aac7f0fa68f1  server/combat_gateway/kit_core.py
b36c5153557abb47996200a67c149a267dacf9b57dfc7dda16dd1d64067f2710  server/combat_gateway/kit_damage.py
d6ef4a6316affbe868cd82aa6b996cd21e82e9b09def8c1466e989d79d234ace  server/combat_gateway/match_economy.py
077d1c2f6dbbb0bb5c77ed6ae60fcbda5aa92e81c198389b5e4be33c42a863bd  analysis/phase7k1a-shared-core/test_resource_cure.py
ee2bfbc159066d9a75bf0298348607a70a84d4c5e585f9634fa3a60ca745cd75  analysis/phase7k1a-shared-core/test_buff_refresh.py
dc74790005ebbea32392f2f561b9872f9743dc6ca20e1d76971f933fac670eae  analysis/phase7k1a-shared-core/extract_core_data.py
b9ec3b5005f8783a96bf20079d0636c1698362612ee12ba2be7e9478ae7bb30f  recovered-client/original/py/3bf1b4b8.py
7e2c8d5afc8e90093d4fc714f2f8f56390b1494da822aa7ed39ab1348c2bde79  recovered-client/original/py/22e8e966.py
71ed3a48eee0c10fdc9f879459e66e5e8a975fb1f6328b5e012f07683c15921c  recovered-client/original/py/6b84e894.py
8b53558f5faadbdea459c311bc1e2ced70c76216a0c372e39a3d71a8abeafb4f  recovered-client/original/py/2c24cb1b.py
f1ac1fddfff92a87ff62f5af28f7c914ea53b16a1315c97635ae920c730a989c  recovered-client/original/py/0e910edd.py
94f72d9e1302f77d7b3afb7a0c82c4b4f4812d820c7f3c4b1de1fa51102b6642  dump/script-decoder/p4-folded-constants-v1/original/py/51b65e1b.py
```
