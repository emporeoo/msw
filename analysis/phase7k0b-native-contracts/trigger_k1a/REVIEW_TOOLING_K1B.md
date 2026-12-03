# Independent pre-freeze tooling review: C-TRIGGER oracle (7K-1B)

2026-10-25. Independent tooling reviewer; I did not write the tooling. This is a
**pre-freeze tooling review only**. It is not native evidence, not a GX/GB/GM
classification and not an approval of any contract.

Nothing was frozen, built or captured. I made no `mcp__ghidra__*` call, since that session
is ARMv7 and never evidence. I did not touch the device, ADB, MuMu, PostgreSQL or any
phase test runner, and I modified no existing file. My throwaway scripts stayed in the
session scratchpad (`review3/`).

## Scope

These files were reviewed at these hashes:

```text
trigger_oracle_k1b.py      d16f7b7c7cd2cfeb82e18fac9f6936c346730e3caecd250d5fbc54f9c432ff44
device_session_k1b.py      031ee6526eef8bc804e41817a53bfa0410efe3de4571e5a63efe21f131effc0d
kit_triggers.py            d4b5bfc10e9e35bfb207bf727ec7933e650c4c0edd13194083298cbbac725342
test_kit_triggers_k1b.py   9e0d026d6f6a33ec2e317b430ef985dc30d1e2569369e46cf8354b2694868508
EXPERIMENT_K1B.md          f7bc5096f2010dbcfb182ca546897053c7805b12d76ee99a3136c9025724a4b9
phase7k0 live/device_session.py (wrapped helper, unchanged)
                           63b38e7bc14d09579cf5c809a0dbe22463124ab5b04f94779560f7e893dcbb3b
```

**Static basis.** STATIC_BINDING_K1B.md (with its addendum) and REVIEW_STATIC_BINDING_K1B.md.

**Precedents.**

- `speed_k1a/speed_oracle_k1a.py` with REVIEW_TOOLING_K1A.md
- `crash_k1a/` with REVIEW_TOOLING.md and `crash_oracle.py` `inspect`
- `stop_k1a/REVIEW_TOOLING.md`
- the 7K-0 `extreme_probe.py` trigger branch and `reference_models.trigger()`

## Method

1. **Read every file.** I read the oracle, the probe string, the model, the session wrapper,
   the runbook and the unit tests line by line. I compared them with the precedents.
2. **Ran the permitted commands.**
   - `preview` reports **33 cases and 98 updates**.
   - The unit tests: **14/14 pass**.
   - A forecast JSON round trip: `json.loads(json.dumps(forecast())) == forecast()` is
     True, so the tuple/list hazard from crash v1 is absent.
3. **Checked native shapes against accepted 7K-0 private evidence, read-only.** The file was
   `phase7k0-kit-contract/private/session0/native-4.json`, case `trigger-unit`.
   - `AddUnit`, `AddGadgets` and `MoveTo` return `True`.
   - **An empty `UpdateTrigger` returns `{'triggers': []}`**, not a falsy value.
   - Rows have exactly the keys `id`, `enter` and `leave`.
   - `GetCurrentPositionInfo` returns a dict with `x`, `y`, `z`, `r` and `o`.
   - The crash v1 capture shows `AddBuilding` and `Create` returning `True`, and all 42 map
     buildings returning `True`.
4. **Built a discrimination analysis** (scratchpad `review3/alt.py`). I first
   re-implemented the frozen model; it agrees with all 33 predictions. I then switched one
   alternative hypothesis on at a time and listed which frozen cases would expose it:

   | Alternative hypothesis | Cases that discriminate |
   |---|---|
   | non-strict `<=` | 15 |
   | double instead of float32 arithmetic | 5 (four diagonals and `tower-29-axis`) |
   | owner radius added | 25 |
   | BOTH acting as HOSTILE | 1 (`faction-both`) |
   | no faction clamp | 1 (`faction-clamped-owner`) |
   | **unsigned clamp, so negative factions become 0** | **0** |
   | no building fallback | 1 (`building-grid`) |
   | building fallback at `<= 0` | 1 (`building-grid`) |
   | no unit fallback | 1 (`unit-radius-fallback`) |
   | first update emits nothing | 26 |
   | owner removal emits no leave | 1 (`removal`) |
   | output sorted by trigger id | 1 (`multi-trigger`) |
   | collision radius used instead of model radius | 24 |

5. **Checked float32 claims directly.** I recomputed the boundary points with
   `kit_triggers.f32`.

## What is sound

**Freeze discipline.**

- `freeze` refuses if a capture exists, and writes with `open('x')`.
- `build` and `comparison` also write with `'x'`; `check` re-derives the comparison and
  asserts it is byte-identical.
- `build` and `compare` both assert `frozen == forecast()`.
- The forecast pins the model and oracle hashes, so the PROBE text, which lives in the
  oracle, is pinned too.

**Build binding.**

- The build record binds the native hash, the frozen hash, the overlay hash, the oracle
  hash and the rendered probe-source hash.
- `compare` re-renders the probe from the frozen file and checks its hash.
- `compare` checks the staged `observer.nxs` against the build record.
- The capture echoes `frozen_sha256` and the native hash, and `compare` asserts both.

**Capture and session.**

- The capture name starts `phase7k0-`, so the reviewed cleanup allowlist removes it.
- `pull` refuses to overwrite a capture.
- The runbook orders pull before cleanup, which was the speed B4 lesson.
- The wrapper is a faithful copy of the accepted `device_session_k1a.py` pattern. It
  overrides only `PHASE`, `LIVE` and `PRIVATE`, and the helper's functions read those module
  globals.
- The private session `phase7k0b-native-contracts/private/trigger-session0` is fresh and
  git-ignored.

**Probe API usage matches accepted probes.**

- `AddUnit` dict keys match the speed precedent, and `SetNoObstacle(guid, True)` matches
  7K-0.
- `AddBuilding` dict keys match `mapper_buildings.json`.
- `SimpleTransport(guid, x, z, 0.)` matches 7K-0.
- `AddGadgets` keys are id, type, r, int_param, int_param2 and sub_type. `r` is passed as
  an int, which satisfies the PyInt check (static claim 1). `obs` is omitted for the unit
  type.
- `RemoveGadgets(id)`, `UpdateTrigger()` and a per-case `Create`/`Terminate` are used as
  before.
- The two repetitions are compared whole, excluding only `repetition`.

**Placement echo.**

- `GetCurrentPositionInfo` is recorded for every live unit after every update.
- It is compared exactly with the intended float32 value.
- A missing unit records `repr(None)`, so it shows as a mismatch rather than being skipped.

**Model largely matches the static chain.**

- Strict float32 `d² < (r + c)²` with no FMA, and the owner radius is not added.
- The unit fallback is `> 0`; the building fallback is `|mr| < 0.001f`, with the exact
  float32 epsilon.
- The clamp is signed, and applies above 3 only.
- Bit 8 takes precedence, so BOTH acts as FRIENDLY.
- The owner is looked up in units, then buildings.
- Self-exclusion is by id across both grids, and ids collapse across grids through a set.
- Unit candidates come before building candidates. The per-grid gather count includes the
  owner.
- Over-cap and wide-candidate cases refuse. Interval-gated triggers refuse.
- Enter and leave are ascending. Output is in storage order, with unchanged triggers
  omitted.
- A removed owner gives an empty set, so every member leaves.
- Removal is order-preserving with no native leave rows. This is implemented in
  `predict()`; see recommendation 11.

## REQUIRED fixes (block freeze)

### R1. `_native_rows` silently accepts falsy `UpdateTrigger` returns as "no events"

`if not update: return []` maps `None`, `{}`, `[]`, `False` and `0` to an empty
update. So a native failure or shape change passes wherever the prediction is `[]`: 28 of
the 98 updates, including most steps of the tower cases.

The accepted 7K-0 capture shows that the real empty value is `{'triggers': []}`.

**Fix:**

- Require `type(update) is dict`, `set(update) == {'triggers'}` and a list value.
- Require each row's `id` to be an int, and `enter`/`leave` to be lists of ints.
- Report any other shape explicitly; never convert it to an empty update.

### R2. Setup and step-call returns are not checked, and never affect `exact`

**(a) The `AddUnit` return is never checked.** Each `AddUnit` row is
`['AddUnit', id, AddUnit_ret, SetNoObstacle_ret]`, but `bad_setup` tests only `call[-1]`.

**(b) `None` counts as success** for every setup call (`is not True and is not None`). The
precedents show that `Create`, `AddUnit`, `AddBuilding` and `AddGadgets` return `True`.

**(c) `setup_nonsuccess` is reported but does not enter `exact`.** No step-call return
(`AddGadgets`, `RemoveGadgets`, `SimpleTransport`, `RemoveUnit` or a re-`AddUnit`) is
inspected at all; they are only echoed in `step_calls`.

Example: case buildings have no position echo. A rejected `AddBuilding`, such as the
negative-`model_radius` 800005, is absent from the native grid. If the model also predicts
it as a non-member, the case reports **`exact: true`** with a non-empty `setup_nonsuccess`.

Prior reviews required complete return accounting:

- crash: "do not silently treat unexpected results as successful setup";
- stop: unconditional observation despite a `None` return.

**Fix:**

- Assert `Create`, every `AddUnit`, every `AddBuilding` and every `AddGadgets` `is True`,
  following the crash `inspect` pattern.
- Classify the `RemoveGadgets`, `RemoveUnit`, `SetNoObstacle` and `SimpleTransport`
  returns. Static review: `RemoveGadgets` returns 1 when the trigger is found. Make any
  unexplained value visible at top level.
- Give each case a status:
  - `exact`;
  - `membership_residual` (placement and setup clean);
  - `inconclusive_placement`;
  - `inconclusive_setup`.
- Only `exact` cases count towards the GX candidate.

This also encodes the runbook's rule that "a placement mismatch makes that case
inconclusive". Today that rule exists only in prose, and the `membership_mismatches` of a
mis-placed case read like a residual.

### R3. "Records every native return" is untrue, and `Create` failure is not fail-closed

The oracle docstring says the probe records "every native return". It does not record:

- the `SetFPS`, `SetObstacleTable`, `SetUseWorldCoor` and `SetRunEnv` returns;
- the per-case final `RemoveUnit` loop;
- `Terminate`, whose exceptions are swallowed.

Also, a `False` from `Create` is recorded, but the probe goes on to call setters and
`AddUnit` on a failed mapper. That risks a native crash that would lose the whole
capture. The speed and 7K-0 probes raise instead.

**Fix:**

- Record these returns, or narrow the claim and bound the setter and `Terminate`
  assumptions in EXPERIMENT_K1B.md, as crash did.
- Raise, after recording, when `Create` is falsy.

### R4. The dependency closure is missing from the frozen record

The forecast pins only `kit_triggers.py` and the oracle. The accepted speed precedent pins:

- `mapper_buildings.json`
- the session wrapper
- `phase7k0-kit-contract/live/device_session.py`
- `phase7d2-removal-lifecycle/device_probe.py`
- `dev-overrides/prepare.py`
- `dev-overrides/build_nxs.py`

crash v1 required exactly this kind of pinning.

Here `mapper_buildings.json` feeds both the probe and the model. A change between freeze
and build to fields the model ignores would alter the native input without any drift
signal; examples are `shape`, `o`, `obstacle_class` and `tile_id`, or a building moved
where no prediction changes. `predict()` does not read those fields.

**Fix:**

- Add a `dependencies` map of sha256s, covering the above plus `test_kit_triggers_k1b.py`.
- Add `criterion` and `owner_approved: False` to the forecast, as speed does.

### R5. Matrix gaps against what the matrix and runbook claim to test

**(a) The negative faction is undiscriminated.** The signed clamp, which is a correction
adopted from the static review, is untested. The "unsigned clamp" alternative reproduces
all 33 frozen predictions, because the only `-1` candidate is compared against an owner of
faction 1.

- Add an owner of faction 0 with a candidate of faction −1, under FRIENDLY and under
  HOSTILE. Signed keeps −1 ≠ 0; unsigned would clamp −1 to 0.
- Move the −1 and 5 units out of the shared four-case faction group. Otherwise a single
  `AddUnit` rejection of an out-of-range faction makes `faction-none`, `-friendly`,
  `-hostile` and `-both` all inconclusive.

**(b) `tower-29-axis` is not on the boundary.** `-77.2 + 15.` is `-62.2`. In float32,
`f32(-62.2) - f32(-77.2)` is **14.999996185302734**, so the model predicts *enter* at the
"exact" point, and the case does not test strictness against a real tower. The
non-strict alternative does not separate it.

- Use `x = f32(tx) + 15.0 = -62.19999694824219`. Its float32 difference is exactly
  `15.0`, which gives a prediction of no entry.
- Or relabel the case as a float32-rounding probe.

**(c) Grid freshness after `SimpleTransport` is untested.** The static review lists it as
UNKNOWN and asks for "moving units, to test grid freshness".

- No move brings a candidate from beyond `r + 64` into range. The largest move in is 27 in
  `ordering`.
- A stale unit grid would therefore give the same results as the model.
- An "exact" outcome would be silently over-read as covering moved candidates.

Add a case that moves a candidate in from beyond the broadphase span, for example from
`x = +300` to `+3`. Optionally add the reverse, with the owner moving far onto a static
candidate.

If the grid is stale, the compare would report a membership residual with clean placement
at exactly that step. That would be attributable only because the case isolates it.

**(d) The `|model_radius| < 0.001` threshold is not discriminated.** Building 800004
(mr 0.0005, radius 6, distance 6.5) is a non-member whether or not the fallback fires. Put
it at distance 5.5 (`z = -5.5`) so the fallback decides membership. 800003 (mr 0.0) tests
only the `== 0` case.

### R6. EXPERIMENT_K1B.md disagrees with the matrix that would be frozen

- It says **32 cases / 97 updates**, but `preview` gives **33 / 98**.
- It claims "the exact `x + model_radius` axis point" (see R5b).

Correct both, and the counts again after R5, before freezing. Also state the expected done
line (`PHASE7K1B_TRIGGER_ORACLE_DONE <2N> 0`).

### R7. The compare has no checker tests

The crash precedent had 12–13 synthetic checker tests and the stop precedent 18. The
trigger compare has none; R1 and R2 were found by reading. `test_kit_triggers_k1b.py`
tests only the model.

**Fix:** add synthetic-capture tests that must **fail or classify correctly** for:

- a `None` or `{}` `UpdateTrigger` return;
- an `AddUnit` returning `False`;
- an `AddGadgets` returning `None` or `0`;
- an `AddBuilding` returning `False` while membership still matches;
- a placement-echo mismatch, which must be inconclusive and not a residual;
- non-identical repetitions;
- unexpected row keys;
- non-int ids.

## RECOMMENDED

1. **Assert the faction constants and record BOTH.** `compare` should assert
   `faction_constants == {friendly: 256, hostile: 512}`. The probe should also record
   `AGGREGATE_FACTION_BOTH`. The constants were resolved statically, and their binding to
   the Python `mapper` table is INFERRED. Today a mismatch is only echoed.

2. **Prove the staged overlay.** Compare the overlay pulled during cleanup
   (`private/trigger-session0/after/dev-phase5a/script/game_hall/__init__.nxs`) with
   `overlay_sha256`, as crash `verify_build_binding` does, not only the local
   `observer.nxs`.

3. **Echo the case inputs** (units, buildings, steps) in each capture row and assert them
   equal to the frozen case. This is the speed B1 option. Hash binding is sufficient today,
   but an echo makes the capture self-describing.

4. **Avoid the obstacle and relocation risk.**
   - In `building-grid`, the owner at (0,0) starts inside the collision disks of 800006
     (radius 60) and 800005 (radius 40). It is later transported to (−40,0), which is
     inside 800006.
   - Every case building uses `obstacle_class=10`, and no placement is checked against
     terrain clearance. The speed precedent filtered its starts with `grid.clear`.
   - Any native relocation would show only as an inconclusive placement, wasting a device
     run.
   - Fix by using small collision radii where only `model_radius` matters, and by adding a
     host-side clear-cell check of every intended position with the accepted 7C-9 grid
     before freezing.
   - Case buildings have no position echo. They rely on the `0xa5a3c4` clamp being the
     identity, which is UNKNOWN. Note this in the runbook.

5. **`unit-radius-fallback` depends on an INFERRED binding.** It assumes that unit `+0x30`
   (the "derived collision radius") equals the `AddUnit` `radius` input. Static review
   lists the `+0x10/+0x30` binding as INFERRED/UNKNOWN.
   - A residual there would be ambiguous between "fallback absent" and "derived radius
     differs".
   - Add a second point that separates them, for example candidates at 2.9 and 3.1 with
     radius 3.0.
   - Label the dependency in the runbook.

6. **Add the static review's matrix items 5 and 6:**
   - a duplicate `AddGadgets` id (natively CONFIRMED to return 0 and create nothing);
   - a unit/building id collision (the set collapses ids).

   Item 6 needs no model change. Item 5 needs the model to stop raising; see 8.

7. **Document scope in EXPERIMENT_K1B.md.** The tower cases use the reconstructed
   `mapper_buildings.json`, which is INFERRED and not a byte record of the client's
   AddBuilding input. So any result is GX on these fixtures only.

   Not measured:

   - Python `_ConditionTrigger`;
   - `home_speed_refresh` callback filtering and leave-driven refresh;
   - `int(distance)` truncation;
   - sub-tiles;
   - the 128 cap;
   - grid pool capacity, where a silently skipped insert would look like a membership
     residual with clean placement;
   - `UpdateTrigger` under real `mapper.Update`-driven movement. This probe never calls
     `Update`, so `now` stays at its initial value.

8. **`kit_triggers.py` refusals and deviations.**
   - **Duplicate id.** It raises on a duplicate trigger id, but the native behaviour
     (refuse, return 0) is CONFIRMED, not UNKNOWN. The module docstring says only UNKNOWN
     branches refuse. Either implement the refusal as a `False` return or document the
     conservative deviation.
   - **Int32 range.** Refuse ids, `r` and `sub_type` outside int32, because the native code
     stores 32-bit `str w0`.
   - **Negative `r`.** Refuse `r < 0`. When `r + 64 < 0` the broadphase span is empty and
     native returns nothing, while the model squares a negative reach and can predict
     members.
   - **Tile bounds.** Consider refusing buildings outside the root tile bounds, because the
     clamp is UNKNOWN.

9. **The boundary docstring is wrong.** It says "one ulp in", but `2**-14` is about 128
   float32 ulps at 5.5 and 2 ulps at −294.5. The strictness test is still valid through
   the exact points. On the axes, float32 and double cannot disagree at these magnitudes,
   so only the diagonals (and R5b) separate float32 from double. Fix the wording.

10. **Tighten `compare`.**
    - Assert that `set(got['positions'])` equals the expected live set after each step.
    - Assert that each step's call list matches the case: a `SimpleTransport` per move, and
      so on.

11. **Removal and move semantics live in `predict()`, not the model.** `predict()`
    mutates `model.triggers` and `model.units` directly. A GX candidate would then cover
    oracle code, not the module a consumer would import. Move `remove_trigger`,
    `move_unit` and `remove_unit` into `kit_triggers.TriggerMapper`, and pin them by the
    model hash.

## How UNKNOWN items would surface in the compare

| UNKNOWN item | How the current compare would report it | After the fixes |
|---|---|---|
| Unit-grid refresh after `SimpleTransport` | Not exercised (R5c), so an exact result would over-claim | A clean-placement residual at the long-range move-in step |
| Grid pool capacity | Silently skipped insert looks like a membership residual with clean placement; indistinguishable from a predicate error. Unlikely at these fixture sizes. | Unchanged |
| `mapper_buildings.json` authenticity | Not detectable by this oracle; it only scopes the claim (rec. 7) | Unchanged |
| Unit `+0x30` derived radius | An ambiguous residual in `unit-radius-fallback` | Rec. 5 separates the two causes |
| Building position clamp `0xa5a3c4` | No echo, so a clamped building looks like a residual | Rec. 4 notes it |
| `now` clock with interval 0 | A non-zero negative initial `now` would gate every trigger, so every update is empty. That gives a loud, matrix-wide residual, not a silent one. | Unchanged |
| Rejected out-of-range faction or radius on `AddUnit` | A `None` echo makes the case inconclusive, but today it is not labelled so (R2) | Labelled `inconclusive_setup` |

## Verdict

**READY AFTER REQUIRED FIXES.**

The freeze, build and drift skeleton and the restoration wrapper follow the accepted
precedents. The model matches the static chain and its adopted corrections. However:

- the compare can report `exact` with failed setup returns (R2) or a falsy native update
  (R1);
- the dependency closure is incomplete (R4);
- three matrix claims are not actually discriminated (R5a, b, d), and one UNKNOWN the
  static review asked to test is not exercised (R5c);
- the runbook disagrees with the matrix (R6);
- the compare has no checker tests (R7).

Make R1–R7 before any freeze, then submit for an independent re-review at the new hashes.
This review approves no contract, bound or classification.
