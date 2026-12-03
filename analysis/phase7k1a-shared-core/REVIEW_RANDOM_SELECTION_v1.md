# Independent random selection review v1

2026-10-22. Paused snapshot; reviewer edited only this report. No recovered code execution, DB, native probe, device, full runner, staging or commit.

**Verdict: SOUND for the source-shaped sequence/integer domain. No new blocking defect found. Original seed/MT-state and unordered-container order parity remain UNKNOWN.**

27 focused tests passed: random_selection7 + kit_random5 + kit_core_v2 15; zero failures/errors/skips/expected failures,2.751 s with venv unittest. Generated kit_core_data regenerates byte-identically via extract_core_data.derive(). Parent owns the next full regression;1144/1143/N1 predates this increment.

## Independent source comparison

Read promoted lib/random.py (base-p48ad435f5.py), whose hash matches the new EXTRA_SOURCES pin, plus existing locked RandomSystem wrapper as text only. No recovered module was imported or executed.

CONFIRMED:

- Choice takes one float draw and uses int(draw*len). Empty sequence still consumes a draw before IndexError. It does not use host Python3 random.choice/getrandbits semantics.
- Shuffle is the source reverse Fisher-Yates loop with one float draw per index, mutates its input in place and returns None.
- Sample first applies the gameplay wrapper's count-to-population cap. The library algorithm then chooses the pool branch using setsize21 plus4**ceil(log(k*3,4)) for k>5, or mappings with keys; otherwise it uses selected-index collision rejection. Pool replacement and draw order match source.
- Non-list TypeError/KeyError during large-population indexing falls back to tuple sampling after retaining draws already made by the failing attempt. Independent extra probe on a100-element set with prescribed draws0,0.5 yielded[50] and draw count2, confirming that branch rather than assuming fallback starts from an untouched stream. Ordered result parity for a set is not implied.
- RandInt is inclusive. Width<2**53 uses a float draw; wider ranges use source log-based bit count int(1.00001+log(width-1,2)) and rejection. Each successful generator.random/getrandbits request, including rejected integer candidates or sample collisions, increments the stream count. This count is API draws, not MT underlying32-bit word consumption.

The implementation calls host random.Random only as the private generator primitive, and hand-ports these higher-level algorithms. A fixed replacement integer seed makes local behavior repeatable, but it does not establish the client's original seed, original caller sequence or Python2 C-extension MT-state compatibility. Those limits are properly labelled in the code/tests/brief.

## Input and provenance limits

The intended range domain is ordinary integral numeric endpoints. Integral floats and bool endpoints inherit source int/equality acceptance; this is distinct from the deliberately strict integer seed policy. Malformed endpoint types may raise different exception types because the port converts both endpoints directly whereas source RandInt first forms b+1. No claim of arbitrary-object exception parity should be made.

Sample accepts source-shaped counts/containers; float/None/negative counts can fail before drawing as the original sequence/repetition/range operations do. It does not validate arbitrary user objects transactionally. Failing custom sequence indexing can consume draws or mutate a shuffle prefix, and the draw counter increments after generator methods return, not before a generator exception. No blanket atomic-refusal guarantee is implied.

EXTRA_SOURCES is a rename/extension of the existing explicitly pinned source map, not a relaxation of old pins. New lib/random.py hash is included in generated input metadata and regeneration is exact. The pin test checks the promoted resolver result, avoiding reliance on the lower-priority base copy. No original source file, historical test or golden was modified by reviewer.

This adds shared RNG selection services only. It does not close critical-hit gameplay, bot policy, geometry contracts, live 91-kit coverage or dedicated-server parity. Continue bounded consumers with recorded seed/draw provenance and independent review.

## Exact reviewed hashes (SHA-256)

```text
308301e169b409cde2c99f25db19cc82c4544221bfab054e23cd4d3436c6e781  server/combat_gateway/kit_random.py
f1d5d9c934762928f442ca38a1ba47e4fbf9d121dc75e8aaf7216b2b362eade2  server/combat_gateway/kit_core_data.json
a6815f6c1eba3d15d34ac1b831f578816df43da61cfd628eb3377853a598bd17  analysis/phase7k1a-shared-core/test_random_selection.py
cb58ad5de54f1440fb284e2aef140d88bd6c344e6413f94a09efdb7e67223fb1  analysis/phase7k1a-shared-core/test_kit_random.py
ea6d41df000283577298c23f66a34a4b9922d0f74e10397dde8d1c783c6cb67e  analysis/phase7k1a-shared-core/extract_core_data.py
2d2f46bf85b4155a11189cbe6f67dcaf4cc3d79a3bbdf70b026d4932b7fa452b  dump/script-decoder/p4-folded-constants-v1/original/py/8ad435f5.py
```
