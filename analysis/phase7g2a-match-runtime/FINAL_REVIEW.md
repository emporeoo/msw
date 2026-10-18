# Phase 7G-2A final review — independent adversarial review (Opus)

Reviewer: Claude Opus 5.5, independent of the implementer (DeepSeek). 2026-10-18.
Workspace `D:\projects\superwar`, `main` = `origin/main` = `f37b86d038f79f400da2a277358be33733ffd650`;
7G-2A is uncommitted. Nothing was staged, committed or pushed. No 7G-2B work.

Labels: **CONFIRMED** = reproduced here or read in code/tests; **INFERRED** = reasoning
or reconstruction policy; **UNKNOWN** = unresolved. The golden reference is the accepted
previous implementation, never evidence of original dedicated-server parity.

The document has two parts. **Part I is the pre-repair review, frozen before any edit**
(its SHA-256 is recorded in Part II). Part II is the separate repair addendum.

---

# Part I — pre-repair review (frozen)

## I.1 Verdict

**SOUND WITH REQUIRED FIXES.**

The architecture is right: one `MatchRuntime` per match owns the only `FrameLoop`,
lanes are GUID-keyed and ordered, the same-timestamp and crossed-timestamp cases cannot
double-advance or regress the clock, socket writes are outside every simulation and
paired lock, and the 15-scenario golden replay reproduces byte-exactly from pristine
`HEAD`. But one production race (F1) breaks the explicit "no duplicate end
notifications" criterion, the runner's supersession allowance is not itself pinned (F6),
and the evidence overstates the hash-chain update (F5) and behaviour preservation (F3).

## I.2 Baseline captured before review

| Item | Value |
|---|---|
| HEAD / origin/main | `f37b86d0…` both |
| Tracked modified | `.gitignore`, `ARCHITECTURE.md`, `HANDOFF.md`, `ROADMAP.md`, 7 historical manifests, 7 production files, `tests/test_peer_layers.py` |
| Tracked **deleted** | 5 × `.codex-remote-attachments/**/…prompt.md` (see F8) |
| Untracked | `analysis/phase7g2a-match-runtime/`, `match_runtime.py`, `tests/test_phase7g2a_runtime.py` |
| Ignored workspace | `.workbuddy-ai/`, `.codex/` |
| `implementation_hashes.json` | `5f36448e…48a6` (runner verified all 16 pins) |
| `preserved_hashes.json` | `208eb846…71d4` (152 pins) |
| `test_supersession.json` | `342f610f…135e` |
| `tests.json` (accepted) | `689e8e10…a8cb` |
| `golden_comparison.json` | `b23fa3b0…34c6` |
| PostgreSQL | stopped at start; started for the suite; 2 accounts / 2 players / 1 migration; stopped again, data retained |

## I.3 Ranked findings

| # | Class | Severity | Finding |
|---|---|---|---|
| F1 | production | **Medium (required)** | Duplicate 236/237/230 to a paired peer at shutdown (cursor mirror race) |
| F6 | evidence/test | **Medium (required)** | Supersession allowance is data-driven from an unpinned file |
| F5 | evidence | **Medium (required disclosure)** | 7G-1 `final_manifest.json` still pins the original hashes of two rewritten manifests |
| F8 | process | **Medium (owner decision)** | `.gitignore` edit and five tracked deletions are in the tree but not in the report |
| F2 | production | Low (recommended) | Late lane re-fans `ALL` computer tiles; mixed-layer batch stamps one layer on all lanes |
| F3 | production/doc | Low (disclose) | Paired computer-hero layer state changed (0 → intro layer) outside golden coverage |
| F4 | architecture | Low (latent) | `flush` take-then-send reorders under two concurrent flushers to one destination |
| F7 | documentation | Low | Several numeric/description inaccuracies; comparator ignores state and session count |
| F9 | test | Low | Some new tests prove less than their names claim; no test for F1/F2/F4 |
| F10 | architecture | Info | Post-disconnect `gateway.poll` still advances `MatchEnd` outside the runtime |

### F1 — duplicate match-end notifications to a paired peer (production, Medium) — CONFIRMED

`GameplayStart.update` calls `runtime.advance_to(now)` (takes and releases the runtime
lock), then copies `runtime.match_end_cursor` into `self.match_end_cursor` **outside the
lock**, then calls `runtime.drain(...)` (takes the lock again). If the peer's driver
advances the runtime between the mirror read and the drain, the session drains
match-end frames that its mirrored cursor does not cover.
`CombatGateway.shutdown_ended_match` later sends `end.frames_since(gameplay.match_end_cursor)`
directly, re-sending them.

Reproduction: `review/probe_cursor_race.py` (deterministic: B polls at a stale
timestamp, A advances 428 000 → 440 000 in the gap, owner inboxes drain).
Result on the 7G-2A tree: B receives **236 ×4, 237 ×2, 230 ×2** instead of ×2/×1/×1.
The accepted code kept a per-session cursor updated in the same call that sent, so
this is a **regression**.

Precondition: a crossed interleaving (both peers poll every 10 ms, so this happens),
**and** B does no further `update` between the race and its shutdown callback. Because
B normally polls throughout the 3 s OVER→shutdown window, that second condition needs
the final match-end events and the shutdown to land in one advance (a driver stall ≥ the
shutdown delay). Narrow, but it violates the scope's "no duplicate end notifications".
REVIEW_PACKAGE §5 Q4 asked exactly this; the implementation answer was wrong.

Fix (bounded): mirror and drain atomically under the runtime lock.

### F6 — runner supersession allowance is not pinned (evidence/test, Medium) — CONFIRMED

`run_tests.py` accepts a pin mismatch whenever `test_supersession.json` declares that
exact `(original, current)` pair. `test_supersession.json` is in neither
`preserved_hashes.json` nor `implementation_hashes.json`. Adding a declaration to it
silently widens the allowance; the run still reports `passed: true` (the path only
appears in `owner_approved_supersessions`). So "the runner permits only the eight
declared paths" is true **today** but not enforced. Fix: pin the record's hash and the
exact eight-path set in the runner.

### F5 — hash chain stops short at the 7G-1 seal (evidence, Medium) — CONFIRMED

Independently verified (`git show HEAD:<path>` in CRLF working-tree form):

* the original `test_peer_layers.py` = `3f6c5e87…9680` = the preserved copy, byte-identical;
* all seven `historical/manifests/` copies are byte-identical to the HEAD files;
* each rewritten manifest equals its original with **only** the declared hash strings
  substituted (byte-level replace), same keys, same order, no metadata change, no
  omitted entry; `manifest_updates.json`/`test_supersession.json` list every old→new pair.

But the old hashes are still referenced elsewhere:

* `analysis/phase7g1-match-end/final_manifest.json` (the accepted 7G-1 closure seal,
  itself pinned unchanged in `preserved_hashes.json`) still records `5ee8873e…` and
  `5ef04baa…` for `baseline_evidence_hashes.json` and `inherited_test_hashes.json`. The
  7G-1 seal therefore **no longer verifies its own directory**. No test checks it, so
  the suite is green. The 7G-1 `checkpoints/*` copies hold the same originals.
* `changed_files.json` of 7D-1/7D-2/7E-1/7F-1 record the originals as history (correct).

Judgment: **not** rewriting the 7G-1 seal was the right restraint, but REPORT §9 says
"recursively dependent manifest hashes" were updated and never discloses the now-stale
seal. Required: disclosure.

### F8 — unreported workspace changes (process, Medium, owner decision) — CONFIRMED

At 11:57 (after the implementer's final suite at 11:48) `.gitignore` was edited
(`.codex-remote-attachments/*` → `.codex-remote-attachments/`, adds `.workbuddy-ai/`)
and five **tracked** `.codex-remote-attachments/**/…prompt.md` files were deleted from
the working tree. Neither appears in REPORT/changed_files (which instead lists
`.workbuddy-ai/memory/2026-10-18.md`). They are not 7G-2A deliverables. A blanket
`git add -A` would commit five deletions. The owner must decide; recommended: restore
`.gitignore` and the five files (or commit their removal deliberately and separately),
and ignore `.workbuddy-ai/` via `.git/info/exclude`. The reviewer did not touch them.

### F2 — late lane re-fans computer tiles (production, Low) — CONFIRMED at runtime level, reachability INFERRED

`_layer_frames` appends an `ALL` tile for every computer unit on **every** lane
transition batch. If a lane registers after the 1 s transition (the second hall's
`start_loop` > 1 s after the shared origin), its own transition re-fans all eight
computer tiles. `review/probe_late_lane.py`: peer A receives **8** duplicate tiles;
the late peer drains **17** (8 from the journal + 8 duplicates + its own). The accepted
code emitted computer tiles per session from that session's own clock, so neither got
duplicates. Also `layer = entries[-1][1]` stamps one layer on every lane in a batch; in
a mixed batch (late lane hitting 3 while another hits 0 in the same frame) a lane's own
tile would carry the wrong layer. Fix (bounded): per-lane layer, and fan computer tiles
once per layer per match.

### F3 — paired computer-hero layer state changed (production/doc, Low) — CONFIRMED

`review/probe_layers.py`, paired, frames 1000–7000: accepted code keeps combat/lifecycle
state for computer heroes 13–20 at layer **0** (positions overlay from `CombatDamage`);
7G-2A gives them the first lane's intro layer **3** (`_hero_rows`). This matches the
single-session code and the computer tiles actually sent to clients, and nothing
currently consumes it (`basic_attack` checks only caster/target layer; targets are the
synthetic layer-0 fixture). It is invisible to the golden traces but contradicts the
"behaviour-preserving" framing. Disclose; no repair (INFERRED to be the more consistent
semantics). Also `_hero_rows` picks the layer from `lanes.values()` in insertion order
rather than sorted order.

### F4 — flush ordering depends on a single flusher per destination (architecture, Low, latent) — CONFIRMED

`review/probe_flush_order.py`: thread 1 takes `[0, 1]`, blocks on send 0; thread 2
takes `[2]` and sends it. Delivered order **`[2, 0, 1]`** (accepted code: `[0, 1, 2]`,
serialized by the lock). In production the only `flush` call site is
`CombatGateway.poll` → `shared_match.flush(self)`, and `poll`, `handle`, inbox callbacks
and every `send_local` for a gateway run on that hall's single loop thread
(`dev_gateway/server.py`), so the hazard is **unreachable today** and per-destination
order is preserved. A mid-batch send failure loses the already-taken remainder, but the
transport error disconnects and `disconnect_gateway` drops that queue anyway, so no
observable difference. Required: document the single-owner invariant. The 256-frame
rule is unchanged (`sent` still counts under the lock).

### F7 — documentation inaccuracies (Low) — CONFIRMED

* Test diff is **+10/−1** (`git diff --numstat`), not +9/−1.
* REPORT §1 says 147 pinned files; the runner pins **152**.
* REVIEW_PACKAGE §3 regenerates `checkpoints/postchange/traces.json` in place,
  overwriting a sealed record; reviewers should write elsewhere.
* `compare_golden.py` ignores the per-step state snapshots and `zip`s sessions (a
  session-count change would pass). One state difference exists and is undisclosed:
  `single_surrender_shutdown` step 50, `sync.accumulator` 1000 → 1866 after OVER
  (the lag lump keeps accumulating phases after OVER; no frame effect).
* "No behaviour change" needs F3's caveat; "chain fully updated" needs F5's.

### F9 — new-test quality (Low) — CONFIRMED

Good: real frame-byte assertions (golden-in-suite, journal immutability, concurrent
driver journal equality), patched-to-raise legacy helper, lock-ownership probes from a
separate thread. Weaker than named: `test_two_clients_poll_while_input_and_teardown_race`
performs no teardown; `test_blocking_send_holds_no_simulation_lock` asserts inside the
sender thread (a failure there would not fail the test; the probe thread's result is
the real proof); `test_recipient_scope_is_not_shared_between_two_humans` runs without
mapper assets, so its tile assertions are vacuous (`[] == []`);
`test_concurrent_drivers…` drives one shared timestamp. Nothing covers F1, F2 or F4.

### F10 — residual match-end driver outside the runtime (Info) — CONFIRMED

After a session is gone, `CombatGateway.poll` still calls
`self.ending.advance(monotonic − ending_clock)` (accepted 7G-1 socket-closed shutdown).
It shares the runtime origin (`ending_clock = loop.start_ms`), takes `end.lock`
(= combat lock) and is monotonic, so it cannot regress or double-fire; but "no session
can advance match-end" needs this caveat. The clock-only `MatchRuntime` created per
entry without combat is never closed (holds nothing).

## I.4 Architecture audit — authoritative match tick

| Claim | Result |
|---|---|
| One runtime + clock per single match | CONFIRMED: `StaticWorld.init_combat` creates it with `CombatDamage`; `CombatDamage.close` closes it |
| One runtime + clock per paired match | CONFIRMED: `PairedMatch.bind_combat` creates it once under `PairedMatch.lock`; second session gets the same `combat.runtime`; closed by the last `disconnect_gateway` or `release_ended_match` |
| No independent session advancement | CONFIRMED for movement, lanes, lifecycle, combat, 235: the only production callers are in `match_runtime.py` (grep). `PairedMatch.update_lifecycle` remains but has no production caller. Exception: F10 |
| Same-timestamp drivers | CONFIRMED: `last_seen_ms` no-op (suite test + reviewer rerun) |
| Crossed read/lock order | CONFIRMED no regression: the later-locked, earlier-read timestamp is a no-op |
| Lanes | CONFIRMED: keyed by `unit_guid`, iterated `sorted`; a second movement for a bound GUID is rejected |
| Input vs frame generation | CONFIRMED: `Movement.receive`, `attacks.enqueue` and `MatchEnd.receive` run under the combat lock (MatchEnd shares it) |
| Stale/disconnect/OVER/requeue | CONFIRMED: closed runtime ignores `advance_to`, rejects `drain`/`register_lane`; requeue builds a fresh `CombatDamage`/runtime/journal |
| Frame rate independent of sessions/factions | CONFIRMED: 15 Hz grid from wall time; N lanes; no 1/2-human branch in the runtime. The paired transport (`PairedMatch.entity_ids`, two entities) is still two-human, pre-existing |
| "Autonomous ticking" | Not claimed; correctly described as driver-based. With no polling session nothing advances (INFERRED acceptable for 7G-2A) |

Lag lump, 5-frame replay, 500/1000 ms boundaries (733 silent / 800 first; 933 silent /
1000 first), clock origin and the retained 235 placement (frame output, then
236/237/230) are reproduced by the golden traces and tests. INFERRED: the lag-lump model,
phase order and 235 placement. UNKNOWN: original host scheduler cadence, tie order,
movement-versus-frame order, dedicated-server parity.

## I.5 Concurrency, locks and send isolation

* Lock order is `PairedMatch.lock → combat.lock (= runtime = MatchEnd lock)`; no inverse
  acquisition found (`report_match_end`/`finish_match_end` release `end.lock` before
  taking the paired lock; `start_loop` binds match-end under paired → combat).
  BuildingEntities has its own leaf lock. CONFIRMED by reading every external lock use.
* No socket write under any simulation or paired lock: CONFIRMED (tests + reading).
* **Send order:** safe under the single-owner-thread invariant; not safe in general (F4).
* S5 window: if a peer's socket closes after OVER but before its inbox delivers `ending`,
  the peer now takes the `disconnect_gateway` path (old: skipped). `review/probe_s5_window.py`:
  shutdown still completes exactly once, both hall results `FINISHED`, combat released.
  Benign (CONFIRMED in fixture).
* Departed-hall callbacks: `post` returns False for departed peers; R1 teardown exactly
  once (suite + golden lost-hall scenario).

## I.6 Journal, scope, freeze and requeue

* `ALL`/`FACTION`/`RECIPIENT` filtering is correct; no leakage found. Frames are
  immutable `Frame` objects; journal tuples are never mutated. CONFIRMED.
* Event copying (`events_since`) is lossless and in order for lifecycle, combat and
  match-end; receive-time 236s are copied at the next advance.
* OVER freezes lanes/lifecycle/combat/phases/235; queued output still drains.
* Requeue: fresh runtime, lanes, journal and cursors. CONFIRMED.
* Late readers: a late lane starts at cursor 0 and receives the whole match history
  (all past 235s and tiles), unlike the accepted per-session lump. Combined with F2.
* Defect found: F1 (cursor mirror not atomic with drain).

## I.7 Golden-oracle audit

* **Authentic and sealed before edits:** CONFIRMED. The reviewer regenerated the
  pre-change traces from a pristine `git archive HEAD` extract in scratch: SHA-256
  `a7b6c4e0…218c`, identical to the sealed file and manifest. Timestamps: traces
  11:06:16, manifest 11:06:28, first production edit 11:07:24. The manifest's production
  hashes match HEAD (two in CRLF working-tree form).
* **Post-change reproduction:** reviewer run (scratch, label `postchange`): frames and
  states identical to the implementer's postchange traces; frames identical to the
  sealed pre-change traces in all 15 scenarios (1 009 frames).
* **What it compares:** per-session `(name, plain-frame hex)` lists in exact order. Single
  sessions are byte-sequence equal; paired are also exactly equal here.
* **Gaps:** paired scenarios cover movement/intro/replication and lost-hall only — no
  paired fountain, lifecycle/combat damage, late registration or computer-hero layer
  state (F2/F3 are outside it). "15/15 byte-identical" is not global equivalence.

## I.8 Test supersession and historical manifests

* Accepted test change: minimal and meaningful. Split into a write pass then a poll pass;
  both deadlines, the 9-tile count, the own-position assertion and the replication half
  are unchanged. +10/−1 (F7).
* Original bytes/hash: CONFIRMED equal to HEAD and the preserved copy.
* Seven manifests: CONFIRMED hash-only substitutions with authentic preserved originals,
  complete old→new map; but F5.
* `preserved_hashes.json` keeps the originals; the runner tolerates only declared pairs,
  but the declaration file is unpinned (F6).
* Historic hash-lock tests keep their value: they now pin the current test bytes and the
  rewritten manifests, so any further drift still fails them.
* **Overlay alternative:** leaving the historical manifests immutable would have made
  `test_phase7e1_entities…hash_locked`, `test_phase7f2_attack…unchanged` and
  `test_phase7g1_match_end…unchanged` fail, so it would have needed edits to three more
  accepted tests (a larger supersession) or an expected-failure marker. Given the
  approved Option 1, the manifest rewrite was the least-invasive route. Not changed;
  acceptable **with** F5 disclosure. Eight paths in historical evidence are modified;
  originals are preserved in `historical/`.

## I.9 Tests

Reviewer rerun `run_tests.py opus-review-pre` (accepted `tests.json` untouched):
**528 run, 527 pass, 1 expected failure (N1), 0 failures/errors/skips/unexpected
successes**; 106 dev gateway, 19 PostgreSQL, 403 combat. Matches the reported totals.

## I.10 CONFIRMED / INFERRED / UNKNOWN corrections

* Correct "no duplicate end notifications" → false under F1 (CONFIRMED).
* Correct "match_end_cursor consistent for shutdown" → not under concurrency (CONFIRMED).
* Correct "only the changed entries and dependent manifests" → the 7G-1 seal is stale (CONFIRMED).
* Correct "behaviour-preserving" → paired computer-hero layer state changed (CONFIRMED, F3).
* Correct "delivery order unchanged" → holds only under the single-owner-thread invariant (CONFIRMED, F4).
* Add INFERRED: late-joiner history replay policy.

## I.11 Required before closure

1. Fix F1 with a regression test that fails on the original.
2. Pin the supersession record and path set in the runner (F6).
3. Disclose F5, F3, F4 and F7 corrections in the phase docs.
4. Owner decision on F8 workspace changes.

Recommended: fix F2 (bounded) with a regression test.

---

# Part II — repair addendum

Part I above was frozen before any edit: byte copy `review/FINAL_REVIEW_prerepair.md`,
SHA-256 `2b5a46c57253be1168bfd0d66ae4cc9d470d84dc2d65cf71666699e667dc8f53`. Its verdict
stands: **the implementation as delivered was SOUND WITH REQUIRED FIXES**. Nothing below
re-labels it. Pre-repair copies of every reviewer-edited implementation file are in
`review/pre-repair-copies/` (`gameplay_start.py` `34b4c7b6…`, `match_runtime.py`
`ca88ac39…`, `run_tests.py` `359ef1b3…`, `implementation_hashes.json` `5f36448e…`).

## II.1 Reviewer (Opus) edits — complete list

| File | Change | Finding |
|---|---|---|
| `server/combat_gateway/gameplay_start.py` (+21/−18) | `update` holds `runtime.lock` (the combat RLock) across `advance_to`, cursor mirror, `drain` and sync mirror; sends still happen after return, outside every lock | F1 |
| `server/combat_gateway/match_runtime.py` (+13/−4) | `_layer_frames` stamps each lane's own layer; computer `ALL` tiles fan out once per layer per match (`fanned_layers`) | F2 |
| `server/combat_gateway/tests/test_phase7g2a_review.py` (new, 3 tests) | F1 race with a real peer thread; F2 late lane; F2 mixed-layer batch | F1, F2 |
| `analysis/phase7g2a-match-runtime/run_tests.py` (+20/−2) | pins `test_supersession.json` (`342f610f…`) and the exact eight superseded paths; refuses any other set | F6 |
| `analysis/phase7g2a-match-runtime/implementation_hashes.json` | updated the three changed pins, added the review test (17 pins) | — |
| `REPORT.md` §13, `unresolved.md`, `REVIEW_PACKAGE.md` §6 | appended review corrections; implementer text untouched | F3–F5, F7 |
| `HANDOFF.md`, `ROADMAP.md` | current state, verdict, owner actions, suite totals | — |
| `ARCHITECTURE.md` | single-owner-thread send-order invariant; atomic cursor mirror | F4, F1 |
| `review/` | probes, pre/post probe results, frozen Part I, pre-repair copies, secret-audit record | — |

Not edited: the accepted `tests.json`, `secret_audit.json`, `golden_comparison.json`,
the sealed `checkpoints/`, `historical/`, `test_supersession.json`, `preserved_hashes.json`,
any accepted test, any historical manifest, the 7G-1 `final_manifest.json`,
`.gitignore`, the five deleted `.codex-remote-attachments` files and `.workbuddy-ai/`.
F3, F4, F7 (code side), F9 and F10 were documented, not changed. The late-joiner
history replay (cursor 0) is documented as INFERRED, not changed.

## II.2 Verification

* **Regressions fail on the original.** All three review tests fail against the
  pre-repair files (F1: 236 ×4 / 237 ×2 / 230 ×2; F2: 8 duplicate tiles; mixed batch:
  lane 11's own tile carries layer 3 instead of 0) and pass after repair.
* **Probes** (`review/probe_results_prerepair.txt`, `…_postrepair.txt`): F1 race
  ×2 → ×1; late lane: peer A 8 → 0 extra tiles, late peer 17 → 9; F3, F4 and the S5
  window unchanged (documented behaviour).
* **Golden replay after repair** (reviewer run to scratch, label `postchange`): 15/15
  scenarios, 1 009 frames, frame-identical to the sealed pre-change traces; states
  identical to the implementer's post-change traces. The sealed `checkpoints/` were not
  regenerated.
* **Runner tamper check:** a copy of `test_supersession.json` declaring a ninth path is
  rejected (`owner-approved supersession record changed`); the genuine record yields
  exactly the eight paths. Pins: `preserved_hashes` 152 (only the eight declared paths
  differ), `implementation_hashes` 17 exact.
* **Full suite** `run_tests.py opus-review-post` (`tests-opus-review-post.json`):
  **531 run, 530 pass, 1 expected failure (N1, unchanged), 0 failures, 0 errors,
  0 skips, 0 unexpected successes**; 106 dev gateway, 19 real PostgreSQL, 406 combat
  (374 accepted + 29 implementation + 3 review). Pre-repair rerun
  (`tests-opus-review-pre.json`): 528 / 527 / N1, identical to the implementer's record.
* **PostgreSQL:** stopped at start; started for each run, `status` healthy with
  **2 accounts / 2 players**, migration `001_guest.sql`; stopped again with data
  retained; never reset.
* **Secret audit** (rerun after all edits, recorded in
  `review/secret_audit_opus_review.json`; the implementer's `secret_audit.json` kept
  byte-identical): clean, `private/` ignored. No proprietary, recovered, DB, credential
  or capture file is publishable. Nothing staged, committed or pushed. No native, device
  or live-client run.

## II.3 Post-repair status by finding

| # | Status |
|---|---|
| F1 | **Fixed and verified** |
| F2 | **Fixed and verified** (duplicate fan-out, per-lane layer); late-joiner history replay carried as INFERRED |
| F3 | Disclosed; no code change (no consumer; consistent with single sessions) |
| F4 | Disclosed + ARCHITECTURE invariant; unreachable in production today |
| F5 | Disclosed; 7G-1 seal intentionally left untouched — **owner to accept** |
| F6 | **Fixed and verified** |
| F7 | Corrected in REPORT §13 / REVIEW_PACKAGE §6 |
| F8 | **Owner decision** (not touched by the reviewer) |
| F9 | Partly addressed by the three review tests; the weaker implementation tests are left as written |
| F10 | Documented (accepted 7G-1 exception) |

## II.4 Historical-manifest judgment

Acceptable with disclosure. The seven rewritten manifests and the one accepted test are
the **eight modified historical paths**; their original bytes are preserved in
`historical/` and verified byte-identical to `HEAD`. The rewrite is a pure hash
substitution. An overlay that left them immutable would have required editing three more
accepted hash-lock tests, so it is not materially safer under the approved Option 1; no
strategy change is recommended. The 7G-1 closure seal now records stale hashes for two of
its files (F5); rewriting it would extend the rewrite into a closure seal and is not
recommended.

## II.5 Closure recommendation

**7G-2A is ready to close once the owner decides F8 and accepts F5.** No further
independent review or live/native proof is needed for this source/test-tier milestone:
golden replay, the threading tests and the full suite carry the claim, and the repairs
are small and regression-tested. The production 180 s combat boundary, N1, the F2
remainder (WAN backpressure), F4, UDP/KCP, reconnect, D1–D3, fog/AOI and journal
compaction remain carried. No 7G-2B functionality exists.

**Exact next owner action:** restore, or deliberately commit separately, the `.gitignore`
edit and the five deleted `.codex-remote-attachments/**` files (do not `git add -A`;
optionally put `.workbuddy-ai/` in `.git/info/exclude`); accept F5; with the project
database started, run `.venv\Scripts\python.exe analysis/phase7g2a-match-runtime/run_tests.py`
(no label) to regenerate the accepted `tests.json`; then stage only the 7G-2A paths and
commit.

---

# Part III — final closure addendum (Opus, 2026-10-18)

Closure and evidence-integrity pass only; no new implementation. Parts I and II stand
unchanged; the independent pre-repair verdict remains **SOUND WITH REQUIRED FIXES**.

## III.1 Final status

**7G-2A is complete at source/test tier and closure-verified; every remaining scoped
gate passed.** It awaits the owner's commit. Deliverables: DeepSeek implemented the
runtime, the S1–S6 send/lock repairs, 29 tests, the golden harness and the owner-approved
supersession. Opus reviewed it and repaired F1, F2 and F6 (three review tests, runner
pins). The review tests were never part of DeepSeek's runs, and DeepSeek's code fails
them (III.3).

## III.2 Owner decisions

* **F8 — resolved by owner decision.** The `.gitignore` edit and the five deleted tracked
  `.codex-remote-attachments/**` prompt files are the owner's intentional changes,
  unrelated to 7G-2A. They are preserved as they are and excluded from the 7G-2A commit;
  `.workbuddy-ai/` and `.codex/` are likewise excluded. Nothing to restore.
* **F5 — accepted as a documented historical-seal exception.** The 7G-1 closure seal
  `analysis/phase7g1-match-end/final_manifest.json` (unmodified, `c70adc1f…`) still pins
  `baseline_evidence_hashes.json` = `5ee8873e…` and `inherited_test_hashes.json` =
  `5ef04baa…`, their **original** hashes. The current working copies, revised only
  through the owner-approved `test_peer_layers.py` supersession, hash to `9e4e8da2…` and
  `05f746fd…`. **The 7G-1 seal therefore does not verify against the current files and is
  not claimed to.** It remains valid as sealed evidence of the 7G-1 state; the original
  bytes of both manifests are preserved in `historical/manifests/` and verified identical
  to the last commit. The supersession was not expanded.

## III.3 Closure verification

| Gate | Result |
|---|---|
| Git | `main` = `origin/main` = `f37b86d0…`; index empty; no unexplained change outside the three categories (7G-2A, owner F8 changes, ignored workspace) |
| DeepSeek-era record | `tests.json` `689e8e10…` copied byte-identical to `review/tests_deepseek_pre_opus.json` before regeneration |
| Canonical suite (no label, `tests.json` `ac834306…`) | **531 run, 530 pass, 1 expected failure (N1), 0 failures/errors/skips/unexpected successes**; 106 dev, 19 PostgreSQL, 406 combat. Identical to `tests-opus-review-post.json` apart from timestamp/label |
| Evidence tiers | DeepSeek pre-review 528/527/N1 (`review/tests_deepseek_pre_opus.json`); Opus reproduction of the unrepaired code 528/527/N1 (`tests-opus-review-pre.json`); Opus post-repair 531/530/N1 (`tests-opus-review-post.json`, canonical `tests.json`) |
| Golden | sealed pre-change traces still `a7b6c4e0…` (manifest match); closure rerun to scratch: **15/15** scenarios, 1 009 frames, frame-identical; sealed pre- and post-change checkpoints untouched |
| Review regressions | pass on the final code; on a scratch tree with the pre-repair `gameplay_start.py`/`match_runtime.py`: **3/3 fail** |
| F6 | final runner rejects a tampered supersession record; the pre-repair runner accepted it (9 paths) |
| Supersession | `test_peer_layers.py` original = HEAD = preserved copy (`3f6c5e87…`), current `1962e255…`; all seven manifest copies authentic; rewrites are pure hash substitutions; record `342f610f…` and the exact eight paths pinned in `run_tests.py` |
| Pins | `preserved_hashes` 152 (only the eight approved paths differ), `implementation_hashes` 17 exact |
| PostgreSQL | stopped at start; started for the run; 2 accounts / 2 players; migration `001_guest.sql` only; stopped again; never reset |
| Secret audit | clean over the exact proposed commit set (`review/secret_audit_closure.json`); no `private/`, recovered source, APK/OBB/NPK, DB, credential, capture or `.workbuddy-ai/` path in it |
| Integrity record | `review/closure_hashes.json` pins the three test records, the frozen Part I and the supersession record |

## III.4 Carried constraints and limits

* F3: paired computer-hero layer *state* follows the intro layer (no consumer).
* F4: per-gateway send order relies on the single owner (hall-loop) thread; there is **no
  claim of general multi-flusher safety**.
* Late lanes replay the whole journal from cursor 0 (INFERRED; belongs with reconnect).
* N1 intentional expected failure; production 180 s combat boundary; F2 remainder (WAN
  send backpressure); F4 gate, UDP/KCP, reconnect, D1–D3, fog/AOI; journal compaction.
* Original host scheduling and dedicated-server parity remain **UNKNOWN**.
* **7G-2B not started.** No live-client, native or device action; no stage, commit or push.
* The DeepSeek-implements / Opus-reviews workflow was used for this phase only; it is not
  adopted as a standing rule.

## III.5 Commit set

The exact 7G-2A path list is `review/commit_paths.txt` (one path per line, reviewed
against `git diff` and the untracked set). It contains the production and test changes,
`test_peer_layers.py`, the seven revised historical manifests, the phase folder (except
the ignored `private/`) and `HANDOFF.md`, `ROADMAP.md`, `ARCHITECTURE.md`. It excludes
`.gitignore`, the five `.codex-remote-attachments/**` deletions, `.workbuddy-ai/`,
`.codex/` and every `private/` file. `git status` stays dirty after the commit because of
the owner's own changes; that is expected.
