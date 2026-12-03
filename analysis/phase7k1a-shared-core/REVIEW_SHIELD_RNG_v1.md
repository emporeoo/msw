# Independent shield, RNG and modifier-branch review v1

2026-10-22. Paused snapshot; reviewer edited only this report. No recovered source execution, device, DB, native probe, full suite, staging or commit.

**Verdict: shield correction SOUND for the represented unsupported domain; match RNG SOUND for bounded ordinary numeric inputs, with a minor seed-validation correction and explicit overflow limits below. No crit consumer or original random-seed parity is established.**

49 focused tests passed: attack7 + attributes14 + random5 + amounts8 + core15, zero failures/errors/skips/expected failures, 4.803 s, venv unittest. Parent owns any full regression after the earlier1110/1109/N1 record.

## Shield correction

CONFIRMED: seven extracted shield attribute names are refused at KitAttributes.prepare before mutation. The shared damage guard checks both legacy raw fields and effective attributes; physical_attack, _deal_one and _apply_health invoke it. The regression verifies all seven refused mutations and injected effective shields across the three paths. This closes the prior reproduced shield100/effective-vs-raw mismatch without implementing absorption or weakening accepted damage behavior. These remain intentionally unsupported shields. No live allowlist changed.

## RNG behavior and isolation

CONFIRMED from pinned recovered random_system text: RollChance truncates odds*10000 toward zero, divides by10000.0, then uses >= against Uniform(0,1). It does not shortcut odds0/1. The local implementation preserves that arithmetic, equality and draw consumption for normal inputs. Its private random.Random object avoids the process-global RNG stream; seeded fixture instances reproduce independently. KitCore snapshot records the local seed/draw count and labels the replacement-server seed policy explicitly. No original seed caller or dedicated-server parity is claimed. Choice/Sample/Shuffle/RandInt are not implemented by this increment and Python-2/host stdlib parity outside the measured random/uniform path remains unproven.

### Minor correction: validate repeated explicit seeds before equality

CONFIRMED: `combat.enable_kits(seed=1)` followed by `enable_kits(seed=True)` or `enable_kits(seed=1.0)` returns the existing core. Constructor validation rejects both types, but the reattachment branch only checks equality and Python treats True/1.0 as equal to1. This does not reseed or alter draws, but violates the unsigned-integer seed API and makes first/repeated attachment validation inconsistent. Validate type/range on every supplied explicit seed before comparing it to the recorded seed; add both repeated-attachment cases.

### Finite arithmetic limit

CONFIRMED direct edge probes: uniform(-1e308,1e308) accepts two finite operands, computes an infinite span, returns inf and increments draws. roll_chance(1e308) raises OverflowError during odds*10000 conversion without consuming a draw. An integer10**1000 also raises OverflowError in math.isfinite rather than the service's usual ValueError.

Recovered stdlib arithmetic may also overflow, so this is not evidence of incorrect original-client behavior. However finite-input validation alone is not a finite-output/refusal guarantee. Before broader callers rely on that guarantee, define a bounded operand domain or explicitly validate the representable span/quantized odds before consuming the stream. Do not silently clamp odds to[0,1], since source truncation and always-draw semantics are intentional. Current crit attributes should stay within their measured/modelled bounds and no consumer is enabled yet.

## Bytecode provenance tool

CONFIRMED: verify_modifier_branches uses xdis load_module/Bytecode as a reader, checks the normalized Python2 image hash and version, and locates the two named code objects. It asserts LOAD_GLOBAL True followed by RETURN_VALUE at UpdateAttr593 and _UpdateMutexAttr858, plus9/4 incoming jumps. The new test regenerates the published branch JSON byte-identically. No recovered code was executed.

This supports the specific claim that the decompiler's apparent fallthrough is wrong and successful branches return True. It does **not** independently certify every numeric modifier operation, branch predicate, mutex formula or the host port as a whole. The evidence JSON correctly labels control-flow-only scope; maintain that distinction in implementation reports.

## Exact reviewed hashes (SHA-256)

```text
3211d32fc6e0bd7300a55a4206fdc760c2fc6bf7fc1fbcfe5d6926dcde3be78e  server/combat_gateway/kit_random.py
f176e7ab90189822abdda1a70c3dad0df3621f6181ca1fb5c790b281aa9fadce  server/combat_gateway/kit_core.py
5b37af68e3fec8f5e2b16eb827792e7038096bbdfcd1e2d5bf752f72a8984d51  server/combat_gateway/kit_attributes.py
44a4d9d5d02a47e3fc588f9146afe76ba2cb7ac41cbb4731fbd78911355caf80  server/combat_gateway/kit_damage.py
bc4641b3f85650ab59fa59bd069ef7bda83bb7f0c63049615a3e9393c63bd5a4  server/combat_gateway/combat_damage.py
7d9d490ef673448d924ffdd4b5e51ac69187dcdc25543d44669596e91829bd33  analysis/phase7k1a-shared-core/test_kit_random.py
b8756d851b525a02c5345235c14ec5edb87934deb8968864bfe82eb2621762cf  analysis/phase7k1a-shared-core/test_attack_attributes.py
845cf74187744be628c999492e91415c077e1a8cc005def86aec78da12f776c7  analysis/phase7k1a-shared-core/verify_modifier_branches.py
794d05faa0a90c615879a2b8db6b48df96ab2888f8b31186737c95418adcfbe9  analysis/phase7k1a-shared-core/modifier_branches.json
3fef64a0999ad8afb80e57bc763fd759c501e61fa79c35eb953db62278ddf6d1  dump/script-decoder/full-recovery/original/part7/outputs/84b05cb8/normalized.pyc
```
