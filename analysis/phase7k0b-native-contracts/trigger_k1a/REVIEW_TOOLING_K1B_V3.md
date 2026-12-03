# Independent pre-freeze tooling follow-up review: C-TRIGGER oracle v3 (7K-1B)

2026-10-25. Independent tooling reviewer. I did not write the tooling or the earlier
reviews. This is a **pre-freeze tooling review only**. It is not native evidence, not a
GX/GB/GM classification, and not an approval of any contract or bound.

Nothing was frozen, built or captured: `trigger_frozen_k1b.json` and
`build-trigger-k1b.json` do not exist. I made no `mcp__ghidra__*` call. I did not touch
the device, ADB, MuMu, PostgreSQL or any phase test runner, and I modified no existing
file. My throwaway scripts are in the session scratchpad under `review5/`:

- `alt3.py` adapts `review4/alt2.py`;
- `bgrid.py` checks the building-grid case step by step.

Scope follows REVIEW_TOOLING_K1B_V2.md: the diff, `preview`, the unit tests and the
alternative-hypothesis analysis.

## Scope (hashes verified by me)

```text
trigger_oracle_k1b.py        e0089dcddae20e09f8ca9efd785f2c534a335a3fc679ff74fa20bfd6c879a5dc
test_trigger_checker_k1b.py  b417b0d86fd1106cf83335791f7bb0ff42209a7881ce5bc4fabb6fcb18f37a0d
EXPERIMENT_K1B.md            8e579410ed5f16019cd145b0d879d7ed3f35ebe0180b3993288e600bc293affc
kit_triggers.py              6e034d8f87efeb5afd934bcd795b61f3a3901b667dc89f486f11b54dda74d73b
test_kit_triggers_k1b.py     e50c0fea038e6ffa575b74e48063b59d1152c2f8484d07c0b4c51f9ffabd322c  (unchanged since v2)
device_session_k1b.py        031ee6526eef8bc804e41817a53bfa0410efe3de4571e5a63efe21f131effc0d  (unchanged since v1)
phase7k0 live/device_session.py
                             63b38e7bc14d09579cf5c809a0dbe22463124ab5b04f94779560f7e893dcbb3b  (unchanged)
patch_v3.py (scratchpad)     fc857ae254f420da3c40f26bb5b9237c6e519a9139e733b62c73bb50069c8b8b
patch_checker.py (scratchpad) 77cdfd5189b11458781c1662ba1eb8f5ff9847bb89afcdccbe4f7a00f74a5c62
```

All six prefixes given by the caller match. I read both patch scripts. Every replacement
they make is present in the current files.

I also re-read in full:

- the current oracle (605 lines);
- the runbook;
- the checker test;
- the changed parts of `kit_triggers.py`: the docstring, `TriggerMapper`, `_members` and
  `update`.

Because I read the whole oracle, any change outside the patch would also have been seen.

## Commands re-run

All commands were run from `D:\projects\superwar` with `.venv\Scripts\python.exe -X utf8`.

- **`trigger_oracle_k1b.py preview`** gives `38 cases; 110 updates; blocked [] ;
  PHASE7K1B_TRIGGER_ORACLE_DONE 76 0`. This matches the runbook. The terrain check is clear
  at the new positions: x = 400 in `grid-freshness`, and the moved buildings and owner
  path in `building-grid`.
- **`-m unittest test_trigger_checker_k1b test_kit_triggers_k1b`**, run from the
  `trigger_k1a` folder, ran **29 tests, all OK**:
  - 14 `Checker` tests, which are v2's 11 plus 3 new ones;
  - 15 model tests.
- **`review5/alt3.py`** is `alt2.py` plus three things:
  - a building `abs(model_radius)` alternative;
  - a stale unit grid with an explicit cell width `w`;
  - a sweep of 64 grid-origin offsets for each `w`.

  The independent re-implementation agrees with **all 38** frozen predictions (0
  mismatches).

### Discrimination at v3

| Alternative hypothesis | v2 | v3 | Change |
|---|---|---|---|
| non-strict `<=` | 16 | 16 | `building-grid` now separates it at steps 1–2: 800002 sits at exactly `d = r + mr = 17` after the owner moves to (−1, 0) |
| double instead of float32 | 4 | 4 | the four diagonals only, as the corrected docstring now says |
| owner radius added | 25 | 25 | — |
| BOTH as HOSTILE | 1 | 1 | — |
| no faction clamp | 3 | 3 | — |
| unsigned clamp | 2 | 2 | — |
| no building fallback | 1 | 1 | `building-grid`, steps 0 and 2 |
| building fallback at `<= 0` | 1 | 1 | `building-grid`, steps 0–2 (800005 enters at distance 3 with reach 4) |
| building fallback only at `== 0` | 1 | 1 | `building-grid`, steps 0 and 2 (800004, `mr` 0.0005) |
| no unit fallback / derived radius ±0.2 | 1 / 1 / 1 | 1 / 1 / 1 | — |
| first update emits nothing | 30 | 30 | — |
| owner removal emits no leave | 1 | 1 | — |
| output sorted by id | 1 | 1 | — |
| collision radius instead of model radius | 27 | 27 | — |
| stale unit grid (box `r + 64 + c`) | 1 | 1 | `grid-freshness` |
| duplicate id replaces | 1 | 1 | — |
| building `abs(mr)` for a negative `mr` (new probe) | — | 0 | not a stated hypothesis; see recommendation K |

None of the v2 discriminators was lost by the building-grid change to `r = 2` and the new
positions.

**Stale grid as a function of cell width** (`grid-freshness`, origin offset swept over 64
values per width):

| Cell width `w` | 16 to 336 | 337 | 400 | 512 | 1024 |
|---|---|---|---|---|---|
| Offsets that discriminate | 64/64 | 63/64 | 54/64 | 42/64 | 21/64 |

So the case discriminates for every grid alignment when the cell is at most 336 units
wide, which is the runbook's "about 336". With the candidate radius in the box
(`r + 64 + c`, c = 5.5), the worst-case bound is about 330. That is still "about 336".
At x = 150 in v2, the bound was about 86.

## Disposition: required fixes N1–N4

| Item | Disposition | Evidence |
|---|---|---|
| **N1** visibility of other returns, and a `RemoveUnit` failure that reads as a residual | **RESOLVED** | See N1 below. |
| **N2** grid-freshness robustness and the owner claim | **RESOLVED** | See N2 below. |
| **N3** stale claims inside the hashes | **RESOLVED for the four listed items**; new stale text found (N5) | See N3 below. |
| **N4** pin the checker test | **RESOLVED** | `DEPENDENCIES` line 64 now includes `test_trigger_checker_k1b.py`, so the forecast hashes it and `build`/`compare` drift-check it. There is no circularity: the checker test does not pin the oracle hash. |

**N1.** Both of v2's options are implemented.

- **Top-level aggregate.** `compare` now builds `observed_other_returns` across every case
  (lines 550–556). The printed summary includes it, because only `cases` is dropped.
- **Removed-unit echo.**
  - The probe records `['RemovedEcho', guid, repr(GetCurrentPositionInfo(guid))]` right
    after each step `RemoveUnit` (line 374).
  - `expected_calls` expects `RemoveUnit` then `RemovedEcho` for each removal, in the same
    order (lines 460–461), so the call-list assertion stays in agreement with the probe.
  - `compare_case` sends any echo not in `REMOVED_ECHOES = ('None', '{}', 'False')` to
    `inconclusive setup`.
  - `RemovedEcho` is excluded from the "other" aggregate, which is correct because it has
    its own gate.
  - The new checker test `test_removed_unit_still_present_is_inconclusive_setup` covers it.
- **Precedent for the expected echo.** 7D-2 (`runtime_remove_contract.md`) CONFIRMED that
  the same getter returns `None` for a removed **building**. `None` for a removed unit is
  therefore INFERRED with a close precedent, and the code labels it INFERRED.
- **Consistency checks.**
  - The teardown list is unchanged: `RemoveUnit` per still-live unit, then `Terminate`.
  - The synthetic capture in the checker emits the same `RemovedEcho` pair.
  - Repetition identity still compares whole rows. The `repr` echo is deterministic, so a
    stable native result cannot cause a spurious nonidentical-repetition raise.

**N2.**

- The candidate now starts at, and returns to, x = 400. The terrain check is clear.
- The oracle comment and the runbook state the UNKNOWN cell-size assumption and correct
  the owner claim: the long moves exercise lookup around a live-read owner position, not
  freshness.
- `alt3` confirms the threshold of about 336 (see the table above).

**N3.**

1. The `tower-29-axis` float32/double claim is corrected in both the oracle docstring
   (lines 100–106) and the runbook (lines 23–25). `alt3` agrees: the diagonals only.
2. The "12 synthetic checker cases" count is replaced by a count-free reference.
3. The `RemoveGadgets` not-found `False` is labelled INFERRED in the runbook (lines 38–39)
   and in the `kit_triggers` module docstring.
4. The `kit_triggers` docstring now says "Statically UNKNOWN branches refuse, with two
   explicit INFERRED assumptions": grid freshness and the not-found return. That is
   accurate.

## Disposition: recommendations A–F

| # | Disposition | Evidence |
|---|---|---|
| **A** owner outside building disks | **RESOLVED for point-versus-disk; residual noted** | See A below. |
| **B** `True == 1` | **RESOLVED** (strict) | See B below. |
| **C** own status for return-only differences | **RESOLVED** | A new `gadget return residual` status ranks below `membership residual`. Two checker tests assert it: one for a `True` versus predicted `False`, one for `0` versus `False`. |
| **D** assert BOTH | **RESOLVED** | Line 539 asserts the whole `faction_constants` dict, including `both == 768`. A checker header-gate subtest uses `both=None`. |
| **E** three small checker tests | **PARTLY** | See E below. |
| **F** int32/type refusal for unit and building ids and factions | **RESOLVED in code; untested** | See F below. |

**A, owner outside the building disks.**

- In `building-grid` the trigger is `r = 2`, and buildings 800002, 800003, 800004 and
  800005 have moved or been resized.
- The owner centre is outside every building's collision disk at all three owner
  positions: (0, 0), (−1, 0) and (−40, 0).
- `bgrid.py` shows that the owner's **own** collision radius (HERO, 2.0) still overlaps
  three disks if native placement uses the sum of radii:

  | Owner position | Building | Distance | Sum of radii |
  |---|---|---|---|
  | (0, 0) | 800003 | 5.5 | 6 |
  | (0, 0) | 800004 | 5.5 | 6 |
  | (0, 0) | 800005 | 3.0 | 4 |
  | (−1, 0) | 800003 | 5.59 | 6 |
  | (−1, 0) | 800004 | 5.59 | 6 |

- Any resulting relocation would surface as `inconclusive placement`, not silently, so
  this is not blocking. See recommendation H.

**B, `True == 1`.** Gadget returns are now compared as `(type name, value)` lists (lines
500–502). The runbook says "differs in value or type".

- **Consequence the owner should know:** the Python type of the `AddGadgets` return
  (bool or int) is not statically established. The static basis gives only "returns 1
  when found" and the duplicate scan.
- Every case adds a trigger. If native returns int `1`/`0`, then every case that is
  otherwise exact becomes `gadget return residual`, and `exact` is False everywhere.
- Membership agreement would still be readable from `membership_mismatches` being empty.
  This is consistent with the stated "exact equality" criterion, so it is not a defect.
  See recommendation I.

**E, the three checker tests.**

- Added: the int-versus-bool return test.
- Still absent:
  - an `AddGadgets` `None` against a `True` prediction;
  - an extra key inside a trigger row;
  - a non-int item inside `enter`/`leave`.
- The code paths are correct by reading:
  - `native_rows` asserts `set(item) == {'id','enter','leave'}` and `type(g) is int`;
  - the typed compare catches `None`.
- Non-blocking.

**F, the int32/type refusal.**

- `TriggerMapper._int32(guid, faction)` is called by `add_unit` and `add_building`. It uses
  `type(v) is int` and the int32 range, so `bool` is excluded.
- The matrix's factions (−1, 0, 1, 2, 5, 7) and ids pass it, and `preview` is unchanged.
- No model test exercises the new refusal, because `test_kit_triggers_k1b.py` is unchanged.
  Non-blocking.

## New findings

### REQUIRED (block freeze; text only, no design change)

**N5. Stale or mislabelled text inside the hash-pinned oracle and the runbook.**

N3 was required because the oracle's own hash is frozen into the forecast. The same
reasoning applies to the following text, which v3 made stale:

1. **Oracle module docstring, lines 17–20.** The per-case status list omits the new
   `gadget return residual`.

   It also defines `inconclusive setup` as "a call whose return is **CONFIRMED by
   precedent** returned anything else". Since v3, `inconclusive setup` is also triggered by
   `RemovedEcho`, whose expected value is **INFERRED**. Frozen as is, the docstring would
   present an INFERRED gate as CONFIRMED, which the evidence-labelling rule forbids.

   Fix: list all five statuses, and say that `inconclusive setup` covers CONFIRMED-`True`
   setup calls and the INFERRED removed-unit echo.
2. **Oracle module docstring, lines 12–15.** This text lists what the probe records but
   does not mention the post-removal `GetCurrentPositionInfo` echo. Add one clause.
3. **Runbook version text.**
   - Line 3 reads "oracle v2 (after REVIEW_TOOLING_K1B.md)".
   - Runbook step 1 (line 79) reads "Independent re-review of the v2 tooling".

   Both should name v3 and REVIEW_TOOLING_K1B_V2.md / this review. Line 4 of the oracle
   docstring ("addressed in v2 below") should also be updated.

These are documentation edits. After them, `preview` and the unit tests should be re-run,
and the new hashes recorded. No further logic review is needed for N5 alone.

### RECOMMENDED

G. **Make the removed-unit echo exception-safe.**

- Today an exception from `GetCurrentPositionInfo(removed_id)` aborts the whole case into
  `errors`.
- `compare` then asserts `not data['errors']` and writes no comparison, so the entire
  device run yields no classification.
- This is fail-closed, so it is not wrong. But 7D-2's own probe wrapped the same getter in
  `safe_info` (try/except) for exactly this call.
- Suggested fix: record `'error: ' + repr(exc)`. It is not in `REMOVED_ECHOES`, so it
  would become `inconclusive setup` for that one case.

H. **Give the `building-grid` owner a small collision radius**, for example
`radius=0.5`.

- This removes the sum-of-radii overlaps listed under A: 4.5 < 5.5 and 2.5 < 3.
- Owner radius does not affect membership (`owner-radius-ignored`), so no prediction
  changes.

I. **Add a top-level `membership_exact` flag** (all `membership_mismatches` empty) next to
`exact`. Then a uniform bool/int typing difference on gadget returns cannot hide
whole-run membership agreement in the summary. It is a reporting aid only; it changes no
criterion.

J. **Add the remaining E tests and one model test for F**:

- `AddGadgets` `None` versus `True`;
- an extra key inside a row;
- a non-int inside `enter`;
- `add_unit` with a bool, or an id outside int32, raising `UnsupportedTrigger`.

K. **Optional.** `building-grid` does not separate a reading in which a negative `mr`
uses `|mr|` (reach 3 at distance 3 is excluded either way). This was not a stated
hypothesis in any review, and it is not required. Moving 800005 to distance 2.5 would
expose it at no cost to the other discriminators. Re-check with `alt3.py` if adopted.

## Things checked that v3 did not break

- **Probe and compare stay consistent.**
  - Step order is: moves, then `RemoveUnit`+`RemovedEcho` per removal, then
    `AddUnit`+`SetNoObstacle`, then `RemoveGadgets`, then `AddGadgets`.
  - That order is identical in the probe (lines 370–384), `expected_calls` (457–466),
    `predict()` and the checker's synthetic capture.
- **The live-set and teardown assertions are unchanged and consistent.** `live` is
  maintained the same way in the probe and in `compare_case`.
- **Repetitions are still compared whole**, excluding only `repetition`. The
  nonidentical-repetition test still raises.
- **The header gates are stricter.**
  - The full faction dict is checked.
  - `version` is still 2 in both the probe and `compare`. Bumping it is cosmetic: the
    frozen and probe-source hashes already bind the structure.
- **Freeze discipline is untouched by the patches.** This covers:
  - the `'x'` open modes;
  - the capture-exists refusal;
  - terrain refusal at freeze and build;
  - `frozen == forecast()` in `build`, `compare` and `check`;
  - the native hash gates;
  - the overlay gates in `gates()`.
- **The model changes are behaviour-neutral on the matrix.** `alt3`'s base reproduces all
  38 predictions. The new refusals reject only non-int or out-of-int32 ids and factions.
- **The CRITERION text** ("exact equality ... every AddGadgets/RemoveGadgets return") is
  compatible with the typed compare.

## How the open UNKNOWN items now surface

| UNKNOWN or INFERRED item | v3 compare |
|---|---|
| Unit-grid freshness | A clean-placement membership residual at `grid-freshness` step 1, for any grid alignment if the cell width is at most about 330–336 |
| `+0x30` derived unit radius | A residual at the 2.9 or 3.1 point of `unit-radius-fallback` |
| `RemoveGadgets` not-found return | A `gadget return residual` in `duplicate-trigger-id`; a bool/int type difference also shows here |
| A failed `RemoveUnit` | `inconclusive setup`, through `RemovedEcho`. The `RemoveUnit` return value itself is in the top-level `observed_other_returns` |
| An exception from the removed-unit getter | The whole run aborts at `not data['errors']` (recommendation G) |
| A rejected out-of-range faction on `AddUnit` | `inconclusive setup` in an isolated case |
| Building clamp, pool capacity, authenticity of `mapper_buildings.json` | Unchanged; documented as scope limits |

## Verdict

**READY AFTER REQUIRED FIXES.**

| Item | Status |
|---|---|
| N1, N2, N4 | Fully resolved |
| N3 | Resolved for every listed item |
| A–D, F | Adopted |
| E | Partly adopted |

The re-run confirms that the changes kept every v2 discriminator:

- `preview`: 38/110, no blocked terrain, `PHASE7K1B_TRIGGER_ORACLE_DONE 76 0`;
- the unit tests: 29 OK;
- the alternative-hypothesis analysis: 0 base mismatches and every v2 discriminator kept.

The changes also add a strictness discriminator in `building-grid` and make grid freshness
robust to cell widths up to about 336.

The only blocker is **N5**: text-only corrections inside the hash-pinned oracle docstring
and the runbook. Chief among them, the docstring labels the new INFERRED removed-unit gate
as "CONFIRMED by precedent", and the status list omits `gadget return residual`.

Once N5 is applied, the author may freeze without another full review. A hash check plus
a re-run of `preview` and the unit tests is enough, with the diff confined to docstring,
comment and runbook text. If recommendation G or H is adopted at the same time, re-run
`alt3.py` and the checker tests as well.

This review approves no contract, bound or classification, and implies no
dedicated-server parity.
