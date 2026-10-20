# Stage A native movement oracle: decision table

Filled only from `native_movement_oracle.json` (11 cases, 1 410 frame positions, 49 record
frames, zero probe errors). Tier: **CONFIRMED (client-native oracle)** — the exact installed
ARM64 client's mapper in `RUN_ENV_SERVER`. This is a stand-in for the unavailable dedicated
server and is never presented as dedicated-server parity.

Probe: `PHASE7J0_MOVEMENT_OK 11 0`, one fresh mapper per case, the source frame order
`Update(dt)` → `GetCurrentPositionInfo` → `GetAllMovementInfo(1,2,NEUTRAL)` →
`CleanupMovementInfoPool()`.

| Question | Answer from the oracle |
|---|---|
| Frames that carry a WALK record (start? every waypoint? periodic?) | **Start of a leg only.** One WALK at the issuing frame, and one at the frame after each intermediate waypoint is reached. No periodic WALK: 1 410 frames produced 49 record frames total. |
| x1/z1: position at emission, or the previous point? | **The authoritative position at emission** (not the previous waypoint). C6 frame 10 emits x1 = −456.171, z1 = −374.221, exactly the mapper's own position that frame. |
| x2/x3: next and following path point? Value at the last segment? | x2 is the **next** point, x3 the **following** one. On the last segment both equal that final point: C1 `x2 = x3 = (−442, −340)`; C3 `x2 = x3 = (−472, −370)`. |
| Speed field value | **2200** = `int(22.0 × 100)` on every WALK; **0** on STOP, TELE and AOI records. |
| Natural end: STOP record? At which frame and position? | **Yes.** C1 stops at frame 25 at z = −340.599792; C3 at frame 20 at (−471.051, −370.252). The STOP carries the position at emission, so it lands slightly short of the final point (the < 1.0 arrival tolerance). |
| `StopMove`: STOP at the current position? | **Yes**, immediately at the current position, in the same frame as the command: C4 frame 10 emits STOP at (−456.171, −374.221) — the position at that instant — and the unit then holds. |
| Same path repeated: no new record? New path: new WALK? | **Same path while moving is a true no-op**: C5's repeat at frame 10 produced no WALK, no STOP, no re-heading and no position change. **A new path emits a fresh WALK** at the issuing frame: C6 frame 10 emits WALK x1 = its current position. |
| Faction 1 receives the faction-2 mover's records? Near and far? | **Near: yes.** C8-near (observer 27 units away) delivers faction-1 WALK at frame 0 and STOP at frame 20, plus an AOI enter at frame 2. **Far: partially.** C8-far (observer 400 units away) delivers the faction-1 WALK and STOP as well, but no AOI enter, and instead an AOI record with `speed = 0` at frame 44. Delivery is therefore **not** gated by distance for WALK/STOP on this no-fog map. |
| Any MOVEMENT_AOI records? When? | **Yes, type 4.** Frame 0 for every unit in the NEUTRAL pool; for faction 1 only when the observer is close (C8-near frame 2, `speed = 1` = enter), and a `speed = 0` AOI at frame 44 in C8-far. `EnableMapAOI` is never called by recovered Python, so this is the mapper's own sight behaviour. |
| NEUTRAL list contents | NEUTRAL (0) carries **AOI records only** (type 4), never WALK/STOP. The source then drops NEUTRAL records before packing, so they are not sent. |
| Per-frame step: equals speed/30 per 33 ms substep along the segment? Arrival rule? | **Two `speed/30` float32 substeps per 15 Hz frame**, i.e. the 33 ms grid, with the heading decomposed by the client's own float32 sine/cosine polynomial and held constant for the whole leg. Step = `f32(22.0/30)` = 1.4666748046875 units per substep, so 2.933349609375 units per frame regardless of 66 or 67 ms. **Arrival:** after each substep, if the distance to the current target is below **1.0**, the leg ends; at an intermediate point the remaining substeps of that frame are dropped and the next frame emits a fresh WALK. |

## Additional measured facts

- **Nearest-point trim (C7).** `MovePathPoints` drops every point before the nearest one,
  including a point the unit is standing on. C7 starts at (−472, −340) with the path
  `[−442,−340], [−472,−340], [−472,−370]`; the emitted WALK is `x2 = (−472,−340)`,
  `x3 = (−472,−370)`, so index 0 was trimmed and the leg already complete at index 1 is
  finished without stepping. Trim is a pure nearest-index rule: no forward-projection
  effect was observed.
- **`RemoveUnit` mid-walk (C10).** No STOP and no further records; the stream simply ends.
  This matches the source's "dead or unknown units are skipped".
- **Record `guid` field is always 0** in this build, and `id` carries the unit GUID. The
  source packs `guid = move_info['id']`, so production must use `id`.
- **Facing (`o`)** is set from the leg direction: C1 π/2, C3 2.8809902667999268, C7 4.71238899230957.
- The `y` field is 0.0 for these units; height is not part of the movement record.

## Reproduction

```
.venv\Scripts\python.exe analysis/phase7j0-native-movement/movement_path.py
.venv\Scripts\python.exe analysis/phase7j0-native-movement/make_movement_probe.py
.venv\Scripts\python.exe analysis/phase7j0-native-movement/movement_probe.py backup|stage|launch|wait|cleanup
.venv\Scripts\python.exe analysis/phase7j0-native-movement/build_oracle.py
.venv\Scripts\python.exe analysis/phase7j0-native-movement/fit_rule.py
```

`fit_rule.py` reproduces all 11 cases at **0.0** maximum position error with the rule above,
which is what Stage B implements.
