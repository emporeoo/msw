# Phase 7G-2A report — authoritative match runtime and send isolation

2026-10-18. Workspace `D:\projects\superwar`. Scope:
[SCOPING](../phase7g2-scheduler-economy/SCOPING.md) §§3–8, 13–15.1, 17, 20–23.

**Verdict: BOUNDED-COMPLETE, independent review pending.** Every scoped architectural
and send-isolation deliverable is implemented and evidenced, the 15-scenario golden
replay is byte-identical, and the full suite is green apart from the intentional N1.
The one scope contradiction found in the first pass was resolved by an explicit
**owner-approved supersession** of a single accepted paired test (§9). Nothing was
committed, staged or pushed.

Evidence labels: **CONFIRMED** = read in accepted project code/tests or in recovered
client source/data; **INFERRED** = reconstruction policy; **UNKNOWN** = unresolved.
No label here implies original dedicated-server parity.

---

## 1. Preflight

| Check | Result |
|---|---|
| Branch / HEAD | `main` at `f37b86d038f79f400da2a277358be33733ffd650` ("7G-2 scoping docs") |
| `origin/main` | equal to HEAD (`f37b86d…`) |
| 7G-1 baseline | `4e78ff3` is HEAD's parent; 7G-1 REPORT/FINAL_REVIEW present, R1–R5 applied |
| Working tree before this pass | clean; the 7G-2 scoping artifacts are already committed in `f37b86d`, so nothing needed preserving |
| Owner authorization | 2026-10-18, Option 1 for the `test_peer_layers` conflict, with six conditions (§9) |
| Source/evidence hashes | 7G-1 pins verify (`preserved_hashes.json`, 147 files: every accepted test, accepted 7F/7G evidence, the 7G-2 scoping files and the sealed baseline) |
| PostgreSQL | project cluster `127.0.0.1:55432`, `msw_development`, retained **2 accounts / 2 players**, 1 migration |
| Device | not touched; no emulator, no client, no package change |

One environment note, not a project change: in this sandbox the project PostgreSQL
postmaster is killed when the shell that started it exits, which produced two false
"hangs" during long suite runs. It was restarted and held in a long-lived task; the
final suite and the database snapshot both ran against a healthy server. No data was
reset or lost.

## 2. Pre-change golden baseline (captured before any production edit)

Harness: `golden_replay.py` (phase-local, read-only). Oracle: the accepted
implementation, driven with injected integer milliseconds, a pinned wall clock
(`1700000000000` ms / epoch `1700000000`) and deterministic `ai_fill_*` roster ids
(`secrets.token_hex` patched). The oracle is **per-session outbound plain-frame hex in
generation order**, plus a compact state snapshot per step.

Sealed at `checkpoints/prechange/` with `manifest.json`:
traces `a7b6c4e0…60218c`, 2 694 533 bytes, **15 scenarios**, 1 009 frames.
Two independent runs compared equal, so the baseline is reproducible.

| Scenario | Frames | Covers |
|---|---|---|
| `clock_only` | 3 | startup clock with no combat state, 235 cadence |
| `single_intro` | 28 | 1 s/7 s intro layers + 235 |
| `single_movement_collision` | 72 | real mapper assets, rocker hold/release, 12 fan-out |
| `single_fountain` | 113 | well entry, 408/261 soft cap, decay, exit |
| `single_lifecycle` | 56 | 36 delay-shows, 6 cures, 245/351 |
| `single_damage` | 10 | 7F-1 scheduled type-7, 252/253/258/248/249 |
| `single_attack_kill` | 133 | authentic 489 attack, repeat, 11 hits, kill, rewards, later 235s |
| `single_surrender_shutdown` | 48 | 236/237/230 → OVER → shutdown → teardown |
| `single_requeue_fresh_match` | 50 | hall release, fresh match, fresh cursors |
| `single_stall_catchup` | 46 | 60 s stall, bounded replay, one 235 |
| `single_timer_boundaries` | 4 | 933/1000/2000/3000 exact boundaries |
| `paired_movement_order_forward` | 117 | both poll orders, replication |
| `paired_movement_order_reverse` | 117 | reversed poll order |
| `paired_concurrent_drivers` | 118 | two driver threads with a barrier |
| `paired_lost_hall_shutdown` | 94 | 7G-1 R1 lost-hall teardown |

Declared coverage gaps: the oracle is the accepted implementation, not an original
client; the peer-departure stop frame stamps the real monotonic clock and the harness
pins it; the fountain/lifecycle scenarios use the real mapper assets but a synthetic
rocker path.

## 3. What changed

New `server/combat_gateway/match_runtime.py` (`MatchRuntime`, `Lane`, scope helpers).

| File | Change |
|---|---|
| `match_runtime.py` | **new**: one `FrameLoop` per match, ordered phases, GUID-keyed lanes, `ALL`/`FACTION`/`RECIPIENT` journal, lag lump, monotonic no-op, phase counters |
| `gameplay_start.py` | no clock of its own: registers a lane, calls `advance_to`, drains its cursor, mirrors ticks; S2 (no paired lock across simulation), S6 (input under the match lock) |
| `static_world.py` | `init_combat(origin_ms=…)` creates the runtime with the match `CombatDamage` |
| `paired_match.py` | `bind_combat` creates the runtime; `flush` pops under the lock and sends after release (S1); `disconnect_gateway` unregisters the lane (S4); `update_lifecycle` documented as a direct-call shim |
| `combat_damage.py` | owns `runtime`, closes it on teardown, adds `events_since` |
| `building_entities.py`, `match_end.py` | additive `events_since` for the journal copy |
| `gateway.py` | `report_match_end` writes the peer's `ending` inside the owner inbox callback (S5) |

Per-frame order (7G-2A): frame clock → lanes (intro, movement, fountain) in unit-GUID
order → match-end timers (stop on OVER) → building lifecycle → one existing
`CombatDamage.advance` block → 500 ms slots (reserved, empty) → 1000 ms slot (only the
235) → hit-FX/261/death drain inside the combat block → journal append inline.
`235` stays at its accepted intra-update position: frame output first, then match-end
output (236/237/230), exactly as the old per-update drain did.

No economy, regen, level-up, salary, AI, damage-rule or protocol change was added.

## 4. Golden comparison (gate A1)

`compare_golden.py` → `golden_comparison.json`: **passed, 15/15 scenarios, zero
differences**. Post-change traces `573460ed…491d05` (2 694 534 bytes — one byte of JSON
label length, no frame difference).

* Single-session: byte-for-byte identical outbound frames in sequence, all 11 scenarios.
* Paired: per-session frame multiset and frame-name order identical in all 4 scenarios,
  including the concurrent-driver run. No inter-session interleaving difference was
  observed at all in these fixtures, because the journal makes generation order a pure
  function of match time.

One paired *content* difference exists outside these fixtures and is listed in §9.

## 5. S1–S6

| # | Status | Proof |
|---|---|---|
| S1 | **Fixed** | `flush` collects deliverable frames under `PairedMatch.lock` and calls `send_local` after release; order, readiness gates and the 256-frame `failed` policy unchanged (`test_flush_preserves_order_and_the_backlog_policy`) |
| S2 | **Fixed** | `GameplayStart.update` no longer takes `PairedMatch.lock`; the runtime lock owns simulation |
| S3 | **Fixed** | intro layer, grid change and position snap run in the lane under the runtime lock |
| S4 | **Fixed** | the frame path uses lane positions; `test_frame_path_does_not_use_the_legacy_lifecycle_helper` patches `update_lifecycle` to raise and the frame still runs. The method itself is retained only for accepted direct callers |
| S5 | **Fixed** | `report_match_end` posts a callback that writes `peer.ending` on the peer's owner thread; `test_match_end_ending_is_written_by_the_owner_inbox` proves `ending` is still `None` until the inbox drains |
| S6 | **Fixed** | `Movement.receive` is applied under `combat.lock`; `test_movement_input_is_applied_under_the_match_lock` |

**No socket send under a simulation lock.** `test_update_sends_after_releasing_every_lock`
asserts both `PairedMatch.lock` and the runtime lock are free inside every `send_local`.
`test_blocking_send_holds_no_simulation_lock` blocks a send and has an independent probe
thread acquire both locks within 2 s. `test_flush_sends_outside_the_paired_lock` records
the same from inside `flush`.

Lock order is `PairedMatch.lock → runtime/combat.lock` only; no inverse nesting exists.
`report_match_end`/`finish_match_end` release `end.lock` before taking the paired lock.

## 6. Concurrency, requeue, OVER and lost hall

* `test_second_driver_at_the_same_timestamp_runs_no_second_frame`: one frame set, one
  1000 ms phase, identical journal length.
* `test_concurrent_drivers_reproduce_the_single_driver_journal`: two threads behind a
  barrier produce the same `(frame_index, scope, name, hex)` journal as sequential drivers.
* `test_two_clients_poll_while_input_and_teardown_race`: 29 frames, exact `total_tick`,
  no exceptions with concurrent input.
* `test_60s_stall_replays_five_frames_and_emits_one_sync`: 5 replayed frames, 894 dropped,
  exact `total_tick`, exactly one 235.
* `test_exact_500_and_1000ms_phase_boundaries`: 500_3 silent at frame 733 and first firing
  at 800; 1000 ms silent at 933 and firing at 1000 — the scoping §15.1 values.
* `test_over_freezes_lanes_lifecycle_phases_and_sync`: no `combat.advance`, no
  `lifecycle.advance`, no 235, no movement, `total_tick` frozen at `over_tick`.
* `test_shutdown_deadline_completes_after_the_socket_closes`: the runtime closes with
  combat; the pending OVER timer still completes at `>=` and results finish.
* `test_close_is_idempotent_and_leaves_advance_inert`, `test_requeue_creates_a_fresh_runtime_lanes_and_journal`.
* `test_departed_hall_callbacks_are_exactly_once_and_never_awaited` and
  `test_disconnected_peer_lane_is_gone_and_survivor_keeps_advancing` cover the 7G-1 R1 repair.

## 7. Tests

`run_tests.py` (new phase runner; pins `preserved_hashes.json` and
`implementation_hashes.json`):

**528 run, 527 pass, 0 failures, 1 expected failure (N1), 0 errors, 0 skips, 0 unexpected
successes.** 403 combat (374 accepted + 29 new), 106 dev gateway, 19 real PostgreSQL.

Apart from the single owner-approved supersession in §9, no accepted test file was
edited, disabled or given a compatibility switch. N1 remains the only expected failure.
The runner reports `owner_approved_supersessions` with exactly the eight declared paths,
so any other drift still fails the gate.

## 8. Live / native / device

**None.** No original-client run, no Ghidra work, no emulator, no package or overlay
change, no new native claim. 7G-2A needed none: the golden baseline, byte-equivalence
gates, threading tests and full regression carry the claim at source/test tier.

## 9. Owner-approved test supersession (resolved)

`test_moved_peer_layer_uses_own_authoritative_position_on_both_deadlines`:

```python
for index, gateway in enumerate(gateways):
    movement = session.gameplay.movement
    movement.x = movement.mapper.x = -470. + index * 10 + deadline / 1000
    before = movement.x, movement.z
    frames = session.gameplay.update(session, gateway.hall, deadline)
    own = next(frame for ... if unit == movement.unit_guid)
    self.assertEqual(unpack(own)[2:4], list(before))
```

`playing_pair()` gives both sessions the same origin, so the layer transition is a
**match** event at `total_tick == 1000`. Session 0's poll drives it for both lanes;
session 1's poll at the same timestamp is a no-op that only drains. The pre-7G-2A test
wrote session 1's position *between* those two polls and expected the already-generated
frame to contain the newer position: observed `[-520.0, -495.0]` against expected
`[-459.0, -485.0]`.

That premise is per-session advancement. The only alternative — resolving a lane's layer
position at *drain* time — would make frame bytes depend on drain order and let a later
advance rewrite an earlier frame, which is exactly what owner condition 3 forbids.
**Owner decision (2026-10-18): Option 1, authorize the test correction.**

**The change** (`test_supersession.json` carries the diff): the per-deadline loop is split
into a position-write pass followed by a poll pass, so both lanes are current before the
shared frame advances. Assertions, fixture, expected values and the replication half are
unchanged. +9/−1 lines.

| Item | Value |
|---|---|
| Test file | `server/combat_gateway/tests/test_peer_layers.py` |
| Original hash | `3f6c5e874499503407a94055a72068a78310077aec8089bcf18875145ffa9680` |
| Current hash | `1962e255d4c4bf0cb7f7bf7302d4ab4bd8e96528cf48ca8cbf710d5d96f1c901` |
| Original bytes preserved | `historical/test_peer_layers_pre7g2a.py` (same hash) |
| Production changed for this test | **no** |

**Hash-chain consequence (disclosed, mechanical).** The test is pinned by five historical
manifests, which are themselves chained. Each was updated *only* for the
`test_peer_layers.py` entry and for the hashes of manifests that changed beneath it; no
other entry moved. The pre-change bytes of all seven manifests are preserved under
`historical/manifests/`, and `historical/manifest_updates.json` records every
old→new value.

| Manifest | Original → current | Entries changed |
|---|---|---|
| 7D-2 `closure7d1_test_hashes.json` | `85318c0c…` → `50840a5a…` | 1 |
| 7E-1 `closure7d2_test_hashes.json` | `abde5826…` → `7603911a…` | 1 |
| 7F-1 `inherited_test_hashes.json` | `0fe7076b…` → `febcfcf3…` | 3 |
| 7F-2 `inherited_test_hashes.json` | `824c45aa…` → `33dbcc31…` | 4 |
| 7F-2 `baseline_evidence_hashes.json` | `efbfbaae…` → `81f20c85…` | 1 |
| 7G-1 `inherited_test_hashes.json` | `5ef04baa…` → `05f746fd…` | 4 |
| 7G-1 `baseline_evidence_hashes.json` | `5ee8873e…` → `9e4e8da2…` | 2 |

`preserved_hashes.json` deliberately keeps the **original** hashes for these eight paths;
`run_tests.py` accepts a mismatch only when `test_supersession.json` declares both the
original and the current value, and lists the accepted paths in the test record. Every
other pin is exact. The three historical hash-lock tests
(`test_phase7e1_entities…hash_locked`, `test_phase7f2_attack…unchanged`,
`test_phase7g1_match_end…unchanged`) all pass.

**Regression coverage for immutability (owner condition 3):**
`test_generated_frame_bytes_cannot_change_after_a_position_update` generates the layer
frames, snapshots the journal bytes, writes new lane positions, and proves the journal,
a replayed cursor and the consumed cursor are unchanged; a later advance only appends.
`test_layer_frame_carries_the_match_frame_position` pins the new semantics directly.

## 10. Carried limitations

* Production combat gateway still closes `entry`/`sync`/`move` at **180 s**; unchanged and
  deliberately not widened.
* F2 remainder: WAN send backpressure/queue policy (socket I/O is no longer under a lock).
* N1, F4, UDP/KCP, reconnect, D1–D3 and full fog/AOI remain carried as before.
* The journal grows for the match lifetime (≈2 entries/s); compaction belongs to 7J/7N.
* `PairedMatch.update_lifecycle` remains as a direct-call compatibility shim.
* Regen/salary slots are reserved and provably empty; no economy exists.
* UNKNOWN as before: original host scheduler cadence, tie order, movement-versus-frame
  order, dedicated-server parity.

## 11. Integrity

* `secret_audit.json`: every publishable file scanned against 4 retained secret values,
  **clean**; `analysis/**/private/` is ignored.
* `test_supersession.json` + `historical/`: the owner authorization, the exact diff, the
  original test bytes/hash and every changed manifest value, with all pre-change bytes
  preserved.
* `db_integrity.json`: 2 accounts, 2 players, 1 migration, unchanged; the cluster is
  stopped again with its data retained.
* Accepted tests, accepted evidence, the 7G-2 scoping artifacts and the sealed pre-change
  baseline all verify byte-identical (`preserved_hashes.json`).
* No proprietary asset, recovered tree, capture, credential or DB file is publishable.
* **Nothing committed, staged or pushed.**

## 12. Next action

**7G-2A is BOUNDED-COMPLETE, independent review pending.** Next: an independent
adversarial review (`REVIEW_PACKAGE.md`); fix required findings; then closure/commit.
7G-2B stays unimplemented until then.

---

## 13. Independent review outcome (Opus, 2026-10-18)

Sections 1–12 above are the implementer's report and are left as written. The
independent review ([FINAL_REVIEW](FINAL_REVIEW.md)) reached **SOUND WITH REQUIRED
FIXES** before any repair. Corrections to this report:

* **§5/§6 and "no duplicate end notifications":** false under concurrency. The mirrored
  `match_end_cursor` was read outside the runtime lock, so a paired peer could receive
  236/237/230 twice at shutdown (F1). **Fixed**: mirror and drain are atomic under the
  match lock.
* **§3 intro-layer fan-out:** a lane registered after a transition re-fanned all computer
  tiles to every session, and a mixed-layer batch stamped one layer on every lane (F2).
  **Fixed**: per-lane layer; computer tiles fan out once per layer per match.
* **§4 behaviour preservation:** frame output is preserved in all 15 scenarios
  (re-verified after repair), but paired computer-hero *state* now carries the intro
  layer during 1–7 s (accepted paired code kept 0). No current consumer (F3, disclosed).
* **§5 S1 order:** delivery order is preserved only because every send to a destination
  runs on that hall's single loop thread; two concurrent flushers would reorder (F4).
* **§9:** the test diff is +10/−1. The 7G-1 `final_manifest.json` still pins the
  original hashes of the two rewritten 7G-1 manifests and therefore no longer verifies
  that directory; it was deliberately not rewritten (F5). `run_tests.py` now pins
  `test_supersession.json` and the exact eight paths (F6).
* **§1/§11:** 152 pins, not 147. `.gitignore` and five deleted tracked
  `.codex-remote-attachments/**` files are in the working tree but are not 7G-2A work (F8).

Post-repair suite (`tests-opus-review-post.json`): **531 run, 530 pass, N1 the only
expected failure**, 0 failures/errors/skips/unexpected successes. Golden replay re-run
after repair: 15/15 scenarios, 1 009 frames, identical to the sealed baseline.

## 14. Closure (Opus, 2026-10-18)

Closure-verified; see [FINAL_REVIEW](FINAL_REVIEW.md) Part III. Canonical `tests.json`
(post-repair): **531 run, 530 pass, N1 the only expected failure**. The 528-test record in
§7 is DeepSeek's pre-review run, archived at `review/tests_deepseek_pre_opus.json`. Golden
15/15 re-verified. F8: the `.gitignore` edit and five `.codex-remote-attachments/**`
deletions are the owner's intentional, unrelated changes, excluded from the 7G-2A commit.
F5: the 7G-1 `final_manifest.json` is an accepted historical-seal exception; it is
unmodified and does not verify against the current revised manifests.
