# 7F-2 independent review package

Implementation is bounded-complete and uncommitted. Independent review is required
before closure. Start with `REPORT.md`, `unresolved.md`, `notification_order.md`,
`prerequisites.json`, `live_proof.json`, `tests.json` and the final manifests.

Derive expected values from the pinned sources before reading implementation assertions.
The new runtime is `basic_attack.py` and `attack_input.py`; physical HP and NB-1 changes
are in `combat_damage.py`. Gameplay/paired integration owns scheduling and delivery.

Focus on active cmd_system behavior, raw integer target versus unit reference,
session-owned 489/297, source integer crossing with full animation rate, MAIN_CAST versus
POST_CAST, 170-ms rocker exception, repeat suppression and per-cast target identity.
Check the pre-hit DirectKill threshold, final 226, physical flags, shared HP/death state,
source resources in 85, retained NB-1 queue order, shared GUID namespace and faction 238.
Check conservative secondary isolation and fixed unsupported-state guards as bounded
restrictions rather than universal source behavior.

Re-run the full current runner with a label, retaining the initial DB running state:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7f2-organic-basic-attack/run_tests.py review
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Expected 465/464/one intentional N1; 345 combat, 101 dev, 19 PostgreSQL. Do not run an
older phase runner or overwrite accepted historical records. No new native probe
is needed for a review of these claims.

`summarize_live.py` recomputes the final proof from ignored attempt 4 evidence. It
checks genuine inbound packets, source crossing independently, receiver completion,
full HP sequence, movement/297 pause/resume, reward retention and unchanged masks.
It does not require the missing optional attack-final aggregate. Review that capture
limitation explicitly: WinError 5 happened after three retained-reward 235s. The
independent held-reader probe is `capture_race_probe.py` / `capture_fault.json`.

Review the original screenshots listed in `visual_qa.json`, especially the airborne
swing and final image containing 226, the dead soldier, +38 and HUD338. Attempt 2's
observer errors and attempt 1/3 setup records are preserved and excluded from final
installed-state claims. The observer never sends an attack; its wrappers invoke
the original handlers. The fixture driver never schedules damage or an attack.

Review concurrent registered-peer tests, divergent cursors, no sends under attack
locks, disconnect callbacks and teardown. Existing send-backpressure F2 is not closed.
Verify all accepted 7F-1 evidence/test bytes, device/DB records and secret audit.

Production files changed: attack_input.py, basic_attack.py, basic_attack_data.json,
combat_damage.py, gameplay_start.py, paired_match.py and static_world.py. Tests are
in test_phase7f2_attack.py. Canonical status/operations/architecture changes are
limited to HANDOFF, ROADMAP, combat README and ARCHITECTURE. CLAUDE is unchanged.

Do not commit or push as part of review without owner authorization. No later
implementation milestone is authorized by this package.
