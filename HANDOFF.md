# MSW revival analysis handoff

Updated: 2026-10-17. Workspace: `D:\projects\superwar`.

This file is the **current technical state and immediate next action** only. Agent rules are
in [CLAUDE.md](CLAUDE.md); milestones in [ROADMAP.md](ROADMAP.md); per-phase history and evidence
in `analysis/<phase>/` (every phase has a `REPORT.md`). Older versions of this file, with the full
per-phase narrative, are in git history (up to commit `e416173`).

## 1. Current status

- **7D-1** is closed (commit `e416173`).
- **Phase 7D-2** (building removal lifecycle) is **complete, independently reviewed and
  documentation-fixed**.
- Independent review verdict: **SOUND WITH REQUIRED FIXES**, documentation-only; the fixes are
  applied.
- **Next action:** commit/push the completed 7D-2 work, then start bounded **Phase 7E-1**
  (section 6).

7D-2 evidence, all in `analysis/phase7d2-removal-lifecycle/`:
[REPORT](analysis/phase7d2-removal-lifecycle/REPORT.md),
[REVIEW_PACKAGE](analysis/phase7d2-removal-lifecycle/REVIEW_PACKAGE.md),
[FINAL_REVIEW](analysis/phase7d2-removal-lifecycle/FINAL_REVIEW.md),
[DOCS_CLOSURE](analysis/phase7d2-removal-lifecycle/DOCS_CLOSURE.md),
[unresolved](analysis/phase7d2-removal-lifecycle/unresolved.md).

Last full suite (final review rerun): 343 run, 342 pass plus 1 intentional expected failure
(N1); 223 combat, 101 dev, 19 real PostgreSQL; pinned 29/22/36 earlier test sources unchanged.

## 2. What is proven today

Bounded, development-only, against the original unmodified Android client:

- **Client research.** NetEase NeoX with embedded Python 2.7; script archive decoded
  (11,484/11,485 original and 988/988 revival sources; one stdlib gap, `py_compile.py`).
- **Login and hall.** Original login, account/player creation, ONLINE and a stable minimal HallUI
  against the dev gateway. The official SDK identity is absent; guest association uses a narrow
  local ADB bridge.
- **Persistence.** Project-owned guest/account/player records in a local PostgreSQL cluster,
  reloaded across client/backend/database restarts.
- **Match handoff and combat login.** Hero Training; online vs-computer allocation; combat
  gateway handshake and session login.
- **Battle bootstrap to gameplay.** Roster, hero selection and confirmation, loading, map
  initialization and startup, then gameplay start with a bounded 15 Hz frame/clock schedule.
- **Movement and sync.** Owned-unit movement over TCP with native-exact static collision
  (42 startup buildings, terrain, layers, fountain), idle/catch-up handling.
- **Two real clients** in one PvE match (independent guests/units), including isolated
  disconnect of one peer.
- **7D-1 / 7D-2.** A development-only dynamic obstacle mechanism (7D-1) and the real building
  lifecycle conclusion (section 3).

There is no damage, skill, minion, jungle, respawn, objective, game-over or results engine.

## 3. 7D-2 conclusion (Success A)

- **Static collision persists.** Tower, base, door, pedestal and well footprints (subtypes 61,
  631/632/633, 64, 65, 66; all 42 placements) persist through death/release. They are removed
  only at match teardown (`mapper.Terminate`).
- **Building release is sight-only at the mapper.** Python `unitReleaseForMapper` calls
  `SetDisableQuery` and `SetSightRange(0,0)`, but `SetDisableQuery` is a **native no-op on
  buildings** (it searches only the mapper unit map; buildings live in the BuildingManager).
  Dead-building targetability is Python/unit state. There is no mapper "query-disabled building"
  state, and the collision footprint remains.
- **No native-only gameplay remover (ARM64, exact installed hash).** The remove function `0xa6fc20`
  has 3 callers, all binding thunks (RemoveBuilding/RemoveTree/RemoveBullet); the mapper
  singleton is loaded only in the binding range; the Building destructor is reached only through
  RemoveBuilding or BuildingManager teardown. **INFERRED, not a full points-to proof:** that no
  other virtual call deletes a Building. The review classified all 84 slot+8 virtual-delete sites
  in the mapper module; strong enough for bounded closure.
- **The only authentic runtime add/remove in this map is the tower cure** (unit 4999, `MAP_CURE`
  73, radius 0). It is **collision-neutral**: native radius gate `r > 0`, 0 cells changed, duplicate
  add / repeat remove rejected, movement through it identical present or absent. The layer-0
  zero-cell result is validated by a radius-2 control; the **layer-3 zero-cell result is
  non-discriminating** (the control changed no layer-3 cells).
- **No non-skill runtime collision-changing object exists in this map.** Summon door 68 is
  hero-skill only (OBB); 35 is absent; 74 is mapper-ignored.
- **Native mutation does not reset traces** (`0xa6be78` is reachable only from `InitUnitTrace`).
  Without a server-side reset the replay is exact on **52 mutated cases (plus 4 unmutated
  controls)**. Deviations stay deferred until an authentic collision-changing object is in scope:
  **D1** server resets every mover's trace on revision (22 mismatches, max 9.59); **D2** eager vs
  lazy push-out at r >= 2 (timing only, stopped units); **D3** target-bound movement end not
  modelled.
- `server/combat_gateway/building_lifecycle.py` is a pure release contract with **no runtime
  caller**. Before wiring it in 7E-1: report whether `world.remove()` removed anything, fail
  closed on orientation 0 and mismatched inputs, pin the `unit_comp` source hash, and fix its
  "disables queries" wording.
- No live client run was staged: nothing collision-relevant could be exercised without 7E-1
  gameplay.

## 4. Active technical baseline

- **Client:** installed Android arm64-v8a `libclient.so`
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f` (3.23.0 / 164). Native
  claims use **ARM64 only**, via the read-only headless `arm64-final` Ghidra program; the live
  Ghidra MCP session holds the ARMv7 library and must not be used as ARM64 evidence.
- **Masters:** original APK/OBB/NPK and extracted trees are unchanged; generated and modified
  artifacts live in ignored working directories.
- **Direct client-to-project-server** via reversible `dev-overrides` overlays; every device run
  restores documents/configs/packages byte-identically.
- **Emulator:** MuMu; primary `adb connect 127.0.0.1:16384`, secondary `127.0.0.1:16416`.
- **Gateways:** dev (hall) gateway default port 22104; combat endpoint default 22105. Commands:
  [dev gateway](server/dev_gateway/README.md), [combat gateway](server/combat_gateway/README.md).
- **PostgreSQL 18:** project-owned cluster on 127.0.0.1:55432, database `msw_development`;
  start/stop/status via `server.persistence.dev_db`; **never reset**
  ([persistence README](server/persistence/README.md)). Retained state: 2 accounts / 2 players,
  both guests retained; the retained guest credential must not change.
- **Transport:** TCP movement/sync only; **no UDP/KCP parity**.
- **Evidence limit:** all native evidence is the exact client in `RUN_ENV_SERVER`, **not** the
  original dedicated server. Dedicated-server parity is UNKNOWN and must not be implied.
- **Tests:** use `.venv\Scripts\python.exe`; latest phase runner
  `analysis/phase7d2-removal-lifecycle/run_tests.py <label>` (see CLAUDE.md).

## 5. Active gates and unresolved boundaries

- **N1** early-disconnect: a peer leaving before the 1 s / 7 s intro deadline may leave the
  survivor without that unit's later layer transition (expected-failure test in
  `test_phase7d1_review.py`).
- **F2** coordinator socket-send locking / WAN backpressure, before WAN or more than 2 clients.
- **F4** simultaneous duplicate hero selection, before arbitrary hero selection.
- **UDP/KCP** lost-stop/redundancy and loss/reorder parity, before any transport change.
- **Reconnect** rebuilding (including re-registration of dead-tower footprints: UNKNOWN).
- **SendGameLoaded** external callback is unimplemented (`external_callback_implemented=False`);
  re-gate dependent results/game-over/reconnect/hall lifecycle.
- **Per-match dynamic registry ownership:** the registry is process-scoped; bind a fresh one per
  match before non-analysis wiring.
- **Authentic dynamic mutation:** hero-skill summon door 68 (OBB) needs native OBB differentials
  and D1/D2/D3 alignment first.
- **Other unproven:** enemy fog/AOI, arbitrary geometry/radii, multiple concurrent matches.

## 6. Next milestone: Phase 7E-1 (proposed, bounded)

Combat-entity lifecycle **without collision mutation** and without a broad damage engine:

- delay-show for all **36** placements with `delay_show_time`; skipped in autocard mode;
  350 to all, **351 per faction** (an early enemy-hero trigger informs only that faction);
- cure 4999 spawns **only for the six tier-1 (631) towers**, 20 units behind the tower (245);
- **sight-only** building release under `building_lifecycle`, footprints kept; wire it only with an
  explicitly scoped, source-backed death trigger;
- cure clear only through the source path (`OnBuildingDie` with a tower spell, then
  `ClearTowerCure`);
- tower **orientation 0** falls back to the hero's orientation in source: handle explicitly and
  fail closed;
- no damage engine; carry N1, F2, F4 and UDP/KCP unchanged.

## 7. Where to read more

- [ROADMAP.md](ROADMAP.md): milestone index.
- [CLAUDE.md](CLAUDE.md): operating rules; [AI_WORKFLOW.md](AI_WORKFLOW.md): delegation/handoff format.
- [ARCHITECTURE.md](ARCHITECTURE.md): design boundaries; [README.md](README.md): project overview.
- Server operations: [dev gateway](server/dev_gateway/README.md),
  [combat gateway](server/combat_gateway/README.md),
  [persistence](server/persistence/README.md), [device overlays](dev-overrides/README.md).
- Earlier phases: `analysis/phase7c9-collision-replication/` (movement, collision, two clients),
  `phase7d1-dynamic-collision/` (dynamic mechanism, CLOSURE/OPUS_REVIEW), `phase7c1`…`phase7c8`
  (combat bootstrap to sync), `phase7a`/`phase7b`, `phase6a`…`phase6c`, `phase5*` (login).
- Script recovery: `tools/MSW_SCRIPT_DECODER.md`, `REVERSE_ENGINEERING_SUMMARY.md`,
  `recovered-client/REPORT.md` (local, ignored).
