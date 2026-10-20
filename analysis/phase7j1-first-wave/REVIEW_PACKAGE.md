# Phase 7J-1 review entry point

The owner requested the complete first wave in `SOL_IMPLEMENTATION_HANDOFF.md`.
This candidate implements all **24 soldiers**, including both mid lanes. No staging,
commit or push was performed. Independent Opus review is the next action; this package
is not itself that review.

Read `REPORT.md` for final behaviour, evidence tiers, failed attempts and corrections;
`unresolved.md` for residuals and deferrals; `NATIVE_FINDINGS.md` for ARM64 experiments;
and `PRE_REVIEW_AUDIT.md` for detached projectile lifetime/provenance.

## Review map

| Area | Files and evidence |
|---|---|
| Source/data | `RESEARCH.md`, `extract_wave_research.py`, `source_hashes.json`, `soldier_source_hashes.json`, `projectile_source_hashes.json`, `packet_source_hashes.json`, `wave_research_data.json`, `lane_geometry.json` |
| Production | `server/combat_gateway/{wave_spawn,wave_sight,soldier_ai,soldier_combat,wave_rewards}.py`, `wave_data.json`; ten existing successors listed in implementation pins |
| Movement | `native_wave_oracle.json`, `wave_movement_replay.json`, `NATIVE_FINDINGS.md`; old 11/11 exact and 34 own records retained |
| Full suite | `tests-final-1.json`: 918/917/N1, retained PostgreSQL, no other failures/errors/skips/unexpected successes; `run_tests.py` is the latest runner |
| Integration seal | `golden_wave.json`, `golden_wave_replay.json`: 24 creations, 20 deaths, 1,350 frames, two byte-identical simulations |
| Live | `live-acceptance-final-1.json`: final original-client L1-L6 pass, including L5 live; `completion.json`: video observations, hash correspondence and L7. Attempt-4 failure and initial attempt-7 clock diagnostic retained. |
| Preservation | `native_probe_cleanup.json`, `live/device_integrity-attempt-N.json`, `integrity-final-1.json`, `service-after.json`, `publication-audit-*.json` |
| Change hashes | Fresh numbered `implementation_pins_vN.json`; older versions retained. Final version pins reports, tooling, tests, production and preceding completion records. |

## Reviewer attention

Verify source packet shapes, especially 472's one unit reference, 127 Ext43 references,
128 raw GUID and normal 248 caster references after a missile outlives its caster.
Compare server capture to completed receiver calls; a deleted caster resolving to None
is allowed only when that exact source packet and prior client deletion are evidenced.
Health scans start at wave creation and include every traceback, observer and receiver
exception through the final log, with zero pending callbacks.

Assess the INFERRED sight/trigger/chase/bullet models as bounded reconstructions.
They are not exact native or dedicated-server claims. Full mid navigation uses measured
corners; general pathfinding and crowding are excluded. L5 permits an explicit integration
fallback under the brief; the final completion record says whether it was needed.

Check wave-disabled goldens, fixture entitlement, shared GUID allocation, non-hero tower
targets, footprint trigger edge, detached bullet callback authorization, EXP pool arithmetic
and death/OVER/teardown isolation. All 1,886 protected paths and 154 frozen public 7J-0
files must remain unchanged. No accepted test or prior record was rewritten.

## Reproduction

Start the retained DB without resetting it, then run a fresh label:

```powershell
.venv\Scripts\python.exe -m server.persistence.dev_db start
.venv\Scripts\python.exe analysis/phase7j1-first-wave/run_tests.py opus-review-1
```

Return the DB to its prior service state afterwards. Never run a historical phase runner
or overwrite an existing evidence label. `golden_wave.py` without `--write` verifies
the candidate seal. Do not regenerate it merely to make a mismatch pass.

Original-client reruns require fresh session/attempt labels, full device backup,
retained-guest proof, normal PvE Easy UI and full byte restoration. Raw assets, logs,
videos, secrets and credentials remain ignored/private. The original APK, OBB, NPK
and native library remain untouched. Do not publish proprietary evidence.
