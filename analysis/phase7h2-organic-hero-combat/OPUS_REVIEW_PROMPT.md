# Independent Opus implementation and architecture review: Phase 7H-2

You are the independent reviewer of Codex's Phase 7H-2 organic hero-combat work in
`D:\projects\superwar`, branch `main`, baseline
`c0979de702c851aaf5191ad02fd1af5d0c69b30e`. Do not treat the implementation report
as authoritative. Verify claims against source, current code and preserved evidence.
Do not stage, commit or push. Write findings in this phase's FINAL_REVIEW.md.

Read AGENTS/CLAUDE, HANDOFF, ROADMAP, master scope, AI_WORKFLOW and the accepted
7H-1 scope addendum/review first. Then read this phase's frozen SCOPING and manifest,
addendum, REPORT, REVIEW_PACKAGE, unresolved, approval and precise pin supersession.
The owner approved exactly five versioned test replacements. Historical test files
and evidence must remain byte-identical. No other waiver, exclusion or reduced
acceptance criterion is authorized.

Review both scoping and implementation. Explicitly decide whether the bounded
caster/target/effect exclusions and positioning fixture satisfy the owner's objective.
Do not invent dependencies on towers or bot AI. Do not waive a missing required
feature merely because the suite is green. Challenge these specific risks:

1. **Authentic command and target integrity.** Original 489 unit ownership, target
   registry identity/faction/dead/space/selection checks, detached references,
   numeric state, hit-time behavior and the soldier-only execution rule. Verify
   snapshot ownership, current-distance tolerance and separate hit bounds against
   the actual command/animation source, not the new tests alone.
2. **Secondary selection.** Source fan first, rear rectangle second, distance order,
   model radius, angle normalization, inclusive float32 bounds, native operation
   precision, exclusion of primary/buildings and per-victim attribution. Trace the
   ARM64 radius field and predicates independently. Static evidence is not a native
   runtime boundary differential. Check that unsupported secondary branches cannot
   cause partial HP mutation or reward settlement.
3. **Chase and lifecycle ownership.** Existing lane/mapper movement and one match
   clock/lock/journal, steering speed/trace preservation, blocked terrain, repeated
   commands, pending casts, 297, movement, death, disconnect, OVER and teardown.
   Verify dead input/ping behavior and reborn resetting the same human lane without
   resurrecting old intent. Reject hidden parallel state or socket sends under locks.
4. **Repeated settlement.** Source pre-death bounty counters/carry, first blood once,
   kill #2 combo, kill #3+ per-combat streak suppression, 500_2 strict inactivity,
   extended combo window, full combat list/caps, shutdown/wipeout/single/faction-first
   order, duplicate/late event identity and two lethal secondary victims.
5. **Assist semantics.** Inclusive history window, reverse damage-time order, distant
   and dead damagers, same-faction/stale exclusion, separate proximity eligibility,
   no KDA for proximity alone, per-recipient integer gold/EXP/level differences,
   assists before killer, owner-only level-up state, salary ties and retention.
   Verify independent oracle formulas against pinned source tables.
6. **Regression integrity.** Verify 1,542 protected historical hashes and the frozen
   scope, exact five-case owner approval and new runner method substitutions. The
   five definitions also run at their normal new IDs; 43 is the unique new-method
   count. Confirm no sixth replacement, skip, tolerance weakening or hidden omission.
   Rerun the current full suite with PostgreSQL and a fresh label, retaining its
   initial running/stopped state. Expected result: 692 run /691 successful/N1 only,
   zero errors/skips/exclusions. Older runners and seals must not be overwritten.
7. **Golden quality.** Replay all historical goldens and the five new scenarios.
   Distinguish independent arithmetic from copying implementation output. Controlled
   events in assist/repeat integration goldens do not count as organic live proof.
8. **Live truth and provenance.** Attempt 4 matches the final runtime/data hashes.
   Independently decode authentic 489s and correlate chase -> animations -> physical
   hits -> two enemy deaths -> shares/461/248/251/249 -> 247. There are 16 authentic
   commands, 27 hit callbacks, 161/161 receiver completions and zero recorded errors.
   Check logs/epochs and absence of injected damage/input rather than trusting flags.
   Inspect original screenshots: swing/HP, normal movement, enemy-well camera and
   returned models. Captain America is partly occluded; the last image follows the
   gateway proof ending. No complete spawn animation is claimed. Attempt 1 is older
   code, attempts 2/3 are preserved setup timeouts. Do not mix these evidence tiers.
9. **Safety and publication.** Every device attempt must restore 113 documents,
   configuration and packages byte-identically, preserve the guest, remove staging
   and stop owned processes. DB retained rows/migrations must equal prior closure,
   with no reset. Verify stopped state separately from `dev_db status`, which queries
   SQL and fails when stopped. Check the final publication audit and proposed paths
   for credentials, personal identifiers, proprietary source/assets and raw captures.
10. **Canonical documentation.** Check current supported behavior/runner in combat
    README and verified status/next action in HANDOFF/ROADMAP. Do not add volatile
    phase findings to CLAUDE or unrelated documentation.

Native claims require only installed ARM64 ELF SHA-256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`,
headless readOnly/noanalysis `arm64-final` and the mapped-image gate. Interactive
Ghidra has ARMv7 open and must never support an ARM64 claim. Never execute recovered
Python on the host or modify proprietary masters. Raw evidence remains private.

Report CONFIRMED / INFERRED / UNKNOWN distinctly. Classify actionable findings by
severity, cite exact source/code evidence, give a concrete reproduction and assess
scope/architecture as well as implementation. State which checks you reran and
exact counts. Preserve N1 and carried F2/F4/UDP-KCP/D1-D3 gates. Give an independent
verdict with required fixes and residual evidence limits; do not silently accept
dedicated-server parity, general navigation, arbitrary kits or two-client assist proof.
