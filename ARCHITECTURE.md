# MSW Revival Architecture Notes

This document separates the intended shape of the project from facts established by reverse engineering. Treat sections marked proposed as hypotheses until confirmed.

## Goal

Recreate enough of the discontinued MSW service to let a compatible client complete a documented playable flow against a replacement server. The server should be developed and run locally during early work. No official server or protocol documentation is currently recorded in this workspace.

## Proposed components

- **Client research:** inspect extracted Android code, native libraries, Python scripts, and runtime behavior.
- **Protocol notes:** document observed messages, endpoint selection, sequence, authentication assumptions, and confidence.
- **Replacement server:** implement the minimum services required by a chosen playable slice.
- **Local environment:** keep endpoints and configuration local and explicit; do not put secrets in source control.
- **Validation:** compare client-visible results with captured or observed behavior and record deviations.

These are planning boundaries, not confirmed MSW subsystems or message formats.

## Design principles

- Implement a small vertical slice before recreating broad systems.
- Prefer evidence from client code and observed behavior over assumptions based on other NetEase games.
- Keep protocol parsing separate from game rules and persistence where the evidence warrants those boundaries.
- Keep account, match, and game state explicit enough to inspect and reproduce.
- Do not claim compatibility for a flow until it has been exercised end to end.

## Decisions still open

- Which client build and platform are the initial compatibility target?
- What is the first playable slice?
- Does the client permit a configurable local endpoint, or will local patching / runtime instrumentation be required?
- Which services are required for the selected slice?
- What state must persist between sessions?
- What deployment and distribution model, if any, is appropriate for a fan project?

## Evidence log

Record a date, artifact/build identifier, observation, reproduction steps, and confidence for each protocol or client-behavior claim. Link findings to the relevant research note or captured artifact. Never record account passwords, bearer tokens, or other live credentials here.
