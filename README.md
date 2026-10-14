# MSW Revival Project

A fan-led preservation and revival project for Marvel Super War (MSW), the discontinued NetEase game. The goal is to understand the client, recover enough behavior to document and recreate it, and build a replacement server so the game can be experienced again. The project is not planned for commercialization.

The work includes client and protocol research, script and asset analysis, server implementation, and eventually connecting a compatible client to the replacement service. The project should distinguish observed behavior from guesses and keep original game files unchanged.

## Current Status

The client research and script-recovery pipeline are now functional.

Completed so far:

- Identified the client as NetEase NeoX with embedded Python 2.7.3.
- Added support for extracting MSW's EXPK-based `script.npk`.
- Reverse-engineered the EXPK entry transformation and bootstrap-loading process.
- Recovered and reconstructed `redirect.py`.
- Recovered the `.nxs` script decoding pipeline: EXPK transform, rotor, zlib, XOR/reverse, and Python marshal loading.
- Reverse-engineered NeoX's customized Python opcode dispatch sufficiently to normalize recovered bytecode.
- Built a reusable Python 3 MSW script decoder.
- Successfully recovered 35/35 validation scripts into readable, grammar-checked Python.
- Completed controlled full recovery and the seven-gap follow-up: 11,484/11,485 original sources and 988/988 revival sources, with validated normalized bytecode for every input.

One source reconstruction gap remains in original lib/py_compile.py, with its unusual value-stack control flow documented. Revival login_main.py and choose_friend.py are recovered. Phase 5 original login and Phase 6A stable minimal HallUI are live-proven. Phase 6B now persists one project-owned guest/account/player in PostgreSQL and reloads the same IDs, region and minimal profile after client/backend/database restarts, with no duplicate rows. All 84 tests pass. Guest association uses a narrow local ADB development bridge; official SDK identity and full game services remain absent. See [Phase 6B report](analysis/phase6b-persistence/REPORT.md), [database setup](server/persistence/README.md), [gateway workflow](server/dev_gateway/README.md), and HANDOFF.md. Phase 6C has not started.

This repository contains research notes, original tooling, and replacement-server work. Proprietary game binaries, assets, and bulk recovered game source are not distributed here.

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
- recovered-client: local recovered sources, normalized bytecode, manifests, and recovery report
- server: bounded replacement login/hall gateway and project PostgreSQL persistence

Update these notes as the project changes. Do not treat the proposed architecture as confirmed protocol behavior.
