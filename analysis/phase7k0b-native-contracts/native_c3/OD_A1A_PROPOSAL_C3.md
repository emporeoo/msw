# OD-A1a unchanged-bounds15Hz domain proposal

2026-10-23. **PROPOSED, OWNER-UNAPPROVED.** Independent scrutiny:
REVIEW_TOOLING_C3.md and REVIEW_CAPTURE_C3.md. Details: REPORT.md. Native oracle
is hash-gated ARM64 client RUN_ENV_SERVER, not the unavailable dedicated server.

Decision requested for a future resumed continuation: extend only OD-A1's existing
crash-free100121 GB trajectory/own TRANS domain to the integer15Hz Update schedule
elapsed=floor((frame+1)*1000/15), starting with a fresh expression accumulator.
Native FPS remains30. Every due33ms expression substep is emitted in order; the
duration-reaching substep emits update3 then end6, first Update begins with2.
Keep xz and own TRANS position<=0.000031, y<=0.000002, all other fields/event
frames exact. All original DOMAIN_PROPOSAL_v11/OWNER_ACCEPTANCE_v11 setup and
exclusions remain: root map/original42 buildings, model radius5.5, ground units,
400ms/speed_rate0.5/offset150x0.1, and no selectable unit in the crash corridor.
No GM primitive or relaxed tolerance is requested.

Evidence: preserved16 flat v14 cases plus24 prospectively frozen nonflat cases,
each repeated twice. New nonflat evidence gives48 native runs,0 errors, identical
repetitions; maxxz/TRANS0.000030517578125, maxy0.000001430511474609375. All432
positions/720 own TRANS records across repetitions checked. Selection/landing
approvals remain as previously granted. Generalization beyond measured spatial
fixtures is INFERRED and is the owner's decision, not a proven universal theorem.

Owner choices on resumption:
- A: accept this additional15Hz schedule under all original OD-A1 preconditions.
- B: accept only the40 measured flat/nonflat finite fixtures, no live generalization.
- C: defer; leave production15Hz movement consumer blocked.

Even A does not enable spl2: its crash path must still be captured/accepted and
actual source/integration/original-client criteria must pass. No owner choice is
assumed from continuation authorization. AGENTS.md and WORKFLOW_ADDENDUM.md require
explicit owner approval of new GB criteria/domain decisions after independent scrutiny.
