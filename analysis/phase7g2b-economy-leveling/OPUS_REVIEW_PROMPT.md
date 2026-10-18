# Independent 7G-2B implementation and architecture review

Review the owner-approved continuation in this workspace. Do not commit or push.
Read AGENTS/CLAUDE, HANDOFF, ROADMAP, then this phase's CONTINUATION.md,
RESCOPE.md and LOGIN_UNBLOCK_PLAN.md. The owner approved all three RESCOPE section
10 decisions, then exactly one extra guest rehearsal after the planned attempt
limit. Both approvals are recorded under continuation/.

Write your original findings and verdict in FINAL_REVIEW.md before making repairs.
Preserve that original review and append a bounded repair/verification addendum.
Do not call Codex's implementation evidence an independent review. Major
architecture changes, phase splitting or new scope/policy decisions require the
owner; stop with the concrete proposed change if one is necessary.

DeepSeek authored the six production/data files and original 46 economy tests.
Codex left those bytes unchanged and added the two-target C1-C3 test supersession,
independent oracle, 28 tests, versioned runner and device/evidence tools. Entry
hashes and ignored original snapshots distinguish authorship. Read
continuation/codex_changes.json and codex-entry-diff.patch; Git's complete diff
contains DeepSeek's pre-existing uncommitted production work too.

Review implementation and architecture, including:

1. Exact independent economy deltas, growth arithmetic/float32/integer packing,
   state projection and the complete 15-scenario candidate. Do not widen the
   allowed changes or seal before assessing them.
2. C1-C3 intent, historical originals, pinned exact target set/decision bytes,
   inherited 152/17 pins, unchanged eight-path exception and historical F5.
3. Phase-delta catch-up with pending remainder and one rate point per firing;
   approved legacy combat-before-salary ordering, including kill/level/cooldown
   interactions. Do not claim original source order or server parity.
4. Ownership, real paired drivers, recipient-only 92, atomic mirror/drain,
   disconnect salary, R1 teardown, OVER freeze, requeue/isolation and fail-closed
   unsupported rewards. Check YAGNI and whether current boundaries remain sound.
5. The proven inherited mock-clock leak and narrowly named runner containment.
   No accepted race test body was changed, and unknown mutations are still errors.
6. Guest proof freshness/identity guards, corrected AccountAvatar filter, the
   explicit extra-attempt approval, separate L0 restore before L1, asynchronous
   capture, exact receiver correlation, stock cutoff and device/DB integrity.
7. Evidence limits: small EXP ring rather than numeric HUD counter, screenshot
   windows versus logical ticks, owner-confirmed level-2 SFX and captured level 3,
   raw hall_exit=1 caused by the old success whitelist, no live regen, no new
   paired live/surrender/native run, and no ten-human/dedicated-server claim.

Latest full regression is 605 run / 604 pass / N1 only, zero other failures,
errors, skips or unexpected successes. Start the retained DB without reset if
stopped, use a fresh label, and restore its initial running state afterwards:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/run_tests_rescoped.py opus-review-1
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

The DB is currently stopped with retained data. Never run an old phase runner or
overwrite a result. No new live or native rerun is needed for document-only work.
Preserve failed attempts and diagnostic records. Keep raw captures, device values,
credentials and logs private. The unchanged historical supersession_proposal.md
contains identifying prose and is excluded from proposed publication; resolve
publication handling before any future commit without losing its private original.

The final source/evidence hashes are in continuation/review_manifest_v2.json and
the verification/audit results in continuation/closeout_verification.json and
continuation/secret_audit_closure.json. The first manifest and its generator are
preserved: whitespace stripping omitted HANDOFF from that inventory; v2 uses the
complete current status path set and includes HANDOFF. Review the relevant raw private evidence
locally when necessary; do not copy its sensitive contents into your review.
