# Independent pre-freeze tooling re-review: C-TRIGGER oracle v2 (7K-1B)

2026-10-25. Independent tooling re-reviewer; I did not write the tooling or the first
review. This is a **pre-freeze tooling review only**. It is not native evidence, not a
GX/GB/GM classification, and not an approval of any contract or bound.

Nothing was frozen, built or captured. I made no `mcp__ghidra__*` call. I did not touch
the device, ADB, MuMu, PostgreSQL or any phase test runner, and I modified no existing
file. My throwaway scripts are in the session scratchpad (`review4/alt2.py` and
`review4/far.py`).

## Scope (hashes verified by me)

```text
trigger_oracle_k1b.py        4c66c79c68717d95ee06273cae5b60d46f05ea18a62d95b1b30b6b9dfa8660ee
device_session_k1b.py        031ee6526eef8bc804e41817a53bfa0410efe3de4571e5a63efe21f131effc0d  (unchanged from v1)
test_trigger_checker_k1b.py  4f2d4406e206f63cf4a9c7fa728674bd6d94233468c4ba6531a660f7f46066c4  (new, R7)
test_kit_triggers_k1b.py     e50c0fea038e6ffa575b74e48063b59d1152c2f8484d07c0b4c51f9ffabd322c
kit_triggers.py              ffe3ee7919174f4a1dca39d58a7a4a1303fa1c170c60df780114b0f5f46336cc
EXPERIMENT_K1B.md            b68940bcec3cf695220543a843443b3f23c7676c2e6f17c03111d1096e5173c8
phase7k0 live/device_session.py (wrapped helper, unchanged)
                             63b38e7bc14d09579cf5c809a0dbe22463124ab5b04f94779560f7e893dcbb3b
```

All six prefixes given by the caller match.

## Method

1. **Read every v2 file line by line**: the oracle (583 lines), the model, both test files,
   the runbook and the wrapper. I also re-read the wrapped helper's `stage` and `cleanup`
   to check the new overlay gate.
2. **Ran the permitted commands.**
   - `preview` gives **38 cases, 110 updates, `terrain_blocked` = []**, and the done line
     `PHASE7K1B_TRIGGER_ORACLE_DONE 76 0`.
   - `-m unittest test_trigger_checker_k1b test_kit_triggers_k1b` ran **26 tests, all
     OK**: 11 checker tests and 15 model tests.
3. **Re-ran the alternative-hypothesis analysis.** `review4/alt2.py` adapts the previous
   reviewer's `review3/alt.py` to the v2 prediction shape (`predicted[i]['rows']`). It
   adds duplicate-id refusal and six new alternatives:
   - fallback only at `== 0`;
   - a derived unit radius of `radius ± 0.2`;
   - a stale unit grid, where the broadphase uses the add-time cell;
   - duplicate-id replacement.

   The independent re-implementation agrees with **all 38** frozen predictions.
4. **Checked terrain** at candidate far-away points with the 7C-9 grid (`review4/far.py`,
   read-only).
5. **Re-read the static basis** for claims the v2 matrix now leans on:
   - the `RemoveGadgets` return;
   - the `AddGadgets` duplicate return;
   - the cell scale.

### Discrimination at v2

| Alternative hypothesis | v1 cases | v2 cases that discriminate |
|---|---|---|
| non-strict `<=` | 15 | 16 (now includes `tower-29-axis`) |
| double instead of float32 | 5 | **4 (the four diagonals only; `tower-29-axis` no longer separates)** |
| owner radius added | 25 | 25 |
| BOTH as HOSTILE | 1 | 1 (`faction-both`) |
| no faction clamp | 1 | 3 |
| **unsigned clamp** | **0** | **2** (`faction-range-friendly`, `faction-range-hostile`) |
| no building fallback | 1 | 1 (`building-grid`) |
| building fallback at `<= 0` | 1 | 1 (`building-grid`, via 800005 `mr = -1`) |
| **building fallback only at `== 0`** | — | **1** (`building-grid`, via 800004 `mr = 0.0005`) |
| no unit fallback | 1 | 1 (`unit-radius-fallback`) |
| derived unit radius `+0.2` / `-0.2` | — | 1 / 1 (`unit-radius-fallback`, the 3.1 / 2.9 points) |
| first update emits nothing | 26 | 30 |
| owner removal emits no leave | 1 | 1 (`removal`) |
| output sorted by id | 1 | 1 (`multi-trigger`) |
| collision radius used instead of model radius | 24 | 27 |
| **stale unit grid** (broadphase box `r + 64 + c`) | — | **1** (`grid-freshness`; see N2 for the cell-scale caveat) |
| duplicate id replaces the existing trigger | — | 1 (`duplicate-trigger-id`) |

## Disposition: required fixes R1–R7

| Item | Disposition | Evidence |
|---|---|---|
| **R1** falsy `UpdateTrigger` | **RESOLVED** | See R1 below. |
| **R2** setup and step returns | **PARTLY** | (a), (b) and (c) resolved; "visible at top level" is open. See N1. |
| **R3** "every native return", and `Create` fail-closed | **RESOLVED** | See R3 below. |
| **R4** dependency closure | **RESOLVED** (one gap: see N4) | See R4 below. |
| **R5a** negative faction | **RESOLVED** | See R5a below. |
| **R5b** `tower-29-axis` on the boundary | **RESOLVED** (with a stale claim: see N3) | See R5b below. |
| **R5c** grid freshness | **PARTLY** | See N2. |
| **R5d** `|mr| < 0.001` threshold | **RESOLVED** | See R5d below. |
| **R6** runbook versus matrix | **PARTLY** | Counts and done line are fixed; new inaccuracies (N3). |
| **R7** checker tests | **RESOLVED** (minor gaps noted) | See R7 below. |

**R1, falsy `UpdateTrigger`.** `native_rows`, lines 432–443:

- It asserts `isinstance(update, dict) and set(update) == {'triggers'}` and a list value.
- Each row has exactly `{id, enter, leave}`, and `type(id) is int`.
- `enter` and `leave` are lists whose items satisfy `type(g) is int`, which also excludes
  `bool`.
- Any other shape raises; nothing is converted to an empty update.
- The checker test covers `None`, `{}`, `False`, `{'triggers': None}`, an extra top-level
  key, a string id and a tuple list.

**R2, setup and step returns.**

- (a) `AddUnit` is now its own row (`['AddUnit', id, ret]`) and is checked.
- (b) Lines 466 and 482 test `is not True` for `Create`, `AddUnit` and `AddBuilding`,
  including a re-`AddUnit` inside a step, so `None` is a failure.
- (c) There is a four-way status, and `exact` only when the status is `exact`.
- `AddGadgets` and `RemoveGadgets` returns are compared with the model.
- The **remaining part of R2 is not done**: `SetNoObstacle`, `SimpleTransport`,
  `RemoveUnit` and `Terminate` are not classified. They appear only in the per-case
  `observed_other_returns`, which the printed summary drops, since it excludes `cases`.
  There is no top-level aggregate.

**R3, "every native return" and `Create` fail-closed.**

- The setters, the final `RemoveUnit` loop and `Terminate` are recorded. An exception in
  `Terminate` is recorded as its traceback.
- `Create` is checked with `is not True`, and the probe raises **after** recording.
- The raised case goes to `errors`, and `compare` asserts `not data['errors']`, so the
  run fails loudly.
- The docstring now states this accurately.

**R4, dependency closure.**

- `DEPENDENCIES` pins all six files from the speed precedent, plus the session wrapper
  and `test_kit_triggers_k1b.py`.
- `criterion`, `owner_approved: False` and `expected_done` are in the forecast.
- `build` and `compare` both assert `frozen == forecast()`.
- The tower directions depend on the 7C-9 grid through `grid.clear`, so a grid change
  shows up as forecast drift. The gap is that the **new** checker test is not pinned (N4).

**R5a, negative faction.**

- The −1 and 5 units have moved to their own cases, `faction-range-friendly` and
  `faction-range-hostile`, with an owner of faction 0.
- The unsigned clamp is now exposed by 2 cases, where v1 had 0.
- The shared four-case group now holds only factions 0, 1 and 2, so a rejected
  out-of-range `AddUnit` can no longer void `faction-none/-friendly/-hostile/-both`.

**R5b, `tower-29-axis` on the boundary.**

- `exact = f32(tx) + 15.0`, and the oracle asserts at line 246 that the float32 difference
  is exactly 15.0.
- The prediction is no entry at `exact` and entry at `exact - 2**-12`.
- The non-strict alternative now separates it.
- See N3 for the stale float32/double claim.

**R5c, grid freshness.**

- The new case `grid-freshness` moves candidate 900002 from x = 150 to 3. A stale-grid
  alternative is exposed **only if** the broadphase cells do not reach x = 150. The cell
  scale `[grid+8]` is UNKNOWN.
- The owner long move (to (−300, −455)) does not test candidate-grid freshness at all.
- See N2.

**R5d, `|mr| < 0.001` threshold.**

- 800004 (`mr` 0.0005, collision radius 6) is now at distance 5.5, where the fallback
  decides membership.
- 800003 (`mr` 0.0) is also at 5.5.
- 800005 (`mr` −1) separates the `<= 0` reading.
- The `== 0`-only alternative is now exposed.

**R6, runbook versus matrix.**

- 38/110 and `PHASE7K1B_TRIGGER_ORACLE_DONE 76 0` match `preview`, and the done line is
  stated in the runbook.
- The R5b wording is fixed.
- v2 adds new inaccuracies (N3):
  - the `tower-29-axis` float32/double claim;
  - "12 synthetic checker cases" when there are 11;
  - "double RemoveGadgets (True then False)" stated as fact;
  - "grid freshness … by the owner".

**R7, checker tests.** The 11 `Checker` tests synthesize an exact capture from the forecast
and mutate it one defect at a time. All required scenarios are present:

- a falsy or malformed update raises;
- `AddUnit` `False` gives `inconclusive setup`;
- `AddBuilding` `False` with matching membership is not exact;
- `None` for a CONFIRMED call gives `inconclusive setup`;
- a placement mismatch gives `inconclusive placement`;
- non-identical repetitions raise;
- structural drift (call list, live set, teardown, setup, inputs) raises;
- the header gates, including swapped faction constants, raise;
- an `AddGadgets` return difference is a residual.

Minor gaps:

- No test sets `AddGadgets` to `None`/`0` against a `True` prediction.
- No test adds an extra key inside a trigger row (only at top level).
- No test feeds a non-int item inside `enter`/`leave`; the code handles all three.

## Disposition: recommendations 1–11

| # | Disposition | Evidence |
|---|---|---|
| 1 | **PARTLY** | `compare` asserts friendly 256 and hostile 512. The probe records `AGGREGATE_FACTION_BOTH`, but it is not asserted to equal 768. Low impact, because the probe sends literal `sub_type` ints. |
| 2 | **RESOLVED** | `gates()` asserts that the cleanup-pulled `after/dev-phase5a/script/game_hall/__init__.nxs` equals `overlay_sha256`. The path matches the helper's `io.OVERLAY` and its `cleanup` pull of every extra under `PRIVATE/after/`. |
| 3 | **RESOLVED** | Each capture row carries `inputs=case`, and `compare_case` asserts `row['inputs'] == case`. |
| 4 | **PARTLY** | See rec 4 below. |
| 5 | **RESOLVED** | Points 2.5, 2.9 and 3.1 with radius 3.0. `alt2` confirms that ±0.2 on the derived radius is exposed. The INFERRED `+0x30` binding is labelled in the oracle comment and the runbook. |
| 6 | **RESOLVED** | `duplicate-trigger-id` and `id-collision` are added. The model returns `False` on a duplicate instead of raising. |
| 7 | **RESOLVED** | The runbook's "Scope limits" covers everything rec 7 listed (see rec 7 below). |
| 8 | **PARTLY** | See rec 8 below. |
| 9 | **PARTLY / regressed** | The axis wording ("2 and 128 ulps") is now correct. But the same docstring (lines 100–101) and the runbook now claim that `tower-29-axis` separates float32 from double, which is false at v2 (N3). |
| 10 | **RESOLVED** | Lines 472 and 481 assert the step call list against `expected_calls`, and the live position set after each step. Line 496 asserts the teardown list. |
| 11 | **RESOLVED** | `move_unit`, `remove_unit` and `remove_trigger` live in `TriggerMapper`, which is pinned by the model hash. `predict()` only calls them. |

**Rec 4, obstacle and relocation risk.**

What is done:

- A host-side 7C-9 clear check covers every intended unit position, initial and per step,
  and is enforced at freeze and build.
- The tower directions are redrawn until clear.
- 800005's collision radius dropped from 40 to 2, and 800006's from 60 to 3.
- The missing building position echo and the clamp are noted in the runbook.

What remains: in `building-grid` the owner still starts **inside** the collision disks of
800003 and 800004 (radius 6, distance 5.5) and 800005 (radius 2, distance 1.41). After its
first move to (1, 0) it is still inside all three. With `r = 0` this is inherent to
testing the fallback, but it is avoidable. See recommendation A.

**Rec 7, scope limits.** The runbook covers:

- the INFERRED `mapper_buildings.json`;
- GX on these fixtures only;
- no building echo and the UNKNOWN clamp;
- `_ConditionTrigger` and `home_speed_refresh` filtering, and leave refresh;
- `int(distance)` truncation;
- sub-tiles;
- the 128 cap;
- pool capacity;
- `mapper.Update` never being called.

**Rec 8, `kit_triggers.py` refusals and deviations.**

Done:

- A duplicate id returns `False`.
- An int32 range refusal covers trigger id, owner, r, sub_type and interval, using
  `type(...) is int`, which excludes bool.
- Negative `r` refuses.
- Unknown `sub_type` bits refuse.

Not done:

- There is no tile-bounds refusal. It is DEFERRED-DOCUMENTED: the runbook states the clamp
  is assumed to be the identity.
- The module docstring still says "Anything the static chain left UNKNOWN refuses", but
  two cases contradict it:
  - unit-grid freshness is UNKNOWN and is modelled as fresh;
  - the `RemoveGadgets` not-found return is modelled as `False` without a static source
    (N3).

## New findings

### REQUIRED (block freeze)

**N1. Make the unclassified returns visible at the top level (the rest of R2).**

The `SetNoObstacle`, `SimpleTransport`, `RemoveUnit` and `Terminate` returns are only in
the per-case `observed_other_returns`. The printed compare summary omits `cases`.

The concrete hazard is the `removal` case. If native `RemoveUnit(900002)` fails, the
probe still drops 900002 from `live`, so its position is never echoed. Native then keeps
it as a member, and the case reports **`membership residual` with clean placement**,
which reads as a model residual rather than a setup failure. A `SimpleTransport` or
`SetNoObstacle` failure is caught by the placement echo; a `RemoveUnit` failure is not.

Fix:

- Add a top-level `observed_other_returns` aggregated over all cases, and print it.
- Either echo `GetCurrentPositionInfo` for each removed id after its removal step,
  recorded by value (expected not a position dict), and treat a dict echo as
  `inconclusive setup`; or state in the runbook that a non-uniform `RemoveUnit` return
  makes the case inconclusive and have `compare_case` apply that rule.

**N2. Grid freshness: make the move-in robust and correct the claim (the rest of R5c).**

- The only freshness-discriminating move is candidate 900002 going from x = 150 to 3, at
  r = 0, so the box is ±64.
- The scan reaches whole cells after `fcvtms`, and the cell scale `[grid+8]` is UNKNOWN.
  Any cell size of about 86 or more makes 150 fall inside a scanned cell. A stale grid
  would then still gather 900002, and an exact result would over-claim freshness, which
  is exactly the R5c failure mode.
- The owner's long move does **not** test candidate-grid freshness. The owner position is
  read live (`s8/s9` from the getter), and 900003 never moves.

Fix:

- Start the candidate much farther away. The 7C-9 grid shows (300, 0) and (400, 0) as
  clear; (300, 300) and (−400, 0) are blocked.
- State in the runbook the cell-span assumption under which the case discriminates.
- Reword "by the candidate and by the owner": the owner move tests the live owner position
  and lookup, not grid freshness.

**N3. Correct the claims that would be frozen inside the oracle hash and the runbook.**

1. The oracle docstring at lines 100–101 says "only the diagonals and `tower-29-axis`
   separate float32 from double". The runbook lists `tower-29-axis` under
   "Float32-sensitive cases". At v2 both are false. The difference is exactly
   representable and dz = 0, so double and float32 give the same membership at both
   steps. `alt2` confirms that `double` is exposed by the four diagonals only. Relabel
   `tower-29-axis` as a strictness case against a real tower.
2. The runbook says "12 synthetic checker cases". There are 11 `Checker` tests.
3. The runbook says "a double `RemoveGadgets` (True then False)". The static basis
   (addendum) establishes only "returns 1 when the trigger was found". The not-found
   return, and whether either is a bool or an int, are not established. Label the model's
   `False` as INFERRED in the runbook and in the `remove_trigger` docstring.
4. Narrow the `kit_triggers` module docstring's "Anything the static chain left UNKNOWN
   refuses", or list the two exceptions: grid freshness and the not-found return.

Because the oracle's own hash is in the forecast, these must be fixed before freeze.

**N4. Pin the new checker test.**

`test_trigger_checker_k1b.py` is what the runbook says "pins" the compare, but it is not
in `DEPENDENCIES`. A post-freeze edit to it would give no drift signal. This mirrors why
R4 required `test_kit_triggers_k1b.py`. Add it.

### RECOMMENDED

A. **Keep the owner outside building collision disks** in the fallback cases.

- Use a trigger `r > 0` with a small collision radius. For example, r = 5 with collision
  radius 1 at distance 5.5: the fallback reach is 6, so it is a member; without the
  fallback the reach is 5.0005, so it is not. The owner is then outside the disk.
- Do the same for 800005.
- This avoids losing both fallback discriminators to one AddUnit relocation, which would
  show as `inconclusive placement`.

B. **Comparisons are Python `==`, so `True == 1` and `False == 0`.**

- A native int `0` or `1` from `AddGadgets`/`RemoveGadgets` matches the model's bools.
- The CRITERION says "exact equality". Either compare `(type, value)` or document that
  returns are compared by value.
- A `None` not-found return would correctly show as a residual.

C. **Give gadget-return-only differences their own status**, for example `return
residual`. Today they are labelled `membership residual`, although the `mismatches` and
`gadget_return_mismatches` lists stay separate.

D. **Assert `faction_constants['both'] == FRIENDLY | HOSTILE`** (rec 1).

E. **Add the three small checker tests** listed under R7: an `AddGadgets` `None`/`0`
against a `True` prediction, an extra key inside a row, and a non-int inside `enter`.

F. **Extend the int32/type refusal to unit and building ids and factions.** Today only the
trigger arguments are checked. The model would accept any Python int for a candidate id
or faction.

## Things checked that v2 did not break

- **Freeze discipline is unchanged.**
  - `freeze` uses `'x'`, refuses if a capture exists, and refuses blocked terrain.
  - `build`, `compare` and `check` assert `frozen == forecast()`.
  - The comparison is written with `'x'`, and `check` asserts it is byte-identical.
- **`build` gates.** It refuses on blocked terrain, and asserts the native hash on disk and
  in `package-hashes-before.json`. The build record still binds the frozen, overlay,
  oracle and rendered probe-source hashes.
- **`gates()` re-renders the probe**, and checks it together with the staged and the
  device-pulled overlay.
- **The capture is unchanged.**
  - Its name still has the `phase7k0-` prefix that the cleanup allowlist removes.
  - The wrapper's `pull` refuses to overwrite.
  - The runbook still orders pull before cleanup.
  - The wrapper is byte-identical to v1.
- **Repetitions are compared whole**, excluding only `repetition`, before per-case
  classification.
- **Probe shape is consistent with the compare.**
  - The setup order is Create, four setters, then buildings, then AddUnit/SetNoObstacle
    pairs.
  - Each step runs moves, unit removals, unit adds, trigger removals, then trigger adds,
    in the same order as `predict()` and `expected_calls`.
  - The teardown is a `RemoveUnit` per live unit, then `Terminate`.
- **The forecast is JSON-safe.** The cases hold only lists, dicts, floats, ints and bools,
  and are rendered by `repr` into the probe and echoed through `json.dumps`, so the inputs
  echo should round-trip.
- **Status precedence** is setup, then placement, then residual, then exact, which is
  conservative.
- **Model behaviour against the static chain is unchanged** from what the first review
  accepted:
  - strict float32 with no FMA;
  - the signed clamp;
  - bit 8 first;
  - the owner looked up in units, then buildings;
  - the id-set collapse;
  - unit-grid-first order, storage-order output and ascending lists.

  The new duplicate refusal (return `False`, nothing created) matches the CONFIRMED
  `0xa4ace8` behaviour.

## How the open UNKNOWN items would now surface

| UNKNOWN item | v2 compare |
|---|---|
| Unit-grid freshness | A clean-placement residual at `grid-freshness` step 1, **only if** the cell span is below about 86 (N2) |
| `+0x30` derived unit radius | A residual at the 2.9 or 3.1 point of `unit-radius-fallback`, separable from "fallback absent" |
| `RemoveGadgets` not-found return | A `gadget_return_mismatches` entry in `duplicate-trigger-id` (labelled `membership residual`; rec C) |
| A rejected out-of-range faction or radius on `AddUnit` | `inconclusive setup` in an isolated case |
| A failed `RemoveUnit` | Currently a clean-placement `membership residual` in `removal` (N1) |
| Building clamp `0xa5a3c4`, pool capacity, authenticity of `mapper_buildings.json` | Unchanged from the first review; documented as scope limits |

## Verdict

**READY AFTER REQUIRED FIXES.**

R1, R3, R4, R5a, R5b, R5d and R7 are resolved, and recommendations 2, 3, 5, 6, 7, 10 and
11 are adopted. The discrimination analysis confirms that the v1 blind spots are closed:

- the unsigned clamp is now exposed by 2 cases, against 0 in v1;
- the `|mr|` threshold is exposed;
- the boundary at `tower-29-axis` is now exact;
- the derived-radius readings are separable.

Four small items block freeze:

- **N1**: the top-level visibility of the remaining returns, and the `RemoveUnit` failure
  that reads as a residual;
- **N2**: a candidate move-in robust to the UNKNOWN cell scale, and the corrected owner
  claim;
- **N3**: the stale `tower-29-axis` float32/double claim inside the hash-pinned oracle,
  the checker count, the INFERRED not-found return, and the model docstring;
- **N4**: pinning the checker test.

None of them needs a new design. After they are made, a further re-review can be limited
to the diff and a re-run of `preview`, the unit tests and `alt2.py`. This review approves
no contract, bound or classification, and implies no dedicated-server parity.
