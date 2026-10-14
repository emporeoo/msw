# Phase 3: original versus revival overlay

Completed 2026-10-13, Asia/Kuala_Lumpur, in `D:\projects\superwar`. Analysis only. Recovered game code was read as text and hashed, never imported or executed. Recovered sources, bytecode, manifests and input blobs were not modified. No APK patching, server implementation or broad packet/protocol reconstruction was performed.

## Result

The strongest revival-related evidence is the removal of two internal-build restrictions in `game_ui/dialog/login/login_main.py`, exposing an existing direct local-game path. This does not establish online authentication bypass, a fake lobby, or a replacement backend. The normal account, discovery, entity initialization and matchmaking paths retain server-facing calls.

| Comparison status | Files |
| --- | ---: |
| Total overlay inputs | 988 |
| Identical source bodies | 7 |
| Modified source bodies | 960 |
| Revival-only virtual paths | 21 |
| Unable to compare / unresolved mappings | 0 |

There are 967 unique original-path matches. Every matched pair also has the same blob stem, but stem equality was checked only after virtual-path matching. All 21 remaining paths are absent from the complete original manifest. Original `lib/py_compile.py` is not an overlay input, so its preserved source gap affects none of these comparisons.

Identical means exact source-body text equality after excluding four verified decompiler header lines. Only `redirect.py` is also byte-identical as a complete published source. The other six have different embedded build filenames. Identical bodies do not establish bytecode or runtime equivalence.

The seven identical paths are `redirect.py`, `launcher_define.py`, `game_data/ResPathProto_sub_HeroModel.py`, `game_ui/dialog/hero_select/panel_team.py`, `game_ui/dialog/hero_select/rank_team.py`, `game_ui/dialog/battle/combat_chat.py`, and `game_ui/components/game_over_ui.py`.

## Mechanical change inventory

| Metric | Lines |
| --- | ---: |
| Added, including new files | 61,257 |
| Removed | 52,981 |
| Total changed source lines, additions + removals | 114,238 |
| Added in the 21 new files | 2,120 |
| Data/configuration category, additions + removals | 110,414 |
| Other categories, additions + removals | 3,824 |

These are reproducible text-edit counts, not counts of semantic changes. Generated constant renumbering and reordered data can amplify them. Git histogram is used for sources over 20,000 body lines. Other sources use `difflib.SequenceMatcher`, with popular-line suppression only for data/localization namespaces. Each file records its algorithm. Neither algorithm promises a minimal edit distance.

Each `.diff` uses the original recovered file's line coordinates, including the four header lines in its offsets but excluding them from the comparison. JSON regions give 1-based source starts and lengths; zero-length spans are insertion anchors. Source/body line counts, blob hashes, published source hashes, body hashes and full source paths are recorded per input.

## Mapping evidence and attribution limits

The confirmed marshal virtual filenames are normalized by converting backslashes to slashes and removing the build root through the final `/script/`. For example, original `.../script/full/script\game_ui\dialog\login\login_main.py` and overlay `.../script/full/script\game_ui\dialog\login\login_main.py` both map to `game_ui/dialog/login/login_main.py`. `redirect.py` has no build prefix. Original and overlay namespaces have no duplicate normalized virtual filenames. Source hashes are verified against the manifests before any comparison.

All 11,484 named original scripts carry global `gbform_android_gbform`, version `3.23.1293`, build paths. All 987 named overlay scripts carry Taiwan `twform_android_twform` paths, with embedded versions spanning `3.23.1277` through `3.23.1311`; both archives also contain `redirect.py`. This metadata demonstrates that the comparison is not against a matching Taiwan base build. It does not prove the files are untouched official patches or establish who made each edit. `build_info.py` also changes `gbform` to `twform` and SVN 397365 to 398944: [diff](diffs/79fb0092.diff).

Consequently, “modified” means changed relative to this supplied original, and “revival-only” means absent from this supplied original. Neither means proven authored by the revival creator. The offline restriction removals are high-signal functional changes; their authorship remains unproven. Most other changes form coherent feature or build-update groups.

## Categories

Primary categories help triage, not prove isolation. Per-file confidence and uncertainty are in [diff_summary.json](diff_summary.json). Several UI files have low-confidence “UI-only” labels because their complete server side effects were not ruled out. Files outside the inspected high-signal set are categorized primarily by namespace. Multiple roles are described in the detailed findings.

| Primary category | Modified | New | Identical |
| --- | ---: | ---: | ---: |
| Boot/startup | 2 | 0 | 2 |
| Login/authentication | 1 | 0 | 0 |
| Networking/transport | 1 | 0 | 0 |
| Session/account | 3 | 0 | 0 |
| Player/profile data | 1 | 1 | 0 |
| Lobby | 4 | 0 | 0 |
| Friends/social | 3 | 0 | 1 |
| Matchmaking | 1 | 0 | 0 |
| Battle/match setup | 10 | 3 | 2 |
| Gameplay | 39 | 15 | 0 |
| UI-only, provisional where uncertain | 25 | 2 | 1 |
| Data/configuration | 868 | 0 | 1 |
| Debugging/development | 1 | 0 | 0 |
| Unknown/other | 1 | 0 | 0 |

No overlay file warrants a primary server-selection category: `login_stage.py`, server-list parsing and URL constants are absent from the overlay. The offline change is categorized as login UI, with its practice/offline role documented explicitly. No uncertain file is asserted to bypass a server solely because of its category.

## Technique findings

| Investigation target | Evidence-backed conclusion |
| --- | --- |
| Skipped network calls | Direct login-screen local entry avoids the online login branch. The local-game function already existed; no general RPC-send removal was found in the high-signal diffs. |
| Hardcoded success / forced state | `connect_combat._ConnectSucc` adds `enter_hall_status = ENTERED` after an actual connection-success callback. It does not synthesize connection success. |
| Fake/default player data | Existing `StartLocalGame` supports no player, generates IDs and uses default fields. New cosmetic-preview helpers also use placeholder cards. Neither creates a substitute online PlayerAvatar. |
| Disabled connection checks / authentication bypass | Not found in the inspected login/gate/account paths. Online checks and error callbacks remain; central modules are absent from the overlay. |
| Replaced server addresses | No replacement gate/backend literal found in changed lines. The literal scan's only newly introduced URL is a survey URL in activity data. URL constants and discovery modules are absent from the overlay. Native/configuration endpoint changes remain outside this phase. |
| Local/offline substitution | Confirmed reuse of original local combat initialization, nonsync notification dispatch and local player defaults. |
| Forced UI transitions / direct lobby | No new direct lobby entry found. The GUI change initializes an empty hero-display list; the hall-scene change removes an audio stop event. |
| Direct battle entry | Login UI calls existing `StartLocalGame` after setting `is_offline_mode`, without taking the normal account/login branch. Static evidence only; playable runtime behavior was not tested. |
| Disabled error handling | No general removal found. Friend application now detects missing hall stubs and sends a diagnostic instead. Combat failure handlers remain. |
| Mocked RPC responses | Not found in high-signal diffs or new scripts. New Tianmu callbacks receive data through ordinary existing server/notification paths. |
| New helper/debug functions | Cosmetic loading/preview helpers, an iOS frame-interval helper and a guard against double-installing a time hook. `_msw_retained_867` is a recovery-generated local, not a revival debug API. |

Negative findings are scoped to the supplied source comparison and inspected paths. They do not rule out APK/native/configuration edits, runtime overrides, or other archives. [investigation_scan.json](investigation_scan.json) preserves heuristic candidates and literal-set differences; token hits alone are not behavior evidence.

## Readiness and Phase 4

Login, lobby and offline entry are understood sufficiently at the source-boundary level to begin a bounded communication investigation. They are not understood sufficiently to implement a compatible backend or claim the client can reach a working online lobby. In particular, the wire handshake, native transport behavior, avatar promotion sequence, required profile fields, SDK/session constraints and minimum post-login response set remain unresolved.

Start exactly at `game_hall/login_stage.py::ConnectGate`, [original 76eb299e.py:1070](../../recovered-client/original/py/76eb299e.py#L1070), and follow its `AsioUdpGateClient(..., proto='msgpack')` and `start_game(5, genv.login_gs_name)` calls to the first AccountAvatar creation/promotion. Treat HTTP server discovery as a prerequisite. Resolve that bounded login boundary before tracing lobby and matchmaking broadly. The complete prioritized list with current paths, hashes, function lines and open questions is [phase4_targets.json](phase4_targets.json).

## Artifacts and reproduction

- [file_mapping.json](file_mapping.json): all 988 inputs and mapping evidence.
- [diff_summary.json](diff_summary.json): line counts, edit regions, algorithms, categories and hashes.
- [diffs/](diffs/): 960 modified-file and 21 new-file unified diffs.
- [category_inventory.json](category_inventory.json): status counts by primary category.
- [high_signal_changes.md](high_signal_changes.md): ranked original/change/purpose/backend findings.
- [revival_only.md](revival_only.md) and [revival_only.json](revival_only.json): all 21 new scripts reviewed.
- [behavior_map.md](behavior_map.md): online and offline flow boundaries and confidence.
- [phase4_targets.json](phase4_targets.json): 15 prioritized module/function groups.
- [investigation_scan.json](investigation_scan.json): added/removed-line heuristics and URL literal differences.
- [input_fingerprints.json](input_fingerprints.json): input manifest SHA256 hashes.
- [validation.json](validation.json): source/input/bytecode integrity and diff reconstruction results.
- `build_diff.py`, `scan_and_targets.py`, `verify_analysis.py`: reproducible static analysis tooling.

~~~powershell
.\.venv\Scripts\python.exe analysis\revival-diff\build_diff.py
.\.venv\Scripts\python.exe analysis\revival-diff\scan_and_targets.py
.\.venv\Scripts\python.exe analysis\revival-diff\verify_analysis.py
~~~

Existing recovery, hashing and manifest tooling was inspected first. No source-diff tool existed in the project tooling. The new scripts use only text, JSON, hashes and Git diff; they do not deserialize or execute recovered game code. The first large-file comparison attempt was stopped because SequenceMatcher was slow on a 145,766-line resource table; the completed method uses Git histogram for those large inputs.

Validation checks all 12,473 input blobs, all 12,473 normalized `.pyc`, all 12,472 published `.py`, and both unchanged manifests against their recorded hashes. Every one of the 981 diffs and its JSON region edits reconstructs the exact corresponding overlay source body. This verifies mechanical correctness and input preservation, not semantic correctness of decompilation or runtime playability.

Files added by this phase are confined to `analysis/revival-diff/`. `HANDOFF.md` and `ROADMAP.md` are updated. Existing unrelated workspace changes were preserved. Phase 3 stops here.
