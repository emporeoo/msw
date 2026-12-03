# Independent cooldown and spell-amount review v1

2026-10-22. Stable snapshot supplied by implementing parent; production/tool edits paused during review. Read-only except this report. No recovered source execution, device, DB, full runner, staging or commit.

**Verdict: SOUND for the implemented shared-service subset. No concrete new defect found in the reviewed timer, notification or exhausted-amount paths. These services have no live charged-ability consumer yet and do not complete checkpoint C.**

## Verification

CONFIRMED: 28 focused tests passed, zero failures/errors/skips/expected failures: test_cooldown_amounts 8, test_kit_core_v2 15, test_core_corrections 5. Executed together with unittest using `.venv\Scripts\python.exe -X utf8`; elapsed 4.345 s. The full latest phase suite, device and client were not rerun by reviewer.

Read spell_comp, spell_system and spell entity through the hash-locked source.py text interface (base/base-p4/base). Test charge rows 101321-101327 come from pinned literal extraction, not execution or an added hero port. Opcode data independently matches typed schema: ReduceCooldown=89, SpellAmount=91, ReduceSpellAmountCooldown=151, including parameter order/defaults.

## Source correspondence

CONFIRMED:

- StartCD resolves next_learn_spell to the current known ID before max-CD calculation and the enter-CD hook. The event receives the integer pre-hook cooldown; post-hook reduction is nonnegative. NORMAL uses the shared `atk` key, EQUIP uses mutex or `equip_spell`; QWER uses its ID. ReduceCD shifts both start/deadline and does not resolve obsolete IDs. Reset is silent. Reset(None) fails closed instead of reproducing a recovered clear-then-lookup-None fallthrough; intended original behavior for that malformed branch is UNKNOWN.
- First learn starts the amount timer before assigning initial amount 1. Independent fixture execution of actual 101321 rows yielded 92, then all-recipient 91(amount=0,is_add=True), then recipient-11 91(amount=1,is_add=True), with one timer at 7000 ms. This matches OnNotifyUpgradeSpell rather than guessing an initially full charge pool.
- One hero-wide recharge timer is faithful to the recovered spell_amount_timer field. CheckNeedAmountTimer emits 91 before the lock test; it locks by UI slot, then starts the coroutine. Timer completion clears its timer handle, checks gameover, removes its lock, resolves the current slot spell, adds one charge and either schedules the next charge or publishes the final amount. The upgraded slot's current amount_time is used only for the next recharge, while the already running recharge retains its original duration.
- Consume publishes amount change, then all-recipient 91, then touches the timer before ON_CAST_SPELL/85. Charge-time reduction and set-start replace/cancel the pending callback and clamp remaining delay to at least 1 ms. Their private 151 notifications retain the caller's original reduction/used-time argument, matching the system wrapper rather than exposing the internal clamp.
- Closing clears callbacks. Gameover suppresses charge gain. Source itself checks gameover before lock removal, so the retained lock in that case is not a newly introduced ordering bug.

## Exhausted amount semantics

CONFIRMED unusual source behavior: CalcSpellAmount treats a returned amount of zero as the proto maximum, then decrements it. That fallback applies both to absent/uninitialized amount storage and a directly invoked zero amount. It must not be independently changed as an assumed bug.

The source command gate separately rejects a spell whose UI slot has a stored amount <=0. The port implements that guard before cast state/cooldown mutation for the supported charged-row domain. I independently used the real 101321 row with only its runtime allowlist temporarily expanded for gate inspection: a stored zero produced `no_spell_amount`; direct consumption at zero returned 1, matching the recovered fallback. No production source or real allowlist was edited. All recovered rows with a cooldown_amount field have a nonzero maximum; there are zero data rows for the key-present/max-zero distinction.

## Limits and next-consumer requirements

- No additional hero/charged spell is live-ported by these tests. Charged casting, mana/resource checks and spell scripts remain separate open work.
- NORMAL/EQUIP key derivation is tested as a service. It does not integrate the accepted BasicAttack cooldown dictionary with KitCore or establish every source maximum-cooldown override. An eventual consumer must use its correct source-derived maximum and lifecycle.
- Notified SUMMONER/EQUIP StartCD remains fail-closed pending C-SIGHT. Private cooldown notifications and isolated 91/151 arithmetic tests do not establish original-client charged-spell behavior or close the cooldown UI live gate.
- This preserves the recovered single recharge timer per hero; it is not evidence for independent simultaneous recharge pools. Slot switching/replacing should receive consumer-specific integration coverage before new kits use it.
- Timer evidence here uses the project's existing match-clock scheduler and source reads. No new native geometry contract, GB bound, GM approval or dedicated-server parity claim is introduced.

Existing original tests remain present; the runner adds the new eight tests. C production hashes and golden companions have been re-registered for this snapshot. Those records are provenance and do not replace the required fresh full regression and subsequent live consumer proof.

## Exact reviewed snapshot hashes (SHA-256)

```text
3ea3204405c1b519b0e24e5bd167a3a7f36888e1f76d36d7e4e363a3c1234397  server/combat_gateway/kit_core.py
95479fdada5d6501a5d192fcccea00e5a31f57ace5bfb015151954217c137f75  server/combat_gateway/kit_core_data.json
896e14bbd383b8dd25f43448f808062ed0f5e7fdc554e1fb9afc02cadb2b7795  analysis/phase7k1a-shared-core/extract_core_data.py
b7413218ecadaf4d9ae1e54ee46ce4ffb4f7bfea5d74d32ae3401da71a164d04  analysis/phase7k1a-shared-core/test_cooldown_amounts.py
5d65f47ddf5eb88eda79f7279aad455d7bc1849b943fe8f06d21be229ed66879  analysis/phase7k1a-shared-core/test_kit_core.py
18dc4be2370acea2946f4b679546b6199a402280a3d563629449e06fdf65d711  analysis/phase7k1a-shared-core/test_kit_core_v2.py
7e24c5e996ded8c62c76507c8b71d301e6dbf74061f96e9242bfaeba8ad44366  analysis/phase7k1a-shared-core/test_core_corrections.py
d33554dd12c928101e590ed0143f8f1c9bf399b1d109de043de3c8332e7c3f6c  analysis/phase7-autonomous-foundations/run_tests.py
51a8d21dfb78b65677b017b129e926bcab2e8805281b07ab091febd62c2b3674  analysis/phase7-autonomous-foundations/production_successors_c.json
58b5842f7479f063ad5ef3ff63dd45e86c003f93346ec7a18016667e111f0f33  analysis/phase7-autonomous-foundations/golden_wave_replay_c.json
b9608f3864b2ccc82918669b4336d5530adf6b73a33d5b6fa5e60af7593cbb3d  analysis/phase7-autonomous-foundations/golden_continuous_replay_c.json
df6dbb832b6b6a83529f8dcb6d0ed0b3394e4c5e5497b7e851c60b1d069cd312  analysis/phase7k0-kit-contract/source_lock.json
cf89176aab9f390888dc27403727d5887713a75519a160fe68047a679bf382b7  recovered-client/original/py/f3484e0b.py
eddcbee9dcb6b6403f8152cf94de198c183d6f51869304e35ae48cc25f51e225  recovered-client/original/py/598332bf.py
649e83893dbb9b5490437dcf4d13f41e4cf9dece982b973e11305f0e73f12d48  dump/script-decoder/p4-folded-constants-v1/original/py/a5e7d797.py
```
