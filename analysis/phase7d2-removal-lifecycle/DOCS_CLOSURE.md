# Phase 7D-2: documentation and project-hygiene closure

2026-10-17. This was the final documentation pass before Phase 7E-1. It was
documentation-only: no gameplay, networking, collision, persistence, protocol, native
logic, test, tolerance or accepted evidence changed.

## 1. Required 7D-2 wording fix (C1) completed

Building release is now described everywhere current as **sight-only at the mapper**:
`SetDisableQuery` is called by Python but is a native no-op on buildings, because it looks
only in the mapper unit map, and buildings live in the BuildingManager. `SetSightRange`
applies.

The docs also preserve these distinctions:
- dead-building targetability is Python/unit state;
- the footprint remains;
- sight is zeroed;
- there is no mapper "query-disabled building" state.

**Fixed:**
- the current sections of `HANDOFF.md`, `ROADMAP.md` and `server/combat_gateway/README.md`;
- 7D-2 `REPORT.md` §2 and §8;
- `REVIEW_PACKAGE.md` (static answer, broadcast step 3);
- `static_building_lifecycle.md` (table, per-subtype rows, implication);
- `runtime_remove_contract.md`;
- `replication_order.md`;
- `architecture.md`;
- checkpoints 02 and 05.

**Left unchanged on purpose:**
- Unit-level `SetDisableQuery` (`unit_notify` calls on units) is correct as is.
- Accepted, closed 7D-1 evidence (`REPORT.md`, `unresolved.md`, `OPUS_REVIEW.md`) still
  holds: query-disable is not obstacle removal, and it already recorded that
  `SetDisableQuery` returned False on building 21.

## 2. Current-status docs updated

**HANDOFF.md, current section.** It now says:
- 7D-1 is closed;
- 7D-2 is complete, independently reviewed (SOUND WITH REQUIRED FIXES, documentation-only;
  fix applied) and ready to commit;
- the Success A wording is correct, with the sight-only correction;
- the cure is collision-neutral (layer 3 noted as non-discriminating);
- native mutation does not reset traces (52 mutated + 4 controls);
- D1, D2 and D3 are deferred;
- N1, F2, F4 and UDP/KCP carry forward;
- next is commit, then 7E-1, with the review's scope.

The historical 7D-1 "next: start 7D-2" line is now marked as superseded.

**ROADMAP.md.**
- *7E-1 scope* follows the final review:
  - delay-show for all 36 `delay_show_time` placements, with `is_autocard` skipping it;
  - 350 to all and 351 per faction;
  - cures only for the six tier-1 631 towers;
  - sight-only release;
  - cure clear only via the tower-spell source path;
  - orientation 0 handled fail-closed;
  - no damage engine.
- *7D-2* is marked as reviewed, with a link to the final review and this file.

**Combat README.**
- It is marked reviewed and points to HANDOFF.
- The suite command now uses the `review` label. The previous command (no label) would
  overwrite the accepted `tests.json`. The command also notes that PostgreSQL must be
  started first.

**Dev-gateway and persistence READMEs.** Each said "Current full suite: Phase 7B, 148
tests". That is now marked historical, with a pointer to the latest phase runner. In
persistence, "never reset" is reconciled with the documented explicit reset command.

**7D-2 `unresolved.md`.** It now lists the final review's open items (D5, D6, the
`building_lifecycle` pre-wiring fixes and the probe limits).

## 3. New documentation files created

| File | Why | Authoritative elsewhere |
|---|---|---|
| `CLAUDE.md` | No agent operating guide existed. `AI_WORKFLOW.md` covers delegation between agents, not repo safety. CLAUDE.md is loaded automatically by Claude Code. It holds the stable rules: scope discipline, the ARM64-only provenance rule, no execution of recovered Python, untouched masters, git/test/PostgreSQL/device rules, artifact placement, and the canonical-source map. It contains no volatile status. | HANDOFF (state), ROADMAP (milestones), server READMEs (commands) |
| `analysis/phase7d2-removal-lifecycle/DOCS_CLOSURE.md` | Required by this pass. | — |

## 4. Existing docs intentionally not duplicated

- **CONTRIBUTING.md:** not created. The project has a single owner plus agents, and
  CLAUDE.md, AI_WORKFLOW.md and the README "Project notes" already cover contribution
  rules.
- **docs/ARCHITECTURE.md:** not created. Root `ARCHITECTURE.md` exists, and gained a short
  "Current implemented shape" index instead.
- **docs/DEVELOPMENT.md:** not created. The server READMEs and `dev-overrides/README.md`
  already cover the dev lifecycle.
- **docs/TESTING.md:** not created. The test rules are short and live in CLAUDE.md; each
  phase's `run_tests.py` documents its pins.
- **docs/REPOSITORY_LAYOUT.md:** not created. The README workspace map was extended
  instead.
- **SECURITY.md:** not created. There is no public contribution or disclosure workflow
  yet.

## 5. Canonical documentation map

| Purpose | Canonical file |
|---|---|
| Project overview (public-safe) | README.md |
| Current technical state | HANDOFF.md |
| Milestones | ROADMAP.md |
| Agent operating guide | CLAUDE.md |
| Agent delegation / handoff format | AI_WORKFLOW.md |
| Boundaries and design principles | ARCHITECTURE.md |
| Hall/login gateway operations | server/dev_gateway/README.md |
| Combat gateway operations | server/combat_gateway/README.md |
| Persistence operations | server/persistence/README.md |
| Device overlays | dev-overrides/README.md |
| 7D-2 evidence | analysis/phase7d2-removal-lifecycle/REPORT.md, REVIEW_PACKAGE.md |
| 7D-2 final review | analysis/phase7d2-removal-lifecycle/FINAL_REVIEW.md |
| 7D-2 open items | analysis/phase7d2-removal-lifecycle/unresolved.md |

## 6. Stale or broken references fixed

**Links.** I link-checked 45 important Markdown files (the root docs, the server and
dev-overrides READMEs, and all 7D-1/7D-2 docs):
- the only broken links were the two forward links to this file, which now exists;
- `REVERSE_ENGINEERING_SUMMARY.md` used 8 machine-specific `file:///d:/projects/superwar/`
  links, now made relative;
- one false positive (`vfunc[+0x20](id)` in `trace_invalidation.md`) needs no change.

**Content.** These were fixed:
- the root README status, which was frozen at Phase 6B ("84 tests", "Phase 6C has not
  started");
- the ARCHITECTURE.md "Decisions still open" list, which predated the resolved decisions;
- the stale "current suite" lines.
- **Follow-up pass, two stale-status labels** (labels only; no technical content rewritten):
  - `REVERSE_ENGINEERING_SUMMARY.md`: the "Reverse Engineering Roadmap" and "Next Immediate
    Action Items" are now marked historical/completed (the script-decryption stage they
    describe is done) and point current work to HANDOFF.md / ROADMAP.md.
  - `ROADMAP.md`: a note now labels sections "1. Preserve and inventory" through
    "5. Expand and preserve", and "Current blockers", as the original planning framework,
    so their old "in progress / not started" labels are not read as current status.

## 7. Documentation debt remaining

**`building_lifecycle.py`.** The docstring says release "always disables queries". That
describes the Python call, not a native effect, and `ReleaseEffect.disable_query` has the
same meaning. It was left unchanged (no code changes in this pass). Fix it together with
the `release()` return-value and orientation-0 changes in 7E-1.

**HANDOFF.md and ROADMAP.md** were consolidated afterwards (section 12), which resolved the
earlier debt items about HANDOFF size and ROADMAP's old "not started" sections.

**Other docs:**
- `dev-overrides/README.md` and `server/dev_gateway/README.md` are phase-by-phase
  changelogs. They are accurate but hard to scan; a short "current usage" header would
  help.
- `AI_WORKFLOW.md` names GPT/Gemini roles. That is the owner's policy; it is left as is,
  and CLAUDE.md complements it.
- Deep historical phase evidence was not link-audited.

## 8. Documentation policy going into 7E

- **Status:** at closure, update only the *current* sections of HANDOFF and ROADMAP. Mark
  superseded "next" lines instead of rewriting history.
- **Volatile numbers:** test totals and case counts go in HANDOFF and the phase REPORT
  only. READMEs should point to them rather than repeat them.
- **Phase folder:** each phase keeps REPORT, REVIEW_PACKAGE, unresolved, checkpoints and an
  independent FINAL_REVIEW, plus a short docs-closure note when a review demands wording
  fixes.
- **Labels:** keep CONFIRMED / INFERRED / UNKNOWN. Distinguish Python call intent from
  native effect, which was the lesson of C1.

## 9. Exact files changed

**New:**
- `CLAUDE.md`
- `analysis/phase7d2-removal-lifecycle/DOCS_CLOSURE.md`

**Modified, repository docs:**
- `README.md`
- `ARCHITECTURE.md`
- `REVERSE_ENGINEERING_SUMMARY.md` (links; historical label on §5)
- `HANDOFF.md`
- `ROADMAP.md` (7E-1 scope, 7D-2 status, historical label on the original framework)
- `server/combat_gateway/README.md`
- `server/dev_gateway/README.md`
- `server/persistence/README.md`

**Modified, 7D-2 documents (still uncommitted, part of the 7D-2 changeset):**
- `REPORT.md`
- `REVIEW_PACKAGE.md`
- `FINAL_REVIEW.md` (follow-up note only)
- `unresolved.md`
- `static_building_lifecycle.md`
- `runtime_remove_contract.md`
- `replication_order.md`
- `architecture.md`
- `checkpoints/02-static-buildings.md`
- `checkpoints/05-release-removal.md`

## 10. No behaviour changed

- No `.py`, `.java`, JSON record, test, fixture, tolerance, `tests.json` or `.gitignore`
  was modified. The `.gitignore` audit found no gap; `analysis/**/private/` and
  `__pycache__` are ignored.
- No tests were rerun, because no executable code changed. The final review's 343-run /
  342-pass + N1 result stands.
- No native probe, live client, device or database operation was run.

## 11. Final readiness decision

- The current docs agree on the 7D-2 outcome (Success A, sight-only release) and on 7E-1
  as the next step.
- **The repo is ready for the 7D-2 commit and push.**
- **7E-1 can begin after that commit**, with the scope in ROADMAP.md.

## 12. Consolidation of HANDOFF.md and ROADMAP.md (2026-10-17)

1. **HANDOFF.md:** rebuilt as a compact current-state handoff: 1,049 -> **156 lines**. Sections:
   current status, what is proven, the 7D-2 conclusion, active technical baseline, active gates,
   the 7E-1 scope and where to read more.
2. **ROADMAP.md:** rebuilt as a milestone index with a completed-milestones table, the 7E-1 scope,
   a provisional "later work" statement and references: 516 -> **73 lines**.
3. **Removed duplication:** the per-phase narratives for 5A through 7C-9 and 7D-1 in HANDOFF; the
   Phase 5-7C mini-phase sections, old "not started" sections, the original five-part planning
   framework and the superseded blockers in ROADMAP; and the script-recovery tail of HANDOFF
   (artifacts, pipeline, validation, resolved issues, opcode status). Each is owned by its
   `analysis/<phase>/REPORT.md` (all 21 phase folders have a tracked REPORT), by
   `tools/MSW_SCRIPT_DECODER.md` (pipeline, commands, ARMv7 Ghidra addresses and hashes),
   `REVERSE_ENGINEERING_SUMMARY.md`, and git history (up to commit `e416173`).
4. **History file:** none created. The unique-content check found nothing that was not already in
   a phase report, the decoder doc or git history. Operational facts still needed were kept in
   HANDOFF section 4 (client hash, MuMu ports, gateway ports 22104/22105, PostgreSQL 55432,
   retained 2/2 DB state, TCP-only, evidence limit) and section 5 (gates, including the
   SendGameLoaded gap).
5. **7D-2 truth preserved:** sight-only release; `SetDisableQuery` native no-op on buildings;
   targetability from Python/unit state; footprint persists; cure 4999 r0 collision-neutral;
   layer-3 non-discriminating; 52 mutated + 4 control cases; points-to analysis still INFERRED;
   verdict SOUND WITH REQUIRED FIXES (documentation-only, applied); next is commit/push 7D-2,
   then 7E-1.
6. **Cross-references:** root `README.md` now describes ROADMAP as a short index; `CLAUDE.md`
   now says to rewrite HANDOFF's current state in place rather than append history. Other
   references (ARCHITECTURE, AI_WORKFLOW, server READMEs) already described HANDOFF as current
   state and ROADMAP as milestones, and were left unchanged. A link check found no new broken
   links (the remaining flags are a local ignored path and a false positive).
7. **Files changed in this step:** `HANDOFF.md`, `ROADMAP.md`, `README.md`, `CLAUDE.md`,
   `analysis/phase7d2-removal-lifecycle/DOCS_CLOSURE.md`.
8. No code, test, JSON, `tests.json`, `.gitignore`, database, device or native evidence changed.
   The repo is ready for the 7D-2 commit/push, and 7E-1 can begin after that commit.

## 13. Final policy note (2026-10-17)

- `CLAUDE.md` gained a stable "Documentation maintenance" section (update the canonical doc that
  owns the changed truth; no volatile state in CLAUDE.md; no unrelated churn).
- `README.md` persisted-record wording was corrected to "project-owned guest/account/player
  records" (no longer implies a single record).
- Self-expiring Git-state wording in `HANDOFF.md` and `ROADMAP.md` ("not yet committed",
  "awaiting commit/push", "starts after the 7D-2 commit") was removed; the durable state is
  7D-2 complete/reviewed/docs-fixed and 7E-1 the next proposed milestone. HANDOFF's immediate
  next action still reads: commit/push the completed 7D-2 work, then start 7E-1.
- Files changed: `CLAUDE.md`, `README.md`, `HANDOFF.md`, `ROADMAP.md`, this file.
- No code, tests, JSON, database, device or native evidence changed; no tests were rerun
  (docs-only).
- The repository is ready for the Phase 7D-2 commit/push; 7E-1 remains next after it.
