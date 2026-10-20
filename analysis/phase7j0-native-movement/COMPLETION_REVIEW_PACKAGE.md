# Phase 7J-0 completion review package

**READY FOR OPUS REVIEW**, 2026-10-20. Read `COMPLETION_REPORT_2026-10-20.md` and the
approved `OWNER_DECISIONS_ADDENDUM_v2.md` first. The original `REPORT.md` and
`REVIEW_PACKAGE.md` are frozen historical Stage A records, not the current status.

Review the new `server/combat_gateway/ai_movement.py` and the narrow authorized
successors of `combat_damage.py` and `match_runtime.py`. The component only handles the
registered layer-0 4039 fixture on clear segments. Entitlement is explicit, scoped and
source-supported; it is not native sight eligibility or a complete AOI implementation.

| Evidence tier | Entry point |
|---|---|
| Original native evidence/correction | `native_movement_oracle.json`, `ERRATUM_SOL_2026-10-20.md`, `fit_rule_v3.py` |
| ARM64 sight/source distinction | `SIGHT_FINDINGS_2026-10-20.md`, `sight-evidence-final-2.json` |
| Production native replay | `replay_movement.py`, `movement-production-stage-b-2.json`: all 11 cases/34 own records exact |
| Integration | `tests/test_phase7j0_ai_movement.py`, `STAGE_B_COMPLETION_2026-10-20.md`: 12 tests; wire bytes, scope/order, authority, refusal and lifecycle |
| Live measured gate | `live-proof-completion-1.json`, `live-acceptance-completion-1.json` |
| Trace clock label correction | `LIVE_TRACE_CLOCK_ERRATUM_2026-10-20.md`; raw trace unchanged |
| Live original artifacts, ignored/private | `private/live/attempt-5/visible-movement.mp4`, `runtime-final.txt`, `server-movement.jsonl`, `command.json`, `video-capture.json`, `motion-contact-sheet.png` |
| Observer provenance | `live/client_observer.py`, `live/observer_hashes-completion-client4.json`, `live_driver_movement.py`; private `proof-provenance.json` |
| Full regression | `tests-completion-final-2.json`: 826/825/N1; v7 production bytes |
| Historical integrity/publication | `completion-entry.json`, final completion preservation record and latest `publication-audit-completion-final-*.json` |
| Device and guest | All five `live/device_integrity-completion-attempt-*.json` records; private fresh backups |
| Database/services | `environment-completion-before-1.json`, `environment-completion-after-1.json`, `environment-service-completion-1.json` |

The video is 19.975878 s, 600 frames, 1600x900. Review approximately 2.0-5.6 s for the
three-segment run and the following idle hold. SHA-256:
`8b15a4c76f646f49a5f90e33346fb1267d8310772108dc393311f78eea20efe2`.
The contact sheet is a crop of frames at 0.5 s intervals, row-major, from 0 to 7.5 s.
It is derived evidence; the original video is authoritative for visual review.

The runner is unchanged. A rerun requires a fresh label and the retained database:
`.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py <fresh-label>`.
Do not run an older runner or overwrite accepted records. Restore the database service
to stopped afterwards. Documentation-only publication changes do not require another
full suite. The final manifest preserves the tested/live production hashes from v7.

Inspect every deferred claim explicitly: full C8 faction parity and native sight/AOI
are not accepted or claimed; general visibility, AI and waves remain deferred. No new
milestone has begun. The owner alone stages, commits or pushes after independent review.
