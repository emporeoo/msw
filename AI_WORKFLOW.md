# AI-Assisted Development Workflow

## Working model

This project relies on AI agents for research, client analysis and decryption, and replacement server development. The human project owner sets priorities, approves project direction, supplies needed artifacts, and makes final decisions.

The current preferred division of work is:

- **GPT:** lead on complex analysis and implementation, including decryption reasoning, protocol reconstruction, architecture, and substantial server changes. Integrate findings from delegated work and check that the result matches the evidence.
- **Gemini:** handle smaller, well-bounded tasks such as navigating a large codebase, locating relevant symbols or files, summarizing a focused area, and other targeted research.

These are task preferences, not fixed capability limits. Choose the agent that fits the work, and give each task a concrete scope and expected result.

## Milestone execution (Phase 7)

The accepted [Phase 7 master scope v2](analysis/phase7-master-scope/SCOPING_v2.md) is detailed enough
to execute from directly. Sol independently scopes and executes each milestone from it (§18 there),
without a separate implementation handoff by default; the owner may still ask for one. Every
milestone ends with an independent review (`FINAL_REVIEW.md`), owner acceptance and an owner commit
before the next begins. Owner-approval points (geometry bounds, GM classifications, the disconnect
policy, five-client provisioning, any coverage reduction) are listed in that document.

## Delegating a task

A useful task brief includes:

1. The question or outcome needed.
2. Relevant paths, game build, platform, and known evidence.
3. Whether the agent should investigate, edit, or both.
4. The expected deliverable, such as file references, a short finding, a patch, or a reproduction command.
5. Any constraints, especially preserving original artifacts and avoiding execution of recovered game code.

For research, ask for evidence and confidence, and ask the agent to distinguish observations from assumptions. For code changes, ask for a concise change report and relevant validation results.

## Integrating work

- Keep original APK, OBB, and extracted inputs intact. Put generated files in designated output locations.
- Avoid having multiple agents edit the same files at the same time. Parallelize independent investigations when their outputs can be reviewed separately.
- Review agent changes and conclusions before treating them as project facts. Check commands, paths, assumptions, and compatibility with the target client build.
- Preserve useful findings in the relevant project document. Update ROADMAP.md when milestone status changes and HANDOFF.md when the active investigation changes hands.
- Never place account credentials, tokens, private keys, or personal data in prompts, source files, logs, or documentation.

## Handoff format

When handing work between agents or sessions, include:

- The goal and current milestone.
- Verified facts, with artifact or file references.
- Hypotheses that remain unverified.
- Files changed and commands run.
- Validation performed and any environment limitations.
- The next concrete action and blockers.

Use HANDOFF.md for the active technical investigation. Keep durable project-wide decisions in README.md, ROADMAP.md, or ARCHITECTURE.md as appropriate.
