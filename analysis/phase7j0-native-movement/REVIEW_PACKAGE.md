# Phase 7J-0 review entry point

**BLOCKED.** Stage 0 and Stage A are complete and verified, and the owner-authorized bounded
audit reduced the reproduction residual from 179.88 to 1.64 while making C6 exact. Stage B and
Stage C were not started because exact reproduction (B1, tolerance 0) still fails for 6 of the
11 Stage A cases. That is a declared STOP condition in `OWNER_DECISIONS.md`, `SCOPING.md` §8
and the brief. The decision now belongs to the owner, not to me.

Start with [CONTRACT_CONFLICT.md](CONTRACT_CONFLICT.md) for the conflict and the three owner
options, then [stage_a_audit.md](stage_a_audit.md) for what the audit proved and what it
fixed. [REPORT.md](REPORT.md) covers what was built; [native_oracle.md](native_oracle.md) is
the measured contract.

## Integrity at hand-off

- HEAD `e4279e493b5e1af11f472cf6b32d40fedaa56473`, branch `main`, **index empty**.
- `server/combat_gateway/` is **byte-identical to entry**: the two owner-authorized
  supersessions (`combat_damage.py`, `match_runtime.py`) were never exercised because
  Stage B never started. `implementation_pins_v1.json` records them with `changed: false`.
- No test, pin, golden, seal, protected path or frozen file was modified. `unresolved.md`
  was appended to only.
- PostgreSQL was stopped at entry, started without reset for each suite, and is stopped
  again with data retained. Device restored byte-identically after both successful launches.
- Nothing was staged, committed or pushed. 7J-1 was not started.

## Files added (all phase-local)

| Group | Files |
|---|---|
| Decisions | `OWNER_DECISIONS_ADDENDUM_v1.md` |
| Tooling | `preflight.py`, `run_tests.py`, `movement_path.py`, `make_movement_probe.py`, `movement_probe.py`, `build_oracle.py`, `check_environment.py`, `pin_implementation.py`, `publication_audit.py` |
| Reproduction models | `fit_rule_v1.py` (as first reported), `fit_rule_v2.py` + `fit_rule_v2_candidate.py` (after the audit), `sweep_rule.py`, `sweep_rule_v2.py` |
| Evidence | `implementation-entry.json`, `movement_path.json`, `movement_probe_inputs.json`, `native_movement_oracle.json`, `native_oracle.md`, `probe_cleanup.json`, `database-before.json`, `environment-final-2.json`, `environment-service-final.json`, `implementation_pins_v*.json`, `tests-baseline-{1,2,3}.json`, `tests-final-{1,3,4,5}.json`, `publication-audit-final-*.json` |
| Reports | `REPORT.md`, `REVIEW_PACKAGE.md`, `CONTRACT_CONFLICT.md`, `stage_a_audit.md`, `unresolved.md` (appended) |

Raw probe source, runtime logs, device backups and per-case captures stay under the ignored
`private/` tree (51 files).

## How to reproduce each gate

```powershell
# entry and contract verification (read-only)
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/preflight.py verify

# the full suite (start the retained cluster first, never reset it)
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py <fresh-label>
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop

# the staged path derivation and its constraints
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/movement_path.py

# the oracle reproduction check (this is the gate that fails)
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/fit_rule_v2.py
# and the model as first reported, for comparison
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/fit_rule_v1.py

# retained-database and protected-history comparison
cd analysis/phase7j0-native-movement; ..\..\.venv\Scripts\python.exe check_environment.py <fresh-label>

# publication audit
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/publication_audit.py <fresh-label>
```

Re-running Stage A on the device needs the retained emulator at `127.0.0.1:16384` and takes
about six minutes: `make_movement_probe.py`, then `movement_probe.py
backup|stage|launch|wait|cleanup`, then `build_oracle.py`. The backup refuses to overwrite
an existing one, so a re-run needs a fresh phase-local private directory or an explicit
move-aside; that is deliberate.

## What to challenge

1. **The measured contract.** `native_oracle.md` is the deliverable with lasting value.
   Check the record semantics, the faction-1 delivery result (WALK/STOP delivered at 400
   units, which is *not* distance-gated on this no-fog map) and the AOI behaviour against
   the raw capture in `private/client0/phase7j0-movement.json`.
2. **The remaining reproduction gap.** The audit cleared the measurement (oracle identical to
   the raw capture, complete case isolation, correct inputs, documented `dt` grid and sampling
   order, bit-exact float32) and fixed three model defects: trim is forward projection, there
   is a real 33 ms substep clock, and arrival is detected both at frame start and inside the
   loop. Six cases still differ by exactly one frame at each intermediate waypoint. Check
   `stage_a_audit.md` and the preserved `sweep_rule_v2.py` output before deciding whether the
   ordering rule can be inferred from the existing 11 cases or needs one more differential.
3. **The probe design.** A fresh mapper per case was necessary: the first attempt proved
   per-unit trace and movement-pool state survive `RemoveUnit`/`AddUnit`, so a shared mapper
   let one case perturb the next. Check that the isolation is complete (buildings are
   re-added per case, units are re-created, `Terminate` is called).
4. **The runner.** It must verify EQ-1's pins through the authorized-supersession resolver
   without weakening anything else. Confirm that a non-authorized production change still
   fails, and that the bare-`preflight` shadowing fix cannot mask an EQ-1 contract failure.
5. **The staging plan.** `movement_path.json` is 80 units / 3.64 s over three segments, with
   a 34.9-unit non-overlapping fixture start, every point within 60 units of the hero and at
   least 128 units from a tower, and a trim-safe first point. Verify it still satisfies the
   frozen criteria if the path is ever reused.

## Open questions for Opus

1. Is the recommended second differential authorized (one straight leg, two budget phases),
   or should B1 be re-scoped to the five exact cases, or should 7J-0 be deferred?
2. Can the one-frame waypoint ordering rule be inferred from the existing 11 cases? The audit
   could not: every ordering tried satisfies C7 and breaks C2/C3, or the reverse.
3. Does the faction-1 delivery result change the AOI/sight gate that `SCOPING.md` §3 defers?
   WALK/STOP for a faction-2 unit reached a faction-1 observer 400 units away.
4. Is the STOP timing (either in-frame or one frame later, at the arrival position rather than
   the final point) acceptable to carry into 7J-1, or should it be re-measured first?

## Verdict

`BLOCKED: exact reproduction of the Stage A oracle fails for 6 of 11 cases (B1, tolerance 0);
the audit cut the residual from 179.88 to 1.64 and made C6 exact, but the waypoint ordering
rule is unresolved; Stage B and Stage C not started; see CONTRACT_CONFLICT.md and
stage_a_audit.md.`
