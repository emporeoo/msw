# MSW Revival Project

A fan-led preservation and revival project for Marvel Super War (MSW), the discontinued NetEase game. The goal is to understand the client, recover enough behavior to document and recreate it, and build a replacement server so the game can be experienced again. The project is not planned for commercialization.

The work includes client and protocol research, script and asset analysis, server implementation, and eventually connecting a compatible client to the replacement service. The project should distinguish observed behavior from guesses and keep original game files unchanged.

## Current Status

This is an in-progress research and development effort. It is **not** publicly playable,
and nothing here is production-ready.

Established so far, at a high level:

- **Client research.** The client is NetEase NeoX with embedded Python 2.7.3. The script
  pipeline is recovered (11,484/11,485 original and 988/988 revival sources, with validated
  normalized bytecode); the one gap is stdlib `py_compile.py`.
- **Replacement login and hall.** A bounded development gateway takes the original client
  through login, a minimal hall and the vs-computer match handoff, with project-owned
  guest/account/player records persisted in a local PostgreSQL database.
- **Combat bootstrap and movement.** A bounded combat gateway brings original clients into
  a PvE map, synchronizes movement over TCP, reproduces native static collision exactly,
  and has a development-only dynamic-obstacle mechanism. Two real clients have been shown
  in one match.
- **Building/entity lifecycle.** Tower and base collision persists through death.
  The runtime models delayed building visibility and six collision-neutral tower cures;
  an opt-in development lifecycle trigger exercises conditional cure clearing and
  sight-only building release through the original client's ordinary unit notifications.

Combat now has one match-owned runtime with economy, levelling, hero death and respawn,
organic basic attacks, tower combat, structure victory, continuous minion waves and a
seven-item equipment core. Original clients confirm surrender, base-kill victory on a
staged structure chain, results, hall return and re-queue. There are still no hero
skills, computer-hero behaviour, jungle or five-human matches; those are the remaining
Phase 7 milestones. The original dedicated server is unavailable, so server behaviour is
reconstructed from the client and its native library.
The current technical state and the next bounded action are in HANDOFF.md and
ROADMAP.md.

This repository contains research notes, original tooling, and replacement-server work. Proprietary game binaries, assets, and bulk recovered game source are not distributed here.

## Project notes

- Keep this a noncommercial fan preservation effort.
- Noncommercial intent does not by itself grant rights to use or distribute copyrighted code, assets, trademarks, or services. Record provenance and permissions, and avoid presenting the project as official.
- Keep original APK, OBB, and extracted files intact. Put generated and modified artifacts in separate working directories.
- Record evidence and confidence for reverse-engineering conclusions. Mark unknowns as unknown instead of silently treating guesses as facts.
- Do not commit credentials, private keys, account data, or captured personal information.

## Documentation

- [HANDOFF.md](HANDOFF.md): current technical state and next actions (start here).
- [ROADMAP.md](ROADMAP.md): short milestone index (detailed history lives in `analysis/<phase>/`).
- [CLAUDE.md](CLAUDE.md): operating rules for AI agents working in this repository.
- [AI_WORKFLOW.md](AI_WORKFLOW.md): how AI agents contribute and hand work off.
- [ARCHITECTURE.md](ARCHITECTURE.md): project boundaries and design principles.
- [REVERSE_ENGINEERING_SUMMARY.md](REVERSE_ENGINEERING_SUMMARY.md): script-recovery summary.
- Server operations: [dev gateway](server/dev_gateway/README.md),
  [combat gateway](server/combat_gateway/README.md),
  [persistence](server/persistence/README.md),
  [device overrides](dev-overrides/README.md).
- Per-phase evidence: `analysis/<phase>/REPORT.md` and `REVIEW_PACKAGE.md`.

## Workspace map

- apk and obb: source packages, if present
- extracted-apk and extracted-obb: extracted game contents
- tools: unpacking and analysis utilities
- dump and unpacked: working outputs
- recovered-client: local recovered sources, normalized bytecode, manifests, and recovery report
- server: bounded development gateway, combat gateway and project PostgreSQL persistence
- analysis: per-phase reports, review packages and analysis tooling (private evidence is ignored)
- dev-overrides: reversible development overlays for the retained test client

Update these notes as the project changes. Do not treat the proposed architecture as confirmed protocol behavior.
