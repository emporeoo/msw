# Phase 7G-2A review package

Independent adversarial review entry points. Read `REPORT.md` first; the scope is
[SCOPING](../phase7g2-scheduler-economy/SCOPING.md).

## 1. What to review

1. **One clock.** Is there exactly one `FrameLoop` per match, and can any session still
   advance simulation? (`match_runtime.py`, `gameplay_start.py`)
2. **Exactly-once frames.** Two drivers, concurrent drivers, stale timestamps.
3. **Order.** Does the journal reproduce the accepted per-session byte order, including
   the 235 position and the end-of-update match-end drain?
4. **Locks.** No socket I/O under the paired or match lock; no inverse nesting; no
   callback that waits on a departed hall loop.
5. **Behaviour preservation.** The sealed pre-change traces and the accepted suite.
6. **The supersession.** Is the `test_peer_layers` change the smallest possible one, is
   the original preserved and hashed, and did the hash-chain update touch only what it had
   to? (`REPORT.md` §9, `test_supersession.json`, `historical/`.)
7. **Immutability.** Does `test_generated_frame_bytes_cannot_change_after_a_position_update`
   actually prove a generated frame cannot be rewritten?

## 2. Code map

| Concern | Where |
|---|---|
| Match clock, phases, lag lump, monotonic no-op | `server/combat_gateway/match_runtime.py` `advance_to`, `_lump`, `_frame`, `_accumulate`, `_phases` |
| Lanes (intro/movement/fountain) | `match_runtime._lanes`, `_layer_frames`, `_hero_rows` |
| Journal and cursors | `match_runtime._append`, `_copy_*`, `drain` |
| Session side | `gameplay_start.start_loop`, `update`, `receive`, `close` |
| Creation points | `static_world.init_combat`, `paired_match.bind_combat` |
| Send isolation | `paired_match.flush` (S1), `gateway.report_match_end` (S5), `gameplay_start.receive` (S6) |
| Lane teardown | `paired_match.disconnect_gateway`, `combat_damage.close`, `gameplay_start.close` |

## 3. Reproduction

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start

# Pre-change baseline is sealed; do not regenerate it.
.\.venv\Scripts\python.exe analysis/phase7g2a-match-runtime/golden_replay.py `
    --out analysis/phase7g2a-match-runtime/checkpoints/postchange/traces.json --label postchange
.\.venv\Scripts\python.exe analysis/phase7g2a-match-runtime/compare_golden.py

.\.venv\Scripts\python.exe analysis/phase7g2a-match-runtime/run_tests.py review
.\.venv\Scripts\python.exe analysis/phase7g2a-match-runtime/secret_audit.py

.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

`run_tests.py` refuses to run if any preserved or implementation hash moved, so a stale
record cannot masquerade as a pass.

## 4. Evidence files

| File | Contents |
|---|---|
| `checkpoints/prechange/` | immutable pre-change traces + provenance manifest |
| `checkpoints/postchange/traces.json` | post-migration traces |
| `golden_comparison.json` | per-scenario verdict, hashes, zero differences |
| `tests-review.json` | full suite record |
| `preserved_hashes.json` | accepted tests, accepted evidence, scoping, sealed baseline |
| `implementation_hashes.json` | production, new tests, tools |
| `changed_files.json` | exact working-tree delta |
| `test_supersession.json` | owner authorization, exact diff, original/current hashes, every changed manifest value |
| `historical/` | pre-7G-2A test bytes, pre-change manifest bytes, original hashes, manifest update log |
| `db_integrity.json`, `secret_audit.json` | environment and secret audit |
| `unresolved.md` | CONFIRMED / INFERRED / UNKNOWN and carried gates |

## 5. Review questions

1. Can any path still run `Movement.update`, `CombatDamage.advance`,
   `BuildingEntities.advance`, `MatchEnd.advance` or the 235 outside the runtime lock?
2. Is the lag lump applied to exactly the systems the scope names, and is one 235 after
   a stall preserved? Is the 5-frame replay bound still `FrameLoop`'s?
3. Does `drain` ever hand `RECIPIENT` output to another unit, or `FACTION` output to
   another faction?
4. Is `match_end_cursor` still consistent for `gateway.shutdown_ended_match`, so no
   notification is sent twice or lost?
5. After `close()`, can a stale cursor read or mutate match state?
6. Does the S5 change still complete the R1 teardown exactly once when a peer's hall loop
   is gone?
7. Is the `test_peer_layers` premise genuinely unsatisfiable under one match clock?
8. Did anything implement 7G-2B (salary, EXP, regen, level-up, spell points)? It must not
   have.
9. Does `preserved_hashes.json` still record the *original* hashes for the eight superseded
   paths, and does the runner reject any other drift?

## 6. Independent review (Opus, 2026-10-18)

Done: [FINAL_REVIEW](FINAL_REVIEW.md) (Part I frozen pre-repair; Part II repair
addendum). Reviewer probes are in `review/` (`probe_*.py <root>`; results in
`review/probe_results_*.txt`). Note: §3 regenerates `checkpoints/postchange/traces.json`
in place; to keep that record intact, write reruns to another path.

## 7. Closure (Opus, 2026-10-18)

[FINAL_REVIEW](FINAL_REVIEW.md) Part III records the closure gates. Test records:
`review/tests_deepseek_pre_opus.json` (DeepSeek, pre-review), `tests-opus-review-pre.json`
(Opus, unrepaired code), `tests-opus-review-post.json` and the canonical `tests.json`
(post-repair). Commit path list: `review/commit_paths.txt`.
