# 7I-2 independent closure review (Opus)

## 1. Verdict

**SOUND WITH REQUIRED FIXES (OUTSTANDING).**

The 7I-2 gameplay mechanics are sound against recovered-client source:

- structure graph and protection;
- hit-time protection;
- base HP, regeneration and map spell 10016;
- lethal ordering and KILL_BASE;
- well attack and healing;
- the original receiver shapes.

I reproduced the test result and verified the live evidence against the raw receiver logs.
An independent stream oracle (§3) also closes most of the self-generated golden risk.

Two source-confirmed omissions remain on the wire (F1, F2). The frozen contract also states one
source fact incorrectly: it calls the pedestals `BUILDING_GOD`, but they are `BUILDING_FLAG` (F1).

I infer that neither omission changes gameplay or visible client state. Each fix would still
change the owner-sealed successor golden and the 669 counts asserted by owner-authorized
successor tests. Under my fix authority, that is an unauthorized historical-contract change, so
I applied no fix. The owner needs to decide (§6).

This is not original dedicated-server parity. I have not accepted the phase.

## 2. What was tested

### Baseline and candidate

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `3b47b2a0936a527c448855bd562278973ee9361b` (7I-1, committed) |
| 7I-2 in Git | unstaged and uncommitted: 10 modified tracked files, 4 untracked production/test files, untracked phase folder |
| Unrelated work | `analysis/research/`, untracked; not read beyond P4 §1/§5, not modified |
| Active pins | `implementation_pins_v5.json` sha256 `14e19090db9cf44d2308ddb7503bd1cea600f2fbd2ed77c5ca3863a61d76bbc0` |
| Runner | sha256 `296a639a70fc…` (the same runner as `tests-review-candidate-1`) |
| Key production hashes | `structure_combat.py` `f30440e3319d8415…`, `tower_combat.py` `395f6b889d791565…`, `structure_data.json` `beaa7673cfd23fe2…` (all pinned in v5) |
| Native | ARM64 `63a1f6e4…4e9f` (recorded in all nine device-integrity records). No native probe was run in this review. |

### Concurrency

- No repo Python process was running; the only Python processes were MCP servers.
- The P4 audit file was last written at 16:52.
- Sol's last candidate write was at 19:20; my run started at about 19:43.
- No other session changed the tree during this review.

### Commands (retained `.venv`; PostgreSQL running at entry and left running)

| Command | Result |
|---|---|
| `python -m server.persistence.dev_db status` | `healthy`, 2 accounts, 2 players (before and after) |
| `run_tests.py opus-independent-review` | **791 run / 790 successful / N1 sole expected failure**. No failures, errors, skips, exclusions or unexpected successes. `golden_error: null`. 1,700 protected paths. Real PostgreSQL. Record `tests-opus-independent-review.json` (sha256 `dbddc8da…`). |
| `check_database.py` | PASS: account, player and migration row fingerprints unchanged |
| `analyze_live.py` | PASS: re-derives the sealed `live-proof.json` from ignored raw evidence without rewriting it |
| `opus_review_oracle.py` (new, review-only) | see §3. Output `opus-review-oracle.json` (sha256 `9c16e132…`) |

### Historical integrity

- `git diff` touches no historical test, golden or analysis file.
- The runner verified the 1,700 protected paths and the 14 replacement slots:
  - five accepted 7H-2 slots;
  - one defence slot (`owner_approval.json`);
  - eight slots (`owner_approval_v2.json`, which supersedes the earlier zero-supersession
    language in SCOPING and CONTRACT_CONFLICT).
- Originals are preserved.
- The four regen successors run the original 7G-2B methods unchanged, with heroes moved
  outside the well. That retains the exact old arithmetic and is not circular.
- The journal successors run the original byte comparisons under explicit
  `start_objectives` isolation, plus the new seal.

### Database and device

- The DB is unchanged and still running.
- All nine `device_integrity-attempt-N.json` records show:
  - 113 documents identical;
  - neox, APK/OBB/native and NPKs identical;
  - guest unchanged;
  - overlay removed;
  - client stopped.
- I did no fresh device run.

## 3. Independent checks performed

### Source (read as text/data; AST literal helper only; nothing recovered was executed)

Paths are under `recovered-client/original/py`.

- **Graph.** `InitTowersAttackOrder`/`OnBuildingDie` (`1a331826.py:145-220`) maps proto
  `pre_die_list` through `building_id_guid_dict`. `structure_data.json` reproduces both
  faction graphs exactly as reported.
  - The buff is deleted when `not pre_die_guids or not all_pre_die`. With all
    `all_pre_die=false`, **one** dead tier-3 tower unlocks the base, and other lanes keep
    their own protection.
  - The implementation pops the key once, so it sends no duplicate 670. CONFIRMED.
- **Removal order.** In the raw log for tower 24: cure 248 (unit 84), then 670(25), then
  tower 248. This matches `ClearTowerCure` running before the post-tower loop. CONFIRMED.
- **Immunity.** Buff 100036 has `immune_effect` 104. `AddBuffFromProto` → `AddImmune(target,
  buff.guid, 104)` → `NotifyAll('NotifyAddImmune', unit, key, tmpl)` (`3bf1b4b8.py:141`,
  `747f619f.py:38`).
  - Wells get default immunity: `AddImmune(unit, unit.guid, default_immune_effect)`
    (`6832c884.py:1499-1501`), so key = GUID 41/42 and template 102. CONFIRMED.
- **Hit-time protection.** Three guards check protection:
  - `validate_hero_attack(at_hit=True)`;
  - `hero_hit_amount`;
  - `after_tower_hit`.

  Each checks `_pre_die_list`. `target()` returns None for wells. Integration tests cover
  rewards, HP and 462 not changing for protected or out-of-order targets. CONFIRMED (code
  and tests).
- **Damage reduction.** `pctr` combines multiplicatively, `Π(1−v)` (`84b05cb8.py:65-71`), so
  faction-1 base damage_reduce = .2 × .8 = .16, as implemented. CONFIRMED.
- **Base rewards.** There is no `BuildingGoldProto` row for 4054/4062 (`074a038d.py`), so
  `FindProtoById(..., default={})` pays zero. The candidate's zero default is source-correct.
  CONFIRMED (not documented by the candidate).
- **Well triggers.** The active map is `pvp_5v5_match_pre_com` → `pvp_5v5_match` →
  `pvp_5v5_match_1v1` (`02cb45cc.py:168-190`).
  - `quanshui` = `((-500,-500,70,1,(100025,)), (500,500,70,2,(100025,)))`.
  - There is no `quanshui_recover` in the chain, so the defaults are .1/.1
    (`2a7b0d3f.py:16-17`). The hard-coded heal block is therefore correct.
  - First-iteration skip, NO_REGEN/fake_dead guard, mana outside the HP-change check, and
    255→259→256 order all match `2a7b0d3f.py:303-359`. CONFIRMED.
- **KILL_BASE.** Reason 1, event `EGameOverEvent.NONE = None`, victim base, `[victim.faction]`
  (`916b9d2b.py:358-370`, `d52f40e4.py:2145-2166`).
  - `KillUnit` returns after OnKillUnit, before `yield 1`, so there is no base 249
    (`6832c884.py:724-782`). CONFIRMED.
- **Receivers.**
  - 669/670: `a5449be1.py:173-200` (`immuneAdd`/`immuneDel` are idempotent dict operations,
    `5c898e40.py:26-38`).
  - 408: `01913d0a.py:2815`.
  - 259: `01913d0a.py:920`; the client sets `unit.health`.
  - 230: `b5abcd99.py:336`.
  - Ext43: `7bee0c97.py:15-29`.

  Wire shapes match REPORT §Wire. CONFIRMED.
- **P4 hygiene.** The constants I relied on are tuples, scalar enum attributes and control
  flow. None is a `BUILD_LIST`/`BUILD_SET` fold (P4's defect class), and P4 found no 7I-2
  dependency. INFERRED unaffected.

### Live evidence (raw ignored receiver log `private/ui/a9-protected-retreat-runtime.txt`, parsed independently)

- **Initial immunity.** 16 initial 669s with keys 66–79 (template 104), plus 41/42 (template
  102). Unlocks 670(25,68), 670(26,69), 670(34,75); the keys match.
- **Tower order.** Each tower: 462 → 670 → 248 → next-frame 249.
- **Base order.** 462 → 248 → 230 `[1, None, {34}, [2], {...}]`. No 249 for 34. The next
  frames are the second allocation's 669s.
- **Well and cures.** Well kill 461 `[41, 16, ...]`. Five 259 cures to ally 12.
- **HP fixture.** Applied only to 24/25/26/34, only when unprotected, inside `_apply_health`
  reached from client melee (`live_driver.py:56-68`). No prerequisite deaths were staged.
- **Screenshots.**
  - `a9-t2-result.png`: Destroy banner, +330.
  - `a9-victory-check.png`: base explosion.
  - `a9-result-detail.png`: **WIN**, all KDA 0/0/0, consistent with the disclosed skeletal
    statistics.
- **Shutdown.** Deadline 864000. The trace records `CombatGameShutdown` at exactly 864000;
  the first poll observed was 864005. That is poll granularity, not a tolerance change.

### Stream oracle (`opus_review_oracle.py`, project server code only)

I took the sealed `golden_structures_v1.json` and removed only the 669/670/408/259 frames. I
then compared it with the same 15 scenarios replayed now, with `start_objectives` isolated:

- frame names and counts are identical in every session;
- 9 sessions are byte-identical;
- the remaining frames differ only by byte deltas of +14 (binary GUID) and +2/−6 (ASCII
  decimal GUID 66→80 inside ExtType 43);
- there are zero length mismatches.

So production equals the isolated history, plus the added notices, plus a uniform GUID shift
from the 14 protection-key allocations. I found no hidden change to movement, clock, damage,
salary, lifecycle or recipients.

**Limit:** none of the 15 scenarios contains a heal (0 cure frames). Healing correctness rests
on the unit tests and the live tier.

## 4. Findings

| # | Severity | Evidence | Finding | Disposition |
|---|---|---|---|---|
| F1 | **Medium** (evidence integrity); Low (gameplay) | CONFIRMED source | SCOPING says "Pedestals are BUILDING_GOD and skipped", and `structure_combat.py:24` protects only sub_types 61/631–633. The pedestals 4301–4320 are sub_type **66 = BUILDING_FLAG** (`d52f40e4.py:1064`; unit rows). `InitTowersAttackOrder` skips only DOOR (65) and GOD (67). It sets `building_proto` for flags (`1a331826.py:110`). So source protects the **12** pedestals that have a `pre_die_list` (45, 46, 49, 50, 51, 52, 55, 56, 57, 58, 61, 62) and unlocks them when their tower dies. The candidate omits 12 initial 669s and 12 later 670s. Gameplay impact is INFERRED none: pedestal rows already carry `default_immune_effect` 104 (the same template), `is_hide_hp_bar`, no attack, and client immunity merges by max. | **Outstanding.** The fix (include sub_type 66, plus v2 seal) changes the owner-sealed golden and the 16-count successor assertions, so it needs owner authorization. Otherwise, record it as a carried gate and correct the pinned SCOPING claim by versioned addendum. |
| F2 | Low | CONFIRMED source; INFERRED impact | Buff 100036 has `notify_client: true` (default type ALL). Source therefore also sends **661 NotifyAddBuff** after 669, and **662 NotifyDelBuff** after 670 (`3bf1b4b8.py:159-162, 501-502`; `22e8e966.py:51,70`). The candidate sends neither, and neither SCOPING nor REPORT mentions them. The client receiver adds a visual buff (`a5449be1.py:8-43`). Its `sfx` code is gated off for buildings: `sfx_enable_type` [0] versus building unit type 6 (`22e8e966.py:286`). The buff has no icon. So no visible effect is expected, but the client's visual-buff registry differs. | **Outstanding.** Same owner decision as F1 (a fix changes the seal). Otherwise carry it as a disclosed wire omission. |
| F3 | Low / disclosure | CONFIRMED source; UNKNOWN delivery | Source applies all building default immunities at creation, with key = GUID: towers/bases 103, wells/doors 102, pedestals 104. It also applies the door 100036 buff and the chain protections inside `CreateBuildings`, before clients load. The candidate sends only the wells' default immunity plus the chain protections, as post-intro 669s. `immuneAdd` is an idempotent set, so the client end state is equal for what is sent. Whether source delivers this state as 669 or as creation rebuild data (`PackRebuildData_Immune`) is UNKNOWN. The selection rationale (wells yes, other defaults no) is undocumented. | Disclose; no fix proposed. |
| F4 | Info | INFERRED | A hero dying inside its well is dropped from membership with no 408 False; reborn sends 408 True. The native trigger's death edge is UNKNOWN. The client's `is_in_well` stays True while dead. | Carry under the existing native trigger-edge gate. |
| F5 | Info | CONFIRMED | `golden_structures_v1.json` is self-generated, and its internal key assertion compares against `structures.protected`, which is circular. The independent stream oracle in §3 closes the main oracle risk. Healing is absent from all 15 scenarios. | Resolved by this review's evidence; no change. |
| F6 | Info | CONFIRMED | `golden_structures_v1` encodes 16 initial 669s per world. Fixing F1/F2 would change it and the successor counts (16/10 → 28/10, plus 661/662). | Informs the F1/F2 decision. |

I found no defect in:

- protection or hit-time rejection;
- duplicate unlock or settlement;
- lethal order or KILL_BASE;
- the post-OVER freeze;
- once-only shutdown;
- surrender;
- paired candidates and cursors;
- cleanup;
- receiver shapes;
- well attack, heal amounts, caps or guards.

## 5. Honest limits

- **Staged live fixture.** HP was set to 1 immediately before actual client melee on
  24/25/26/34. Initial positions were changed and ally 12 started at half health. This
  establishes live mechanism and receiver functionality only. It does **not** show natural
  full-health lane or base destruction, match balance, or native edge-case parity.
- **One client.** One original client on one gateway, across two allocations. There was no
  simultaneous two-client run; paired races are integration-tier only.
- **Well healing** is proven by packets and client state, not by an observed healing
  animation.
- **Result statistics** are skeletal (KDA/objectives 0). WIN, faction, transport, release and
  fresh allocation are proven; statistics parity is not.
- **UNKNOWN:** original dedicated-server behaviour, native trigger/sight/flight edges, and
  creation-time immunity delivery (F3).
- **Not rerun:** native probes and device runs. Neither was needed for the findings; F1/F2
  are source-level and need no device evidence.
- **Carried gates** are unchanged: N1, F2-WAN, F4, UDP/KCP, D1–D3/door-68, the 180 s capture
  boundary, and F1 cooldown UI.

## 6. Files, state and owner decisions

### Files written by this review (untracked, phase-local)

- `FINAL_REVIEW.md`;
- `opus_review_oracle.py`;
- `opus-review-oracle.json`;
- `tests-opus-independent-review.json`;
- `private/tests-opus-independent-review.txt` (ignored).

I changed no production, test, golden, pin, SCOPING, REPORT, unresolved, HANDOFF, ROADMAP,
P4 or `analysis/research/` file. `publication-audit.json` predates these four public
review files, so rerun the audit before publication.

I staged, committed and pushed nothing. PostgreSQL is running and unchanged. The public files
I added contain no proprietary source or secrets.

### Owner decision

Choose one:

- **(A)** Accept 7I-2 as a bounded Phase 7 milestone with F1–F3 recorded as carried gates.
  At acceptance, update HANDOFF/unresolved and correct the pinned SCOPING pedestal claim by
  versioned addendum.
- **(B)** Authorize one bounded fix pass. It would add BUILDING_FLAG chain protection and
  661/662 buff notifications, with a v2 full-world seal and successor-count updates,
  preserving v1.

### Recommendation

The evidence supports owner acceptance of 7I-2 as a **bounded mechanism milestone**, under
(A) or after (B). It does not support claims of complete 5v5 parity, natural-match parity or
dedicated-server parity. I recommend (A) with explicit recording of F1–F3. A fix is cheap, but
it is not needed for gameplay correctness.
