# MSW Revival Project

**Development ended. This repository preserves the work for anyone who wants to study it or continue it.** The original maintainer is no longer working on the project. There is no hosted server or supported public build.

This was a noncommercial fan preservation project for Marvel Super War. It documents the original Android client and implements a replacement server using recovered client behavior and ARM64 observations. The original dedicated server was unavailable. Server behavior is reconstructed, and parity with the original dedicated server is unknown.

## What works

- **CONFIRMED · Original-client runs.** The replacement gateway demonstrated guest login, a minimal hall, match handoff, and bounded combat. Two original clients were shown in the same match. Individual experiments verified movement and synchronization, basic attacks, waves, structure combat, a seven-item equipment core, and match results and re-queue. The phase reports record the setup and limits of each result.
- **CONFIRMED · Source and regression evidence.** The final work adds opt-in tower scaling and a shared hero kit core for learning, recall, and selected cooldown, buff, damage, and healing behavior. The roster shell and native geometry work cover narrower cases. See the [shared-core report](analysis/phase7k1a-shared-core/REPORT.md), [roster report](analysis/phase7k2-roster-shell/REPORT.md), and [test history](analysis/phase7-autonomous-foundations/TEST_STATUS.md).
- **UNKNOWN · Full playability.** The proposed five-human PvE match, the complete roster and equipment set, and original-server parity were never demonstrated. Native probes of the installed ARM64 client in `RUN_ENV_SERVER` establish behavior only for that client and tested inputs.

## Roadmap for a fork

The [roadmap](ROADMAP.md) and [accepted Phase 7 scope](analysis/phase7-master-scope/SCOPING_v2.md) preserve the original plan. They are a backlog for future maintainers.

1. Make the clean-clone setup reproducible, including the extraction tools, local map inputs, and regression harness.
2. Finish [7K-1A and 7K-1B](HANDOFF.md). Review the shared kit changes and finish native trigger, projectile, displacement, and sight validation before wiring the dependent gameplay paths. The trigger oracle was prepared for capture.
3. Finish hero integrations, item effects, Easy bot skills, jungle, matchmaking, and five-human match support. The original Phase 7 target was five humans against five skill-using Easy bots, with all 91 hero kits and 100 items covered.
4. Carry forward the existing integration gates, including disconnect handling, UDP/KCP and reconnect, dynamic collision, and startup. See the [technical handoff](HANDOFF.md) and the phase reports for exact dispositions.

## Fork and set up the server

Use GitHub’s **Fork** button, then clone your fork with its history. Keep the existing commits if you intend to reproduce historical evidence. On Windows, use Python 3.13 and PostgreSQL 18, then run these commands from the repository root.

```powershell
git clone -c core.autocrlf=false https://github.com/YOUR-ACCOUNT/msw.git
Set-Location msw
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r server/dev_gateway/requirements.txt -r server/persistence/requirements.txt
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe -m server.persistence.dev_db status
.\.venv\Scripts\python.exe -m server.dev_gateway.server --help
.\.venv\Scripts\python.exe -m server.combat_gateway.server --help
```

The [database guide](server/persistence/README.md) covers PostgreSQL installation paths, migrations, and shutdown. The project uses a separate local database and creates local credentials for it.

To connect a client, supply your own compatible game installation. The historical device setup used the 3.23.1327 script runtime, ARM64 engine 3.23.0, and a MuMu emulator with ADB. Use the [device setup and restoration guide](dev-overrides/README.md), [hall gateway guide](server/dev_gateway/README.md), and [combat gateway guide](server/combat_gateway/README.md) for the corresponding development runs. Keep the original packages and extracted masters intact.

Some combat modes and full regression tests require local map data under ignored paths. The original extraction used the client to read map entries compressed with Oodle. See the [map extraction findings](analysis/phase7c9-collision-replication/collision_model.md) and [script recovery notes](REVERSE_ENGINEERING_SUMMARY.md). The `tools/denpk2` Git link has no tracked submodule configuration. Recover the pinned MSW fork revision separately if you need that unpacker. A fresh clone provides the source and setup references, with the asset and tool reconstruction still open.

The [Assignment 1 runner](analysis/phase7-autonomous-foundations/run_tests.py) pins the pre-assignment Git HEAD, an empty index, and historical source bytes. Its recorded results come from the retained development workspace with local inputs and PostgreSQL. A future maintainer will need to reconstruct that baseline workspace or update the verifier for this commit while preserving the historical checks. Original-client and native measurements have separate reproduction requirements.

## Documentation and evidence

| Start here | What it contains |
| --- | --- |
| [HANDOFF.md](HANDOFF.md) | Final technical state, latest evidence, and the first unfinished tasks |
| [ROADMAP.md](ROADMAP.md) | Milestones and unresolved acceptance gates |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Replacement server boundaries and design |
| [REVERSE_ENGINEERING_SUMMARY.md](REVERSE_ENGINEERING_SUMMARY.md) | Client script recovery and tooling |
| [Assignment 1 report](analysis/phase7-autonomous-foundations/REPORT.md) | Final work and links into the phase evidence |
| [CLAUDE.md](CLAUDE.md) and [AI_WORKFLOW.md](AI_WORKFLOW.md) | Research and contribution conventions used during development |

Git preserves source, reports, fixtures, and reproduction tools. Keep original APKs and OBBs, bulk recovered game code, raw captures, Ghidra databases, local credentials, and retained account data in a private backup. Before republishing this history, review older client-derived evidence for embedded third-party credentials and redistribution rights. When publishing new findings, label them confirmed, inferred, or unknown and record the evidence tier.

## License

This snapshot has no project-wide open-source license. GitHub’s fork feature is available under its terms. For redistribution or reuse outside those terms, obtain permission from the relevant rights holders. Marvel Super War, its game assets, and trademarks belong to their respective rights holders. Third-party tooling is subject to its own licensing terms. This fan project is unaffiliated with the game’s rights holders.
