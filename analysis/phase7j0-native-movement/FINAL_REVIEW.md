# Phase 7J-0 independent Opus review

2026-10-20. Independent review of the Sol completion candidate against
`OWNER_DECISIONS_ADDENDUM_v2.md`. This is source reconstruction with the matched client
ARM64 library as a stand-in. It is **not** proof of original dedicated-server parity.

**Verdict: ACCEPTED — READY FOR OWNER FINAL ACCEPTANCE.** No production, test, pin,
golden or frozen-file change was made or needed. The review added only the evidence files
listed at the end.

## 1. Scope conformance

| v2 requirement | Finding |
|---|---|
| Only `combat_damage.py` / `match_runtime.py` superseded; `ai_movement.py` new | **CONFIRMED.** `git diff` touches exactly those two plus HANDOFF/ROADMAP; the only new server file is `ai_movement.py`. The original hashes `46e668…`/`a9b7a5…` equal HEAD `e4279e4` blobs with the CRLF checkout filter. The current bytes `3cb935…`/`43cde2…`/`185017…` equal pins v7 and v9. The `entry.json` production plus protected sets cover all 150 tracked `server/` py/json files. |
| No automatic start | **CONFIRMED.** No production caller of `create_target`, `grant_visibility` or `move_path` exists (grep). Only `live_driver_movement.py`, `replay_movement.py` and the phase tests call them. Probe: 59 frames of a normal match produce no mover, no 143 and no opcode 6. |
| Server-owned, fixture-only entitlement, no unconditional broadcast | **CONFIRMED.** `_unit` admits only `combat.target`, a live, layer-0 4039 in `mapper_units`. The grant requires a living, human, opposing hero in the same match. It emits one faction-scoped 143, and duplicate grants emit nothing. Movement goes only to `FACTION(unit)` and the entitled factions. No `ALL` scope, neutral record or client-reachable entry point exists. Human lanes and movement are unchanged. |
| AOI-enter precedes refresh; control precedes movement | **CONFIRMED.** The runtime copies pending combat events (245, then 143) in `_ai_movement` before journaling opcode 6. Entering factions are excluded from `_emit` and receive `[4,…,1]` then the current WALK/STOP. |

## 2. Native movement replay (independently rerun)

I reviewed `replay_movement.py`. It drives production `AIMovement` only from the oracle's
start position, per-frame `dt` and command events. Every frame, it compares
`<4f` x/y/z/o bit patterns, presence, faction-2 own WALK/STOP packed rows and the raw
float32 source-used fields. The production code reads no recorded output.

The oracle hash `4cb8d21a…` is unchanged since Stage A pins v1. The rerun is
`movement-production-opus-review-1.json`: **11/11 cases exact, 34 own records,
zero errors** (C1–C10 including C8 near and far).

The 33 ms global substeps, the 22/30 per-substep step, the trim/turn transitions,
`int(100*x)` packing, GUID identity and per-faction order all come from the
production code under that exact comparison.

The comparison covers trajectories and own records only. Full C8 observer-stream and sight
parity is not claimed, consistent with v2.

## 3. Lifecycle (tests plus independent probe)

I reviewed the 12 phase tests. My probe `opus_review_probe.py` → `opus-review-probe-1.json`
(passed) independently confirmed the following:

- invalid guid/observer and same-faction/AI observer grants are refused;
- a duplicate grant gives a single 143;
- the entry packet is `[4,1]` for faction 1 and `[1]` for faction 2;
- a path replacement while moving emits one new WALK;
- stop, then a second stop, emits nothing more;
- death mid-walk removes the mover immediately, with zero later opcode 6, and later
  `move_path`/`stop`/`grant` are refused;
- cross-match isolation: match B receives 0 packets and has no mover;
- a split session-cursor drain equals the full drain (`[1,1,1,2]`);
- runtime teardown leaves 0 movers, and a closed runtime refuses drains.

On OVER, `MatchRuntime._frame` returns before `_ai_movement`, and `step` and the commands
also refuse when `game_over` is set. The only `mapper_units` removal sites are the three
death paths, each paired with `ai_movement.remove`. The later `pending_delete` runs after
those, and `step()` re-checks `_unit` anyway.

## 4. Original-client evidence (attempt 5)

| Claim | Independent check |
|---|---|
| Artifact hashes | The video `8b15a4c7…`, `runtime-final.txt` `d320204d…` and `server-movement.jsonl` `41177290…` hashes match the acceptance record. |
| Video | ffprobe gives 1600x900, 600 frames, 19.975878 s. In frames I extracted, the red 4039 is idle to 1.8 s, then walks up (+z), left (−x) and down (−z), matching the planned three segments. It is idle from about 5.5 s through the hold. The camera stays on the stationary hero. |
| 32 positions / 3.401 s / segments | I recomputed these from the raw log (single epoch): 1360 samples, 32 moving, 32 distinct, a 3.401 s span and 8/12/12 per segment. All moving samples are `run`, all 736 later samples are `idle`, and all 592 earlier samples are `idle`. The final position is 0.66031 from (−472,−370); the server endpoint is 0.65263 away. |
| Receiver | The receive sequence is 245 → 143 → 6×5, with matching ENTER/DONE and five original `HandleAIMovement` completions. The delivered rows equal the server trace rows. All 29 engine "ERROR" banner lines come from before fixture creation (latest 17:42:00 vs 17:42:16). There are none after it. |
| Server-driven | `client_observer.py` (hash `b99949…` matches the observer record) is a pass-through: it decodes, logs, then calls the original receiver and `HandleAIMovement`. It sends nothing. The UI helpers issue only `adb input tap`. `record_move.py` issues no input. It writes the MOVE trigger once, and the driver issues the single `move_path`. |

## 5. Attempts and the trace-clock erratum

Attempts 1–4 have no `MOVE` or `command.json`, so no path command was issued in them,
consistent with the report. The final evidence comes only from attempt 5.

The erratum checks out. The hook logs the pre-advance `CombatDamage.tick`. The first trace
row is `tick 16000` (creation). The command's `tick` is 78533. The next row is
`78533+67 = 78600`, the first moving frame, and STOP occurs in row `82133+67 = 82200`.
Command to stop is 3667 ms, and there are 54 moving frames.

The wall clocks agree:

- the MOVE mtime equals `command_trigger_wall` (17:43:18.8975);
- the client received the first WALK at 17:43:19.009 and the STOP at 17:43:22.575;
- the client sample clock (78697–82098) falls inside the server window;
- the video shows walking from about 1.9 s to 5.5 s. The video's t=0 starts shortly after
  `capture_start_wall`, so the 2.048 s wall offset of the trigger shows as about 1.9 s.

## 6. Integrity, device, database

- **Full suite rerun** `tests-opus-review-1.json`: **826 run / 825 successful / N1 sole
  expected failure**. There were zero failures, errors, skips, exclusions or unexpected
  successes, with `golden_error null`. Pins are v9, there are 1,886 protected paths, and
  coverage is complete. The suite ran against real retained PostgreSQL. Preflight
  verification passed before and after.
- **Device** (live, read-only, now): the current inventory equals all five fresh backups
  `completion-client0..4`. That covers 113 documents, the packages, the retained guest and
  the ARM64 native `63a1f6e4…`. No `phase7j0` video remains on `/sdcard`.
- **Database**: it was stopped at review entry and started without reset. Accounts 2,
  players 2 and migrations match `environment-completion-after-1.json`. It is stopped
  again with data retained, and no gateway listeners remain on 22104/22105.
- **Publication**: the retained guest credential appears in none of the 155 public
  candidate files. The video and raw logs are git-ignored. The latest audit is
  `publication-audit-completion-final-3.json` (PASS).

## 7. Deferrals (verified as not claimed)

The candidate does not claim, and its docs consistently defer:

- native sight eligibility and refresh timing;
- complete sight-grid/AOI;
- full C8 near/far faction-record parity;
- general visibility, leave/re-entry and reconnect;
- dead-observer revocation;
- minion AI, waves, steering and pathfinding;
- a second live client, UDP/KCP and dedicated-server parity;
- all carried gates (N1, F2/F4, D1–D3 and so on).

`proof-provenance.json` records `native_sight_eligibility_reproduced: false`.

## Non-blocking observations (no change made)

1. When a mover exists, `_ai_movement` copies pending combat events before the lanes. This
   only shifts journal placement of between-frame events in fixture matches. Normal
   matches have no mover and are unchanged.
2. Faction-2 own-stream records are journaled even with no faction-2 human. This mirrors
   the native own stream and is undeliverable, so it is harmless.
3. The runner pins `ai_movement.py` but does not reject other new untracked production
   files. I checked manually: the only new file under `server/` is `ai_movement.py`.
4. `live/evaluate.py` counts only `Traceback` and observer errors. My broader
   time-located scan (§4) found nothing after fixture creation.

## Review evidence added

`FINAL_REVIEW.md`, `opus_review_probe.py`, `opus-review-probe-1.json`,
`movement-production-opus-review-1.json`, `tests-opus-review-1.json` and the ignored
`private/tests-opus-review-1.txt`. Frame extracts used for visual review stayed outside
the repository. No staging, commit or push was performed.

**ACCEPTED — READY FOR OWNER FINAL ACCEPTANCE**
