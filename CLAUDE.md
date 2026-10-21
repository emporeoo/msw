# agent operating guide

These are rules for AI agents working in `D:\projects\superwar`. They cover how to work,
not what the current state is.

For state, read **[HANDOFF.md](HANDOFF.md)** (current technical state, next action) and
**[ROADMAP.md](ROADMAP.md)** (milestones) first. Then read the current phase's
`analysis/<phase>/REPORT.md`. Delegation conventions are in [AI_WORKFLOW.md](AI_WORKFLOW.md).

## Project

A noncommercial fan preservation and revival project for Marvel Super War. It builds a
replacement server that the original, unmodified Android client can talk to. The original
dedicated server is unavailable: server behaviour is reconstructed from recovered client
Python and the client's ARM64 native library, and must be labelled as such.

## Scope discipline

- Work only on the milestone the owner has scoped. Never start the next phase, such as
  the one named "Next" in HANDOFF/ROADMAP, unless asked.
- Keep milestones bounded. Do not broaden one to fix a carried gate (N1, F2, F4,
  UDP/KCP, D1–D3 and so on) unless it is in scope.
- Change production code only for the scoped milestone, or for a concrete bug that
  invalidates a claim.

## Evidence and claims

- Label conclusions **CONFIRMED / INFERRED / UNKNOWN**. Never present an inference or a
  development-mechanism proof as gameplay behaviour.
- Never imply original dedicated-server parity. Client native in `RUN_ENV_SERVER` is the
  stand-in, and it is not proof of the dedicated server.
- Native claims use the **ARM64** library only, the exact installed hash
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  - The interactive Ghidra MCP session has the **ARMv7** library open. Never use it as
    ARM64 evidence.
  - ARM64 analysis uses the read-only headless `arm64-final` program under
    `analysis/phase5b-connect-reply/native/project` (`analyzeHeadless … -readOnly -noanalysis`).
  - Hash-gate any script against the expected image.
- Do not weaken tolerances or acceptance criteria. Do not edit accepted tests or evidence
  to make something pass.
- When a native call returns an unexpected value (for example False), explain it rather
  than ignore it.
- Classify every new native geometry contract as **GX** (exact against the ARM64
  `RUN_ENV_SERVER` oracle), **GB** (bounded residual) or **GM** (labelled source model).
  - A GB bound is proposed from measured evidence and becomes an acceptance criterion only
    after the owner approves it.
  - GM needs explicit owner approval per primitive.
  - Accepted contracts and their tolerances are not reclassified.
- A documented exception, deferral or coverage-register entry is open work. Never report
  it as completed functionality. Reducing agreed coverage needs explicit owner approval.

## Proprietary and recovered material

- Never modify the APK, OBB, NPK or extracted masters (`apk/`, `obb/`, `extracted-*`,
  `unpacked/`, `dump/`, `recovered-client/`, `revival*/`). Put generated files in separate
  working or ignored directories.
- **Do not execute recovered client Python as host game code.** Read it as source or data.
  Literal-extraction helpers under `analysis/` exist for that purpose.
- Never commit proprietary assets or binaries, recovered source trees, Ghidra projects,
  raw captures, credentials, guest secrets, DB secrets or device identifiers. `.gitignore`
  covers these, including `analysis/**/private/`. Keep private evidence there.
- Each phase runs a secret audit before publication. Keep that practice.

## Git

- Commit or push only when the owner asks. Prefer new commits over amending.
- Commit messages and PRs follow the attribution rules provided by the session.

## Tests

- Use `.venv\Scripts\python.exe`. The system Python lacks `psycopg`.
- The full suite is the **latest phase runner**, `analysis/<current-phase>/run_tests.py`.
  - It pins earlier test-source hashes.
  - With no label it writes that phase's accepted `tests.json`. Pass a label (for
    example `review`) for reruns.
  - Never run an older phase's runner: it overwrites that phase's accepted record.
- The expected-failure test N1 is intentional. Any other failure, error, skip or
  unexpected success is a regression.
- Report exact counts, and say what was not rerun.
- Native probes and live-client runs are separate evidence tiers. Unit tests do not
  replace them, and they are not rerun for documentation-only changes.

## PostgreSQL

Run `python -m server.persistence.dev_db start | status | stop`; details are in
[server/persistence/README.md](server/persistence/README.md).

- Start it before the suite, and stop it afterwards if it was stopped before.
- **Never reset it** unless the owner explicitly asks. Data must be retained.

## Device

- The emulator is MuMu: primary `adb connect 127.0.0.1:16384`, secondary `16416`.
- Device overlays and backups are reversible ([dev-overrides/README.md](dev-overrides/README.md)).
- Every device run must restore documents, configs and packages byte-identically, and
  record that.
- Never change the retained guest credential.

## Where things go

- New phase work goes in `analysis/<phaseNN-name>/`:
  - `REPORT.md`, `REVIEW_PACKAGE.md`, `unresolved.md`, `checkpoints/`;
  - machine-readable JSON records;
  - hash-locked tooling;
  - `private/` for ignored raw evidence.
- An independent review goes in `FINAL_REVIEW.md` in the same phase folder.
- When status changes, rewrite HANDOFF.md's current state in place (keep it short; do not
  append per-phase history, which belongs in the phase's REPORT.md and git history), add a
  row or update the scope in ROADMAP.md, and touch a server README only for operational
  changes.

## Documentation maintenance

If your work changes the truth, update the canonical doc that owns that truth.

- At the end of any scoped milestone or closure pass, audit the documentation your work
  affects, and fix what it made stale within the same scope when safe.
- `HANDOFF.md`: update when the current technical state, active gates or immediate next
  action changes.
- `ROADMAP.md`: update when a milestone starts, completes, is re-scoped, or the next
  proposed milestone changes.
- Server/component `README.md` files: update only when their operation, setup, commands,
  configuration or supported behavior changes.
- `ARCHITECTURE.md`: update only for durable architectural decisions.
- `CLAUDE.md`: update **only** when stable operating rules, safety requirements, evidence
  policy, workflow or canonical-document responsibilities change. Never put phase status,
  test totals, temporary findings or other volatile state in it.
- Record detailed milestone findings in `analysis/<phase>/`, not duplicated into top-level
  docs.
- Do not edit unrelated docs for style, completeness or churn.

## Canonical sources

| Purpose | File |
|---|---|
| Current technical state | HANDOFF.md |
| Milestones | ROADMAP.md |
| Phase 7 scope (accepted) | analysis/phase7-master-scope/SCOPING_v2.md |
| Agent rules | CLAUDE.md |
| Hall/login gateway operations | server/dev_gateway/README.md |
| Combat gateway operations | server/combat_gateway/README.md |
| Database operations | server/persistence/README.md |
| Device overlays | dev-overrides/README.md |
| Phase evidence | analysis/<phase>/REPORT.md, REVIEW_PACKAGE.md, FINAL_REVIEW.md |

Put volatile numbers (test totals, case counts) in HANDOFF and the phase report, not here.
