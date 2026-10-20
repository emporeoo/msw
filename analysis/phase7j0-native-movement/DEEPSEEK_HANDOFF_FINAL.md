# DeepSeek implementation brief: Phase 7J-0 (FINAL, owner-approved)

You are the **implementer**. Opus did the research and wrote this brief. Opus will
independently review your work afterwards, and the owner accepts it and does all Git
operations. **Do not stage, commit, push or rewrite history.**

**Owner approval:** D1–D4 were APPROVED on 2026-10-20 ([OWNER_DECISIONS.md](OWNER_DECISIONS.md),
`owner_approval.json`). This file is the authoritative brief, frozen in
`scope_freeze_final.json`. `DEEPSEEK_HANDOFF.md` and `scope_freeze.json` are the
preserved *proposed* versions; read them for history only.

**Binding order:** Stage 0 → **Stage A (native oracle) before any production edit** →
Stage B → Stage C. Movement timing, per-frame positions, WALK/STOP records, faction
delivery and AOI observations come **only** from the Stage A oracle. STOP and write a
concrete `CONTRACT_CONFLICT.md` for the owner if:

- Stage A contradicts the proposed contract;
- exact reproduction fails;
- device restoration or integrity fails;
- a historical contract would need to change.

## 0. Read first, in order

1. `CLAUDE.md` (rules) and this folder:
   - [OWNER_DECISIONS.md](OWNER_DECISIONS.md): approvals, binding order and STOP conditions;
   - [RESEARCH.md](RESEARCH.md): all evidence, with addresses and line numbers;
   - [SCOPING.md](SCOPING.md): slice, gates, STOP list. Its "PROPOSED" status is
     superseded by OWNER_DECISIONS.md;
   - [unresolved.md](unresolved.md);
   - `native_movement.json`, `entry.json`, `source_hashes.json`, `scope_freeze_final.json`.
2. Recovered source, read as text only, never imported or executed:
   - `recovered-client/original/py/32acf5e0.py` lines 76-116 and 171-247 (server move system);
   - `d2fcdf88.py` lines 111-140 and 184-219 (client receiver);
   - `61ccb70a.py` lines 269-300 (frame order).
3. Gateway code:
   - `server/combat_gateway/match_runtime.py` (whole file);
   - `combat_damage.py`: `SoldierState` (~164), `create_target` (~327), the death paths
     that pop `mapper_units` (~614, ~819, ~987) and close (~1210);
   - `collision.py`: `MapGrid.line_clear`, `grid_line_clear` and `StaticMapper` substep rules;
   - `hero_select.notify_frame`, `static_world.unit_frame`, `runtime_guids.py`.
4. Procedures and tests to copy from:
   - native probe template: `analysis/phase7c9-collision-replication/prepare_native_probe.py`;
   - device run: `analysis/phase7d2-removal-lifecycle/device_probe.py`;
   - live staging: `analysis/phase-eq1-equipment-core/live_driver_equipment.py` and `check_environment.py`;
   - the EQ-1 runner and preflight; `dev-overrides/README.md`; `server/persistence/README.md`.

Do not re-derive the architecture. If something here is wrong, record it with
evidence in `CONTRACT_CONFLICT.md` and STOP.

## 1. Hard rules (anti-hallucination)

- Every claim carries a tier: `CONFIRMED (source)`, `CONFIRMED (native ARM64)`,
  `CONFIRMED (client-native oracle)`, `CONFIRMED (original-client live)`, `INTEGRATION`,
  `INFERRED` or `UNKNOWN`.
- Never call the 4039 mover a minion, wave or AI. It is a **scripted test fixture**.
- Never claim dedicated-server parity. Client `RUN_ENV_SERVER` is a stand-in.
- Native claims come only from the ARM64 image `63a1f6e4…4e9f` through read-only headless
  `arm64-final`, hash-gated (`ExportMovement.java` exists here). Never use the
  interactive ARMv7 Ghidra MCP session.
- No test may derive its expected value from the production code it tests. Wire oracles
  come from the source formula; position oracles come from Stage A native output.
- Do not invent tolerances. Reproduction must be exact, or you STOP.
- Do not move the unit with opcode 12 (`NotifyPosToAllList`), opcodes 2/3/32
  (teleport/set-model/force-set), TELE records, client positions or a modified client.
- Do not edit any protected path: `analysis/**` outside this phase folder, `tools/**`,
  any existing `*/tests/*` file, goldens, pins, or `apk/ obb/ extracted-* unpacked/ dump/
  recovered-client/ revival*/`. Add only new, versioned files.
- If accepted behaviour must change, write `CONTRACT_CONFLICT.md` and STOP for the owner.
- Do not start or modify other phases (7J-1, EQ-2, 7K, 7L, 7M).

## 2. Stage 0: preflight (no production change)

1. Record the entry: `git rev-parse HEAD`, branch, `git status --porcelain=v1
   --untracked-files=all`, `git diff --cached --name-only`. HEAD must be
   `e4279e493b5e1af11f472cf6b32d40fedaa56473`, or a later commit the owner names. The
   index must be empty. Write `implementation-entry.json`; never overwrite `entry.json`.
2. Verify that every hash in this folder's `entry.json` `protected` and `production`
   maps still matches, and that every file hash in `scope_freeze_final.json` matches
   (§8). That covers the preserved proposed freeze, so its hashes are checked too.
3. Create `analysis/phase7j0-native-movement/run_tests.py` and `preflight.py`. Model them
   on `analysis/phase-eq1-equipment-core/run_tests.py`/`preflight.py`, but:
   - **do not** call EQ-1 `preflight.verify()`: it is HEAD-locked to `85d3942` and
     raises at `e4279e4` (RESEARCH §0);
   - re-verify EQ-1's `implementation_pins_v3.json`, its frozen contract hashes
     (`SCOPING.md`, `entry.json`, `source_hashes.json`, `equipment-derived.json` against
     its `scope_freeze.json`) and its `golden_equipment.py` verify;
   - call 7I-2 `verify_history()`, `approved_replacements()`/`apply_replacements()` and
     the `golden_structures_v2.py` verify;
   - check the 7H-2 `golden_candidate_v2.json` and 7I-1 `golden_tower_v2.json` seals the
     same way EQ-1 does;
   - check this phase's own entry/freeze; discover the same suites plus
     `analysis/phase7j0-native-movement/tests`;
   - require a fresh label and write `tests-<label>.json`;
   - fail on anything other than the single expected failure N1.
4. Check `python -m server.persistence.dev_db status` and record whether PostgreSQL was
   running. Start it without reset if needed. Snapshot the retained rows the way EQ-1
   `preflight.database()` does.
5. Run the baseline: `.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py
   baseline-1`. Expected: 814 run / 813 successful / N1 only (the EQ-1 final count). Any
   other result means STOP and report.

## 3. Stage A: client-native oracle (owner D1 APPROVED; mandatory before Stage B)

Before staging, take a verified fresh backup (document/config/package/NPK hashes plus
the guest credential hash only, never the raw credential). After the run, restore
byte-identically and record the integrity evidence. If backup verification or
restoration fails, STOP. Do not start Stage B.

Goal: measure what the native server mapper emits, so production can be checked against
it rather than against itself.

1. Write `make_movement_probe.py`. It generates an overlay probe in the same style as
   7C-9 `prepare_native_probe.py` (`_phase7c9_mapper_oracle`), using
   `dev-overrides/prepare.py build`. The probe code must:
   - `mapper.Create('', '5v5_marvel', 0)`; `SetFPS(30)`; `SetObstacleTable({(0,12):0,(1,13):0})`;
     `SetUseWorldCoor(False)`; `SetRunEnv(RUN_ENV_SERVER)`; `SetMessageMode(MESSAGE_REMOTE)`;
     `EnableSightMap(True, True)`; plus the inquanshui sub-tile and buildings exactly as 7C-9;
   - `AddUnit` one mover shaped like the 4039 fixture: faction 2, speed 22.0 (template mod
     14 = 22000/1000), radius 3.0, the template model radius, sight 100. Also add one
     faction-1 observer (hero-like) placed per case;
   - per case:
     - call `MovePathPoints(guid, [{'x':..,'z':..}, …])` (optionally `StopMove` at a
       given frame, or a repeat or a new path);
     - then for each frame of the 15 Hz integer grid
       (`dt = ((i+1)*1000//15) - (i*1000//15)`): `Update(dt)`, then
       `GetCurrentPositionInfo(guid)`, then `GetAllMovementInfo(f)` for f in
       (1, 2, NEUTRAL), then `CleanupMovementInfoPool()`. This order is source
       `UpdateAIMovement4Server`;
     - print one JSON line per frame with the position and every record dict verbatim;
   - cases (keep the set small):
     - C1: one straight clear segment;
     - C2: two segments with a corner;
     - C3: three segments;
     - C4: `StopMove` mid-segment;
     - C5: the same path issued again while moving;
     - C6: a new path issued while moving;
     - C7: a path whose first point is behind the unit (trim);
     - C8: observer near versus far (faction-1 and faction-2 delivery, AOI records);
     - C9: path ends naturally (final record);
     - C10: `RemoveUnit` mid-walk.

     Use the same open-ground points as the planned live path (SCOPING §4).
2. Run it with a `device_probe.py`-style runner (`movement_probe.py`, modes
   backup/stage/launch/wait/cleanup) on the primary MuMu device `127.0.0.1:16384`.
   - Back up first.
   - Restore documents, `neox.xml`, packages and NPKs byte-identically and record the
     hashes in `probe_cleanup.json`.
   - Keep the retained guest credential unchanged. Raw output goes to `private/`.
3. Write `native_movement_oracle.json`: case inputs, per-frame positions, records and the
   probe and log hashes. Write a short `native_oracle.md` that fills this decision table:

| Question | Answer from the oracle |
|---|---|
| Frames that carry a WALK record (start? every waypoint? periodic?) | |
| x1/z1: position at emission, or the previous point? | |
| x2/x3: next and following path point? Value at the last segment? | |
| Speed field value | expect 2200 |
| Natural end: STOP record? At which frame and position? | |
| `StopMove`: STOP at the current position? | |
| Same path repeated: no new record? New path: new WALK? | |
| Faction 1 receives the faction-2 mover's records? Near and far? | |
| Any MOVEMENT_AOI records? When? | |
| NEUTRAL list contents | |
| Per-frame step: equals speed/30 per 33 ms substep along the segment? Arrival rule? | |

If any answer contradicts RESEARCH §3 or makes SCOPING §4 impossible, STOP (SCOPING §8).

## 4. Stage B: production (smallest safe path)

New module `server/combat_gateway/ai_movement.py`:

- class `AIMovement`, owned by `CombatDamage`, which constructs it lazily or at init.
  It uses the **same** `CombatDamage.lock` and adds no lock of its own;
- state per mover: `guid`, `points` (float32 pairs), `index`, `moving`, `speed`
  (unit/s), `last_emitted`, and the Stage A path-hash/no-op state;
- `move_path(guid, points) -> bool`:
  - accept only the current single 4039 fixture (`CombatDamage.target`), alive, with
    the match not over or closed;
  - require a non-empty list of dicts with exactly the keys `x` and `z`, finite numbers;
  - require every segment, from the current position onward, to be clear on the
    faction/layer-0 static grid (`MapGrid.grid_line_clear` or the variant 7C-9 shows is
    native-exact);
  - apply Stage A no-op/trim/replace rules;
  - on any failure, return False with no mutation;
- `stop(guid) -> bool`;
- `step(delta_ms) -> list[(faction, records)]`:
  - advance each mover with the Stage A-verified rule (start from 7C-9 substep facts:
    33 ms substeps, speed/30 per full step, remainder steps, float32);
  - write `SoldierState.x/z/yaw` and `mapper_units[guid]['x'/'z'/'moving']`;
  - return the records Stage A says to emit, per faction;
- remove a mover on death (hook beside each existing `mapper_units.pop`) and on close.

`match_runtime.py` changes, kept minimal:

- In `_frame`, after `self._accumulate(delta)` and before `self._lanes(delta)`, call
  `self._ai_movement(delta)`.
- `_ai_movement` calls `self.combat.ai_movement.step(delta)` when one exists and it has
  movers. For each `(faction, records)` with records, it journals
  `self._append(FACTION(faction), 'NotifyAIMovement', notify_frame(records, 6))`, with
  factions in ascending order.
- With no movers it must append nothing. That keeps all goldens byte-identical.

No change to `movement.py`, `replication.py`, sessions, the hall, persistence or opcode 12.

Live staging lives only in `analysis/phase7j0-native-movement/live_driver_movement.py`,
modelled on the EQ-1 driver:

1. Create the 4039 fixture at the start point.
2. After a stated delay, under `combat.lock`, call `move_path` with the SCOPING §4 points.
3. Log the server per-frame positions and journaled opcode 6 frames privately.

Production must never call `move_path` on its own.

## 5. Stage C: one original-client live proof

- Use the EQ-1 live procedure: the retained guest, backup/stage/cleanup, a read-only
  observer overlay, and `check_environment.py`-style DB and history fingerprints before
  and after.
- Add a **read-only** client sampler that logs, about every 100 ms, the fixture's
  `unit.position`, `orientation`, `is_ai_moving` and the clogic move state. It also logs
  any exception from `NotifyAIMovement`/`HandleAIMovement`. It assigns nothing.
- Pass criteria (SCOPING C1):
  - at least 3 s of motion across at least 2 segments;
  - at least 10 distinct intermediate client positions between the endpoints;
  - the final client position within 1 unit of the final point;
  - running animation while moving (screenshot or recording) and idle after STOP;
  - zero receiver exceptions;
  - no opcode 2/3/12/32 frame for the fixture GUID in the server log.
- Restore everything and record the restoration. Do not retry more than twice without
  reporting. A second client (secondary device `16416`) is optional and allowed only
  through the unchanged 7C-9 two-client procedure. Otherwise two-recipient delivery
  stays INTEGRATION.

## 6. Tests

Add new file(s) only: `analysis/phase7j0-native-movement/tests/test_phase7j0_ai_movement.py`
(and/or `server/combat_gateway/tests/test_phase7j0_ai_movement.py`).

1. Wire: the opcode 6 bytes for a WALK and a STOP frame equal msgpack of
   `[[record…], 6]` built from the source formula (×100 `int()` truncation, speed
   `int(22.0*100)`), independent of production helpers.
2. Oracle replay: for each in-scope Stage A case, the server per-frame positions and
   emitted records equal `native_movement_oracle.json` **exactly**.
3. Input refusals:
   - non-list, empty, non-dict item, extra or missing keys, NaN/inf/bool/str values;
   - blocked segment;
   - unknown GUID, a hero GUID, a dead fixture, after OVER, after close;
   - each refusal causes no mutation and journals nothing.
4. Ordering: the opcode 6 entry precedes that frame's lane and lifecycle entries.
   There is exactly one opcode 6 frame per faction per tick when records exist and
   none otherwise. Repeated `advance_to` of a stale time adds nothing.
5. Duplicates and no-op: the same path while moving emits no extra WALK (per oracle);
   a new path replaces the old one; `stop` twice emits one STOP.
6. Death mid-walk: no STOP, no further records, mover removed, `mapper_units` entry gone.
   OVER mid-walk: the runtime freezes, with no records after `over_tick`. Teardown or
   close clears all movers.
7. Delivery: two faction-1 sessions on one runtime each drain identical opcode 6 frames
   through their own cursors. Faction scope follows the oracle. A second match's runtime
   receives nothing (cross-match isolation).
8. Combat integration: after the fixture moves, attack range and tower distance
   computations use the new `x/z`. This is integration tier only; it makes no chase claim.
9. Regression: the full new runner. The 7I-2 v2 seal, component seals and EQ-1 golden
   stay byte-identical with no mover.

Tests prove the server contract only. They never prove client-visible motion.

## 7. Commands

```
.venv\Scripts\python.exe -m server.persistence.dev_db status        (start without reset if needed)
.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py baseline-1
.venv\Scripts\python.exe -m unittest analysis.phase7j0-native-movement.tests...   (targeted; or discover the folder)
.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py final-1     (after the last production edit)
```

Stop PostgreSQL again if it was stopped at entry. Never reset it.

## 8. Freeze and pins

- Before Stage B, write `implementation_pins_v1.json` (hash of every new or changed file)
  and keep it current with new versions (`v2`, …). Never overwrite a version.
- Do not edit any file listed in `scope_freeze_final.json`: `scope_freeze.json`,
  `SCOPING.md`, `RESEARCH.md`, `OWNER_DECISIONS.md`, `owner_approval.json`, both
  handoffs and the records. `unresolved.md` is append-only. Any change to a frozen file
  is an owner decision.
- Your runner (D4) verifies `scope_freeze_final.json` on every run.

## 9. Required end-of-task package (in this folder)

- `REPORT.md`:
  - what was built;
  - the Stage A decision table;
  - exact test counts (baseline and final);
  - live result with tiers;
  - restorations;
  - what was not run.
- `REVIEW_PACKAGE.md`: files changed with hashes, how to reproduce each gate, and open
  questions for Opus.
- `unresolved.md` (append a new dated section; do not delete the research section).
- `native_movement_oracle.json`, `native_oracle.md`, `probe_cleanup.json`, `live-proof.json`,
  environment before/after, `tests-baseline-1.json`, `tests-final-1.json`,
  `implementation_pins_v*.json`.
- `publication_audit.py` plus its output. Check that no raw proprietary bytes,
  decompilation, credentials, guest IDs, device IDs, IPs or DB secrets are in tracked
  files. Raw material stays in `private/`.
- Final verdict line: `READY FOR OPUS REVIEW` or `BLOCKED: <exact reason>`. Never
  "accepted".

The Opus review afterwards will re-check the native and source claims independently,
including those in RESEARCH.md. It will not only check that you followed this brief.
