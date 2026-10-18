# Phase 7G-2B independent implementation and architecture review

2026-10-18. Reviewer: Claude Opus 5.5 (Claude Code), independent of DeepSeek (original
production/data and 46 tests) and Codex (continuation, oracle, 28 tests, runner,
device/evidence tooling). Codex's implementation evidence is not counted as review.

Part A below is the **original review, written before any repair**. It is preserved
unchanged. Part B is the bounded repair/verification addendum.

---

## Part A: original findings and verdict (pre-repair)

### A.1 What was examined

- Operating docs: CLAUDE.md, HANDOFF, ROADMAP, CONTINUATION, RESCOPE, LOGIN_UNBLOCK_PLAN,
  owner approvals (`continuation/owner_approval.json`,
  `continuation/additional_guest_approval.json`), `codex_changes.json`.
- Production: full `match_economy.py`, `hero_attributes.py`, `match_runtime.py`, and the
  Git diffs of `combat_damage.py` and `basic_attack.py`. The six production/data files
  and DeepSeek's test file hash-match `entry_hashes.json`, so Codex did not change them.
- Recovered client source, read as text only: `exp_system` (`AddUnitExp`,
  `AddUnitsSalaryExp`, `UnitLvlUp`, `AddSpellPoint`), `unit_system` (salary, rate
  points, `InitGoldExpPerSec`, regen, `GetLevelDiffExpRatio`,
  `CalcGoldAndExpByHeroList_Monster`, `SyncGoldPer5Sec`, `UpdateFrame_UnitLevel`),
  `combat_update` phase order, `mod_system`, `mod_data` (`UpdateResult`,
  `PackNotifyData`), `attr_trigger`, `spell_system` (`StartSpellCooldown`,
  `NotifyUISpellCooldownWrapper`), `spell_comp`, and the 262/366/261 packers.
- Tests and tooling: `economy_oracle.py`, both continuation test files, the C1-C3 diff,
  `run_tests_rescoped.py`, `golden_rescoped.py`, `guest_proofs.py` and its pre-fix copy,
  `summarize_guest.py`, `record_guest_prerequisite.py`, `live_driver.py`,
  `analyze_economy_live.py`.
- Evidence: `economy-live-verified.json`, `guest_prerequisite.json`,
  `guest_attempts.json`, `live_ui_observations.json`, integrity, closeout and audit
  records. `review_manifest_v2.json` has 106 entries and all of them verify. Private raw
  guest logs were read locally only to check F2, and their hashes match the published
  `raw_evidence_sha256`. No sensitive content is copied here.

**Fresh regression (this review):** `continuation/tests-opus-review-1.json` reports
**605 run / 604 pass**, with N1 as the only expected failure. There were zero
failures, errors, skips or unexpected successes, and no clock cleanup was needed. The
golden replay matches `golden-candidate.json` byte-for-byte (SHA-256 `2df0c2db…7689`).
The pins are 152 preserved + 17 inherited + 56 current, and the target set is exactly
the two approved tests. The retained DB was initially stopped. It was started without
a reset for the run and stopped again afterwards. No live, device or native run was
performed.

### A.2 Independent arithmetic checks

All values below were recomputed from the source rows, not from production methods:

- The gold change point is `30*1000 + combat_vx_time 8000 = 38000` because
  `combat_vx == COMBAT_5V5_VX`. Only the first point is shifted, as in
  `InitGoldExpPerSec`. With strict `>`, the first paying phase is 39,000.
- Gold is 300 / 303 / 453 / 669 at 38 / 39 / 89 / 161 s. EXP totals are 0 / 3 / 182 /
  470: 3/s for 39–60 s, then 4/s from 61 s. The thresholds 180 and 290 are not
  cumulative, giving level 2 with remainder 2 at 89 s and level 3 with remainder 0 at
  161 s (`>=`). This matches the candidate, the oracle and the live receiver state.
- `UpdateResult` with the unused terms at zero reduces exactly to `org*(1+pct)`.
  `PackNotifyData` uses `int(x*1000)` with the org==calc collapse. The level-2/3
  attributes and the 994/989 cooldowns follow from these.
- The coincident-kill fixture gives total EXP 178 + 52 = 230 before salary, then level 2
  with remainder 50, plus 4 salary = **54**, and gold 453 + 38 = **491**. Kill EXP uses
  pre-salary levels, as the approved ordering policy requires.
- `GetLevelDiffExpRatio` (Python 2 integer division, first `<=` row, `lv_max` fallback),
  the kill path's `int(exp*ratio)` and `exp_infos` taken after `AddUnitExp`, and
  `UnitLvlUp`'s order (trigger 255/256, then 262, then 92, then averages) all match the
  source. The 262 wire form `(guid, lv, fake_level, exp, health, max_health, mana)` is
  the source `PackParms`.

### A.3 Findings

Severity is the reviewer's judgement. Every finding is labelled CONFIRMED, INFERRED
or UNKNOWN.

**F1 (Medium): source owner-only `NotifyUISpellCooldown` is omitted on the attack-speed
rescale.** CONFIRMED source. `attr_trigger._ModUnitAttr_AtkSpeed` calls
`spell_system.StartSpellCooldown(unit, atk_spell, cooldown=add_cooldown)` with the
default `is_notify=True`. For a non-ultra spell with an actor,
`NotifyUISpellCooldownWrapper` sends
`NotifyOne(player, 'NotifyUISpellCooldown', unit, spell_id, ui_slot, add_cooldown)`.
`MatchEconomy._rescale_attack_cooldown` rescales the deadline but emits nothing.

- **Reachable on the supported path.** A kill at the hit (about 267 ms into a 999 ms
  cooldown) that crosses a level threshold triggers it. So does a salary level-up
  while the attack cooldown is pending. Both are exercised in tests.
- **Not disclosed.** REPORT, unresolved and CONTINUATION describe the rescale as the
  source trigger.
- **Effect (INFERRED):** a stale client attack-button cooldown. The difference is about
  `left*(1-1.001/1.00568)`, roughly 3–4 ms at level 2.
- **Why the review does not repair it:** adding it means deriving a new opcode and
  packer and changing client-visible output with no live evidence. That is new scope,
  so it is an owner decision.

**F2 (Medium, evidence): the accepted L0 record carries an unexplained
`client_creation_schema_valid: false`.** CONFIRMED.

- `summarize_guest.py` still counts every `account_created` row. This is the same
  class-filter defect that the watcher fix removed from `guest_proofs.py`.
- In private attempts 2 and 3, the rows are one `AccountAvatar` (received_seq 1, stub
  and owner match) and one `PlayerAvatar` (received_seq 3). The `false` flag comes
  only from the PlayerAvatar row.
- `guest_prerequisite.json` (attempt 3, the L0 pass) and `guest_attempts.json`
  (attempt 2) publish `false` with no explanation in any document.
- L0 itself is not invalidated: the watcher's corrected `created` proof was written
  and the AccountAvatar row is valid. The record is misleading as published, though.

**F3 (Low): the rescale arithmetic is not in source operation order, and the tests use
tolerances.** CONFIRMED.

- **Arithmetic:** the source computes `100000/atk/100.0` and
  `left*1.0/old_cooldown*cooldown`. The implementation computes `1000.0/atk` and
  `left*cooldown/old_cooldown`. These differ in the last ULP for 1,718 of 1,998 sampled
  (left, level) pairs.
- **No observable effect (CONFIRMED by exhaustive check):** deadlines compare against
  integer ticks. Across all five heroes, levels 1–18 and left 1–1999 ms, the two forms
  round to different integers only at left = 1,934 ms. Maximum cooldowns are 999 ms
  and below, so that value is unreachable.
- **Tests:** both rescale tests and the regen tests use `assertAlmostEqual(places=9)`
  even though exact source arithmetic is available.
- No behaviour change is required. The REPORT should say "rescale equivalent on the
  integer tick grid" rather than imply bitwise source arithmetic.

**F4 (Low): the integer kill-EXP wire type deviates from source and is misdescribed.**
CONFIRMED.

- **Source:** `AddUnitExp` executes `add_exp *= self.newbie_exp_ratio` with the ratio
  1.0 (a float), so the source would send kill EXP 52 as the float `52.0` in 258/248.
  Salary EXP is a float anyway.
- **Implementation:** it skips the multiplication to keep the accepted 7F integer bytes.
- **Docs:** REPORT says "the salary EXP grant keeps the integer wire type… value
  unchanged". The grant concerned is the kill grant, and the source wire type is float.
- The value is numerically identical. Record this as a project byte-compatibility
  deviation, not source-exact behaviour.

**F5 (Low): health regen covers heroes only, but the source iterates every unit.**
CONFIRMED.

- **Source:** `UpdateFrame_UnitHealthRegen` iterates `unit_dict`.
  `MatchEconomy.regen` iterates `GetAllHeroes`.
- **Supported-path effect:** none. The only damageable non-hero is 7F target 4039, and
  its template mods `{6,14,1,8,9,15}` contain no `health_regen` (code 10), which is
  CONFIRMED from the data. Other non-hero units are not damaged on any supported path.
- **Disclosure:** not stated.

**F6 (Low, provenance wording): the oracle's independence is in its code, not its data.**
CONFIRMED.

- **Shared data:** `match_economy_data.json` (oracle ROWS) is byte-identical to the
  production `economy_data.json`. Extraction is verified separately by
  `test_extractor_reproduces_the_committed_data` and the 29 source pins.
- **Shared code:** the oracle also reuses the production `notify_frame` packer and the
  project's deterministic growth/GUID sort. The live receiver run, not the oracle,
  shows that the client decodes those bytes.
- The claims are true but should state this boundary.

**F7 (Low, provenance): the analyzer version that produced `economy-live-diagnostic1.json`
is not preserved.** CONFIRMED. `analyze_economy_live.py` was edited before the verified
pass. Pre-fix copies were kept for the runner, watcher and tests, but not for this
analyzer. The diagnostic record remains interpretable from its own fields. Only the
verified record is used for acceptance.

**F8 (Pre-commit blocker, already known): `supersession_proposal.md` is publishable.**
CONFIRMED.

- **Exposure:** `git check-ignore` does not match it, so a bulk `git add` of the phase
  folder would publish its identifying account-picker prose.
- **Pin constraint:** it is pinned in `current_hashes_v3.json`, so redacting it in place
  would break the active runner gate.
- **Proposed owner decision:** add the exact path to `.gitignore` before any commit.
  This keeps the pinned local bytes and the private original. Alternatively, redact it
  under a new pin version (`current_hashes_v4.json` plus a new runner version).

### A.4 Observations (no defect)

- **O1:** `MatchEconomy.salary` does not consult `combat.settlement_salary`. The source
  gates `UpdateFrame_HeroSalary` on `gaming_settlement_salary`. Nothing in the project
  sets it to False, so there is no behaviour difference today.
- **O2:** `match_runtime._scope` treats any tuple audience as RECIPIENT without
  checking the tag. Only `CombatDamage.events_since` produces tuples. This is fine now,
  but it is a narrow contract.
- **O3:** the live driver's milestone snapshots hex-encode the whole journal under
  `combat.lock` on the poll thread. It runs four times and the record shows zero
  dropped frames or milliseconds, which is acceptable for phase tooling. The
  screenshot/ADB work is correctly off-thread.
- **O4:** `exp_pool_bonus`, the non-unity `level_diff` branches, `modify_resource`,
  `lock_exp` and `fake_level` are thin source mirrors. They are unreachable or inert on
  the supported path and fail closed. This is acceptable source fidelity, not YAGNI
  growth worth removing.
- **O5:** NotifyUnitLevel/AddSpellPoint for computer heroes skips `aiHeroLearnSpell`
  (deferred to 7M, disclosed). `CombatDamage.frames_since` has no production caller, so
  its recipient exclusion cannot drop live output.

### A.5 Assessment by review area

1. **Economy deltas and the seal candidate: SOUND.**
   - The oracle derives every salary phase's payload, scope and order, and the
     authoritative state, before projection.
   - 235 rows are projected only after exact validation. 230 permits only the
     `lv`/`g`/`gpm`/`gp`/`is_max_g`, faction-total and `max_g` fields. All other
     frames compare byte-exact to the 7G-2A seal, with exact session counts.
   - Negative tests show that post-salary corruption and a 92 leak are rejected.
   - The allowed delta set was not widened. The candidate (15 scenarios / 1,427
     frames) is **accepted** as the 7G-2B regression seal. The goldens contain no
     attack path, so F1/F3 do not touch it.
2. **C1–C3 supersession: SOUND.**
   - The diffs are minimal. All scenario names stay. Six C1 and three C2 scenarios keep
     full-list equality.
   - C3 asserts exactly one byte-identical queued frame, mirrored cursors equal to the
     runtime and to `len(events)`, an identical drain, and frozen state on repeat and
     later updates.
   - The runner pins the approval, the supersession record, the original and current
     test hashes, the eight-path 7G-2A allowance, and the 152/17 pins. Both inherited
     implementation replacements must equal the current pins, and F5 is untouched.
3. **Catch-up and ordering: SOUND as approved policy.**
   - Catch-up pays the full accumulator and keeps the sub-period remainder, with one
     rate point per firing (source call semantics).
   - Combat runs before regen/salary, then 235, then one combined 261. This is labelled
     reconstruction policy.
   - Kill-at-boundary, multi-level and cast-rate cases are correct. A cast in progress
     keeps its start-time rate; the remaining cooldown rescales (F1/F3 aside).
   - No source phase-order or parity claim is made.
4. **Ownership, drivers and teardown: SOUND.**
   - There is one `MatchEconomy` per `CombatDamage` per match, with copied rate lists.
     All mutation happens under the runtime RLock.
   - 92 reaches only its owner through `drain(unit_guid)`. The cursor mirror and drain
     are atomic under the lock.
   - A departed hero is still paid without a duplicate payout. OVER freezes the
     economy, and requeue is isolated. Unsupported rewards stay fail-closed.
   - The boundaries are sound for two humans. Nothing assumes one or two humans in the
     economy itself.
5. **Clock leak: SOUND containment.**
   - Restoration happens only after one of three named inherited tests, and only for a
     `Mock`. Any other mutation becomes an error.
   - No inherited test body was changed. Neither this rerun nor the final Codex runs
     needed cleanup.
6. **Guest proofs and device evidence: SOUND, except F2.**
   - The epoch/run-root freshness, the stopped-run rejection and the SDK-identity
     fail-closed checks are intact. The AccountAvatar filter repair is minimal.
   - The extra rehearsal is explicitly owner-approved and recorded. Economy mode
     requires the L0 record.
   - Capture is asynchronous. Receiver correlation is exact over the 1,556-send prefix.
     The stock 180 s cutoff held, and all four device sessions restored byte-identically.
7. **Evidence limits: SOUND.**
   - **Claims made:** the EXP ring is not a numeric counter; screenshot windows are not
     logical ticks; level 2 is owner-confirmed and level 3 is captured.
   - **Recorded as-is:** raw `hall_exit=1` is explained and was not rewritten.
   - **Claims not made:** live regen, a new paired/surrender/native run,
     ten-human/WAN behaviour, or dedicated-server parity.

### A.6 Verdict (pre-repair)

**SOUND WITH REQUIRED FIXES.**

- **No correctness defect** in the approved economy, ordering, ownership or teardown
  contracts.
- **The seal candidate is accepted.**
- **Fixes the review can make:** F2 (evidence clarification without rewriting records)
  and the F3–F6 disclosures. These are documentation/evidence only.
- **Owner decisions:** F1 needs one (implement the cooldown notification in a bounded
  follow-up, or accept it as a disclosed limitation; the reviewer recommends accepting
  it given the effect of a few milliseconds). F8 needs one before any commit.
- **Proposed status after Part B:** bounded-complete once the owner accepts F1's
  disposition and resolves F8.

---

## Part B: repair and verification addendum

*(Appended after Part A was written. Part A is unchanged.)*

### B.1 Repairs applied (documentation/evidence only)

No production, test, runner, pin, seal, historical record or private file was changed.
Every pre-existing record keeps its original bytes.

| Finding | Repair |
|---|---|
| F2 | New hash-gated tool `continuation/opus_l0_schema_recheck.py` writes `continuation/opus_l0_schema_recheck.json`. Before reading, it checks each private log against the published `raw_evidence_sha256`. Result for attempts 2 and 3: one valid `AccountAvatar` row (seq 1, stub/owner match), with the other row `PlayerAvatar` (seq 3). The published `false` is a summarizer artifact. `guest_attempts.json` and `guest_prerequisite.json` are **not** rewritten. |
| F1, F3–F6 | Corrections added to the current-status headers of `REPORT.md` and `unresolved.md`. The historical DeepSeek text below those headers is untouched. |
| F8 | No change. The owner's decision is recorded in HANDOFF/unresolved. |
| Status | HANDOFF, ROADMAP and CONTINUATION section 7 now point to this review. |

### B.2 Verification

- **Full suite (pre-repair, same code as now):** `tests-opus-review-1.json`, 605 run /
  604 pass / N1 only. There were 0 failures, 0 errors, 0 skips and 0 unexpected
  successes. The golden output equals the candidate.
- **Pin gate after the documentation edits:** `run_tests_rescoped.verify()` passes
  (152 / 17 / 56 pins, exact two-target supersession). The repairs touched no code or
  tests, so the suite was not rerun.
- **Secret audit:** `continuation/secret_audit_opus-review.json` scanned 111 proposed
  files against 4 retained values, with 0 matches. `supersession_proposal.md` is still
  excluded (F8).
- **Retained DB:** it was initially stopped, was started without a reset for the suite,
  and is now stopped with data retained (port 55432 free).
- **Not rerun (not required for documentation/evidence repairs):** live client, device,
  native probe, paired live run, 428 s surrender, regen live. No evidence is invalidated
  by these repairs.
- `review_manifest_v2.json` is a historical inventory. HANDOFF, ROADMAP, REPORT,
  unresolved and CONTINUATION now differ from it by design.

### B.3 Final verdict

**SOUND WITH REQUIRED FIXES; the fixes within review scope are applied. The seal
candidate `golden-candidate.json` (SHA-256 `2df0c2db…7689`) is accepted.**

7G-2B becomes **BOUNDED-COMPLETE** once the owner makes two decisions:

1. **F1:** accept the omitted `NotifyUISpellCooldown` as a disclosed limitation
   (recommended), or authorize a bounded follow-up to derive the opcode/packer and add
   it, with live evidence.
2. **F8:** before any commit, either git-ignore
   `analysis/phase7g2b-economy-leveling/supersession_proposal.md`, or redact it under a
   new pin/runner version.

No stage, commit or push was performed.

---

## Part C: owner decisions and closure addendum

*(Appended after Parts A and B. Both are unchanged.)*

### C.1 Owner decisions (2026-10-18)

- **F1, approved limitation.** The omitted source owner-only `NotifyUISpellCooldown`
  on an attack-speed cooldown rescale is accepted as a documented 7G-2B limitation. It
  is not implemented here and is carried to Phase 7K skill/cooldown work for
  reconsideration.
  - **Finding stands:** the omission (A.3 F1) is CONFIRMED, and no complete UI-cooldown
    parity is claimed.
- **F8, approved redaction.** Identifying information is to be redacted from
  `supersession_proposal.md` before publication.

### C.2 Closure work

| Step | Result |
|---|---|
| Private original | `closure/redact_proposal.py` checks that the proposal is the pinned original (`bea648df…dc55`, which is also the entry-snapshot hash). It copies the file exclusively to git-ignored `private/closure/supersession_proposal.unredacted.md` and hash-verifies the copy. The entry snapshot holds a second private copy. |
| Redaction | One line changed: a personal Google account display name and partial email were replaced by "personal account details redacted". A two-line publication note was added after the title. All other bytes, technical content, owner decisions and chronology are unchanged. The new SHA-256 is `bf157552…69df`. The tool locates the line by hash and contains no identifier. The hashes and provenance are in `closure/redaction_record.json`. |
| Pins | `closure/freeze_pins.py` carries all 56 v3 pins. It refuses any change other than the recorded redaction, and adds 6 more: the reused rescoped runner, the redaction tool and record, the F2 recheck tool and record, and the new closure test. Result: `closure/current_hashes_v4.json`, 62 pins. `current_hashes*.json` v1–v3, all manifests, seals and earlier records are unchanged. |
| Runner | `run_tests_closure.py` is now the active runner. It reuses `run_tests_rescoped.py` only after verifying that file's exact SHA-256 (`2d6004d7…c231`), and pins the redaction record and the v4 pins. Its entry-snapshot check covers 38 of 39 files; the exemption is the single redacted proposal, which is checked by hash. A Python audit hook makes opening either unredacted copy an error, and records every git-ignored repository file the run opens. The old `run_tests_rescoped.py` now fails its v3 pin by design and must not be run for acceptance. |
| Tests | New `test_phase7g2b_closure.py` (5 cases): the redaction pin is consistent, changes to the published proposal or the record are rejected, the exemption is exactly one path, and forbidden opens raise. No existing test or assertion was changed. |
| Dependencies | [closure/DEPENDENCIES.md](closure/DEPENDENCIES.md) separates what a fresh checkout can verify from the local-only prerequisites (DB, proprietary map assets, `recovered-client/` as data, the 38-file private entry snapshot). |

### C.3 Verification

| Record | Run | Pass | Fail | Error | Skip | Expected | Golden | Unredacted read |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `closure/tests-closure-1.json` | 610 | 609 | 0 | 0 | 0 | N1 | candidate-identical | false |
| `closure/tests-closure-2.json` | 610 | 609 | 0 | 0 | 0 | N1 | candidate-identical | false |

- **Suites:** 106 dev, 19 real PostgreSQL and 485 combat cases (480 earlier plus the 5
  closure cases). No clock cleanup was needed in either run.
- **Golden:** all 15 scenarios match `golden-candidate.json` (SHA-256 `2df0c2db…7689`).
  The historical 7G-2A seals and recordings are unchanged.
- **Closure-1 provenance limit:** closure-1 ran under runner SHA-256 `927efbc6…6b76`.
  That version piped `git check-ignore` in Windows text mode, which appended CR to
  every path, so its ignored-read *grouping* is malformed. The gate result (tests,
  golden, forbidden-read flag) is unaffected. The fix uses NUL-separated bytes, and
  the exact pre-fix runner bytes could not be reconstructed. Closure-2 ran on the final
  runner (`c5ee3c62…7749`) and is the authoritative dependency record. Both records are
  preserved.
- **DB:** `closure/db_integrity-closure-1.json` shows rows, profiles, timestamps and
  migrations unchanged across both runs. There are 2 accounts and 2 players. The DB
  was initially stopped, was started without a reset, and is stopped again with data
  retained.
- **Not rerun:** live client, device or native runs. The redaction and pin/runner
  changes do not touch production code or any live evidence.

### C.4 Closure verdict

All mandatory gates are resolved:

- F1 accepted as a limitation.
- F8 redacted.
- Seal accepted.
- Suite and goldens green twice.
- DB retained.
- Publication audit: see `closure/publication_audit-final.json` and the commit
  instructions in `closure/COMMIT.md`.

**7G-2B is BOUNDED-COMPLETE**, provided the publication audit is clean. Carried
limitations are F1 (owner-accepted, deferred to 7K) and the F3–F6 disclosures, plus
N1, F2 WAN, F4 selection, F5, F10, UDP/KCP, reconnect, D1–D3, fog/AOI and journal
compaction. No original dedicated-server parity, source phase-order equivalence,
live regen, or ten-human claim is made. Nothing was staged, committed or pushed.
