# MSW script decoder

Python 3 recovery tool for this client's NeoX Python 2.7 scripts. Recovered code is parsed, normalized, decompiled, and grammar checked. It is never imported or executed. Original blobs and archives are opened for reading only.

## Usage

Run from D:\projects\superwar:

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r tools\requirements-script-decoder.txt
.\.venv\Scripts\python.exe tools\msw_script_decoder.py tools\denpk2\extracted-original-backup\blobs\ba668dfa.bin --out dump\decoded-game
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --sample-dir tools\denpk2\extracted-original-backup\blobs --sample-count 35 --out dump\decoded-samples
.\.venv\Scripts\python.exe tools\test_msw_script_decoder.py -v
~~~

The original extraction is in tools/denpk2/extracted-original-backup/blobs. The old tools/denpk2/extracted path no longer exists. revival-extracted contains the overlay archive; it was excluded from the earlier 335-script validation and is processed separately during full recovery.

Normal invocations accept at most 300 named inputs, a JSON path manifest, or a bounded size sample. The diverse 300-script validation manifest is dump/script-decoder/coverage300/manifest300.json. Its selection helper uses recovered imports, filename hashes, and size strata; it excludes the original 35. Metadata selection does not decrypt the rest of the archive.

Explicit batch mode lifts the count limit and uses isolated workers with a 120-second per-file timeout. It records failed files and continues. A repeated batch command skips only successful outputs with matching input hash, source hash, input stage, decoder fingerprint, and dependency versions. Changed, failed, corrupt, or missing outputs are retried. Both normal and batch modes require --out and reject output directories inside or surrounding source blob directories.

Controlled validation commands:

~~~powershell
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --manifest dump\script-decoder\coverage300\manifest300.json --out dump\validation300
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --manifest dump\script-decoder\sample_manifest.json --out dump\regression35
.\.venv\Scripts\python.exe -m unittest discover -s tools -p 'test_msw*.py' -v
~~~

Batch commands:

~~~powershell
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --batch --batch-dir tools\denpk2\extracted-original-backup\blobs --out dump\recovered-all
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --batch --manifest my-selected-paths.json --out dump\recovered-selected
~~~

--batch-dir requires --batch. For raw archive entries it selects AA 5B normal scripts and the CF C3 bootstrap from .bin/.nxs files, recording other headers in scan-exclusions.json. Auto mode recovers the bootstrap through EXPK and zlib without rotor or reverse/XOR. Its expanded bytes match the existing dump/redirect/redirect.marshal exactly. With --input-stage nxs it accepts already read native script content. --resume also enables verified skipping for controlled runs. --timeout sets the isolated worker timeout. --keep-intermediates requires the requested debug artifacts to exist before a result can be skipped. A worker timeout keeps completed stage results and is recorded as a failure.

Source is saved under OUT/HASH/original_basename.py. Validated normalized Python 2.7 bytecode is always saved as OUT/HASH/normalized.pyc, including when subsequent decompilation fails. report.json records input hashes, every stage, code-object counts, opcode coverage, source paths, and SHA256 hashes of both outputs. Full original paths are metadata only and are never used as output directories. --keep-intermediates additionally writes decrypted.marshal and normalized.marshal for debugging. A decompilation failure retains normalized disassembly and its error in the report, without emitting partial Python.

Verified resume checks both .py and .pyc hashes. Aggregate reports are refreshed every 25 files and at completion; atomic per-file result.json checkpoints retain progress between those writes.

Full recovery uses tools/msw_recover_archives.py to hash both complete source directories before recovery, split each archive into eight disjoint manifests, and run the existing isolated batch scheduler. Run `prepare`, then `original`, then `revival`, then `publish`. Work files and diagnostics stay in dump/script-decoder/full-recovery. Published files use source blob stems under recovered-client/ARCHIVE/py and pyc; original virtual filenames are retained only as evidence in the manifests. Publishing verifies input inventories and hashes every output.

Source grammar validation detects declared future features and selects fissix's print-function grammar when print_function is imported. This permits Python 2.7 calls such as print(value, file=stream) while rejecting print statements in those modules.

The Unicode adapter also intercepts the decompiler's LOAD_CONST renderer for Unicode values. Otherwise its unicode_literals handler mistakes xdis's str subclass for a byte string and prepends b to u-prefixed literals. Byte-string rendering remains delegated to the original handler; normalized constants are unchanged.

Python 2.7 marshal Unicode accepts surrogate code points encoded in UTF-8. Both the data reader and decompiler Unicode representation use surrogatepass, preserving those values and their original marshal bytes. Other malformed UTF-8 remains rejected. Evidence: CPython v2.7.3 Python/marshal.c TYPE_UNICODE and Objects/unicodeobject.c PyUnicode_DecodeUTF8Stateful, case 3. The real fb079db3.bin regression compares its surrogate-containing literal with the recovered source through parsing only.

For full recovery, `retry-original` and `retry-revival` retry only recorded failures with a bounded 600-second timeout. Publishing retains each result's actual decoder fingerprint and independently rechecks all source grammars, .pyc headers, marshal objects, instruction validity/counts, and artifact hashes using the final tools. Successful outputs from earlier decoder revisions are preserved after this verification. `publish-revival` refreshes only the overlay export after additional retries.

The seven-gap follow-up uses the already published normalized .pyc as its source of truth:

~~~powershell
.\.venv\Scripts\python.exe tools\msw_recover_sources.py affected
.\.venv\Scripts\python.exe -m unittest discover -s tools -p 'test_msw*.py' -v
.\.venv\Scripts\python.exe tools\msw_recover_sources.py regression
.\.venv\Scripts\python.exe tools\msw_recover_sources.py publish
~~~

`affected` targets the seven explicitly scoped blobs and verifies their .pyc headers, hashes, complete marshal contents, instruction counts, and original blob hashes before source reconstruction. `regression` checks the earlier 335 original scripts plus 20 revival scripts against their published source hashes. `publish` requires a clean regression at the current decoder fingerprint, preserves previous manifests/checkpoints and failure diagnostics, and updates only newly recovered source, checkpoints, and manifest status. It never writes .pyc. Audit artifacts are under dump/script-decoder/source-gaps. `verify` independently hashes every published artifact and original blob.

tools/msw_decompiler.py supplies scoped uncompyle6 adaptations only when ordinary decompilation or grammar validation fails. These support recursive conditional lambdas, absolute boolean targets, correct branch boundaries around decorators/ternaries, compound early returns, and optimized backward loop tests followed by a return. Decompiler tokens can redirect a backward conditional edge through an equivalent final jump back, while removing an erroneous synthetic loop-exit marker. The original instructions remain untouched.

A POP_JUMP whose target is its successor still performs a truth test; it is rendered as `if expression: pass`. An unconditional forward skip after a call can retain the expression result in a synthesized local and omit the skipped instructions only when no external branch enters that block and a supported suffix demonstrably never consumes the retained stack value. Module frames and unsupported stack/control-flow shapes are excluded from that adaptation. Neutral forward jumps lose only unnecessary decompiler markers. No opcode, marshal, normalized bytecode, or original blob is changed.

Six gaps now recover. Original d2e42803.bin remains a parse failure: function compile has JUMP_IF_TRUE_OR_POP 132 at normalized 129, directly before LOAD_FAST file. Its two paths leave different callable/argument positions for CALL_FUNCTION 3 at 138. The native instruction has the same adjacent-target shape before normalization. Substituting a conventional `dfile or file` expression would change that evidence, so no guessed source is published. See recovered-client/REPORT.md and dump/script-decoder/source-gaps/REPORT.md for the exact stack trace and remaining limitation.

Exit status 0 now requires every input to produce grammar-checked source. report.json separates decompile from grammar and records fully_recovered, source_validated, failure_stage, error_type, opcode coverage, and unmapped opcode offsets. Per-file result.json checkpoints support resuming interrupted jobs.

## Evidence and input stages

The proven pipeline for original AA 5B denpk2 blobs is:

1. Undo the fixed-state EXPK RC4 layer.
2. Rotor decrypt with the exact key constructed in dump/redirect/redirect.py.
3. Consume exactly one complete zlib stream, recording any zero-only suffix padding.
4. XOR the first 128 decompressed bytes with 0x9A, then reverse the whole buffer.
5. Parse exactly one complete Python 2.7 marshal code object.
6. Normalize bytecode in every nested co_consts code object.
7. Decompile and check source grammar.

The EXPK stage was added only after a direct rotor probe failed and native evidence established the missing transform. FUN_00efc530 at Ghidra 0x00efc530 checks archive magic 0x4B505845 and calls FUN_0100176c before archive decompression or through FUN_00efb904 for memory readers. FUN_0100176c implements RC4 PRGA from a fixed 256-byte permutation at Ghidra 0x01ec5228. denpk2/src/npk.rs does not implement this global EXPK layer. Its per-entry flags describe other transforms.

On the original samples: raw AA 5B becomes 1D 04 after EXPK decoding, then 78 DA after rotor decoding. Direct rotor on AA 5B produces 6A 50 and fails zlib. The 35 complete zlib streams and independently parsed marshal objects validate the extra stage.

--input-stage auto recognizes the proven AA 5B entry form. --input-stage expk forces the archive layer. --input-stage nxs accepts bytes already returned by the native archive reader and starts at rotor; it does not apply the EXPK transform again. These modes concern content provenance, not the filename extension.

The historical rotor port lives in msw_rotor.py. It preserves signed 16-bit key conversion, C division semantics, shuffle order, byte-sized rotor positions, and carries. Each encrypt/decrypt call resets to the initial positions, matching redirect.py's use of decrypt rather than decryptmore. It requires no Python 2 installation. The original implementation and license are retained in references/rotormodule.c.

Historical source: https://raw.githubusercontent.com/python/cpython/v2.3.7/Modules/rotormodule.c
Opcode reference: https://raw.githubusercontent.com/python/cpython/v2.7.3/Include/opcode.h
Copyright 1994 by Lance Ellinghouse, Cathedral City, California Republic, United States of America. See references/rotormodule.c for the full permission notice and disclaimer.

The revival blob c58a65d3.bin has one zero byte after a complete zlib stream. The preserved loader calls zlib.decompress, which ignores bytes after the stream. Recovery permits zero-only suffix padding with a per-input warning. Truncated streams, nonzero suffixes, and concatenated zlib streams remain rejected; marshal still must consume exactly one complete object. Its separate decompiler failures were resolved in the seven-gap follow-up.

## Bytecode handling

The ARMv7 binary SHA-256 is 08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9. PyEval_EvalFrameEx is at Ghidra 0x0131f094; the other same-named function is a thunk. Dispatch table 0x0131f516 uses opcode-1. The interpreter fetches one byte below 0x5A and three bytes from 0x5A onward.

msw_opcode_map.json has 118 regular opcode entries and one explicit super-instruction. The combined 335 validated scripts exercise 100 regular mappings and the super-instruction. The mapping file is unchanged by the larger validation. Reserved or unknown opcodes fail with their code name and offset.

NeoX 0x94 at handler 0x0131fa14 pushes local 0 followed by const[arg]. It expands to LOAD_FAST 0 and LOAD_CONST arg. All absolute and relative jumps and co_lnotab addresses are relocated. Relocation iterates when a target grows beyond 16 bits and needs EXTENDED_ARG. Existing EXTENDED_ARG widths are retained. Non-jump argument bytes are preserved. The marshal writer patches only co_code and co_lnotab strings; all other original bytes, constants, interned references, flags, and stack sizes are preserved.

0x74 is a FOR_ITER variant with a STORE_FAST lookahead optimization. The following STORE_FAST remains a separate three-byte instruction in stored bytecode, so both can be normalized to the equivalent standard instruction sequence. Other native lookahead paths likewise optimize successive ordinary instructions without changing the stored instruction widths. They are not silently treated as packed instructions.

Corrections established while validating sample semantics:

| NeoX | CPython 2.7 | Evidence |
| --- | --- | --- |
| 0x79 | SETUP_LOOP, 120 | for-loop samples; shared PyFrame_BlockSetup handler |
| 0x83 | SETUP_EXCEPT, 121 | try/except KeyError in lib/game.py |
| 0x5F | LOAD_CLOSURE, 135 | pushes the cell pointer |
| 0x62 | LOAD_DEREF, 136 | calls PyCell_Get |
| 0x69 | JUMP_IF_FALSE_OR_POP, 111 | truth value 0 jumps without popping at 0x0132388e |
| 0x77 | JUMP_IF_TRUE_OR_POP, 112 | positive truth value jumps; false pops |
| 0x68 | SETUP_WITH, 143 | __exit__/__enter__ and PyFrame_BlockSetup; not a FOR_ITER handler |

The last short-circuit correction recovered the chained comparison in anim_control.UpdateAnim. The closure correction recovered equip_normal2's nested callback. This is why decompiler acceptance and source grammar alone are insufficient proof of a guessed map.

## Larger validation and fixes

The original 35 still pass. The new disjoint 300-script sample passed all stages after two conservative fixes. Initial recovery was 292/300: six files failed because (255, 0) line-table continuations may fall inside instructions; two codec modules failed because xdis 6.1.7 emitted malformed Unicode literals.

Line relocation now accumulates zero-line continuation entries until an actual line change. Actual line changes still require valid boundaries, and out-of-range line tables are rejected. Unchanged bytecode offsets keep the original line table byte-for-byte. CPython 2.7.3's assemble_lnotab in Python/compile.c emits these continuation pairs.

The decompiler-only UnicodeLiteral adapter uses a correctly escaped Python 2 Unicode representation, preserving every character. Normalized marshal data is unchanged. A regression checks the full 256-character codec table and its leading NUL/control characters against the original marshal constant.

Reports and manifests are in dump/script-decoder/coverage300. The larger sample has 6,041 code objects, 966,991 normalized instructions, and 571 occurrences of 0x94. Combined coverage is 100/118 regular mappings, plus 0x94. The sample includes 15 initializers, 46 scripts with generators, 54 with closure code objects, 109 with loops, 50 with exception handlers, 15 with finally, 8 with with-statements, and 109 with classes. Maximum nesting depth is five; one script has 828 code objects.

30 targeted checks pass, including the new line-table and Unicode regressions, independent stage reporting, resume integrity, output isolation, worker failures/timeouts, and CLI batch gates. Batch behavior was checked on two already validated script copies plus an intentionally corrupt fixture; the full archive was not decoded.

Observed: both validation sets pass, all sampled input hashes remain unchanged, no unmapped opcode or new super-instruction appeared, and recovered game code was never executed. The pipeline is ready for deliberate full-archive recovery with per-file failure recording and verified resume.

Unverified: real script occurrences of the remaining 18 regular mappings and decompiler behavior for code shapes outside the sample. EXTENDED_ARG is among those unobserved in real scripts but is covered by targeted width/relocation tests. Source grammar and literal-value checks do not establish behavioral equivalence of arbitrary game code.

Compiler reference: https://raw.githubusercontent.com/python/cpython/v2.7.3/Python/compile.c
