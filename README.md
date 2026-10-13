# MSW Revival Project

A fan-led preservation and revival project for Marvel Super War (MSW), the discontinued NetEase game. The goal is to understand the client, recover enough behavior to document and recreate it, and build a replacement server so the game can be experienced again. The project is not planned for commercialization.

The work includes client and protocol research, script and asset analysis, server implementation, and eventually connecting a compatible client to the replacement service. The project should distinguish observed behavior from guesses and keep original game files unchanged.

## Current state

- The APK and OBB are extracted in the workspace.
- The script archive was unpacked with denpk2 into hash-named blobs.
- The Python 2.7 script bootstrap, redirect.nxs, is not decrypted yet. See HANDOFF.md for findings and next steps.
- A redirect probe helper exists at tools/probe_redirect.py. It requires a suitable Python 2.7 environment and a compatible rotor module; it has not yet been run in that environment.
- The server directory is currently empty. No replacement server is implemented yet.

## Project notes

- Keep this a noncommercial fan preservation effort.
- Noncommercial intent does not by itself grant rights to use or distribute copyrighted code, assets, trademarks, or services. Record provenance and permissions, and avoid presenting the project as official.
- Keep original APK, OBB, and extracted files intact. Put generated and modified artifacts in separate working directories.
- Record evidence and confidence for reverse-engineering conclusions. Mark unknowns as unknown instead of silently treating guesses as facts.
- Do not commit credentials, private keys, account data, or captured personal information.

## Documentation

- ROADMAP.md tracks milestones and their completion criteria.
- ARCHITECTURE.md captures the proposed client, server, and research boundaries as they become known.
- HANDOFF.md tracks the current script-decryption workstream and its next actions.
- AI_WORKFLOW.md describes how GPT, Gemini, and other AI agents should contribute and hand work off.

## Workspace map

- apk and obb: source packages, if present
- extracted-apk and extracted-obb: extracted game contents
- tools: unpacking and analysis utilities
- dump and unpacked: working outputs
- server: planned replacement server implementation

Update these notes as the project changes. Do not treat the proposed architecture as confirmed protocol behavior.
