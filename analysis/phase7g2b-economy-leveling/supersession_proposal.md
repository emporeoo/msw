# 7G-2B focused blocking report — accepted-test supersession needed

> **Publication redaction (2026-10-18, owner decision F8):** one personal Google account display name and partial email address in section 4 were removed. The unredacted original is retained only in ignored private storage; hashes and provenance are in `closure/redaction_record.json`. No other text changed.

## 0. Owner decision record (2026-10-18)

| Question | Owner answer |
|---|---|
| Apply the three minimal supersessions? | **No — reject the milestone as scoped.** Salary must not be accepted as activating inside scenarios the sealed traces cover. 7G-2B needs re-scoping before any further work. |
| Original-client live proof? | **Attempt it now, owner present at the device.** |

Consequences recorded and applied:

* **No accepted test, manifest, sealed trace or closure seal was edited.** The four
  failing assertions stand. The suite is red by the owner's decision, not by an
  unresolved implementation question.
* The phase is **NOT BOUNDED-COMPLETE** and is **not closeable as scoped**. The
  implementation, data, extractor, tests and split golden gate remain in the tree as
  evidence for the re-scoping decision; nothing was reverted.
* The live attempt was made (§4) and is recorded in
  [live_attempt.json](live_attempt.json). It did not reach a match.

**What re-scoping has to resolve.** The conflict is structural, not cosmetic: the sealed
7G-2A traces are a byte-equality oracle for scenarios that jump to 428 000 ms, and passive
salary changes frames from 39 000 ms onward. Any future 7G-2B must pick one of:

1. **New baseline per milestone** — keep the 7G-2A seal as the 7G-2A record and add a
   7G-2B seal that the 7G-2B gate compares against, so no accepted test's premise changes.
2. **Time-bounded scenarios** — re-scope the sealed scenarios so none crosses a phase
   boundary, and move the OVER/requeue coverage to a scenario that starts after salary.
3. **Explicit economy-off fixture mode** — a documented, test-only match mode with salary
   disabled, used only by the sealed-trace comparisons. This is the option the phase prompt
   explicitly forbids as a way to pass tests, so it needs the owner to reverse that rule
   before it can be considered.

Option 1 is the least invasive and preserves every existing seal. It is not applied here
because it is a scope change, and the owner asked for re-scoping to be decided first.

2026-10-18. This file is the **owner decision request** required by the phase prompt's
stop rule. Nothing here has been applied: no accepted test, manifest or sealed evidence
was edited. The full suite currently reports **577 run, 572 successful, 4 failures, 1
expected failure (N1), 0 errors, 0 skips, 0 unexpected successes**
(`tests-predecision.json`).

Labels: **CONFIRMED** = reproduced here; **INFERRED** = reconstruction policy;
**UNKNOWN** = unresolved.

---

## 1. Why the four failures are not production bugs

Passive salary activates at match time **39 000 ms**. Every failing assertion is a phase
7F/7G premise that assumed the match never has gold, EXP or levels other than the start
values. The new behaviour is the milestone's purpose, and the sealed 7G-2A traces are
deliberately not rewritten.

The split golden gate (`golden_compare.py`, `golden_comparison.json`) proves the boundary
is exact:

| Scenario | Sealed frames | Frames now | First difference | Salary boundary frame | Frames before the boundary |
|---|---|---|---|---|---|
| `clock_only` | 3 | 3 | none | 2 | identical |
| `single_intro` | 28 | 28 | none | — | identical |
| `single_movement_collision` | 72 | 72 | none | — | identical |
| `single_fountain` | 113 | 113 | none | — | identical |
| `single_lifecycle` | 56 | 56 | none | — | identical |
| `single_damage` | 10 | 10 | none | — | identical |
| `single_attack_kill` | 133 | 133 | none | — | identical |
| `single_timer_boundaries` | 4 | 4 | none | — | identical |
| `single_surrender_shutdown` | 48 | 144 | 43 | 0 | identical (43 frames) |
| `single_requeue_fresh_match` | 50 | 146 | 43 | 0 | identical (43 frames) |
| `single_stall_catchup` | 46 | 80 | 44 | 1 | identical (44 frames) |
| `paired_movement_order_forward` | 58 / 59 | same | none | — | identical |
| `paired_movement_order_reverse` | 59 / 58 | same | none | — | identical |
| `paired_concurrent_drivers` | 59 / 59 | same | none | — | identical |
| `paired_lost_hall_shutdown` | 44 / 50 | 139 / 147 | 43 | 0 | identical (43 frames) |

The frames that appear only after the boundary are exactly the economy opcodes:
`NotifyAllUnitSalaryExp` (366), `NotifyUnitLevel` (262), `NotifyUnitHealth` (255),
`NotifyUnitMana` (256), `NotifyCombineUnitMod` (261), `NotifySpellLvState` (92). Nothing
before the boundary changed, in any scenario, in either session of a paired match.

---

## 2. The four conflicts

### C1 — `test_phase7g2a_runtime.JournalTests.test_single_session_frames_match_the_sealed_prechange_bytes`

* **Scenarios affected:** `single_surrender_shutdown`, `single_stall_catchup`.
* **Asserted contract:** every frame of every listed scenario is byte-identical to the
  sealed 7G-2A pre-change trace.
* **Why it can no longer hold:** both scenarios jump the match clock to 428 000 ms /
  60 000 ms, i.e. far past the 39 000 ms salary threshold. The 235 at 428 000 ms now
  carries the post-salary gold rows, and the frame stream carries the new 366/262/255/
  256/261/92 notifications. The change is the milestone.
* **Smallest supersession:** remove those two names from the compared tuple and let the
  new phase-owned split gate carry them. The remaining six names stay fully byte-identical.
  The sealed traces, `checkpoints/`, and the manifest are untouched.
* **Alternative considered and rejected:** comparing only the pre-39 s prefix *inside*
  the accepted test. That duplicates the phase-owned gate in an accepted file and makes
  the accepted test depend on a phase-7G-2B constant, which is worse than removing two
  scenario names.

### C2 — `test_phase7g2a_runtime.JournalTests.test_paired_frames_match_the_sealed_prechange_bytes`

* **Scenario affected:** `paired_lost_hall_shutdown`.
* **Asserted contract:** same as C1, for both sessions of the paired scenarios.
* **Why it can no longer hold:** identical reason; this scenario starts at 428 000 ms.
* **Smallest supersession:** remove `paired_lost_hall_shutdown` from the compared tuple,
  keep the three movement/concurrency scenarios fully byte-identical.
* **Evidence retained:** `golden_comparison.json` still covers it, with 43 identical
  frames per session before the first economy frame.

### C3 — `test_phase7g1_match_end.GameOverIntegrationTests.test_queued_journals_drain_after_over`

* **Asserted contract:** `self.assertEqual(start.combat_cursor, 1)` after one queued
  combat event is drained at 434 000 ms.
* **Actual:** `96`. The assertion is a *count of combat events*, and the same advance now
  produces the salary payout for ten heroes: one 366, ten level-up chains and one 261.
* **What the test is actually for (and still proves):** a combat event queued before OVER
  is drained to the session, and `combat_cursor` advanced past it. Both still hold.
* **Smallest supersession:** `assertGreaterEqual(start.combat_cursor, 1)`, with the
  existing `assertIn('queued', ...)` unchanged. This is a one-token change and does not
  weaken the drain contract.

### C4 — no fourth test; the run counts 4 failures because C1 reports one failure per
affected scenario (two sub-tests).

---

## 3. What the owner is being asked to approve

Approve **one** of:

1. **Recommended — the three minimal edits above** (two scenario-tuple trims and one
   `assertEqual` → `assertGreaterEqual`), recorded in a new
   `analysis/phase7g2b-economy-leveling/test_supersession.json` that the phase runner
   pins, with the original test bytes preserved under `historical/`. No historical
   manifest, no sealed trace and no 7G-1 closure seal is touched.
2. **Defer** the decision: the phase stays **NOT BOUNDED-COMPLETE** with four accepted
   assertions failing, and 7G-2B cannot be reviewed as green.
3. **Reject**: 7G-2B would have to be re-scoped so salary does not activate inside any
   scenario the sealed traces cover, which is not possible while implementing the
   milestone's own contract.

I have not applied option 1. The working tree contains only the implementation, the new
phase-owned tests and the phase records.

---

## 4. Original-client live proof — attempted, blocked at the client account boundary

Attempted on 2026-10-18 with the owner present, exactly as the owner asked. **No match was
entered**, so no live economy observation exists. Evidence:
[live_attempt.json](live_attempt.json), `private/live1..4/`, `private/s01..s14.png`,
`private/ui-actions.jsonl`.

### Setup that worked

| Step | Result |
|---|---|
| Device backup | 113 document hashes, ARM64 native present, retained guest present (`private/client0/`) |
| Reversible overlay | `prepare.py combat-observe` built and staged; `server_list` and `neox.xml` replaced |
| Gateways | hall `192.168.1.42:22104` and combat `192.168.1.42:22105` bound; stock combat boundary untouched |
| Client | title screen shows `Phase5A_DEV (Singapore and Malaysia)`; `Enter Game` reached the gate |
| Protocol | `connect_server` (method 2) received, `connect_reply` (type 1) sent, state `CONNECTED` |
| Overlay hooks | `PHASE5A/5B/5C/5D`, `LOGIN_COMPLETION`, `PHASE5_LOGIN_SUCCESS`, `PHASE6A/6C`, `PHASE7A/7B` all logged |

### The blocker

Four attempts, identical outcome. After `connect_reply` the client:

1. performs an HTTPS lookup against `https://g104na.update.easebar.com/server.list` and
   `account_control.list`,
2. receives a real **773-entry** account list,
3. refreshes the login server entry (`RefreshLoginServerEntry … auto_select=950104`),
4. returns to the title screen with `auth_uid_present: false`, `account=None`,
   `login_step: 3`,
5. closes the gate TCP connection without ever sending a login frame.

So the client stops at its SDK **account** boundary, one step before the hall. This is a
different boundary from the policy/Terms prompts the owner already accepted: it is an
identity question, not a consent question.

### Deliberate non-action

A Google Play "Choose an account" dialog appeared (personal account details redacted). It
was dismissed with BACK rather than selected. Signing in with that account would inject a
real Google identity into a flow the project documents as using only the retained project
guest and no SDK identity. Supplying an identity is an owner decision, not an agent action,
so the attempt stopped there.

### Restore

`device_session.py cleanup` ran and verified: 113 documents byte-identical, `neox.xml`
byte-identical, packages and ARM64 native unchanged, retained guest unchanged, overlay
removed (`dev-phase5a/script/game_hall/__init__.nxs`, `server_list`,
`localdata.before_login`), client stopped, `generated/` cleared. Recorded in
[device_integrity.json](device_integrity.json).

### What a future run needs

Either the owner supplies the account identity the client insists on, or the phase
establishes a documented way to reach the hall without it. The milestones to observe are
unchanged: 303 gold and the first 366 at 39 s, level 2 at 89 s, level 3 at 161 s, then a
byte-identical restore.
