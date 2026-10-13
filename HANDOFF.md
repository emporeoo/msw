# MSW client-script recovery handoff

Updated: 2026-10-13. Workspace: D:\projects\superwar.

The bootstrap is recovered and the normal-script decoder is implemented. This replaces the previous bootstrap-blocked handoff. Server implementation remains outside this workstream.

## Verified artifacts

- Bootstrap reconstruction: dump/redirect/redirect.py, redirect.marshal, redirect_tree.json. These were reviewed and left unchanged.
- Original extracted blobs: tools/denpk2/extracted-original-backup/blobs. The former tools/denpk2/extracted/blobs path no longer exists. revival-extracted contains different bytes and was excluded from final validation.
- Reusable Python 3 CLI: tools/msw_script_decoder.py.
- Usage and evidence: tools/MSW_SCRIPT_DECODER.md.
- Final recovery report: dump/script-decoder/REPORT.md.
- Final per-sample results and input hashes: dump/script-decoder/validated35/report.json.
- Exact 35 sample paths: dump/script-decoder/sample_manifest.json.

## Proven pipeline

Raw AA 5B denpk2 entry -> fixed-state EXPK RC4 -> rotor.decrypt -> zlib -> XOR first 128 bytes with 0x9A -> reverse all bytes -> Python 2.7 marshal -> recursive NeoX opcode normalization -> readable Python.

The EXPK transform is required for these raw entries. It is established by FUN_00efc530's EXPK read path and FUN_0100176c's fixed-permutation RC4 implementation. S-box address: Ghidra 0x01ec5228. It changes AA 5B to 1D 04, then the recovered rotor key yields 78 DA. A blob already obtained after native archive reading uses --input-stage nxs and begins at rotor.

The Python 3 rotor port follows the historical implementation and needs no Python 2 runtime. The marshal reader patches only code and line-table strings, preserving the rest of the original marshal payload.

## Validation result

35/35 original AA 5B scripts passed every stage and produced grammar-checked Python source. Sizes span 171 to 169,470 bytes. There are 257 code objects, 81,175 normalized instructions, and 21 0x94 super-instruction occurrences. Original sample hashes were checked after recovery and all were unchanged. No recovered code was executed.

13/13 targeted offline checks pass, including pyc parser compatibility, nested constants, argument-byte preservation, super-instruction and line relocation, extended jump growth, cipher reset/carry, and invalid-source rejection.

## Opcode evidence

ARMv7 libclient.so SHA-256: 08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9.

PyEval_EvalFrameEx is at Ghidra 0x0131f094; the similarly named 0x0043304c function is a thunk. Its dispatch table at 0x0131f516 uses opcode-1. NeoX keeps Python 2.7's argument threshold 0x5A and one/three-byte instruction widths.

The map contains 118 regular mappings and explicit 0x94 -> LOAD_FAST 0; LOAD_CONST arg. Jumps and line tables are relocated. 0x74 is a FOR_ITER variant whose following STORE_FAST remains an ordinary stored instruction. The sample covers 61 regular mappings and 0x94.

Corrected during validation: loop/exception setup, LOAD_CLOSURE/LOAD_DEREF, and both short-circuit jumps. SETUP_WITH was also identified from its native handler. Full details and every mapping are in dump/script-decoder/opcode_mapping.md. There are no unresolved super-instructions in the samples or recovered dispatch.

## Commands

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r tools\requirements-script-decoder.txt
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --sample-dir tools\denpk2\extracted-original-backup\blobs --sample-count 35 --out dump\decoded-samples
.\.venv\Scripts\python.exe tools\test_msw_script_decoder.py -v
~~~

Substantive commands actually run are recorded in dump/script-decoder/commands.json. Dependencies are installed in the existing .venv. Capstone was used for native rotor diagnostics and is not a decoder dependency.

## Next step and unverified scope

The sample pipeline is ready for controlled batches. Full archive processing has not been performed, and the CLI intentionally accepts at most 35 inputs per invocation. Next, select another group for the other 57 regular mappings and additional control-flow coverage before lifting this limit.

Full archive success and behavioral equivalence of decompiled source remain unverified. There is no current blocker for the validated sample pipeline. Source grammar checking and structural bytecode validation do not execute or behaviorally test game code.
