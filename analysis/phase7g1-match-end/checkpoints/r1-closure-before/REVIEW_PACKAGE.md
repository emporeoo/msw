# Phase 7G-1 implementation package

**BOUNDED-COMPLETE, independent review pending.**

Read `REPORT.md`, `notification_order.md`, `unresolved.md`, `prerequisites.json`,
`tests-continuation.json` (495 tests), `tests-closure.json` (earlier 495),
`tests.json` (earlier 493 tests), `live_proof.json`
and integrity records. Source/data locks can be
verified without executing recovered code. Re-derive data with
`extract_match_end_data.py`; it writes this phase's derived data, not old evidence.

Rerun the suite with a label:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7g1-match-end/run_tests.py review
```

Retain the database's initial running/stopped state. Never reset it. Accepted old
evidence and inherited test sources are pinned. No old runner is necessary.

Review pending-shutdown ownership, paired callback posting, journal draining and
allocation release. Check that game-over input cannot advance combat and that
repeated leave cannot release a newer allocation. Tests cover both real
`GameplayStart` loops, including a lagging peer, plus socket-close deadline survival.

Live tooling is phase-local: `device_session.py`, `prepare_observer.py`, `ui.py`,
`release_promotion.py`, `run_live.py`. The observer wraps original control/notify
functions and never calls surrender itself. The driver only records snapshots and
stops after a healthy second match; it injects no gameplay. Read immutable snapshots,
not the mutable private `gameplay.json` writer target.

Attempt 4 confirms one-client authentic surrender, direct-230 results, normal hall
return and a fresh second combat without gateway restart. The continuation prompt
explicitly accepts direct-230 normal results; no recovery query appeared naturally.
Review the actual wall/logical timings, the no-output/rejected-input evidence after
OVER, and the fresh object identities and initial snapshots. Periodic full state
snapshots were not emitted during OVER; internal freeze guards are source/test tier.

The original award panel displays a locally randomized percentile from MVPFakeProto
and a contribution-derived Coin Collector badge. They are cosmetic client behavior,
not authoritative ranking, achievement settlement or account rewards. The overview
and authoritative local stats agree. See the report for the exact source path.

Only the phase-local proof duration changed during continuation: the inherited
three-minute capture cutoff was too short. `test_live_driver.py` covers this.
All 30 focused match-end tests and that separate tooling regression passed after
the live run. Production and server-test source locks remain unchanged.

`close_continuation.py` re-derives the live records from ignored private evidence.
`verify_and_lock.py` is the historical incomplete-checkpoint builder, not the
continuation closure command. Earlier sealed bytes are preserved privately and
referenced by `checkpoints/continuation-preflight.json`.

Final device/DB/environment records carry the continuation suffix; earlier integrity
and setup attempts remain preserved. No stage, commit or push was performed.
