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

## Current implemented shape (2026-10)

The planning boundaries above now have bounded implementations. Details stay in their
canonical documents:

- **Client target:** the installed Android ARM64 build (native `libclient.so`
  `63a1f6e4…4e9f`) on an emulator, driven through reversible development overlays
  ([dev-overrides](dev-overrides/README.md)).
- **Login/hall service:** [server/dev_gateway](server/dev_gateway/README.md).
- **Persistence:** a local project PostgreSQL cluster ([server/persistence](server/persistence/README.md)).
- **Combat service:** [server/combat_gateway](server/combat_gateway/README.md). It covers
  bootstrap, TCP movement sync, native-exact static collision, a match-owned transient
  building/cure lifecycle, bounded direct damage, one organic melee attack and soldier rewards, and a
  development-only dynamic-obstacle registry. Runtime entities share one match GUID
  allocator. Mutable HP, damage/death queues, rewards and event journals belong to
  the match, including the bounded paired path. Cast/repeat state shares that ownership,
  and faction-scoped vision uses independent journal cursors; sync reads authoritative gold.
  This state is collision-neutral and adds no SQL persistence.
- **Match end ownership:** surrender, OVER, the end journal and shutdown deadline
  belong to the match under its combat lock. Static result metadata survives any
  one session closing; live counters remain in shared combat state. A pending
  shutdown clock survives socket close. Paired update exclusion prevents simulation
  after OVER, and each live connection drains notifications and closes on its owner
  thread; a peer whose hall loop has exited receives no callbacks and is excluded
  from the teardown barrier, which releases shared state once. Hall results are a separate frozen transient copy; allocation release
  waits for shutdown and hall return. Retained accounts/players outlive the match.
- **One match, one clock:** `MatchRuntime` (`server/combat_gateway/match_runtime.py`)
  is created with the match's `CombatDamage` and owns the only `FrameLoop`, the
  15 Hz frame index, the total tick, the 500/1000 ms accumulators and the ordered
  phase list. It reuses `CombatDamage.lock` as its simulation lock, so no second
  competing simulation lock exists. One *lane* per bound human unit (keyed by unit
  GUID) carries that unit's movement, intro layers and fountain; lanes are stepped
  in GUID order by whichever session polls. Sessions own only their socket, input
  decoding and a journal cursor: they call `advance_to(now)` (idempotent, exactly
  once per due frame, stale time is a no-op) and then drain their own cursor.
  The runtime keeps an append-only journal scoped `ALL`, `FACTION` or `RECIPIENT`,
  copied from the existing `CombatDamage`/`BuildingEntities`/`MatchEnd` journals in
  generation order. Sends happen on the owner thread after the simulation returns,
  outside every match/paired lock. Per-destination send order depends on every send
  to a gateway (frame drain, replication `flush`, inbox callbacks) running on that
  gateway's single hall-loop thread; `flush` takes frames under the paired lock and
  sends after it, so a second concurrent flusher to one destination would reorder.
  A session's mirrored subsystem cursors are read atomically with its drain. Lane positions, not other gateways' `Movement`
  objects, feed the lifecycle phase. `PairedMatch.lock` keeps hall/peer bookkeeping,
  replication and the teardown barrier only; `PairedMatch.update_lifecycle` remains
  only as a direct-call compatibility shim and is unreachable from frame advancement.
- **Status and next milestone:** [HANDOFF.md](HANDOFF.md) and [ROADMAP.md](ROADMAP.md).

## Decisions still open

Resolved items are marked; see HANDOFF.md for the evidence.

- Which client build and platform are the initial compatibility target? *Resolved: the
  installed Android ARM64 build.*
- What is the first playable slice? *In progress: login → hall → vs-computer PvE match
  with movement, collision, bounded building/cure lifecycle and controlled direct
  damage plus one source-timed organic 100101 attack. Broader combat remains deferred;
  current scope and review state are in ROADMAP.md and the phase report.*
- Does the client permit a configurable local endpoint, or will local patching / runtime
  instrumentation be required? *Resolved for development: reversible device overlays.*
- Which services are required for the selected slice? *Partly resolved: login/hall and
  combat gateways.*
- What state must persist between sessions? *Currently one guest/account/player profile.*
- What deployment and distribution model, if any, is appropriate for a fan project?
  *Open.*

## Evidence log

Record a date, artifact/build identifier, observation, reproduction steps, and confidence for each protocol or client-behavior claim. Link findings to the relevant research note or captured artifact. Never record account passwords, bearer tokens, or other live credentials here.
