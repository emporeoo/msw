# P4: read-only audit of decompiled-source constant collections

Research and evidence audit only, 2026-10-19. I changed no production code, test, golden,
pin, script, decompiler, normalized `.pyc`, recovered `.py`, APK/OBB/NPK or historical
report. I started no server, database, emulator or client, and staged nothing. I read
recovered bytecode as data only (`tools/msw_marshal27.py`, cross-checked with `xdis`);
nothing recovered was imported or executed. Bulk results are in the session scratch
directory, outside the repository.

Labels: **CONFIRMED** means shown directly from bytecode, published text or library code.
**INFERRED** is reasoned. **UNKNOWN** is unresolved.

## 1. Baseline and coverage

- Branch `main`, HEAD `3b47b2a0936a527c448855bd562278973ee9361b` (7I-1 committed, as the
  previous research said). Nothing is staged.
- The working tree holds the uncommitted 7I-2 work (seven modified gateway files, plus
  untracked 7I-2 files) and `analysis/research/`.
- Tool and manifest hashes (sha256[:16]) were unchanged before and after:
  - `original_manifest.json` `c0d1be1c625be803`
  - `revival_manifest.json` `a5190023334c3bba`
  - `msw_decompiler.py` `56a5fd0ac6067ecf`
  - `msw_marshal27.py` `97f02cbe2ac74941`
- Decompiler stack: uncompyle6 3.9.3, xdis 6.1.7 (`.venv`).

| Corpus | Bytecode scanned | Published `.py` paired | Unavailable |
|---|---:|---:|---|
| Original archive | 11,485 `.pyc` | 11,484 | 1. `d2e42803` (`lib/py_compile.py`) has no published source (known gap) |
| Revival overlay | 988 | 988 | 0 |
| Active updater copies (`runtime-alignment/decoder_artifacts`, `analysis/*/private/active-source`) | 59 unique pairs (117 copies) | 59 | 0 |

| Collection sites (bytecode `BUILD_LIST`/`BUILD_SET` fed only by `LOAD_CONST/FAST/GLOBAL/NAME`) | Count |
|---|---:|
| Lists/sets checked against published text | 20,425 (original 16,719; revival 3,584; active 122) |
| **Confirmed mismatches** | **4,325** in **414 files** (original 3,722/386; revival 570/22; active 33/6), 393 unique module paths |
| Matching, including folded collections whose rendering happens to be correct | 16,071 (13,133 below the threshold; 2,938 folded with no constant or with index = value) |
| Ambiguous after automation, then resolved manually | 29: 2 were mismatches (counted above), 27 were correct text that my non-ASCII string normalizer could not equate |
| Unresolved | 0 |
| Tuple sites (`BUILD_TUPLE`) | 584,696, not textually compared (see §5) |

## 2. Method and controls

1. **Bytecode reconstruction.**
   - Walked every nested code object of each normalized Python 2.7 `.pyc`, handling
     `EXTENDED_ARG`.
   - For each `BUILD_LIST`/`BUILD_SET`/`BUILD_TUPLE` with N > 0, required the preceding N
     instructions to be `LOAD_CONST`/`LOAD_FAST`/`LOAD_GLOBAL`/`LOAD_NAME`. Code-object
     constants were excluded.
   - Recorded each element's const index and its value from `co_consts`, the containing
     code path, the offset and the following store target.
2. **Prediction.** I predicted a defect wherever the decompiler's collection folding
   applies: list or set, N ≥ 5, at least one constant whose index differs from its value
   (§4).
3. **Published comparison.**
   - Parsed every paired published `.py` with fissix's Python 2 grammar, exactly as the
     recovery pipeline validates source; nothing was executed.
   - Collected every list/set literal with its elements normalized.
   - A site counts as **mismatch** when the index-rendered sequence is present and the
     value sequence absent. It counts as **match** in the reverse case. Otherwise it is
     ambiguous and checked by hand.
   - This avoids line matching. Decompiled line numbers do not follow `co_lnotab`.
4. **Controls.**
   - 13,133 lists/sets below the threshold match, including the function-local
     `SummonerComponent.__init_component__` list `[10005, 10009]`, which has consts
     `[None, 10005, 10009]`.
   - No folded collection was a mismatch without being predicted. No predicted site
     matched.
   - **Independent loader:** `xdis.load_module` agrees with my reconstruction on 300/300
     randomly sampled predicted sites. Two differ only in UTF-8 versus Latin-1 display of
     identical byte strings.
   - **Raw marshal bytes:** the `equip_comp.py` constant tuple at offset 92 holds
     `69 01 … 69 06`.

## 3. The two known examples, reproduced (CONFIRMED)

| Module (stem) | Site | Published | Bytecode values |
|---|---|---|---|
| `both/data/data_components/equip_comp.py` (`94ae9f2d`) | module, offset 30, `SHOW_EQUIP_TYPE_LIST` | `[2, 3, 4, 5, 6, 7]` | `[1, 2, 3, 4, 5, 6]` |
| `gcore/systems/mod_system.py` (`51b65e1b`) | module, offset 49, `NEED_NOTIFY_MOD_NAME` | `[3 … 9]` | `['max_health','speed','atk_speed','shield','mgc_resist','phy_armor','atk_damage']` |
| same | module, offset 76, `HERO_NEED_NOTIFY_MOD_NAME` | `[10 … 16]` | `['max_mana','health_regen','mana_regen','strength','agility','intelligence','abt_power']` |
| `gcore/components/equip_comp.py` (`954f93ef`), control | `SummonerComponent.__init_component__`, offset 6 | `[10005, 10009]` | same (N = 2, not folded) |

**Correction to the earlier report §3.8:** it called the trigger "INFERRED: module-level".
That is wrong. The trigger is **collection size ≥ 5 in any scope**. There are 214
function-level mismatches. Example: `unit_notify.NotifyUpdateKuileiStatus` publishes
`[4, 5, 6, 7, 8, 9, 10, 11]` for `['run','idle','hit','flyhit','dizzy','die','magic3a_2','magic2a']`.
That report is left unchanged as a historical record.

## 4. Root cause and limits (CONFIRMED in library code)

- `uncompyle6/scanner.py` `bound_collection_from_tokens` folds a `BUILD_LIST`/`BUILD_SET`
  whose ≥ 5 operands are all `LOAD_CONST/FAST/GLOBAL/NAME` into `ADD_VALUE` tokens
  (`if count < 5: return None`). The Python 2 scanner calls it only for `BUILD_LIST` and
  `BUILD_SET` (`scanners/scanner2.py` ~l.324-343).
- `scanner2` gives a `LOAD_CONST` token `attr = oparg` (**the index**), with the value in
  `pattr`. Python 3 scanners store the value in `attr`.
- `semantics/n_actions.py` `n_const_list` prints `elem.attr` for const elements. Python 2
  constants therefore print as indices.
- Variable elements (`ADD_VALUE_VAR`) print `pattr` and stay correct. **Mixed lists keep
  their names and corrupt only the constants**: 15 sites. Example:
  `unit_visual.AddUpdateSoldier` publishes `…, 'anim_rate', 1]` for `…, 'anim_rate', 5]`.
- `tools/msw_decompiler.py` has no override for this path.
- **Limits:**
  - Tuples are never folded by `scanner2`. All-constant tuples are also compiled to a
    single tuple constant, rendered through the normal path. Tuple and dict literals are
    therefore outside this defect (CONFIRMED by code; not textually compared).
  - Lists and sets below 5 are unaffected.
  - Sizes of confirmed sites: 1,363 have 5-9 elements, 2,952 have 10-49, 10 have 50+.
  - A site whose index happens to equal its value renders correctly by accident.
- Other failure classes were not searched beyond this pattern (§9).

## 5. Inventory of material confirmed defects

Most mismatches are in rendering/tech caches (`game_data_res/TechCache*` ≈ 3,190), `lib/`
(221), `engine/`, UI and language tables. The table lists every site in a module that a
project phase reads or cites for gameplay, or that future scope will need. Hashes are the
manifest `py` sha256 prefixes; all published files were re-verified against the manifests
(§8).

| Module (stem) | Scope / symbol / offset | Published | Bytecode | Relevance |
|---|---|---|---|---|
| `gcore/systems/statistic_system.py` (7d99c710) | `CalcHeroScore` (and `_Card`) `l`, off 668 | `[18,19,20,21,1]` | `[1.4,1.6,1.8,2.0,2.2]` | 7G-1 results score |
| same | `punish`, off 1462 | `[31,32,33,34,28]` | `[0.2,0.4,0.6,0.8,1.0]` | 7G-1 results score |
| `both/data/data_components/equip_comp.py` (94ae9f2d) | `SHOW_EQUIP_TYPE_LIST` | `[2..7]` | `[1..6]` | EQ-1 (already corrected in the research report) |
| `gcore/events/attr_trigger.py` (4bf6b2f4) | `_ModUnitAttr_CdReduce` `slots`, off 15 | `[1,2,3,4,5]` | `['spl1','spl2','spl3','spl4','splp']` | 7K / EQ cooldown reduction |
| `gcore/systems/spell_system.py` (a5e7d797) | `GetRecommendUpSlot` defaults, off 27/123 | `[2,3,2,2,3]`, `[3,6,3,3,6]` | `[1,2,1,1,2]`, `[2,3,2,2,3]` | 7K/7M auto spell-upgrade |
| `both/data/data_components/query_interface_comp.py` (dbb66f70) | `GetUnitSpellIdList` `spell_names`, off 58 | `[2..8]` | `['atk1','spl1','spl2','spl3','spl4','splp','spells']` | resource/GM only |
| `gcore/systems/mod_system.py` (51b65e1b) | `NEED_NOTIFY_MOD_NAME`, `HERO_NEED_NOTIFY_MOD_NAME` | indices | attribute names | no consumer in client source |
| `gcore/systems/ai_system.py` (1c5f43ae) | `_GenRandomWayPoints` off 52/88; `_GetBestWayDict.default_way_list` off 140 | `[1..5]`, `[3,2,1,5,4]`, `[3,4,3,4,5]` | `[-15,0,15,-30,30]`, `[15,0,-15,30,-30]`, `[1,3,1,3,2]` | 7J/7M |
| `gcore/ai/ainodes/hero_nodes.py` (ea37b013) | `GetNearestMonsterList.MONSTER_ID_SET` (13) | `[1..13]` | `[2002,2005,2008,2014,5101,…,4014]` | 7L/7M |
| `gcore/systems/unit_system.py` (6832c884) | `_BaiguiGroupSetup.pos_list` | indices | coordinate tuples | not on current map path |
| `gvisual/visuals/unit_visual.py` (c4edaf55) | `AddUpdateSoldier` (mixed) | `…,'anim_rate',1]` | `…,'anim_rate',5]` | client visual only |
| `both/consts.py` (d52f40e4, base and **active** copy) | 13 incl. `FRIEND_SHARE_GOLD/EXP_RATIO_LIST`, `KILL_HERO_COMBO_*_GOLD_LIST`, `BASE_ATTR_LIST`, `CLIENT_SHOW_ATTR`, `HeroRecordKeys`, `EMOTE_LIST` | indices | e.g. gold ratio `[1.0,0.8,0.55,0.43,0.37]`, combo gold `[20,40,100,160,240,320,…]` | no consumer in recovered gcore |
| `both/consts3.py` (cce81169, base and active) | 9 channel/UI lists | indices | strings | none (`PACK_MOD`/`PACK_NOT_HERO_MOD` are tuples, unaffected) |
| `game_ui/dialog/game_over/*` (21938705, 6c506a03, 496a9be5, fa8687f1) | results UI slot/button/camera lists | indices | values | 7G-1 cited the modules only |
| `gcore/spells/*` | 15 sites in 12 files (`heimao`, `fenghuangnv`, `yinxingnvxia`, `mds_spl2`, …) | indices | values | **no** Captain America, Black Widow, Thor or Iron Man kit |
| `game_data/map_data/{practice4,5,6,newbie6,imba}/event.py` | one module list each | `[109,109,4,26,126]` | `[300,300,-1,0,8]` | not the 5v5 map |
| `both/player_info.py` (a07805cb) | `match_divider_tendency_winrate` ×3 | `[18,…]` etc. | `[0.5]*5` | 7A cites only, unused by server |
| `both/train_comp.py` (91cadba8) | `NEWBIE_ATTR_LIST` | `[2..11]` | attribute names | 6A cites only |

The full per-site list (module, code path, offset, published versus bytecode) is in the
scratch summary. It is not published because it reproduces proprietary literals.

## 6. Impact matrix

Method:

- Intersected affected modules with every phase's `source_hashes.json` and with all
  non-private `analysis/` and `server/` files that cite a stem.
- Checked every `extract*.py` for the affected *symbols*, not just the modules.
- Scanned all 20 production JSON data files for any length-≥5 array equal to either
  rendering of any confirmed site.
- Exactly one array matched: `economy_data.json` `salary.exp.val_per_sec = [3,4,5,6,7]`.
  It comes from a `MapSalaryProto` **tuple** constant, so it is a coincidence and **not
  affected**.

| Milestone / item | Class | Impact | Evidence |
|---|---|---|---|
| **7G-1 results `score` = 2.2** (`server/combat_gateway/match_end.py:74`, comment l.75; `tests/test_phase7g1_match_end.py:281`; `FINAL_REVIEW.md` N2; `live_proof.json`) | **1. CONFIRMED affected contract** | **Low** | See below |
| 7G-2 SCOPING l.817 ("2.2 result score … recheck when hero kills exist") | 2. Documentation only, same root | Low | Planning text; no separate code |
| Research REPORT §3.8 scope wording ("module-level") | 2. Documentation only | Low | Corrected in §3 here; the instances it cites are right |
| EQ-1 `SHOW_EQUIP_TYPE_LIST` | 4. Not affected (already resolved from bytecode) | — | Research REPORT §3.1, §3.8 |
| 7K: `_ModUnitAttr_CdReduce` slots, `GetRecommendUpSlot` | 3. Future exposure | Medium if ported from text | A 7K/EQ port of cooldown reduction or auto-upgrade would get indices in place of slot names/orders |
| 7J/7M/7L: `ai_system` waypoint offsets, `hero_nodes.MONSTER_ID_SET` | 3. Future exposure | Medium if ported from text | Same |
| 7C-6/7C-7 startup/pregame data (`PACK_MOD`, `PACK_NOT_HERO_MOD`) | 4. Not affected | — | Tuples; these phases also ran their own bytecode audits |
| 7F-1/7F-2/7G-2B/7H-1/7H-2/7I-1 extractors and data | 4. Not affected | — | No affected symbol read. Share ratios come from `ExpGoldShareProto`/`ExpKillWeightProto` data tuples, not `consts.py` lists. The 261 path uses `DUAL_NOTIFY_ATTR` (dict). Production JSON scan is clean. |
| 7I-2 (uncommitted) | 4. Not affected | — | `extract_structure_data.py` reads no affected module. Its `source_hashes.json` lists affected modules (`consts.py`, `unit_notify.py`, `unit_system.py`) only for other symbols. No 7I-2 file was opened for editing. |
| 6A/6C/7A hall and handoff | 4. Not affected | — | Cited modules only; no affected value used by `server/dev_gateway` |
| Inventory references (`revival-diff`, `runtime-alignment`, phase hash manifests) | 4. Not affected | — | Hash lists, not value dependencies |

**7G-1 score detail.**

- The published `punish = [31,32,33,34,28]` drives every zero-KDA score negative, onto
  `max(score, 2.2)`. That is the only reading under which "k=d=a=0 always floors to 2.2"
  holds.
- With the bytecode lists, the zero-KDA heroes of one faction score about **5.1-6.1
  (losing side) and 8.1-9.1 (winning side)**. That assumes neutral inputs: ctp, gj and
  prtc 0, equal levels, no flee, rolling factor 1. Those inputs are INFERRED.
- The defective-list dependence is CONFIRMED.
- The impact is low: the score is a results-screen and MVP value only. It is not persisted
  (Phase 8 boundary), and no client exception was observed with 2.2.
- **Not** declared invalid: 7G-1's surrender, game-over, teardown, hall return and
  re-queue contracts do not depend on it.

## 7. Proposed follow-ups (proposal only; none performed)

1. **R1 (tooling, separate authorized task):** a decompiler fix in `tools/msw_decompiler.py`.
   - Render `ADD_VALUE` from `pattr` for Python 2, or disable folding.
   - Add regressions for both known examples, one mixed list, and the < 5 control.
   - Republish affected sources only through the existing verified publish process, as a
     new versioned output. Do not overwrite the current `recovered-client/` evidence
     silently.
   - Owner decision: `recovered-client/` is master evidence under CLAUDE.md.
2. **R2 (interim rule, documentation):** until R1, any list/set literal of five or more
   elements taken from published `.py` must be checked against bytecode. Promote this
   audit's scanner to hash-locked tooling if the owner wants a reusable check.
3. **R3 (7G-1 score):** record N2 as an erratum.
   - Replace the hard-coded 2.2 with a source port of `CalcHeroScore`, using the bytecode
     lists, when results statistics are filled (kills/assists exist from 7H). The natural
     place is a small results-statistics item in **7N**, or a bounded 7G-1 erratum
     milestone if the owner prefers.
   - It needs an owner-approved, versioned replacement of the 7G-1 test assertion. Do not
     edit the accepted test.
4. **R4 (future milestones):** 7K, EQ-1/EQ-2, 7J, 7L and 7M implementers must take the
   §5 values from bytecode.

## 8. Change-control verification

- Recovered sources: all **24,945** published recovered files match their manifest
  sha256: 11,485 + 988 `.pyc` and 11,484 + 988 `.py`.
- Repository state:
  - Tracked-file diff hash unchanged (`git diff | sha256sum` equal before and after).
  - Zero staged files.
  - `git status` shows the same 13 entries.
  - Only this file was added.
- Tools and manifests unchanged (§1).
- **7I-2 tree.** During this audit, *untracked* 7I-2 evidence files changed:
  `live/device_integrity-attempt-3.json`, `live/observer_hashes*.json`, `private/live/attempt-4/*`,
  `private/client0/*` and `private/ui/*`.
  - This audit ran no device, server, database or 7I-2 tooling, and its writes went only
    to the session scratch directory.
  - The changes therefore come from a concurrent 7I-2 activity outside this audit. The
    owner should confirm that this was expected.
  - 7I-2 tracked production diffs are unchanged.

## 9. Not checked / unknown

- Tuple, dict and other literal forms were not compared textually. They are excluded by
  the decompiler code path (CONFIRMED by code reading only).
- Decompiler failure classes other than this collection pattern (for example the
  conditional-expression artefact noted in the earlier report) were not audited.
- Scratch or private decodes outside `analysis/*/private/active-source` and
  `runtime-alignment/decoder_artifacts` were not scanned. That includes the previous
  session's scratch `EquipProto` decode, whose rows are tuples.
- The exact 7G-1 score under real match inputs (ctp, gj, resource counters) is UNKNOWN,
  and dedicated-server behaviour is unavailable.
- Unaffected status for phases means no dependency was found on an affected symbol by the
  checks in §6. It does not certify every recovered value those phases used.

## Verdict

**MATERIAL ISSUES FOUND — BOUNDED REPAIRS RECOMMENDED**
