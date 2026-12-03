# Independent correction review v1

2026-10-22. Reviewer of `REVIEW_SOL_ENTRY.md`, read-only except this report. Parent paused conflicting production/tool edits. HEAD remains `4109ce4871a79ea416a215f3eb068b509876b126`; exact snapshot hashes follow. No DB, full phase runner, device, native probe, staging or commit.

**Verdict: SOUND for the corrected narrow subset. No blocker found for a genuine recall/learning retry. This is not completion of 7K-1A or approval of OD-A1a.**

## Verification

CONFIRMED: 32 focused offline tests passed, zero failures/errors/skips/expected failures: `test_kit_core_v2` (15), `test_core_corrections` (5), `test_kit_selection` (5), `test_kit_damage` (5), `test_force_rate_validation_v2` (2). Loaded together with unittest using `.venv\Scripts\python.exe -X utf8`. Runtime 89.252 s. No full-suite or original-client rerun by reviewer. Entry full-suite results predate this snapshot and are not evidence for these edits.

Read the actual pinned recovered source as text only: common_town_portal; buff_system; spell_system StartSpellCooldown/NotifyUISpellCooldownWrapper; spell_comp cooldown calculation/storage; notify receivers and buff/unit visual behavior. No recovered code was executed.

## Prior findings

- **R-S1 resolved:** recall emits FX destruction False, matching the source. New tests assert it on completion and interruption.
- **R-S2 resolved for current captured configurations:** root map bytes are hash checked, root-clear query centre is required, original building identities/factions/positions/radii are bound and a complete registry is required. Unknown/duplicate buildings refuse before hash mutation. Existing five selection tests continue to replay captured native outputs. This remains an adapter with fixed radius/type/filter assumptions. A live consumer must still bind unit exclusion/priority/ground-unit preconditions and the accepted mapper configuration; these are not newly approved by this review.
- **R-S3 resolved as a retrospective validator:** `validate_force_rate_v14_v2.py` retains original frozen files and original comparison, checks full case/frame/own-TRANS counts, expected field set, all non-position TRANS values, code ordering, per-frame XYZ and native return values. Reports 16 cases, 144 frames, 240 own-faction TRANS records; max xz and TRANS residual 0.000030517578125, max y 0; repetitions identical. Mutation tests reject shortened frame lists, y drift and non-position record changes. The record explicitly labels this retrospective and flat-only. Other-faction code-4 sight records are outside its TRANS claim. **All heights remain zero; non-flat 15 Hz timing remains UNKNOWN. OD-A1a still requires owner approval.**
- **R-S4 resolved for the source damage/cure callbacks audited here:** source `damage_system` and `cure_system` eventPublish names, except intentional ON_TAKE_DAMAGE, are now in the refusal set. Tests verify refusal precedes health/event mutation. ON_TAKE_DAMAGE dispatch remains the narrow recall-specific service, not a general source-compatible damage callback contract with full parameters.

## Effect add/delete and run3 label

CONFIRMED source order: buff effects are applied before NotifyAddBuff; effect deletion precedes NotifyDelBuff. Effect GUID allocation, payload value, buff GUID and `show_combat_text` are consistent for the sole accepted GOHOME default effect. The patch emits 666/667 in that source order. Generic effect priorities, immunity, events and overlapping effect arbitration remain outside the implemented recall-only subset.

The request called this opcode 665, but the generated source map identifies AddEffectAction=666 and DelEffectAction=667. Observer expectations must use those actual opcodes.

The missing **667 (`NotifyDelEffectAction`) is a strong source-supported explanation** for run3's stuck overhead Channeling label, not yet live-proven causality:

1. NotifyAddBuff -> BuffVisual.AddBuffFromProto independently calls OnUnitRefreshEffect for `gohome`, setting `cur_show_effect_name` and the displayed effect text. StateDisplayProto names `gohome` as Channeling.
2. NotifyDelBuff -> BuffVisual.DelBuffFromProto removes the visual buff, but that non-IS_SYNC path does not clear the displayed `cur_show_effect_name` field.
3. NotifyDelEffectAction explicitly clears that field, refreshes the effect UI name, and removes common effect SFX.

Thus the old code could create the label through 661 even while omitting 666, then leave it behind because 667 was absent. FX fade False addresses source fidelity but is not the primary textual-label cleanup mechanism. Run3 itself remains partial evidence on pre-correction bytes. The retry must observe 666/667 receiver completion and actual label removal before reporting the visual failure fixed. No new screenshot or receiver evidence was fabricated by this review.

## Geometry-free cooldown service

CONFIRMED for supported current QWER/recall IDs: max cooldown is reduced before integer conversion; ON_SPELL_ENTER_CD receives the integer value and mutable reduction list; the nonnegative post-hook result is stored with start tick. Ordinary QWER notification is private; ultimate notification is faction then private, matching source. Notified SUMMONER/EQUIP paths refuse before mutation because enemy-faction sight sharing is not implemented. This correctly avoids granting C-SIGHT implicitly. Cooldown 0 may still notify as the source does.

Limits, not a completeness claim: the source resolves an obsolete spell ID through next_learn_spell before cooldown handling; this service instead refuses IDs absent from current slots/switches. NORMAL/EQUIP shared cooldown keys, charge/reduction/reset services and notified summoner behavior are not implemented. There is no current live spell-damage/cooldown-88 consumer, and the report must not claim these complete. The existing original-client learning test does not close F1 cooldown UI.

## Historical tests

Original `test_kit_core.py` is byte-identical to the hash recorded in entry review. The original had been an unaccepted checkpoint C test, not accepted historical behavior. `test_kit_core_v2.py` changes the expected recall event sequence for the source correction; the runner explicitly selects and records the successor. This is transparent and does not relax the desired result. Historical native frozen evidence remains preserved.

## Exact snapshot hashes (SHA-256)

```text
b74afd848cb26ab9f9b9d63b4d02e1e1ab58f68bf95079627066e55f2b41ddf3  server/combat_gateway/kit_core.py
450264d12cd1468d3fca74ce5b8480b6fc2fb22815a17a884f971c84328ae95c  server/combat_gateway/kit_core_data.json
b8fd4bd30acae8ba0f2bbcf04009e3d71492a3fb80a8538bd2dd67216d98fd46  server/combat_gateway/kit_damage.py
6e0bbb13a237505c62875c6842d8adea697489ed0b4ffd64fb6c2eccc02485b3  server/combat_gateway/kit_selection.py
5d65f47ddf5eb88eda79f7279aad455d7bc1849b943fe8f06d21be229ed66879  analysis/phase7k1a-shared-core/test_kit_core.py
18dc4be2370acea2946f4b679546b6199a402280a3d563629449e06fdf65d711  analysis/phase7k1a-shared-core/test_kit_core_v2.py
7e24c5e996ded8c62c76507c8b71d301e6dbf74061f96e9242bfaeba8ad44366  analysis/phase7k1a-shared-core/test_core_corrections.py
2a9b267a71d2f4abecd89c908f46d0b299add950115e23d6949aea25f3d4baf9  analysis/phase7k1a-shared-core/test_kit_selection.py
321c30c164515eed9151ac9c823e07fe28fdcee4523c358dd153d2ceca4e08f4  analysis/phase7k1a-shared-core/test_kit_damage.py
b6845cef953f3b00c45fea18f6d6be7b531ca2a41cb20ea3bda8568a82a6613e  analysis/phase7k1a-shared-core/extract_core_data.py
57a68da3371ba030dfbcdadb735451d31eb64b9148632c0598d1e6354f77c4ad  analysis/phase7k1a-shared-core/live/learning_recall_run3.json
df6c1ad26fe6d97fafeadfef714379cf24cd5c791284740a8fe7cb3a431dfae6  analysis/phase7k0b-native-contracts/validate_force_rate_v14_v2.py
c120c3d7c203c892cea45346e299bd47a6d84e20cae9d070bf1d2116df326e16  analysis/phase7k0b-native-contracts/test_force_rate_validation_v2.py
76789eca7585ad32b15c92fe614a83a576cb55b09179b4838956cc69c8973755  analysis/phase7k0b-native-contracts/force_rate_validation_v14_v2.json
7a9e6e1ea815d29795200f3e430bc0dce47b9fefe6f749cf6911ab4fabc56c4f  analysis/phase7k0b-native-contracts/force_rate_frozen_v14.json
ea61a1cdfcc1aec03df9c67ac9639a6ab50391463bcc8b939ad3bdccda71b38d  analysis/phase7k0b-native-contracts/force_rate_comparison_v14.json
f0b74d44d87ccab5b649ebe3adb1d4255ea7836f16839d1a72f53b4e051db7d8  analysis/phase7-autonomous-foundations/run_tests.py
179480ac20ac74427c81b59c726bc85384f4358b7e83ea6b88c282589b75fb6f  recovered-client/original/py/862f3428.py
829e59362b49a20f412abaa0bd20bb9b85f463d1f2f947af7448c8f1885f9f7d  recovered-client/original/py/4082d633.py
b9ec3b5005f8783a96bf20079d0636c1698362612ee12ba2be7e9478ae7bb30f  recovered-client/original/py/3bf1b4b8.py
cf89176aab9f390888dc27403727d5887713a75519a160fe68047a679bf382b7  recovered-client/original/py/f3484e0b.py
2ffafe33d55ee6ad3d9821ba338906eabb26ac8c0f26729bf02c204131e9f016  recovered-client/original/py/a5449be1.py
e7cff29bb7de3875520042656b8467a8f77f4bac0d667a876acb0158f9d4955a  recovered-client/original/py/0a9e44d3.py
28caa337d23ec28c4e83fe0c4818b9c3d514db1a73ecdc0f5ec537eae70ee216  recovered-client/original/py/c4edaf55.py
f7240919ef6062d753a79904b1a2fb02ac8a319e99350785cd306eb9b158e312  recovered-client/original/py/11c30892.py
649e83893dbb9b5490437dcf4d13f41e4cf9dece982b973e11305f0e73f12d48  dump/script-decoder/p4-folded-constants-v1/original/py/a5e7d797.py
```
