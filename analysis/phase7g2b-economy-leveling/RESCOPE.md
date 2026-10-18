# Phase 7G-2B bounded re-scoping proposal

2026-10-18, Asia/Kuala_Lumpur. **PLANNING ONLY. OWNER APPROVAL PENDING.**
7G-2B remains **NOT BOUNDED-COMPLETE**, rejected as previously scoped. This is a
scoping audit, not an implementation review, repair, restart or approval.

## 1. Executive recommendation

Approve **strategy C, implemented through an explicit, narrow strategy A
supersession**: evolve the three conflicting test methods to preserve their
original purpose while checking the economy-enabled match. Keep every existing
scenario. Compare historical bytes where behavior is unchanged, then assert exact
source-derived economy state, wire contents, delivery and the documented phase
order. Preserve original test bytes and every old seal/manifest. Introduce a
versioned 7G-2B runner and its own reviewed recording only after authorization.

This **requires a new explicit owner decision reversing the previous refusal for
these specific test expectations**. It is a recommendation, not permission already
given. A new seal alone cannot change the old tests' full-list equality or the
`combat_cursor == 1` assertion. Do not remove scenarios, replace equality with a
lower bound, suppress salary, mark these failures expected, or declare green by
choosing the favorable run.

Freeze economy code while decisions and the small, separate
**7G-2B-LIVE-UNBLOCK** prerequisite are handled. Its first target is restoring the
already demonstrated project-local guest proof sequence. Existing evidence shows
a missing AccountAvatar proof-release step, not a demonstrated requirement for a
personal Google identity. See [LOGIN_UNBLOCK_PLAN.md](LOGIN_UNBLOCK_PLAN.md).

If the owner requires both unchanged historical expectations against the current
production match and normal salary from 39 s, the requirements are mutually
inconsistent. Keep the milestone blocked. Neither a new seal nor relabeling four
failures fixes that contradiction.

## 2. Verified baseline and limits

**CONFIRMED by read-only inspection in this pass:**

| Item | Finding |
|---|---|
| Git | Branch `main`; HEAD, `main` and local `origin/main` all `3b92fbd1712c646fa88d32ab46ebeaf9e6d4040d`. No fetch/contact with the remote; this verifies the local tracking ref, not current remote state |
| Index | Empty on entry; no stage, commit, push, checkout or Git mutation performed |
| Existing tracked modifications | `HANDOFF.md`, `ROADMAP.md`, combat README, `basic_attack.py`, `combat_damage.py`, `match_runtime.py` |
| Existing untracked work | 7G-2B analysis folder, `hero_attributes.py`, `match_economy.py`, `economy_data.json`, `test_phase7g2b_economy.py` |
| Scope/source pins | All 29 scheduler/economy source pins and all 28 7G-2B source pins verify |
| Current implementation pins | All 11 entries in 7G-2B `implementation_hashes.json` verify |
| 7G-2A preserved pins | 152 entries; exactly the eight existing 7G-2A supersession paths differ. No additional mismatch found |
| Historical implementation | 7G-2A's 17 implementation pins have two current production mismatches, `combat_damage.py` and `match_runtime.py`, expected from the uncommitted economy work. Its test file remains unchanged |
| 7G-2A closure | Reviewed source/test closure at this commit, 531 run / 530 pass / intentional N1, 15 scenarios / 1,009 historical frames. This pass does not reopen that closure |
| F5 | Existing accepted 7G-1 `final_manifest.json` exception remains. It does not verify against two manifests revised in 7G-2A. Do not rewrite the historical seal or widen this exception |
| Recorded integrity | `db_integrity.json`: 2 accounts / 2 players unchanged, never reset. `device_integrity.json`: 113 documents, config/packages/native identical, guest unchanged, overlay removed |
| Live | Four attempts, no post-reply login frame, no hall/combat, no economy proof. Integrity above is recorded prior evidence, not a new device/DB verification |

The required operating/canonical docs, master scope, scheduler/economy scope and
derived data, 7G-2A report/review/package/contracts, 7G-2B artifacts, implementation
and relevant 7F-2/7G-1 tests/live paths were inspected. Recovered sources were read
as text/data only. No recovered code, test suite, extractor, replay, native probe,
gateway, database command or client/device command was run.

### Exact suite accounting

| Existing record | Run | Pass | Failure entries | Errors | Expected failures | Skips / unexpected successes |
|---|---:|---:|---:|---:|---:|---:|
| `tests-predecision.json` | 577 | 572 | 4 | 0 | 1 N1 | 0 / 0 |
| `tests-postdecision.json` | 577 | 562 | 4 | 10 | 1 N1 | 0 / 0 |

Each has 106 dev, 19 PostgreSQL and 452 combat cases, comprising 406 inherited
combat cases plus 46 new cases. The four failure entries are **three test methods**:
C1 has two failing scenario subtests; C2 stops at the first failing paired session
assertion; C3 has one failure. This is not four separate failing test methods, nor
does it mean four divergent scenarios exhaust all assertions needed.

The 46 new methods were counted from the test AST: extraction 4, model 5, salary
6, EXP 4, level 6, notify 6, combat-after-level 3, regen 9, lifecycle 3. The review
package's salary 7 / regen 8 breakdown is incorrect; the total 46 is correct.

### Evidence inconsistencies to carry into continuation

- `REPORT.md`/HANDOFF describe all eleven identical scenarios as below 39 s.
  `clock_only` reaches about 60 s but has no combat/economy object. Ten identical
  scenarios stay below the boundary; the eleventh is economy-inapplicable.
- `REVIEW_PACKAGE.md` live locator still describes an initial launch with empty
  Documents. Later `live_attempt.json` and integrity/private records establish four
  attempts and 113 documents. Use the later records for current status.
- The original proposal says extra economy opcodes explain the divergence. **235
  contents also change**, and 230 results must read economy-increased gold/levels.
  Checking only new opcodes would miss wrong absolute syncs and results.
- `golden_compare.py` checks the first differing index against a capture-time
  boundary. It does not validate all post-boundary deltas, exact session count,
  unchanged-state projections, or source order. Its `TickRecorder` stamps an entire
  drained batch with the session's final tick. Three long-jump scenarios therefore
  have boundary index 0, even for unchanged introductory output. A reported
  `passed: true` is a narrow prefix check, not complete post-salary validation.
- `probe-v2.txt` contains 531 cases with three earlier implementation failures and
  ten socket errors. It is not proof of an unchanged pristine 7G-2A run. The report
  says socket errors also happened on pristine 7G-2A; that attribution remains
  **reported, not independently established by this artifact**.

These are corrections in this proposal. Prior reports, decisions and recordings
remain intact and historically interpretable.

## 3. Strategy decision matrix

| Strategy | Correctness and coverage | Accepted-file changes | Provenance | Complexity / reviewability |
|---|---|---|---|---|
| A. Minimum explicit supersession | Sound if original intent is preserved with exact assertions; simply trimming scenarios or `>= 1` loses coverage | Two test files for C1-C3; owner must reverse prior refusal. Runner allowances must cover their exact new hashes | Preserve original bytes, hashes, decision and diff; no historical manifest cascade | Small surface, straightforward review when each replacement is independently justified |
| B. Immutable tests, separate versioned current acceptance plus legacy execution | Honest two-track contract: originals pass against preserved 7G-2A, revised progression contract passes against 7G-2B | Originals/manifests untouched. New runner must explicitly select/version replacements or omit conflicts with an approved coverage map | Strong if legacy commit, files, execution root and per-track results are pinned | More machinery. Existing working-tree runner still returns failure with the four entries, or additional errors. Redefining the active full suite requires approval |
| C. Time-aware historical oracle | Best intent/coverage: old bytes in unchanged regions, exact independently derived deltas after activation, full lifecycle/paired coverage | C is an assertion design, not an escape from authorization. Applying it in C1-C3 changes two accepted files, hence A's explicit permission | Old seals immutable; new trace accompanies rather than replaces them | Moderate comparator work, but every changed field/event has a reviewable reason. **Recommended through A** |
| D. Economy-off fixtures | Old bytes can pass while exercising a different match; progression regressions can be masked | Test harness/production mode changes and explicit owner reversal needed | Historical comparison becomes mode-specific | Adds a second behavior solely for compatibility. **Reject for this continuation** |

B is viable if the owner prioritizes immutable test source. A separate seal alone
is not B: B also needs an authorized versioned test-selection mechanism and an
explicit definition of which suite gates the current tree. The unchanged
`run_tests.py` would still be red. Do not silently filter tests, turn four entries
into expected failures, or call a partial suite the full suite.

The recommended route retains one normal economy-enabled production path and one
active regression contract. Historical test source is retained as evidence, while
the active assertions evolve only with authorization. An economy seal is a
regression oracle after review, never the independent oracle for its own creation.

## 4. Exact golden differences and complete C1-C3 resolution

### Existing recorded comparison

Indices below are zero-based frame-list indices, not simulation ticks.

| Scenario | Historical -> current frames | First difference | Recorded boundary index | First differing current message |
|---|---|---:|---:|---|
| `single_surrender_shutdown` | 48 -> 144 | 43 | 0 | 255, before the historical 235 |
| `single_requeue_fresh_match` | 50 -> 146 | 43 | 0 | 255, before the historical 235 |
| `single_stall_catchup` | 46 -> 80 | 44 | 1 | 366, before the historical 235 |
| `paired_lost_hall_shutdown`, peer 0 | 44 -> 139 | 43 | 0 | 255, before the historical 235 |
| same, peer 1 | 50 -> 147 | 43 | 0 | 255, before the historical 235 |

The record reports 11 wholly identical scenarios, four divergent scenarios, 1,427
current frames versus 1,009 historical frames across all sessions. The identical
scenario names/counts are in `golden_comparison.json`; preserve all 15 in the new
gate, including fountain and requeue, which C1 does not currently select.

**CONFIRMED from decoding existing artifact bytes:** the historical first changed
235 has tick 427,733 in surrender/requeue/paired, 59,733 in stall, and every hero
row is `[guid, 30000, 30000, 0, 0]`. The replacement first 255 contains HP
`2322.8798828125`. Stall's first 366 contains EXP/current-total
`179.19900512695312` for each hero, the float32 representation of 179.199.

**INFERRED by static arithmetic from current code, not captured post-change 235
bytes:** first lump payout gives 479.199 gold in stall, so 235's gold/total fields
must both be 47,919; the 428 s jump gives 1,583.199, so both fields must be 158,319.
Bounties remain zero. These large-jump values differ from an ordinarily polled
match because the source-shaped phase applies its newly selected rate to the
entire accumulated delta, consuming one rate point per firing. At normal 39 s the
row must instead be `[guid, 30300, 30300, 0, 0]`.

The existing comparison saves only the first mismatching pair and summary counts,
not a complete 7G-2B post-change trace. It therefore cannot establish an exhaustive
byte diff now without a new replay, which this planning pass forbids. New output
must account for changed 235 values, 366, 262, 255, 256, 261, recipient-only 92,
and the economy fields in 230/results. No claim that only those bytes changed is
accepted until the complete comparison below passes.

### C1: single-session historical frames

Location: `test_phase7g2a_runtime.JournalTests.`
`test_single_session_frames_match_the_sealed_prechange_bytes`, lines 170-180.

- **Intent:** the scheduler preserves outbound bytes/order for eight selected
  scenarios. Exact conflicting assertion is
  `self.assertEqual(sessions[0]['frames'], expected)` inside the scenario subtest.
- **Observed conflicts:** `single_surrender_shutdown` and `single_stall_catchup`.
  `single_requeue_fresh_match` diverges in the phase replay but is not in this
  test's tuple. It must still be covered by the replacement phase gate.
- **Smallest defensible evolution:** retain all eight names, fixture clocks and
  historical data. Leave the six unaffected full-list comparisons exact. For the
  two affected scenarios, replace full-list equality with a versioned assertion
  helper that proves both the unchanged historical projection and the exact new
  progression contract. Add requeue coverage in the new 7G-2B suite. Do not shorten
  surrender/stall to avoid salary or drop them from the tuple.
- Preserve the historical bytes/order of every unaffected event. For each 235,
  compare tick/flags/multiplier/unit ordering and all non-economy fields exactly;
  derive current gold/total/bounties independently. Check every added message's
  payload, multiplicity, recipient and position, not an opcode allowlist. For
  230 retain exact schema/reason/faction/base and derive changed result fields
  from authoritative end-state expectations. Check OVER freeze, one shutdown,
  reward retention and fresh requeue state separately from the byte projection.

### C2: paired historical frames

Location: same class, `test_paired_frames_match_the_sealed_prechange_bytes`,
lines 182-191. Exact assertion:
`self.assertEqual(sessions[index]['frames'], expected['frames'])`.

- **Intent:** preserve both recipients' output and order in four paired scenarios.
  Only `paired_lost_hall_shutdown` conflicts today. There is one failing subtest
  entry because the first session assertion aborts its body, not proof that the
  second recipient is correct.
- **Evolution:** retain all four names and exact equality for the three movement/
  concurrency scenarios. For lost-hall, assert exactly two sessions, validate each
  independently using C1's field-aware contract, and retain the departure and
  teardown assertions. Accumulate failures so one peer cannot hide another.
- Prove a single shared payout/state transition per due phase with both drivers,
  while each connected recipient receives each eligible ALL event once. Each human
  receives only its own 92. A departed lane stops movement; its retained hero still
  receives salary while a survivor drives. No delivery to a closed peer or departed
  hall callback. The barrier releases state once; survivor shutdown remains exact.

### C3: queued events drain after OVER

Location: `test_phase7g1_match_end.GameOverIntegrationTests.`
`test_queued_journals_drain_after_over`, lines 247-256.

- **Intent:** a combat event queued before OVER survives and is delivered, with
  the session cursor advanced. It appends `('queued', request(999))`, advances
  match-end to 428,000, suggests surrender, then updates to 434,000.
- Exact assertions: `assertIn('queued', [name for name, _ in frames])` and
  `assertEqual(start.combat_cursor, 1)`. The recorded actual cursor is **96**.
  Salary adds combat events before the OVER transition, so one is no longer the
  journal length. Hardcoding 96 would repeat the same faulty premise.
- **Replacement:** retain the queued frame object/encoded bytes and its source
  event index. Require exactly one matching `(name, bytes)` in the first drain,
  in source journal order. Under `runtime.lock`, require the session's mirrored
  combat cursor to equal the runtime combat cursor and `len(combat.events)`, and
  its journal cursor to equal `len(runtime.journal)`. Assert the queued index was
  consumed and all eligible events through those cursors were delivered once.
  A repeat update at the same time and a later update during frozen OVER must
  deliver no queued copy and advance no combat state. Check shutdown delivery
  separately so its permitted end events do not invalidate that assertion.
- Add a paired, crossed-driver drain/shutdown regression to preserve 7G-2A F1's
  atomic cursor mirror. Compare recipient-filtered journal slices and exact
  sequence/multiplicity, not just sets or `cursor >= 1`.

### Required added boundary scenarios

| Window/path | Mandatory source/test or golden proof |
|---|---|
| 38,000 / 38,999 / 39,000 | Regular 15 Hz advancement; unchanged 300 gold/no salary before activation; one +3 payout, exact 235 30300 and one 366 afterward |
| 88,000 / 89,000 and 160,000 / 161,000 | Levels 1 -> 2 (EXP 2), then 2 -> 3 (EXP 0); exact growth, notification order/rounding, owner 92 and level-scaled attack timing |
| 428,000 through OVER/shutdown | Both ordinary advancement and the preserved long-jump fixtures; independently calculated rewards/results, no economy after OVER, exact end notification and shutdown counts |
| Stall/catch-up | Existing 66 -> 60,000 path plus a stall after salary activation; paid delta plus retained accumulator, next payout, rate-boundary crossing, no duplicate 235/366 from stale drivers |
| Paired fan-out/disconnect | Two real fixture sessions, concurrent/crossed driver timestamps straddling 39/89 s, divergent drain cursors, owner-only 92, survivor salary after departure, F1/R1 teardown |
| Requeue/isolation | Close first match, allocate next via existing lifecycle, fresh mutable salary lists/attributes/spell points/journals/cursors; no replay of old state. Separate two-runtime test for accidental shared mutable objects |
| Coincident attack/kill and salary | Hit or lethal drain in a salary/level frame; exact EXP ratio/grant, gold sync timing, one kill/reward, one ordered mod flush under the chosen policy in section 6 |

Keep all existing rate/max-level/regen/fail-closed tests. Add missing exact 600/601 s
EXP checks. The current test called `test_two_drivers_do_not_double_pay` repeats
one session at the same timestamp; it is not a paired concurrent payout test.
Supplement it; do not claim ten-player transport/live proof from ten hero rows.

## 5. Historical seal and runner policy

**Proposed authorization boundary: two active test files and new phase-owned
assertion/runner/evidence tooling. No historical manifest or recording edits.**

1. Before an authorized edit, preserve exact current on-disk bytes of the C1/C2 and
   C3 files under this phase's `historical/`; verify them against the historical
   pins, including their actual newline bytes. Original SHA-256 values are:
   - `test_phase7g2a_runtime.py`:
     `c778319ee70573b661ed6f3b50fbb7fcc73065cf1ff3a03e87097ab5d38812c0`.
   - `test_phase7g1_match_end.py`:
     `64179a6a9fc093610a14c948fd873a94178428a8e6281f2d1854ac68f1b724fd`.
2. New phase decision record must cite the owner's actual response, scope,
   rationale, exact methods, old/new hashes, preserved paths and precise diff.
   Do not edit the previous rejection to look like approval.
3. Preserve 7G-2A's manifests, 7G-1's closure seal, all checkpoints, previous
   supersession and current pre/postdecision records. Do not repeat 7G-2A's
   seven-manifest rewrite cascade. Resolve historical pins against archived
   original bytes and record the live-path replacement explicitly.
4. Create a **versioned phase runner**, e.g. `run_tests_rescoped.py`, rather than
   quietly giving the old result a new meaning. The existing runner currently
   checks the 152 baseline pins with only the old eight-path allowance; its
   `phase_supersessions()` allowance is applied to the 11 implementation pins,
   not to the baseline C3 test pin. Merely adding a phase decision JSON will not
   authorize C3 there. It also does not pin its phase decision file and does not
   pin the inherited C1/C2 test source. Close these holes in the new runner.
5. Pin the new decision record's literal SHA-256 and the exact two test target
   paths. Require old hash, archived bytes and approved new hash all to match.
   Reuse the independently pinned eight-path 7G-2A allowance unchanged. Check
   all other inherited test/evidence pins exactly, including unchanged 7G-2A
   implementation-test sources; separately pin current production/data/tools.
   No arbitrary declared path, missing record, missing oracle or missing assets
   may downgrade the gate to a skip or pass. Tamper probes use scratch copies.
6. The new runner discovers the full current dev/persistence/combat suites with
   C1-C3 revised, verifies all 15 golden scenarios and produces labelled records
   at new paths. N1 remains the only expected failure; zero other failures,
   errors, skips or unexpected successes. Report actual counts after additions,
   not a promised 577. Preserve old runner/output as the rejected attempt record.
7. Record complete new traces with match generation, event-generation tick/frame,
   scope and recipient, plus payload bytes and independently expected state.
   Requeue must reset its time origin. Use emission metadata, not final batch
   capture time, to partition unchanged/economy output. Validate session and
   scenario sets, field-level changes, unaffected frame order and exact state.
   Review the allowed deltas before sealing 7G-2B. Repeat to a fresh path to check
   determinism; never regenerate an existing seal in place.

These rules preserve historical meaning without asserting that historical
manifests verify a newer implementation in place. An authorized new manifest may
reference old manifests and the explicit resolution record; old manifests do not
need to point forward. F5 stays exactly the previously disclosed exception.

## 6. Scope contradictions and bounded review actions

### Catch-up: source semantics versus the full-wall-time promise

**CONFIRMED:** recovered `gcore/combat_update.py` (`61ccb70a.py`, lines 325-337)
passes the complete phase accumulator to salary, then resets it to zero.
`unit_system.py` (`6832c884.py`, lines 1621-1665) chooses one new rate point per
call and applies that rate to the whole supplied delta. The original host's
stall treatment is **UNKNOWN**; the five-frame replay/lump policy is **INFERRED**.

Current `_lump` accumulates backlog but does not fire phases. In the 66 -> 60,000
fixture, the first replay frame fires at 59,733 with accumulated delta 59,733;
four later frames leave **267 ms pending** in `phase_1000` at 60,000. The first
payout is 179.199 gold, not 180. The code does not show those 267 ms being discarded
or permanently lost. Reset-without-carry is not the same as throwing away time:
the firing uses the entire accumulator. Add a conservation/next-firing test.

**Recommended revised gate:** pay the exact accumulated delta at phase firing;
retain subsequent sub-period time for the next firing; consume at most one rate
point per firing. Explicitly replace the scope's unqualified "N seconds pays
N x rate once" promise with this phase rule. Do not force a full wall-time payout
or integrate rate intervals piecewise solely to match the prose. Stalls that span
activation/rate changes follow the source call rule, not ordinary 39/89/161 s
timelines. This policy revision needs owner approval under decision 2.

### Event order: an actual supported-path policy choice

Source order is damage -> regen -> salary/level-up -> **235 -> 58 -> 261 -> death
drain**. Current code still bundles damage/58/death inside `CombatDamage.advance`
before regen/salary, then emits 235 and flushes 261. The planned split in the
scope was not implemented. Calling this only a cosmetic 235-position difference
is incomplete: a kill coincident with salary can use a different level-difference
EXP ratio, level-up timing and gold/result state.

**Recommended bounded contract:** retain the legacy combat-block-before-235
ordering for this continuation, as the scope's section 6.3 exception permits,
and explicitly label the whole relevant ordering as reconstruction policy. Do
not claim source phase-order equivalence. Require the coincident kill/salary test
to calculate kill EXP from pre-salary levels, then salary/level transitions, exact
235 including that kill's gold, and one final combined mod flush. Level-scaled
attacks on following frames use the new stats; a cast already in progress and
its rescaled cooldown need independent source checks.

Opus must inspect whether this retained policy is correct for the bounded client
contract, including multiple level-ups in one frame, paired delivery and OVER.
If a concrete correctness bug requires the original planned phase split, stop
and propose the exact additional byte/state differences for owner approval.
Do not silently widen C1/C2's approved delta set or retain a broken policy merely
because it preserves an old recording. Approval of decision 2 accepts a labelled
ordering deviation, not original-server parity.

### Remaining genuine implementation/review risks

| Risk | Required bounded action |
|---|---|
| Level-1 exactness versus genuine higher levels | Preserve exact 100 damage, attack speed `1.0010000000000001`, cooldown 999/full animation rate and existing rejection tests. Independently verify level-2/3 damage/cooldowns 994/989, a kill that itself crosses an EXP threshold, and enemy-average ratio cases other than 1.0 |
| Speed change during a cast | Inspect cast-rate lifetime versus remaining-cooldown rescaling from `attr_trigger`; test a real phase-induced transition mid-cast/cooldown, without globally changing level-1 timing |
| Attribute batching / dict order | Check max-HP/mana increments and 262 sequencing against `AddUnitExp`/`UnitLvlUp`; sorted growth/GUID order is deterministic project policy, Python-2 iteration order UNKNOWN. Do not equate deterministic project bytes with original-server order |
| Float encoding | Assert exact authoritative double arithmetic and existing float32 wire results; 261 uses integer x1000 packing. No looser tolerance or new float64 packer just to erase a rounding difference |
| Recipient event API | Verify 92 reaches only its owner through runtime drain. `frames_since` intentionally excludes recipient events; audit production/direct callers so fallback shutdown paths neither lose eligible events nor replay them |
| Ownership / extensibility | Separate runtime/hero mutable state, fresh copied rate lists and exactly-once payouts under actual two-session threads. Economy code should iterate heroes/owners without a one/two-human assumption; paired transport remains bounded to two humans |
| EXP-pool / fixture restriction | Keep unsupported shared rewards and non-empty pools fail-closed. The implemented bonus is unreachable on the supported path; do not claim full pool behavior. Controlled direct-damage and organic paths have distinct accepted guards |
| Match end | Preserve F1 atomic mirror/drain, R1 lost-hall barrier, pending socket-closed shutdown, exact 236/237/230 counts, frozen combat and fresh results/requeue with enlarged journals |
| Live observation can itself stall simulation | `run_live.py` calls screenshot/ADB capture synchronously in the gateway poll, with timeouts exceeding the 19 s level-3 margin. Move capture/observation off the driving thread in future phase tooling, record immutable milestone output, and prove capture does not manufacture lag-lump behavior |

No 7H/7I/7K, AI, persistent progression or general multiplayer work is introduced.

## 7. Updated acceptance gates, proposed and not approved

| Tier / gate | Mandatory closure requirement | Current status |
|---|---|---|
| Source/test S1 | Verified pinned source/data derivation, exact level-1 equivalence, normal salary/levels, regen clamps/no notify, owner-only spell state, supported higher-level attack and kill rewards | Implementation/tests exist; bounded follow-up and independent review required |
| Source/test S2 | Exact catch-up/phase policy from section 6, coincident-event checks, real paired drivers, isolation, OVER/cursor/teardown/requeue | Coverage incomplete; policy approval pending |
| Source/test S3 | Full versioned current runner, only N1 expected, no other failure/error/skip/unexpected success | Blocked by C1-C3 authorization; socket reproducibility also unresolved |
| Golden G1 | All 15 scenarios; complete bytes/state mapping; unchanged regions exact; every changed field/event independently justified and reviewed; new repeatable seal | Existing split comparator insufficient; new authorization pending |
| Live L0 | Guest-only entry demonstrated with fresh account proof chain and restore, as companion prerequisite | Blocked, not started here |
| Live L1 | One ordinary original-client match inside stock 180 s: 235/366 at 39 s, level-2/3 262/UI at 89/161 s, correlated receiver success/errors, integrity | No economy live evidence; remains mandatory unless owner explicitly changes evidence tier later |
| Integrity I1 | All old seals/tests/evidence archived/pinned per section 5; new decision/runner tamper checks; secret audit; DB retained and byte-identical device restore | Historical pins checked read-only; fresh continuation checks pending |
| Closure I2 | Independent Opus implementation AND architecture review, frozen original findings, bounded fixes and verification; canonical docs then owner commit/push decision | Not performed; this proposal is not that review |

Regen remains source/test tier: the supported live path leaves heroes full and
provides no authentic damage/resource-spend trigger. 92's Captain America payload
is unchanged at levels 1-3; require correct delivery, not an invented visible
upgrade-button change. Live surrender at 428 s is outside the stock window:
retain 7G-1 live evidence plus current deterministic regression, without claiming
a new live surrender proof or lengthening the gateway.

### Bounded fixture reproducibility after authorization

Keep economy defects, C1-C3 contract conflicts and socket failures as separate
categories. Ten recorded errors are WinError 10053 in pregame, selection-accept
and startup fixtures. Environment causation is **INFERRED**, not proven simply
because a standalone run reportedly passed.

Run up to three matched trials of those unchanged fixture classes on a preserved
`3b92fbd` tree and the current tree with the same venv, launch context and process
lifetime; record source hashes, command, interpreter, ports, server-thread exit/
exception and DB availability without secrets. No old full-suite runner and no
overwrite of accepted records. Retain DB data and initial running/stopped state.
Then require two consecutive clean full versioned current-suite runs with new
labels. Keep every failed attempt. No retry-until-green, timing relaxation or
extra expected failure. If matched failures persist or differ by tree, stop the
fixture investigation at that evidence boundary and report the actual cause or
remaining UNKNOWN; do not wave them away as economy-independent.

## 8. Bounded continuation sequence

1. Owner records decisions below. Until then economy, tests, manifests, seals,
   device and DB stay frozen. Login prerequisite can be separately authorized;
   that does not authorize economy edits.
2. DeepSeek prepares the two-file supersession, independent expected-value
   assertions, original-byte archives and versioned runner. Implement only the
   listed missing coverage and concrete scoped defects. Preserve all scenario
   names; no broad architecture rewrite or carried-gate repair.
3. Run bounded fixture reproduction and labelled full/golden checks, with exact
   counts and complete differences. Resolve catch-up/ordering wording and active
   docs as explicitly approved. Do not seal arbitrary current output as expected.
4. Execute the authorized guest prerequisite separately, economy frozen while it
   is diagnosed. Once L0 passes and the implementation is stable, perform one
   owner-attended economy run per the companion plan. Capture no personal
   identity and stop on unanticipated account requirements.
5. Opus independently derives expectations, reviews implementation **and
   architecture**, writes original findings before repairs in this phase's
   `FINAL_REVIEW.md`, preserves those findings, then adds a repair/verification
   addendum. Scope includes order, attributes, clocks/locks, fan-out/cursors,
   provenance/runner tamper resistance and capture behavior. Repair bounded bugs;
   reopen scope for new policy changes. Verify required tests after repairs and
   identify evidence invalidated by a repair before requesting further live work.
6. Only after all approved gates pass: publish updated phase report/package/
   unresolved and canonical current state, audit secrets, and give the owner a
   concrete commit path list. The owner decides when to commit/push. This task
   grants no Git publication authorization.

## 9. Confidence, carried issues and pass integrity

**CONFIRMED:** local Git state/pins, recorded counts and exact assertions,
comparator limitations, source phase rules, missing account proof files/creation
events, and successful earlier guest login without SDK UID. Prior live/integrity
facts are explicitly existing evidence, not newly rerun observations.

**INFERRED:** recommended regression contract, retained ordering policy, pending
phase-time interpretation of catch-up, and restoring the missing proof watcher as
the best first login remedy. That remedy has not been run and is not guaranteed.

**UNKNOWN:** original dedicated-server behavior/parity; external scheduler cadence/
ties; original Python-2 iteration order; current SDK internal/account-store state;
whether a fresh guest replay will encounter another blocker; root cause of socket
fixture aborts. Client `RUN_ENV_SERVER` remains a stand-in. No native claim added.

N1, F2 WAN remainder, F4 duplicate-selection gate, 7G-2A F4 single-flusher
invariant, F5 historical exception, F10 pending MatchEnd driver, UDP/KCP,
reconnect, D1-D3, full fog/AOI and journal compaction remain carried. No gate is
weakened or pulled into this milestone.

This pass writes only this proposal, its login companion, and scoped current-state
corrections/pointers in HANDOFF/ROADMAP. All pre-existing implementation, tests,
records and manifests stay intact. Validation is read-only hashing, artifact/
source inspection and document secret checks; tests, native and live runs were
not rerun.

Document verification: four touched files scanned in memory against four retained
secret values, credential/email patterns and local links; zero matches or broken
links. The old `secret_audit.json` was not overwritten. The other **1,529
non-ignored files** have an identical before/after aggregate path/content SHA-256:
`1cfbe34059c2e0c8c2b39fcdd60f718f4fc3080a56f9316c5071356a496c0e85`.
This checks the pass's local changes, not device/DB state or an implementation
acceptance gate. Ignored private evidence was read only.

Paths touched in this pass:

- `analysis/phase7g2b-economy-leveling/RESCOPE.md` (new).
- `analysis/phase7g2b-economy-leveling/LOGIN_UNBLOCK_PLAN.md` (new).
- `HANDOFF.md` (scoped status corrections and proposal pointer).
- `ROADMAP.md` (proposal pointer; approval still pending).

Final `git status --short` below includes the pre-existing uncommitted
implementation. Only the four paths above were written in this pass. The two new
documents are inside the already untracked phase directory; the index is empty.

```text
 M HANDOFF.md
 M ROADMAP.md
 M server/combat_gateway/README.md
 M server/combat_gateway/basic_attack.py
 M server/combat_gateway/combat_damage.py
 M server/combat_gateway/match_runtime.py
?? analysis/phase7g2b-economy-leveling/
?? server/combat_gateway/economy_data.json
?? server/combat_gateway/hero_attributes.py
?? server/combat_gateway/match_economy.py
?? server/combat_gateway/tests/test_phase7g2b_economy.py
```

## 10. OWNER DECISIONS REQUIRED

**No decision below has been silently made. The previous rejection remains binding.**

1. **Approve C through A? Recommended: yes.** Explicitly authorize intent-preserving
   C1-C3 revisions in the two named accepted test files, preserved originals,
   strict two-target supersession, versioned current runner and new reviewed
   phase seal under sections 3-5. All old manifests/seals stay unchanged. If no,
   select B with its explicit two-track acceptance semantics, or retain blocked
   status. An unchanged old suite cannot be green against normal economy matches.
2. **Approve the revised behavior gates? Recommended: phase-delta catch-up with
   pending remainder and explicitly labelled legacy combat ordering**, with the
   exact tests/review stop condition in section 6. This revises the full-wall-time
   stall promise and acknowledges more than a cosmetic source-order deviation.
   If source phase order is mandatory instead, request a separately bounded
   phase-split proposal before implementation; do not silently choose it here.
3. **Authorize the separate guest-only LIVE-UNBLOCK prerequisite? Recommended:
   owner-attended replay of the existing fresh proof-release path, no personal
   Google identity, followed by one 180 s economy run only when L0 is satisfied.**
   If guest entry cannot be restored within its bounded plan, pause mandatory
   live proof and bring back an explicit alternative evidence-tier decision.

After the owner decides, DeepSeek implements within the approved bounds; Opus
reviews later. This planning pass stops here.
