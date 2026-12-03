# C-TRIGGER unit-trigger native oracle (7K-1B)

2026-10-25, oracle v4 (after REVIEW_TOOLING_K1B.md, _V2.md and _V3.md). Prospective evidence, not an approved
contract.

**Question.** Does the replacement `kit_triggers.TriggerMapper` reproduce native
`mapper.AddGadgets(GADGET_TRIGGER_UNIT)`, `RemoveGadgets` and `UpdateTrigger()` exactly?
That means the same `AddGadgets`/`RemoveGadgets` returns, the same triggers in the same
order, and identical ascending enter/leave id lists after every update, for the exact
ARM64 client in `RUN_ENV_SERVER`.

**Static basis.** STATIC_BINDING_K1B.md (with its addendum), independently scrutinized in
REVIEW_STATIC_BINDING_K1B.md.

**Matrix.** 38 cases and 110 updates, two repetitions. The expected done line is
`PHASE7K1B_TRIGGER_ORACLE_DONE 76 0` (see `trigger_oracle_k1b.py preview`). Every
intended unit position is checked host-side against the accepted 7C-9 grid before freeze.
Each case creates and terminates its own mapper with the established setup.

- **Axis boundaries** (24 cases): exactly `d == r + c` on both axes, and `2**-14` inside
  (2-128 float32 ulps, so float32 and double agree here); `r ∈ {0, 3, 10}`; hero 5.5 and
  soldier 2.5; two base points.
- **Float32-sensitive cases**: the four 3-4-5 diagonals at the reach are the only cases where
  float32 and double arithmetic differ. `tower-29-axis` (`f32(tx) + 15`, an exact float32
  difference of 15.0) tests strictness against a real tower, and both arithmetics exclude it.
- **Radii**: the owner's own model radius is ignored. The unit collision-radius fallback is
  probed at 2.5/2.9/3.1 with radius 3.0; this depends on an INFERRED binding (unit `+0x30`
  is the `AddUnit` `radius`), and the probe points separate the two readings.
- **Building grid**: model radius; the `< 0.001` fallback at 0.0 and 0.0005, each placed
  so the fallback decides membership; a negative model radius that does not fall back;
  and a 60.0 radius.
- **Factions**: none, FRIENDLY, HOSTILE and BOTH (acts as FRIENDLY); owner 0 against −1
  and 5 (signed clamp); an owner of 7 clamped to 0.
- **Ownership and ids**: a building owner, and a unit/building id collision (one member).
- **Ordering and output**: ids inserted out of order; several triggers in storage order
  with unchanged triggers omitted.
- **Lifecycle**: removal from the middle of the vector; a duplicate `AddGadgets` id
  (CONFIRMED False); a double `RemoveGadgets` (True is CONFIRMED for a found id, False for
  an absent id is INFERRED); candidate removal, with a removed-unit position echo; owner
  removal (every member leaves); re-adding.
- **Grid freshness**: a candidate moves from x = 400 straight into range. This assumes a
  grid cell narrower than about 336 units (cell size UNKNOWN). The owner's long moves test
  candidate lookup around a live-read owner position, not grid freshness.
- **`home_speed_refresh` geometry**: the 42 map buildings, with a hero owner at `r = 0`
  walking radially through towers 29, 22, 36 and 39.

**Criterion.** Exact equality of every row list, every gadget return and every placement
echo. Each case gets one status:

- `exact`;
- `membership residual`;
- `inconclusive placement`: a `GetCurrentPositionInfo` echo differs from the intended
  float32 input;
- `inconclusive setup`: a `Create`, `AddUnit` or `AddBuilding` return was not `True`, or
  a removed unit still echoes a position;
- `gadget return residual`: an `AddGadgets`/`RemoveGadgets` return differs in value or
  type.

Every other native return is recorded and aggregated in the top-level
`observed_other_returns`. A shape surprise raises. A
fully exact run is a **GX candidate on these fixtures only**. Any residual is evidence for
an owner proposal, never a self-approved bound. The compare is pinned by the synthetic checker cases in
`test_trigger_checker_k1b.py`.

**Scope limits (not measured here).**

- The tower cases use the reconstructed `mapper_buildings.json`, which is INFERRED and is
  not a byte record of the client's own AddBuilding input. Case buildings have no position
  echo, and the tile-bounds clamp is assumed to be the identity (UNKNOWN).
- Python `_ConditionTrigger` and `home_speed_refresh`'s callback filtering are not
  covered, including that `is_enter` is ignored and leave events also refresh.
- Also not covered: `int(distance)` truncation, sub-tiles, the 128 cap and grid pool
  capacity. A silently skipped insert would show as a clean-placement residual.
- The probe never calls `mapper.Update`, so `now` stays at its initial value and only
  interval-0 triggers are in scope.

## Runbook (order matters)

1. Independent tooling reviews v1-v3 are done; v3's only blocker (N5, text) is applied in v4.
   Before freezing, check the hashes, then re-run `preview`, the unit tests and the alternative-hypothesis script.
2. Record the entry state of MuMu, ADB and PostgreSQL. Do not change PostgreSQL for the
   device run. ADB: the daemon was **not** running at session entry. This session started
   it, so stop it afterwards.
3. `trigger_oracle_k1b.py freeze` (refuses if a capture exists or terrain is blocked).
4. `adb connect 127.0.0.1:16384`, then `device_session_k1b.py backup`.
5. `trigger_oracle_k1b.py build`, then `device_session_k1b.py stage`.
6. `device_session_k1b.py launch`, then poll `log.txt` in the runtime directory for
   `PHASE7K1B_TRIGGER_ORACLE_DONE 76 0`.
7. **`device_session_k1b.py pull` before cleanup.**
8. `device_session_k1b.py cleanup <label>`, then verify `live/device_integrity-<label>.json`.
9. Restore MuMu and ADB to their entry state and record it.
10. `trigger_oracle_k1b.py compare`, then an independent post-capture review.

Raw logs, backups and the capture stay under the ignored `../private/trigger-session0/`.
