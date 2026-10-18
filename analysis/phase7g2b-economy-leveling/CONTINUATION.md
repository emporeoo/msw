# Approved 7G-2B continuation: Codex implementation handoff

2026-10-18. **Approved source/test continuation, separate guest prerequisite and
one-client economy proof completed. Ready for Opus implementation/architecture
review. NOT BOUNDED-COMPLETE; independent review has not occurred.**

The owner approved all three decisions in [RESCOPE.md](RESCOPE.md) section 10 in
this conversation and explicitly asked Codex to implement the continuation.
[owner_approval.json](continuation/owner_approval.json) records that authorization
and pins both approved planning documents. Their bytes remain unchanged.

## 1. Authorship and preserved state

DeepSeek authored the original six production/data files, the original 46 economy
tests, extractor and first phase tooling. **Codex changed none of those six
production/data files or the original 46-test file.** Their entry hashes are in
[entry_hashes.json](continuation/entry_hashes.json), and the 39-file entry snapshot
is retained under ignored `private/continuation/deepseek-before/`. It includes
the original report/package and failed-run records. Keeping it private also
avoids republishing identifying text in an old account-picker report.

Codex authored:

- The narrow C1-C3 revisions in the two approved inherited test files, original
  bytes under `historical/`, and [test_supersession.json](continuation/test_supersession.json)
  with exact original/current hashes and diffs. Scenario tuples are unchanged.
- `server/combat_gateway/tests/economy_oracle.py`, a data/formula oracle that
  checks exact economy output and state before projecting historical behavior.
- `test_phase7g2b_continuation.py` (13 cases) and `test_phase7g2b_tooling.py`
  (15 cases), separate from DeepSeek's 46 cases.
- [run_tests_rescoped.py](run_tests_rescoped.py), [golden_rescoped.py](golden_rescoped.py),
  and phase-local continuation tooling for fixture diagnosis, fresh guest proofs,
  reversible device sessions and asynchronous capture.
- Current phase/canonical documentation and separate continuation evidence.

No APK/OBB/NPK, recovered source, native project, credential, database row,
historical manifest, prior golden recording or previous rejection record was
edited. Three owner-attended guest rehearsals and one separate economy run used
reversible loose overlays and the original launcher, each followed by verified
byte-identical restore. No Git
stage, commit or push occurred.

## 2. Regression and golden results

| Record | Run | Pass | Fail | Error | Expected | Skip / unexpected success |
|---|---:|---:|---:|---:|---:|---:|
| `continuation/tests-codex-final-1.json` | 603 | 602 | 0 | 0 | 1 N1 | 0 / 0 |
| `continuation/tests-codex-final-2.json` | 603 | 602 | 0 | 0 | 1 N1 | 0 / 0 |
| `continuation/tests-codex-live-fix-1.json` | 605 | 604 | 0 | 0 | 1 N1 | 0 / 0 |

The first two are consecutive runs against the same frozen source pins and runner hash
`2e744660bc05e318f6d519c2ff2209ece7de4e80a8833558c0bff95304cb55d3`.
Each has 106 dev, 19 real PostgreSQL and 478 combat cases. They predate a live
watcher fix and two regression cases. The latest run has 480 combat cases:
406 inherited, DeepSeek's 46 and Codex's 28, with the same dev/PG counts. All three
include all 15 golden scenarios. Latest frozen runner SHA-256 is
`2d6004d7a9f87938477c3d3c794547cae350fe0207563cb210adc110f727c231`.

New independently checked review candidate:
[golden-candidate.json](continuation/golden-candidate.json), **15 scenarios / 1,427
outbound frames**, SHA-256
`2df0c2dbc059ae731c0ca0e8482d99383d0d601522a09dcfaecd6ecdec497689`.
[golden-repeat.json](continuation/golden-repeat.json) is byte-identical. This is a
review candidate, not a claim of independently reviewed final closure. The
historical 7G-2A seal remains 1,009 frames and `a7b6c4e0...60218c`, unchanged.

Every candidate salary phase validates exact payload bytes, scope, order and
authoritative state against raw source-derived rows/formulas, not production
`HeroAttributes` or `MatchEconomy` methods. 235 is independently computed before
its historical projection. Added 366/262/255/256/261/92 frames are removed from
the projection only after exact validation. 230 permits only independently
derived economy result-field changes; the remaining schema/content is exact.
Non-economy output order and bytes match the historical seal. State projections
match the accepted 7G-2A postchange snapshots, preserving that phase's already
disclosed state exceptions. Exact session and scenario sets are required.

Candidate metadata records generation, emission tick, grid frame, runtime frame
stamp and audience. The legacy runtime stamps its final `loop.frame_index` on
replayed frames; the separate grid-frame field prevents that stamp from being
mistaken for each emission's logical frame. No runtime change was made for it.

Negative oracle tests demonstrate that a post-salary gold corruption and a 92
recipient leak are rejected before projection. Unchanged regions therefore do
not mask arbitrary differences after 39 s.

## 3. Approved catch-up and ordering contracts

**CONFIRMED in tests:** the 66 -> 60,000 stall pays 59,733 ms and retains 267 ms.
At 60,733 the next firing consumes a full 1,000 ms including that pending time.
A post-activation stall also conserves paid plus pending time. One overdue rate
point is consumed per firing. No wall-time or piecewise-rate salary policy was
substituted. The ordinary 39/89/161 s timeline is not asserted for long-jump
fixtures. Exact 600/601 s EXP-rate coverage was added.

**Approved reconstruction policy, not source phase-order equivalence:** the
existing combat block (damage, FX, death drain) runs before regen/salary, 235 and
the final combined 261 flush. A lethal hit in the 89 s frame now explicitly proves
kill-driven level-up before salary, EXP remainder 54, 491 gold/49100 sync, one
reward/death, one combined mod flush and one next-frame delete. A living target
proves the in-progress cast retains its rate while remaining cooldown rescales
at the actual salary level-up. No production phase split was introduced.

The supported soldier EXP bonus rows contain only ratios 1.0. Tests check those
source rows over varied enemy averages. Non-unity threshold/fallback cases are
explicitly **synthetic mechanism tests**, not invented gameplay evidence.

## 4. Socket fixture investigation

All three matched fixture trials passed on both preserved `3b92fbd` server code
and current code, ten socket cases per trial. See
[fixture_repro.json](continuation/fixture_repro.json). No old full-suite runner
was used, and inherited fixture sources were not edited.

The first three continuation full runs are preserved:
`tests-codex-1.json`, `tests-codex-diagnostic.json` and
`tests-codex-clock-diagnostic.json`: **599 / 588 pass / 0 failures / 10 errors /
N1** each. They predate four additional guard cases and the final frozen runner.
They are diagnostic iterations, not acceptance records. Runner/tools were being
edited during diagnosis; their ending file-hash fields must not be used as
complete executable-source provenance. Final runs freeze and hash the runner
at entry and have exact current pins.

The combined-run diagnostic first observes a leaked `MagicMock` after inherited
`RaceTests.test_two_clients_poll_while_input_and_teardown_race`. Later socket
fixtures see `monotonic_ns` at **1,716 ms** while `monotonic()` reads real elapsed
time. Gateways report `selection_period_expired`, then close the client socket.
This is not an economy assertion defect or an unexplained network failure.

[clock_pollution_effect.json](continuation/clock_pollution_effect.json) reproduces
all ten fixture errors with that exact captured mock value and all ten passes
after restoring the real clock. The standalone three-attempt probes in
`clock_leak_probe.json` and `clock_leak_confirmed.json` did not reproduce the
thread scheduling leak; their negative results remain intact. The latter filename
does not imply a positive result. The combined-run observation plus controlled
clock-effect experiment establishes the cause for these continuation failures;
the cause of every earlier historical abort is not retroactively proven.

The versioned runner restores a leaked mock **after** one of three explicitly
named inherited threaded clock-patch tests has finished. It does not change
their bodies, assertions, timeouts or intra-test behavior. Unexpected clock
mutation is an error, not a new blanket allowance. Two guard cases verify that
boundary. Both final runs happened to need no cleanup, and still passed. The
golden observer scopes its own mock restoration with an outer context.

## 5. Runner, provenance and rerun commands

The new runner pins the owner's approval, exact two-target supersession and both
plan files. It verifies preserved originals and approved new bytes, the unchanged
eight-path 7G-2A allowance, all 152 preserved pins and 17 inherited implementation
pins with exact declared replacements, and 56 current code/tool/evidence pins in
[current_hashes_v3.json](continuation/current_hashes_v3.json). It also verifies
the 39-file private entry snapshot. `current_hashes.json` and
`current_hashes_v2.json` are earlier freezes, retained without rewriting.
`runner_pre_live_fix.py`, `guest_proofs_pre_player_filter.py` and
`test_tooling_pre_player_filter.py` preserve exact pre-fix source. Historical F5
stays unchanged.

With the retained project DB running, use a fresh label:

```powershell
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/run_tests_rescoped.py opus-review-1
```

It refuses to overwrite a record/log. N1 must be the only expected failure, with
zero failures, errors, skips or unexpected successes. Expected negative CLI
parsing tests print usage/error text; the JSON result supplies actual counts.
Do not run an older phase runner or DeepSeek's pre-rescope runner against the
superseded active tests.

The runner recomputes all 15 source-checked goldens and requires exact candidate
bytes. For an additional explicit trace, choose a new filename under continuation:

```powershell
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/golden_rescoped.py --out analysis/phase7g2b-economy-leveling/continuation/golden-opus.json --compare analysis/phase7g2b-economy-leveling/continuation/golden-candidate.json
```

No original recordings/manifests or pre/postdecision results were rewritten.
Tamper tests use private temporary roots and reject extra target declarations,
changed originals/current tests, missing decisions and stale/wrong-root login
proofs. The active runner does not grant arbitrary mismatches from an unpinned
decision file.

## 6. Guest-only prerequisite and live proof

**L0 and L1 have observed evidence, with limits below; review remains pending.**
The owner attended the guest-only rehearsals.
[guest_attempts.json](continuation/guest_attempts.json) contains safe
event times, source/overlay hashes, explicit single-anchor clock mapping and
restoration references; raw logs remain ignored/private.

Attempt 1 reached CONNECTED and original AccountAvatar creation. The client
created replacement gates and closed 89.05 ms after server creation. The owner
reported several Enter Game presses. Repeated UI entry is a supported explanation
for the replacement gates, but not proof of their sole cause. The single corrected
retry used a fresh backup and epoch with one Enter Game press requested.

Attempt 2 reached fresh CONNECTED/created/promoted proofs, original login, retained
guest resolution, original PlayerAvatar ONLINE and original hall startup, with
empty SDK identity and zero client tracebacks/observer errors. A **Codex tooling
defect** then stopped the gateway as `guest_proof_failed`: the existing observer
calls both account and player creation `account_created`, and the new watcher
incorrectly treated the later PlayerAvatar record as the account. Stable hall
duration was not established, so this is not an L0 pass.

The corrected filter selects `AccountAvatar`, matching the established watcher.
No freshness/identity/schema predicate was loosened. Two new regression cases
check PlayerAvatar coexistence and continued rejection of an invalid account
registry. [watcher_fix_validation.json](continuation/watcher_fix_validation.json)
reproduces the original error and passes the corrected predicates against the
preserved log in an isolated offline directory. It writes no live proofs and
does not convert attempt 2 into a live pass. The full 605-case run passed after
the fix. Both guest attempts restored byte-identically; DB snapshots after each
match the original retained rows/profiles/timestamps/migrations.

The original attempt limit was reached and Codex stopped for the owner. The
owner explicitly authorized exactly one additional rehearsal with the tested
filter, then economy only after L0:
[additional_guest_approval.json](continuation/additional_guest_approval.json).
This extension is separate from, and does not rewrite, the original plan.

Attempt 3 passed fresh CONNECTED/created/promoted, original login, retained guest,
PlayerAvatar ONLINE, original hall startup and a five-second post-proof window.
The original hall UI was visually verified in a follow-up capture. The first
asynchronous screenshot shows loading; the later hall image follows the planned
gateway stop. This timing limit is explicit in
[guest_prerequisite.json](continuation/guest_prerequisite.json). Client errors
were zero. The prerequisite record was written only after byte-identical restore
and retained DB verification. No Google account was selected or identity injected.

The separate economy run used a fresh backup/root/epoch and the original normal
match UI, Captain America, no attacks, grants, time jumps or cutoff extension.
[economy-live-verified.json](continuation/economy-live-verified.json) checks all
four immutable states and received packets against the independent source oracle:

| Logical tick | Level | Gold | EXP remainder / total | Original completed 235 handler tick |
|---:|---:|---:|---:|---:|
| 38,000 | 1 | 300 | 0 / 0 | 37,965 |
| 39,000 | 1 | 303 | 3 / 3 | 38,971 |
| 89,000 | 2 | 453 | 2 / 182 | 88,981 |
| 161,000 | 3 | 669 | 0 / 470 | 160,950 |

All four received 235 payloads and receiver sync fields contain the corresponding
server tick. Exact checks cover **346 economy packets, two growth flushes**, every
hero's 366/262/255/256 and owner-only 92. Exact float32 health/mana at receipt are
checked separately from authoritative doubles. The complete **1,556-send prefix
through 161 s** matches original receiver arguments in order. Another 1,207
pre-existing fountain speed-mod packets in that prefix are separately identified;
they are not economy growth flushes. All **1,736** tracked original handlers over
the full run completed; receiver/observer/protocol/reference errors are zero.

Capture start delays were 8/457/13/21 ms and complete screenshot/log-pull durations
1,429/1,042/901/966 ms. These are capture windows, not timestamps of instantaneous
UI updates. Final gameplay is 180,000 ms / 2,700 frames, with zero dropped frames
or milliseconds. `boundary_close` occurs 180,034.0961 ms after gameplay entry;
the retained gateway then ends as `gameplay_active` after its normal 12 s grace.

Both successful drivers retain raw `hall_exit=1`: the old hall runner's success
whitelist omits custom `guest_prerequisite_ready` and `gameplay_active`. These are
not process exceptions. Acceptance here uses exact stop/events/receiver/state and
integrity evidence, not a rewritten exit code. Production whitelist is unchanged.

[live_ui_observations.json](continuation/live_ui_observations.json) records visible
300/303/453/669 gold, baseline level 1, owner's explicit confirmation of level 2
and its effect, and the captured level-3 indicator/light/arrow. EXP is a small
progress ring, not a numeric HUD counter; exact 0/3/2/0 is from original completed
receiver state. The still images preserve the ring but are not precise numeric
readings from it. HUD clocks 00:30/00:31/01:20/02:32 are kept distinct from logical
ticks. No screenshot clock was relabelled. 92 is unchanged at levels 1-3, so no
upgrade-button change is claimed. Regen remains source/test-only.

`economy-live-diagnostic1.json` is retained as the first successful analyzer pass.
The verified pass adds exact float32 and final cutoff/drop checks and corrects
an inaccurate diagnostic prose claim about null sync fields. Neither result is
an independent architecture verdict or proof of original dedicated-server parity.

Continuation tooling:

- `continuation/device_tool.py`: fresh per-session backups, exact retained-guest
  check, package/native gate, existing guarded endpoint overlay, original
  launcher and byte-identical cleanup. It does not touch recovered masters.
- `continuation/guest_proofs.py`: the demonstrated account creation/promotion
  predicates, now bound to the exact fresh run root and unique observer epoch.
  Wrong/stale epochs, missing response/current markers, stopped runs, unexpected
  schemas and present SDK identity fail closed. No credential is injected and
  no proof is fabricated to bypass a missing observation.
- `continuation/client_observer.py`: observes original receiver entry/completion
  for 235/366/262/255/256/261/92, logs economy state and an epoch marker, and
  assigns no gameplay/auth/UI state. It is newly authored overlay code compiled
  by the client, not recovered game code executed on the host.
- `continuation/live_driver.py`: separate guest rehearsal and economy modes,
  mandatory successful guest prerequisite before economy mode, stock 180 s combat
  cutoff, immutable captures on a worker thread. The capture-isolation test holds
  capture blocked while gateway polling and match advancement continue.

No further live attempt is needed or silently authorized by these results.
Personal Google account use, new SDK bypasses, remote-service interception and
unattended login remain outside scope.

## 7. Opus implementation AND architecture review

**Done:** [FINAL_REVIEW.md](FINAL_REVIEW.md) reports SOUND WITH REQUIRED FIXES. The seal
candidate is accepted and the documentation/evidence fixes are applied. In Part C the
owner accepted F1 as a limitation (deferred to 7K) and approved the F8 redaction. 7G-2B
is BOUNDED-COMPLETE. **The active runner is now `run_tests_closure.py`**: section 5's
`run_tests_rescoped.py` fails its v3 proposal pin after the redaction, by design. The
text below is Codex's pre-review request and is retained as written.

This document supplies implementation evidence, not an independent verdict.
Opus should preserve original findings before repairs in this phase's
`FINAL_REVIEW.md`, then add a repair/verification addendum. No such file was
authored by Codex.

Review specifically:

1. The independent salary/growth/wire oracle and exact allowed 235/230 deltas;
   state projections, session counts, recipient scoping and no masking after 39 s.
2. Intent preservation of C1-C3 and tamper resistance across historical/current
   pins. Do not broaden the existing F5 exception or rewrite historical seals.
3. The approved combat ordering and catch-up interpretation, especially kill EXP
   at a salary boundary, growth/float precision, cast-rate lifetime and rescaling.
4. Real paired drivers, exactly-once fan-out/cursors, disconnect salary, F1/R1
   teardown, fresh match state and unsupported reward guards.
5. Whether the runner's narrowly named clock cleanup is a sufficient containment
   of the proven inherited fixture defect; no assertion/tolerance was relaxed.
6. Freshness and identity fail-closed rules, the PlayerAvatar class-filter repair,
   device restore completeness and asynchronous capture. Inspect actual L0/L1
   evidence, UI/capture limits, exact receipt correlation and raw exit-code labels.
7. Authorship/diffs and claims: no original dedicated-server parity, no source
   phase-order equivalence, no live regeneration, no general ten-player transport
   or non-unity soldier-ratio gameplay claim.

Stop for owner approval before a major architecture change, a production phase
split or a new policy/scope decision. N1, WAN F2, selection F4, send-owner invariant,
F5, F10, UDP/KCP, reconnect, D1-D3, fog/AOI and compaction remain carried.

## 8. Integrity and remaining gates

DB was initially stopped and was started without reset. The final guard verifies
unchanged retained rows/profiles/timestamps/migrations, two accounts/two players,
and restores the initial stopped state:
[db_integrity.json](continuation/db_integrity.json). Four continuation device
integrity records cover login1/login2/login3/economy1, each with 113 documents,
config/packages/native/NPK byte-identical and guest retained. Staging is removed,
client stopped, and 22104/22105/22114/22115/55432 have no listeners.

The publication audit excludes unchanged historical `supersession_proposal.md`
because its account-picker prose contains pre-existing personal identifiers.
Its original is retained privately and hash-pinned; resolve its future publication
treatment before any commit. This is not a claim that every old prose file is
identity-clean. No publication occurred. No native probe, two-client live replay,
428 s live surrender or live regen was rerun in this continuation.

Independent Opus implementation/architecture review and candidate-seal acceptance
remain mandatory. Preserve original findings before bounded repair and verification.
No stage, commit or push; the Git index is empty.

Review entry: [OPUS_REVIEW_PROMPT.md](OPUS_REVIEW_PROMPT.md). Final hashes are in
`continuation/review_manifest_v2.json`, with closeout checks and the proposed-file
audit alongside it. The first manifest/creator are preserved; its inventory
stripped a leading status space and omitted HANDOFF. V2 uses the complete current
path set. This bookkeeping correction changes no implementation/test/live evidence.
