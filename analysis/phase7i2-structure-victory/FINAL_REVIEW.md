# 7I-2 independent closure review (Opus): final, after the authorized correction

The pre-correction review (verdict SOUND WITH REQUIRED FIXES, OUTSTANDING) is preserved
byte-identically at `checkpoints/FINAL_REVIEW-pre-correction.md`. The owner then
authorized Option B (`owner_approval_v3.json`): one bounded pass for F1 and F2, with F3
and all unrelated native limits excluded. This document records the final state.

## 1. Verdict

**SOUND**: a bounded Phase 7 mechanism milestone. The required fixes F1 and F2 are
applied and verified, and the remaining findings are disclosed limits.

- **Gameplay mechanics.** Structure graph and protection, hit-time protection, base HP,
  regeneration and map spell 10016, lethal order and KILL_BASE, and well attack and
  healing were sound before the correction and are unchanged.
- **F1.** Pedestal (BUILDING_FLAG) protection now follows the source skip rule.
- **F2.** The protection buff's 661/662 notices now follow the source order and arity,
  and the original client accepted them in a live run.
- **F3** (excluded) and the other limits in §5 remain. Nothing here claims original
  dedicated-server parity, natural full-health match parity or two-client live evidence.

I have not accepted the phase.

## 2. What was tested

### Baseline, state and concurrency

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `3b47b2a0936a527c448855bd562278973ee9361b` (7I-1, committed, owner-accepted) |
| 7I-2 in Git | unstaged and uncommitted (see §6) |
| Active pins | `implementation_pins_v7.json`. v1–v6 are preserved; v6 was the correction development pin. |
| Native | ARM64 `63a1f6e4…4e9f`. No native probe was run. Bytecode was read only via `xdis`, as data. |

No concurrent repo activity was observed. `analysis/research/` was not modified.

### Commands (retained `.venv`; PostgreSQL running throughout)

| Command | Result |
|---|---|
| `dev_db status` (before, during and after) | healthy, 2 accounts / 2 players |
| `run_tests.py opus-independent-review` (pre-correction) | 791 / 790 / N1; preserved |
| `run_tests.py correction-dev-1` (pins v6) | 795 / 794 / N1, `golden_error` null |
| `run_tests.py correction-final` (pins v7) | **795 run / 794 successful / N1 sole expected failure**. 0 failures, errors, skips, exclusions or unexpected successes; golden checks pass; 1,700 protected paths; real PostgreSQL |
| `check_database.py` | PASS: rows, players and migrations unchanged |
| `analyze_live.py` (attempt 9) | PASS: unchanged seal |
| `analyze_live_correction.py` (correction-1, run twice) | PASS: seal `live-proof-correction-1.json` is stable |
| `opus_review_oracle.py` / `opus_review_oracle_v2.py` | v1 and v2 stream oracles (§3) |
| `publication_audit_v2.py --record` | PASS: `publication-audit-correction.json` |

The 795 tests are the 791 pre-correction tests plus the 4 new `CorrectionTests`.

## 3. Verification of the correction

### Source contract (`SCOPING_ADDENDUM_v1.md`)

All CONFIRMED from recovered source, read as text only.

- **F1.** Unit rows 4301–4320 have sub_type 66 = BUILDING_FLAG (`d52f40e4.py:1064`).
  `InitTowersAttackOrder` skips only 65 and 67 (`1a331826.py:145-167`), so 12 pedestals
  are protected. The keys follow ascending `building_dict` order, which is INFERRED from
  CPython 2.7 int-key dict layout, and the `post_tower_guids` order matches.
- **F2.** `AddBuffFromProto` sends 669 inside `AddImmune`, then 661 with ten arguments
  (`3bf1b4b8.py:136-162`). The caster is the building, `left_duration` is
  `0 − total_tick_time`, then max 0, amount 1, None, False, None (`22e8e966.py`).
  `DelBuffFromUnit` sends 670, then 662 `(unit, buff_id, guid, caster)`.
- **Trimming.** The `5c357121.pyc` bytecode confirms `NewPackParams` never trims trailing
  defaults: `callable(ArgSpec)` is False. All ten 661 arguments therefore travel.

### Implementation

- The production change is `structure_combat.py` only: the skip set, plus two `_emit`
  calls per add and per removal.
- The four new tests use a source-AST oracle for receiver arity, read from the hash-gated
  `a5449be1.py`, rather than the implementation's own constants. They also assert the
  pairing order, the unlock order, and that the skip rule excludes wells, doors and gods.

### Contract changes, all explicitly recorded

| Changed | How |
|---|---|
| `test_phase7i2_structure.py` (7I-2 candidate) | One assertion: 16 → 28 immunities, pedestal graph added. Four tests added. |
| Successor module | `contracts_v1` → `contracts_v2` under the same eight historical slots (`owner_approval_v3.json`). Four bodies changed (counts, v2 seal); four renamed only. |
| Seal | `golden_structures_v2.json` `52bb4f63…0fafb` from the new `golden_structures_v2.py`, with in-hook adjacency checks. v1 seal and generator unchanged. |
| Runner | Approval v3 overlay (v2 still hash-verified), v2 seal, pins v7 |

Before any expectation was updated, the correction failed exactly five assertions: the
candidate assertion and the four affected successors. No other contract was touched.
Byte-identical pre-correction copies are in `checkpoints/pre-correction/`.

### Independent stream oracle (v2)

Comparing the v2 seal minus only 669/670/661/662/408/259 against isolated history:

- frame names and counts are identical in all 15 scenarios;
- residual byte deltas are only +26 (binary GUID) and +3/−4 (ASCII decimal 66 → 92);
- that is the uniform shift from the 26 protection keys.

There is no hidden change to movement, clock, damage, salary, lifecycle or recipients.

### Original-client live check (`correction-1`)

Setup:

- one retained guest, one gateway;
- the same disclosed position fixture as attempt 9;
- HP 1 for tower 24 only, set immediately before the actual client melee hit;
- no injected attack or notification.

CONFIRMED from the raw receiver log:

- **Initial notices.** 28 × 669 and 26 × 661 completed (ENTER = DONE), with zero observer
  errors. Each 661 immediately follows its 669 with the same unit and key.
- **Client state.** The original `buff_info_dict` held `{key: 100036}` and
  `immune_tmpl {key: 104}` for sampled towers, the base and pedestals 45, 46, 49 and 50.
- **Unlock.** Tower 24's death produced 462, then cure 248, then 670/662 (25), then
  670/662 (49), then 248 (24). Afterwards 25 and 49 had empty buff and immunity state.
- **Restoration.** The device restored 113 documents, configs and packages
  byte-identically; the guest is unchanged and the overlay removed.

**Procedural disclosure.** Early login taps opened the Google account chooser and its
sign-in page. Both were dismissed with Back; no account was selected or entered, and the
guest proofs show the SDK identity was absent.

## 4. Findings and dispositions

| # | Severity | Evidence | Finding | Outcome |
|---|---|---|---|---|
| F1 | Medium (evidence) / Low (gameplay) | CONFIRMED source; CONFIRMED live | Pedestals are BUILDING_FLAG and must be chain-protected; SCOPING said BUILDING_GOD | **Fixed.** Code, tests, v2 seal, addendum, live. |
| F2 | Low | CONFIRMED source/bytecode; CONFIRMED live | 661/662 protection-buff notices were missing | **Fixed.** Code, tests, v2 seal, live. |
| F3 | Low / disclosure | CONFIRMED live; UNKNOWN source delivery | The client lacks the default (key = GUID) immunities: towers/bases 103, pedestals 104, doors 102. An unlocked pedestal therefore has no client immunity, where source keeps its default. | **Carried** (owner-excluded). Gameplay impact INFERRED none; pedestals are never server targets. |
| F4 | Info | INFERRED | A hero dying in its well gets no 408 False | Carried under the native trigger-edge gate |
| F5 | Info | CONFIRMED | The self-generated seal's oracle risk | Closed by the v1 and v2 stream oracles |
| F7 | Info (prior phase) | CONFIRMED bytecode | The accepted 7G-2B claim that 255 trims `play_anim` contradicts the `NewPackParams` bytecode, which never trims. INFERRED receiver-equivalent via the client default. | **Reported, not changed.** Outside 7I-2; needs a separate owner decision. |

## 5. Honest limits

- **Staged fixtures.** Attempt 9 staged pre-hit HP on 24/25/26/34 and set positions;
  correction-1 staged tower 24 only. These are mechanism and receiver proofs, not natural
  full-health play, balance or native edge-case parity.
- **One client.** One original client on one gateway; there was no simultaneous two-client
  run. Correction-1 covered the initial notices and one unlock pair (25, 49) in one
  allocation. Other pedestal unlocks are integration-tier.
- **Healing and results.** Well healing is shown by packets and client state, not by
  animation. Result statistics are skeletal; WIN, faction, transport, release and requeue
  are proven.
- **UNKNOWN:** dedicated-server behaviour, native trigger/sight/flight edges, and F3
  delivery.
- **Not rerun or carried:** native probes were not rerun. The existing carried gates are
  unchanged: N1, F2-WAN, F4, UDP/KCP, D1–D3/door-68, the 180 s capture boundary and F1
  cooldown UI.

## 6. Files, Git state and recommendation

### Changed

- **Production.** `server/combat_gateway/structure_combat.py`.
- **Tests.**
  - modified: `tests/test_phase7i2_structure.py`;
  - added: `tests/test_phase7i2_contracts_v2.py`;
  - retired from discovery: `tests/test_phase7i2_contracts_v1.py`, preserved at
    `checkpoints/pre-correction/`.
- **Phase records, updated:** REPORT, unresolved, REVIEW_PACKAGE (status note), this
  review, `run_tests.py`.
- **Phase records, new:**
  - `SCOPING_ADDENDUM_v1.md`, `owner_approval_v3.json`;
  - `golden_structures_v2.py`/`.json`;
  - `implementation_pins_v6.json`/`v7.json`;
  - `live/client_observer_v2.py`, `live/device_session_v2.py`,
    `live/observer_hashes-correction-1.json`, `live/device_integrity-correction-1.json`;
  - `analyze_live_correction.py`, `live-proof-correction-1.json`;
  - `opus_review_oracle_v2.py`, `opus-review-oracle-v2.json`;
  - `publication_audit_v2.py`, `publication-audit-correction.json`;
  - the test records;
  - `checkpoints/pre-correction/`, `checkpoints/FINAL_REVIEW-pre-correction.md`.
- **Canonical docs:** HANDOFF, ROADMAP and the combat README (7I-2 state only).

### Unchanged

- SCOPING.md, both earlier approvals, the v1 seal and generator, `publication-audit.json`;
- every historical or accepted file, every recovered/APK/OBB/NPK artifact;
- `analysis/research/`, CLAUDE.md, ARCHITECTURE.md.

### Git

Nothing was staged, committed or pushed. Tracked modifications remain the ten files listed
in the audit allowlist; new work is untracked. No proprietary source, raw evidence or
secret is in the public set; raw material stays under the ignored `private/`.
PostgreSQL is running and unchanged.

### Recommendation

The evidence warrants owner acceptance of 7I-2 as a **bounded Phase 7 mechanism
milestone**, with F3, F4 and F7 recorded as carried items. It does not warrant claims of
complete 5v5, natural-match or dedicated-server parity.
