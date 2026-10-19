# P4 decompiler repair and verification

Date: 2026-10-19. Scope: the folded list/set constant defect from
[DECOMPILER_P4_AUDIT.md](DECOMPILER_P4_AUDIT.md). This was static tooling work only: no device, server, database,
Ghidra or gameplay suite was used, and no recovered code was executed.

**Verdict: REPAIRED AND VERIFIED — READY FOR OWNER REVIEW**

## 1. Starting state

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `b5602c1eb01203ac132fb60567591ca9cc67583b` ("Phase 7I-2") |
| Status at start | clean: no unstaged, staged or untracked entries |

**CONFIRMED:** 7I-2 is committed at `b5602c1`. HANDOFF.md still describes the 7I-2 candidate as
uncommitted. That is stale, but it is outside this task, and HANDOFF.md was not edited. No 7I-2 file
was touched.

## 2. Changed paths

Tracked:

| Path | Change | SHA-256 (working tree) |
|---|---|---|
| `tools/msw_decompiler.py` | +55 lines: `folded_constants()` and `RenderedConstant` | `35d67b69…26371f5` |
| `tools/msw_script_decoder.py` | 2 lines: the adapter is entered in `_decompile_payload` | `6225ae30…4328` |
| `tools/msw_p4_overlay.py` | new: overlay generation and corpus verifier | `b1a128e5…22ac` |
| `tools/test_msw_decompiler_folded.py` | new: 13 regression tests | `eeb2f690…e0ca` |
| `analysis/research/hero-training-equipment-feasibility/p4-repair/overlay_manifest.json` | new: value-free hash/provenance manifest | `aafdd9cb…73fc0` |
| this report | new | — |

Ignored, never tracked: `dump/script-decoder/p4-folded-constants-v1/` (45 MB). `git check-ignore`
matches `.gitignore:96 dump/`.

Two notes on the edited tool files:

- **7I-2 entry snapshot.** `analysis/phase7i2-structure-victory/entry.json` records the old hashes of
  `tools/msw_decompiler.py` (`56a5fd0a…`) and `tools/msw_script_decoder.py` (`0fc004fa…`) under
  `tracked_hashes`. CONFIRMED: only `preflight.py` writes that field, and nothing reads it. No `run_tests.py`,
  `scope_freeze_v2.json` or 7H-2 `baseline.json` protects any `tools/` path. The snapshot is a historical
  record and was not edited.
- **Decoder fingerprint.** `msw_batch.fingerprint()` hashes the decompiler files, so it changes from the
  earlier value to `41b99a6f…7d9e`. Earlier recovery checkpoints therefore no longer count as cached
  successes for new `msw_batch` runs. That is intended: new runs use the repaired decompiler.

## 3. Root cause (re-verified against the installed uncompyle6 3.9.3)

1. `Scanner2` folds any `BUILD_LIST`/`BUILD_SET` with 5 or more operands, all of them
   `LOAD_CONST`/`LOAD_FAST`/`LOAD_GLOBAL`/`LOAD_NAME`. The fold is in
   `scanner.py:bound_collection_from_tokens`, with `if count < 5: return None`. Each operand becomes an
   `ADD_VALUE` or `ADD_VALUE_VAR` token that copies `attr` and `pattr`.
2. For Python 2, `LOAD_CONST.attr` is the **co_consts index**, and `pattr` is the value.
3. The new tokens have `optype=None`. As a result, `n_actions.py:n_const_list` prints `repr(elem.attr)`, the
   index, for every constant. `ADD_VALUE_VAR` prints `pattr`, so variable names come out correctly.
4. `n_const_list` is the only consumer of `ADD_VALUE`. `n_dict` and the code at line 767 delegate to it.
   `make_function36` handles Python 3.6+ only.

This trigger is size-based, in any scope. Tuples, dicts and shorter lists are not folded, so this defect
cannot reach them. That does not certify them correct in general.

## 4. Alternatives and the fix chosen

| Option | Result |
|---|---|
| A: global text/regex substitution of indices | Rejected by the brief. Unsafe: an index can coincide with a real value. |
| B: disable Python 2 folding (`bound_collection_from_tokens → None`) | Correct values, but it re-flows layout and is slower. On the largest affected data module (`38804398`), 6,210 differing lines against the chosen fix and 2.5 s against 1.2 s. On `51b65e1b`, a 2-line count change. It would turn the 2,938 already-correct folded renderings into layout diffs. |
| **C (chosen): render folded constants through the walker's own `n_LOAD_CONST`** | Only element text changes. Separators, wrapping and line-start logic stay in uncompyle6. |

How the fix works (`tools/msw_decompiler.py:folded_constants`):

- A context manager patches `SourceWalker.n_const_list` with `unittest.mock.patch.object` and restores it
  on exit.
- For a Python 2 walker (`version < (3, 0)`) and a LIST/SET node, each `ADD_VALUE` token's text is
  rendered by calling the active `n_LOAD_CONST` into a temporary buffer. That active renderer includes the
  project's existing `UnicodeLiteral` handling. The original output stream and pending-newline state are
  restored afterwards.
- The rendered text is wrapped in `RenderedConstant`, whose `repr` and `str` are that text. The unmodified
  library `n_const_list` then lays the collection out as before.

Why it is safe:

- **Version gate:** it raises `RuntimeError` unless `importlib.metadata.version('uncompyle6') == '3.9.3'`.
  `tools/requirements-script-decoder.txt` pins that version. Python 3 walkers and dict nodes pass through
  unchanged.
- **Strict:** it raises if a folded Python 2 constant's `attr` is not an `int` index, so it never guesses.
- **Idempotent:** tokens that already carry a `RenderedConstant` are skipped, and nested entry is tested.
- **Covers both paths.** `decompile_payload` tries the unadapted path first and the `adaptations()` path
  second. The fix is entered in `_decompile_payload` for both, and both are tested.
- **Untouched:** global packages, normalized bytecode, `validate_source`, the grammar and all other
  adapters.

## 5. Before and after (no bulk proprietary source)

| Site | Bytecode | Published (old) | Repaired |
|---|---|---|---|
| `equip_comp.py` `SHOW_EQUIP_TYPE_LIST` (`94ae9f2d`) | `[1..6]` | `[2, 3, 4, 5, 6, 7]` | `[1, 2, 3, 4, 5, 6]` |
| `mod_system.py` `HERO_NEED_NOTIFY_MOD_NAME` (`51b65e1b`) | 7 attribute-name strings | `[10, 11, 12, 13, 14, 15, 16]` | the 7 strings (checked equal to bytecode by test) |
| `mod_system.py` `NEED_NOTIFY_MOD_NAME` | attribute-name strings | indices | strings (checked equal to bytecode by test) |
| synthetic `[7, -3, 2.5, 'abc', u'é中', b'q\'"\\\xff\x00\n']` | — | `[1, 2, 3, 4, 5, 6]` | exact values; element text identical to the unfolded rendering |
| synthetic mixed `[7, x, 'abc', y, -3]` | — | `[1, x, 4, y, 2]` | `[7, x, 'abc', y, -3]` |

## 6. Tests

New file: `tools/test_msw_decompiler_folded.py`, with 13 tests.

- **Synthetic Python 2.7 bytecode.** Built with the existing `assemble` helper and a local marshal writer
  that supports float, unicode and bytes. It covers:
  - a 6-element list of mixed types with non-sequential values, negatives, floats, str, unicode
    (non-ASCII), and bytes with quotes, a backslash, `\xff`, NUL and a newline;
  - a 5-element folded set;
  - a mixed `LOAD_CONST` + `LOAD_NAME` list, where names stay names;
  - a function-local `LOAD_FAST`/`LOAD_GLOBAL` mixed list, and a nested code object returning a folded set;
  - controls: a 4-element list, `[10005, 10009]`, a 5-element `BUILD_TUPLE`, a `BUILD_MAP` dict, and a
    5-element folded list whose index equals its value;
  - ASCII-only output, and folded element text equal to unfolded text;
  - the old renderer, the same pipeline with the adapter replaced by `nullcontext`, printing exactly the
    audit's index rendering;
  - controls rendered byte-identically by the old and new renderers;
  - patch scoping, nested idempotence, refusal of other uncompyle6 versions, and the adapted fallback path.
- **Hash-gated recovered `.pyc` read as data** (`94ae9f2d`, `51b65e1b`). The `.pyc` SHA-256 must equal
  the manifest value. Expected values come from bytecode operands; no source is copied. The repaired
  output must equal the operand values, and the old output must equal the co_consts indices.
- **Verifier checks** (`msw_p4_overlay`):
  - the masked-skeleton check rejects a renamed variable or a list↔tuple change;
  - the comparator reads UTF-8 byte strings rendered as characters, and it classifies index rendering.

The existing `tools/test_msw_decompiler.py` and the other `tools/test_msw*.py` files are unmodified.

Closure command, run once after the last tool change:
`.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tools -p "test_msw*.py" -v`

Result: **Ran 67 tests: OK.** 67 ok, 0 failures, 0 errors, 0 skips, 0 expected or unexpected failures.

| File | Tests |
|---|---|
| `test_msw_batch` | 11 |
| `test_msw_decompiler` | 14 |
| `test_msw_decompiler_folded` | 13 (new) |
| `test_msw_script_decoder` | 29 |

The first, focused run of the 11 decompiler tests failed 5 times and errored once. Every one of these was
a defect in the fixtures' own expectations: py2 bytes render as `b'…'`, negatives parse as `UnaryOp`, and
the index-equals-value control was miswired. They were fixed in the test, not in the adapter.

Not run, and not relevant to a tools-only change: the gameplay full suite (`analysis/<phase>/run_tests.py`),
native probes and live-client runs.

## 7. Corpus verification

Method:

- `python tools/msw_p4_overlay.py run --out dump/script-decoder/p4-folded-constants-v1`
- `python tools/msw_p4_overlay.py summarize --out … --manifest …/p4-repair/overlay_manifest.json`

How it works:

- **Inventory.** It builds 12,532 sources: 11,485 original, 988 revival and 59 distinct active pairs,
  deduplicated by the `(pyc, py)` hash pair.
- **Selection.** It selects every source with a `.py` that contains at least one `BUILD_LIST`/`BUILD_SET`
  fed only by plain loads: 1,691 files. No other source can contain this defect.
- **Integrity first.** For each file it checks the `.pyc` and the published `.py` against the recovered
  manifest hashes. Active pairs use their recorded hashes.
- **Independent operands.** It reads bytecode operands with the project's own `Marshal27` reader, not xdis,
  which the decompiler uses.
- **Regeneration.** It regenerates source with the real `decompile_payload` plus `validate_source`. For files
  with folded sites, it also regenerates with the adapter disabled.
- **Comparison.** It parses (never executes) the published and regenerated text with the fissix Python 2
  grammar. Every list/set literal is compared with the operands, with multiplicity checking.
- **Structural check.** With literal elements masked, published and regenerated text must be token-for-token
  identical. The literal runs between skeleton tokens are then compared one by one.
- **Workers.** These run in chunked subprocesses with a 1,800 s timeout. The summary streams one file at a
  time.

Results: all 1,691 files were verified with 0 timeouts, 0 decompile failures, 0 integrity failures and 0
errors. All rows carry decoder fingerprint `41b99a6f…`.

| | original | revival | active | total |
|---|---:|---:|---:|---:|
| Sources in inventory | 11,485 | 988 | 59 | 12,532 |
| Files with list/set sites, regenerated | 1,591 | 80 | 20 | 1,691 |
| List/set sites compared | 16,717 | 3,584 | 122 | **20,423** |
| Folded sites (≥5 plain loads, ≥1 constant) | 3,724 | 571 | 34 | 4,329 |
| **Defective in published text** (folded, indices ≠ values) | 3,722 | 570 | 33 | **4,325** |
| …of which the count-based comparator also flags | 3,720 | 570 | 33 | 4,323 |
| Published sites matching bytecode (controls) | 12,997 | 3,014 | 89 | 16,100 |
| **Repaired sites matching bytecode** | 16,717 | 3,584 | 122 | **20,423 (100%)** |
| Remaining P4-class mismatches | 0 | 0 | 0 | **0** |
| Old renderer reproduces the published file | 1,591 | 80 | 20 | 1,691 (100%) |
| Files changed, so overlay files written | 386 | 22 | 6 | **414** |
| Unexpected structural (non-literal) differences | 0 | 0 | 0 | **0** |
| Changed literal runs / runs expected from defective sites | 3,725 | 571 | 34 | 4,330 / 4,330 |

Notes on the table:

- **Normalization.** "Reproduces" compares text after removing only CRLF publication line endings and the
  `# Decompiled from: Python …` header line. That header records the host interpreter: 3.13.0 when
  published, 3.13.16 now. Nothing else is normalized.
- **The 2 sites the count-based comparator misses** are in `822a9a03` (module level) and `a5e7d797`
  (`SpellSystem.GetRecommendUpSlot`). In both, the old index rendering coincides with another correct
  literal in the same file, so a multiplicity count cannot flag them. The audit settled them by hand. Here
  they are confirmed structurally:
  - the old renderer reproduces the published text exactly;
  - it always prints indices for folded constants;
  - their indices differ from their values;
  - after repair they match the bytecode.
- **The 5 "unexpected regions"** reported by the first-pass diff were all in those two files (`822a9a03`
  and `645e5b04`). They came from diff alignment: corrected values coincide with a neighbouring list's old
  indices, so the matcher shifted a `]` or a name into the changed region. The linear masked-skeleton check
  shows the structure is identical, and every changed run is an element run.
- **The 4,330 changed runs** match the 4,325 defective sites exactly, file by file. Four mixed lists are
  split into several runs by their variable names.
- **Controls:** 16,100 already-correct published sites, including 13,133 under the size threshold and the
  folded variable-only or index-equals-value lists. All are still correct, and all 1,277 unchanged files are
  byte-identical to their masters after normalization.

**Erratum to the P4 audit.** Its "20,425 eligible sites" is 20,423. The audit's own per-file results also
total 20,423, and they agree with this run for each of the 1,691 files. The 2 hand-resolved sites were
counted twice: once among the 4,325 mismatches and again among the 29 ambiguous cases. The audit's other
counts stand: 4,325 bad sites in 414 files; 16,071 correct controls (13,133 + 2,938); and 27 comparator-only
non-ASCII ambiguities. The latter disappear with this run's UTF-8 byte-string comparator. The audit file
was not edited.

Not covered:

- `lib/py_compile.py` (`d2e42803`): no published source, and it remains undecompilable for a known,
  separate reason.
- Active pairs without list/set sites (39 of 59): unaffected by construction.
- Decoded copies outside the folders the audit listed.

## 8. Integrity (end of task)

- **Recovered files:** all 24,952 hash-recorded files match. That is every `py` and `pyc` in
  `original_manifest.json` and `revival_manifest.json`, plus the active `result.json` records. The
  manifests, `recovered-client/REPORT.md` and all other `tools/` files hash the same as before the task.
- **Nothing written to protected paths:** no write to `recovered-client/`, its manifests, the APK, OBB,
  NPK or extracted masters. `msw_p4_overlay.run` refuses an output under `recovered-client/` or any path
  `git check-ignore` does not ignore.
- **Tracked files:** `git diff` shows no change under `server/`, `analysis/`, `HANDOFF.md`, `ROADMAP.md` or
  `CLAUDE.md`. That covers the 7G-1 score code and test, the goldens, pins and 7I-2 artifacts.
- **Final `git status --short --untracked-files=all`:**
  ```
   M tools/msw_decompiler.py
   M tools/msw_script_decoder.py
  ?? analysis/research/hero-training-equipment-feasibility/p4-repair/overlay_manifest.json
  ?? tools/msw_p4_overlay.py
  ?? tools/test_msw_decompiler_folded.py
  ```
  This report is added after that snapshot. **Nothing is staged, committed or pushed.**

## 9. Corrected-source overlay

| Item | Value |
|---|---|
| Location (ignored) | `dump/script-decoder/p4-folded-constants-v1/` |
| Version | `p4-folded-constants-v1`; decoder fingerprint `41b99a6fdf01ed64c35c9c9d5fead0a52b0959f012e32aaa423f2b6907fc7d9e` |
| Content | 414 differential sources, mirroring the published relative paths (`original/py/<blob>.py`, `revival/py/<blob>.py`, `active/<stem>-<pycsha12>.py`); CRLF, like the masters |
| Private records | `results/<corpus>/<id>.json` (per file, with per-site operand values); `site_values.jsonl` (sha `4296ba8d…`); `manifest.json` (sha `677926a2…`); `inventory.json` (sha `338b2f01…`) |
| Public record | `p4-repair/overlay_manifest.json`, which holds totals and one row per changed file: blob id, virtual path, `.pyc`, published and overlay SHA-256, and site counts. It holds **no values or source text.** |
| Regenerate | `.\.venv\Scripts\python.exe -X utf8 tools\msw_p4_overlay.py run --out dump\script-decoder\p4-folded-constants-v1`, then `… summarize --out dump\script-decoder\p4-folded-constants-v1 --manifest analysis\research\hero-training-equipment-feasibility\p4-repair\overlay_manifest.json`. `run` resumes and skips results with the current fingerprint. |

Lookup procedure for future sessions:

1. Find the module by `virtual` path or blob `id` in `p4-repair/overlay_manifest.json`.
2. If the file is listed with an `overlay`, check `sha256(dump/script-decoder/p4-folded-constants-v1/<overlay>)`
   equals `overlay_sha256`, then read that copy instead of `recovered-client/<corpus>/py/<id>.py`. If the
   overlay is missing (it is local-only), regenerate it with the command above, or read the bytecode.
3. If the module is not listed, its published master is unaffected by this defect class. Either it has no
   folded list/set, or regeneration produced identical text.

The search order of `recovered-client/` and the paths used by accepted tests are unchanged.

**Blocked by design (owner decision):** republishing corrected masters into `recovered-client/` and
updating its manifests. The overlay is complete and usable without it.

## 10. Impact and forward rule

- **7G-1 `CalcHeroScore`.**
  - The repaired `statistic_system.py` (`7d99c710`) now renders all 9 of its list sites as the bytecode
    values, including the 4 defective folded lists.
  - The audit's assessment stands. The accepted 2.2 floor depends on the misprinted penalty list, and the
    real lists give different scores. Impact is low: it affects only the results-screen score, not gameplay
    or persistence.
  - The code (`server/combat_gateway/match_end.py:74`), the accepted test (`test_phase7g1_match_end.py:281`)
    and the goldens are **unchanged**. This remains a later bounded, versioned gameplay erratum, suggested for
    7N, that needs owner authorization.
- **No new dependency found.** This task only regenerated tooling output; it did not revisit gameplay
  extractors. The audit's dependency scan stands: 7C-6/7C-7, 7F, 7G-2B, 7H-1/7H-2, 7I-1 and 7I-2 do not
  read affected values. Earlier gameplay phases are **not** re-certified wholesale. P4 checked only
  dependencies on this one defect pattern.
- **Forward rule** for 7J, EQ-1/EQ-2, 7K, 7L, 7M and later:
  - take any list/set expression with 5 or more elements from the verified overlay (through the lookup
    above) or from raw bytecode;
  - do not treat old published text as authoritative for those expressions;
  - other expression kinds are not covered by this repair.
- **Out of scope and untouched:** the 7I-2 F3 default-immunity gate, and the message-255 argument issue.

## 11. Limitations and review notes

- **No upstream fix.** The fix is a project-local adapter tied to uncompyle6 3.9.3. Any upgrade must
  re-verify it; the adapter refuses other versions.
- **Overlay is machine-local.** It sits in ignored `dump/`; other machines must regenerate it, which is a
  long-running job. The public manifest's hashes let them verify the result.
- **Comparator limits.** The comparator recognizes number, string, bool/None and tuple literals and
  `float('inf'/'nan')`. It reports anything else as unexplained, and none remained. Uncertain cases are
  covered by both the structural defective count and the masked-skeleton check.
- **Memory.** The first summarize pass used `difflib` with `autojunk=False` on very large token lists. The
  harness stopped it during memory pressure. The final pass replaced this with a linear check (about 23 MB
  peak on the largest file) and streams per-site values. The first-pass per-file results were reused, and
  every file was re-checked from hash-verified stored text.
- **Suggested independent review:**
  - spot-check a few overlay files against `xdis` disassembly;
  - confirm the adapter's `version < (3, 0)` gate against any future Python 3 corpus use;
  - decide whether to republish corrected masters as a new versioned `recovered-client` revision.

**Verdict: REPAIRED AND VERIFIED — READY FOR OWNER REVIEW**
