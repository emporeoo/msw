# Phase 7J-2 independent final review (Opus)

2026-10-21. Reviewer: Opus. Implementation under review: Sol, pins v9, "READY FOR OPUS REVIEW".

**Verdict: READY FOR OWNER ACCEPTANCE**, with one networking defect fixed and one evidence-tool
imprecision corrected. Neither changes any packet the original client received in the accepted
single-human configuration (shown byte-exactly below). No dedicated-server parity is claimed.

Labels: CONFIRMED means recovered client Python/data read as text or accepted project evidence.
INFERRED and UNKNOWN keep their meanings from REPORT.md. No recovered Python was executed. No
native probe was run, and the interactive ARMv7 Ghidra session was not used.

## 1. Baseline and preservation (verified independently)

| Check | Result |
|---|---|
| HEAD / index | `213347257fbb61f8634431d24cfa44169bc39489` on `main`; index empty; no staging, commit or push |
| Tracked analysis paths | `git diff HEAD -- analysis/` is empty: no accepted evidence, test, golden or pin was edited |
| Preflight | 2,135 historical paths, 1,886 protected paths and 154 frozen 7J-0 files verified, with all source manifests |
| `wave_data.json` | Unchanged, `b5227556…f1351e` |
| First-wave golden | v3 and the new v4 are both byte-identical to accepted v2 (`a30f7695…63b1e42`, 1,480,226 bytes). Only the replay `inputs` differ. |
| Baseline suite before changes | Fresh label `opus-review-baseline`: 979 run / 978 successful / N1 only, which reproduces Sol's `tests-final-6.json` |
| Live acceptance record | Independently re-evaluated from the preserved attempt-3 raw evidence after re-hashing every input. Result is identical to `live-acceptance-attempt-3-final-v2.json`, all of LW1–LW8. |

## 2. Source fidelity audit

The review read the production diff in full, plus the cited recovered sources as text
(`6832c884` CreateServerUnit/_CreateAndInitPvpSoldier, `b0a72ec9`, `2dcd8c81`, `1a331826`).

| Area | Finding |
|---|---|
| Scheduler | Matches `_UpdateMapSpawnSoldierEvent`: the level update happens before the increment, limited events are removed after the loop, the schedule does not drift and the global next time is a minimum. Queued event objects stay mutable, as in source. CONFIRMED. |
| Level | Creation reads the current global level, capped at 50, with base level 0 for all 16 units. Living soldiers never re-level. CONFIRMED. |
| Creation order | Source order: 245 → `CastPassiveSpellInborn` (super buff: 255 plus queued mods) → 472 → speed mod → DirectKill. The implementation emits the same order. CONFIRMED. |
| Super trigger and buff | Uses the enemy `f*_tower3_count` (sub-type 633, decremented on death). The buff is +30 % max/current health and +100 % attack, with no 661. The float equality used in reward validation (`x*1.3` against `(x+0)*(1+0.3)`) is exact. CONFIRMED. |
| `soldier_enhance` | The ratio table, hero-victim exclusion, one-frame delay, born-and-died skip and the discarded take-damage return all match source. Average-level float subtraction follows source CPython semantics. CONFIRMED. |
| Special combat | Siege/super spells, missile-based ranged selection, cooldown 1000 and rate 1000/1100, damage indices and the priorities table (`43:10`, `44:30`) are correct. Missile authorization uses object identity. CONFIRMED (flight geometry INFERRED). |
| Rewards | Per-level rows, sharing, pool and super-enhanced health validation are correct. A single death path (`settle`) releases the scheduler, mod-queue, AI, combat, sight and mover state. |

No source-fidelity defect was found.

## 3. Defects found and fixed

### D1: late-binding human lane lost the journal in continuous mode (networking, fixed)

**CONFIRMED by reproduction.** `MatchRuntime._compact_journal` compacted to the minimum of the
*registered* consumers. In a paired match, if one human drained before the other bound its lane,
the second lane started at `journal_base`. That lane then never received the earlier frames,
including `NotifyCreateUnit` for soldiers that were already alive. The probe used: one human
draining to 9 s, then a second human binding.

| Mode | Late lane frames | Soldier creations received | Live soldiers |
|---|---|---|---|
| first (accepted contract: replay from 0) | 105 | 4 | 4 |
| continuous, Sol v9 | **0** | **0** | 4 |
| continuous, fixed | 105 | 4 | 4 |

A client that misses the creations of live soldiers would later receive 127/252/249 frames for
units it has never been told about. Sol's paired tests did not catch this because `paired()`
binds both lanes before the first advance.

**Fix** (`match_runtime.py`): the runtime records the human units whose lane has bound or
departed (`bound_humans`). Continuous compaction is skipped while any human hero has not yet
bound. A late peer therefore starts at base 0 and replays from the start, exactly as in
first-wave mode. A human that departs without binding (`unregister_lane`) releases the hold.
If a human never binds and never departs, retention falls back to the historical full-journal
behaviour, which is bounded by match length. First-wave and no-wave modes are unaffected
because compaction is off there.

**Tests:** new `tests/test_opus_review.py` covers:

- late lane replay equal to first-wave mode;
- release on departure;
- single-human compaction unchanged.

Both late-lane tests fail on the v9 logic (`journal_base` 132 != 0) and pass with the fix.

Sol's `test_continuous_retention.py::test_recorder_registered_before_frames_keeps_its_unread_tail`
uses a fixture with **two** humans (11 and 16) but binds only lane 11. It asserted that the
journal was released while human 16 had never bound, which is exactly the D1 loss. That
unaccepted 7J-2 test now states the corrected contract and remains strict: the rows are
retained while human 16 is unbound (`journal_base` 0), then released to base 2 when 16 departs.
Its recorder-tail property is unchanged.

### D2: live evaluator deleted-caster matching (evidence tooling, corrected; verdicts unchanged)

For a received 248 with a `None` caster, the evaluator checked that *some* emitted 248 had a
caster deleted *anywhere earlier in the log*. It then consumed the *first available* emitted
248 with equal fields, which could belong to a caster that had not been deleted. GUIDs restart
with each fresh match allocator, so a deletion from an earlier match could also satisfy the
check. The new `deleted_caster_match` limits deletions to the receipt's own match (after its
last 230) and consumes only the emission whose caster was deleted. The 662/670 path already
used this boundary.

Every one of the 15 `None`-caster 248 receipts in attempts 2/3 has a valid caster deleted in
the same match. Re-evaluation with the corrected evaluator therefore reproduces attempt 2
(still LW6/LW7 failed) and attempt 3 (all eight gates pass) exactly. The versioned
`live-acceptance-attempt-3-final-v3.json` is the corrected-evaluator record. It is identical in
content to v2, and v2 is preserved. A regression test covers the new helper.

### Tooling successors (not defects)

- `golden_continuous.py` and its test now verify the **latest** successor instead of a
  hard-coded v1, so a pinned replay record is not tied to superseded inputs.
- `final_integrity.py` checks every first-wave successor from v3 onward against v2.
- `seal_implementation.py` takes an explicit authorization string and includes v3+ first-wave
  successors.

## 4. Observations not changed (no defect)

- `CombatDamage.frames_since` and `MatchRuntime.drain` register an implicit consumer when
  called without one. This is only reachable from tests and the lane-owned GameplayStart path,
  so there is no production stall. It is a latent hazard for future callers in continuous mode.
- The take-damage reduction of `soldier_enhance` is computed but never applied. This is a
  CONFIRMED source quirk, not a fix.
- The 30-minute benchmark raises base HP to 1e9 in its fixture only. Natural game over
  (KILL_BASE at 571.066 s, 20 s freeze, one 230, once-only shutdown) is proven separately with
  unmodified HP. The two are labelled distinctly and remain so.
- Late-match balance diverges from source because towers do not level over time (carried,
  out of scope).

## 5. Final regression and evidence (final code)

| Record | Result |
|---|---|
| `tests-opus-review-final-2.json` | **983 run / 982 successful / N1 sole expected failure**; zero failures, errors, skips, unexpected successes or exclusions; real retained PostgreSQL; all historical component goldens matched; pins v11 |
| `tests-opus-review-final.json` | Preserved failed intermediate (pins v10): 983 run / 981 successful, 1 failure (the D1 retention test above, before its contract update), N1 |
| `golden_wave_v4.json` | Byte-identical to v2 (`a30f7695…`) |
| `golden_continuous_v2.json` | Byte-identical to v1 (`37a0c348…`), two replays plus a matched first-wave prefix through 37,933 ms |
| `performance-opus-review-final.json` | 27,000 frames / 1,800,000 ms, mean 7.787 ms, p99 27.122 ms, max 49.581 ms (budgets 10/33/66), 339 peak live soldiers, journal/combat events 0 at 5/10/20/30 min, teardown empty, inputs unchanged (AMD Ryzen 5 7535HS, 12 logical CPUs, Windows 11, Python 3.13.16) |
| `natural-lifetime-opus-review-final.json` | Identical to `natural-lifetime-final-v1.json` apart from input hashes |
| `integrity-opus-review-final.json` | PASS: historical/protected paths, three device restorations, guest, DB rows/migrations, ports free, goldens |
| `implementation_pins_v11.json` | Final pins. v10 is a preserved intermediate (it predates the retention-test update). |

The suite counts went from 979 to 983 with the four new review tests.

## 6. Original-client validation on the final code

No new device session was run. This is justified because the change is provably inert for the
validated configuration:

- The live acceptance used one human lane, bound at runtime construction before any advance.
  D1's guard is satisfied from the first frame, so the compaction schedule, journal contents
  and drained frames are unchanged.
- `golden_continuous_v2.json`, which hashes every journal row a draining recorder receives over
  340 s, is **byte-identical** to v1. The first-wave golden v4 is byte-identical to v2.
- D2 changes only offline evaluation. Re-evaluating the preserved raw evidence gives identical
  verdicts.

Attempt 3 therefore stands as original-client proof of the final single-human behaviour
(LW1–LW8 pass). D1's paired late-binding scenario is proven at **integration tier only**. A
two-human original-client run was never a 7J-2 gate and was not performed.

## 7. Integrity of history, devices and database

- Accepted v1/v2/v3 goldens, earlier pins v1–v9, all test/live/performance records and the
  attempt-1/2/3 records are preserved untouched. Every new artifact uses a fresh version or label.
- No device was touched in this review. Attempt 1–3 restorations remain as recorded, with 113
  documents per session, unchanged packages/NPKs/native and the retained guest unchanged.
- PostgreSQL: started without reset for the suites (it was stopped at entry). Fingerprints are
  unchanged: 2 accounts, 2 players, 1 migration. It is stopped again at the end
  (`service-after-opus-review.json`). Gateways were never started, and ports 22104/22105 are free.

## 8. Remaining limitations and carried issues

These are unchanged from REPORT.md and `unresolved.md`:

- Dedicated-server behaviour is UNKNOWN.
- INFERRED: event dict order, intermediate native speeds, radius sight/trigger edges and guided
  missile flight.
- UNKNOWN: crowding and pathfinding.
- Tower level-up over time is deferred.
- Enhancement damage ratios are integration-tier only.
- Carried gates N1, F2/F4, UDP/KCP, reconnect, D1–D3/door-68 and the others stay open.
- Added by this review: paired late-binding replay is integration-tier only (§6).

No 7K, EQ-2, jungle, hero-AI or five-human work was done.

## 9. Verdict

**READY FOR OWNER ACCEPTANCE.** Source fidelity is sound. The one material networking defect
(D1) is fixed and tested. The evidence-tool imprecision (D2) is corrected without changing any
verdict. The full suite passes with N1 the sole expected failure. Historical goldens are
byte-identical, the benchmark is within budget and attempt-3 original-client proof remains
valid for the final code.
