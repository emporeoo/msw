# MSW revival analysis handoff

Updated: 2026-10-17. Workspace: `D:\projects\superwar`.

Current technical state and immediate next action only. Rules: [CLAUDE.md](CLAUDE.md).
Milestones: [ROADMAP.md](ROADMAP.md). Detailed evidence belongs in `analysis/<phase>/`.

## 1. Current status

**Phase 7F-1 is complete and independently reviewed: SOUND WITH REQUIRED FIXES
(documentation-only, applied).** It adds controlled authoritative direct damage to one
stationary 4039 soldier: HP 1226/1126/1026/0, ordinary death and next-tick deletion, and
+38 gold/+52 EXP once, retained by later 235s. Production code needed no review change.
[FINAL_REVIEW](analysis/phase7f1-direct-damage/FINAL_REVIEW.md). 7E-1 is committed as
`20fa26e`; 7F-1 is uncommitted.

**Next action:** owner decides on committing 7F-1, after confirming the unrelated
`.gitignore` edit (review NB-5), then scopes the next bounded milestone. No later
implementation milestone has started.

7F-1: [REPORT](analysis/phase7f1-direct-damage/REPORT.md),
[packets](analysis/phase7f1-direct-damage/notification_order.md),
[live proof](analysis/phase7f1-direct-damage/live_proof.json),
[unresolved](analysis/phase7f1-direct-damage/unresolved.md).

Latest full suite: **418 run, 417 pass, one intentional N1 expected failure**;
298 combat, 101 dev, 19 real PostgreSQL. 44 new tests; 53 inherited test, 54
recovered-source and four data/reader locks.

## 2. What works in the bounded development flow

- Original compatible Android client: login, retained project guest/account/player,
  minimal HallUI, Hero Training, online PvE allocation and combat login.
- Roster, original hero selection/lock, loading, map startup, gameplay entry and
  bounded 15 Hz clock/TCP owned movement with native-exact catalogued static collision.
- Two real clients in one bounded PvE match, including isolated peer disconnect.
- **7E-1 entity lifecycle in the move path:** all 36 delay-show placements, six tier-1
  cure spawns, conditional cure clear and sight-only static building release.
- Development-only dynamic-obstacle mechanism from 7D-1 remains separate.
- **7F-1 controlled direct damage:** match-owned `CombatDamage` and one shared runtime GUID
  allocator (cures 66–71, then the target). Source-backed type-7 actions with fail-closed
  guards, signed overkill, 252/253 flush, one 258/248, a next-tick 249, and rewards read
  by 235. Only the opt-in analysis driver creates the fixture.

There is no organic attack input, attack formula, healing, skill, minion AI or wave,
tower targeting, hero death or respawn, objective, game-over or results engine.

## 3. Current lifecycle contract

- **36 delay-show placements:** 18 towers and 18 pedestals. Autocard skips construction
  and this path. 350 carries metadata to all. **351 is per faction**: early hostile hero
  informs only its faction; timer informs remaining factions plus the owner.
- **Six cures only:** towers 23/24/30/31/37/38, subtype 631, create 4999 / MAP_CURE 73,
  radius 0, via ordinary 245. Position uses tower direction, 20 units behind. Source
  orientation-zero fallback affects cure facing; runtime rejects it without a
  source-backed visual hero orientation. All six current orientations are nonzero.
- **Clear is conditional:** tower-spell entry exists, then nested cure release/248,
  362, tower release/248; 249s follow next tick. No spell means the cure remains.
  INFERRED: in source the tower's started attack spell normally holds that entry, so the
  no-spell branch is an edge case. A future damage caller must populate the hook.
  No ClearAllTowerCure runtime call is invented.
- **Static release is sight-only at mapper level.** SetDisableQuery is called in Python
  but is a native building no-op. Targetability is unit state. No mapper query-disabled
  building field exists. All 42 static registrations/footprints persist until teardown.
- Cure add/remove affects entity/mapper registration, **zero collision cells**.
  `release()` reports the real remove result separately from call intent and collision.
- Lifecycle is match-owned, including the bounded paired match. It does not use or
  revise the process-scoped development dynamic-obstacle registry. No transient SQL.
- The normal `sync` diagnostic remains clock-only. The opt-in analysis
  `run_live.py --prove-lifecycle` is a mechanism trigger, not authentic damage gameplay.

## 4. Evidence limits and latest live result

**7F-1 CONFIRMED:** attempt 3 with one retained client. The original client shows
target 72 with HP 1226/1126/1026/0, a visibly shrinking bar, the death animation, +38
and HUD gold 338. The client observer shows EXP 52/52, 249 after 248, and reward
retention in later 235s. **UNKNOWN:** native radius 4 vs input 3; the attempt-2-only
initial-position offset; organic attacks; dedicated-server parity. See the 7F-1
[unresolved](analysis/phase7f1-direct-damage/unresolved.md).

**7E-1 CONFIRMED:** two attempts with one retained client. The corrected second observer
captured 50 snapshots, six cure models/radius-zero native registrations, cure removal
with tower-37 spell and retention without tower-38 spell. Both released tower mapper
objects remained. The 361-cell client window (98 blocked samples) and all four server
mask hashes were unchanged; tower center stayed blocked. No receiver traceback,
observer error or malformed/protocol error. First attempt's overwritten observer is
recorded, not treated as mapper evidence.

**Source/test-only:** early hero-trigger and opposite-faction 351 delivery, autocard,
orientation-zero behavior. **UNKNOWN:** exact native proximity boundary and external
scheduler ties, full enemy fog/AOI, authentic damage and original dedicated-server parity.
No live hero traversal across cures is claimed. Existing 7D-2 native evidence is reused;
its layer-3 positive control was non-discriminating. No new native probe was run.

## 5. Retained environment and operations

- **Client ARM64:** `libclient.so`
  `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
  Native evidence is this client in RUN_ENV_SERVER, not the original dedicated server.
  ARM64 analysis uses read-only headless `arm64-final`; interactive Ghidra holds ARMv7.
- **MuMu:** primary `adb connect 127.0.0.1:16384`, secondary `16416`. Reversible
  [overrides](dev-overrides/README.md) only. Latest cleanup: 113 documents, neox and
  package/NPK hashes identical, guest unchanged, generated staging removed, client stopped.
- **PostgreSQL 18:** project cluster 127.0.0.1:55432, `msw_development`, retained
  **2 accounts / 2 players**. Profiles/timestamps/migrations unchanged. Stopped with
  data retained. Never reset. [Operations](server/persistence/README.md).
- **Gateways:** hall 22104, combat 22105. Client/proof/gateway processes stopped;
  22104/22105/22114/22115/55432 free. Secret audit clean. Masters unmodified.
- **Tests:** `.venv\Scripts\python.exe analysis/phase7f1-direct-damage/run_tests.py review`.
  Start PostgreSQL first, retain its initial running/stopped state afterwards. Use a
  label for reruns. Do not run an older phase runner.
- [Hall operations](server/dev_gateway/README.md), [combat operations](server/combat_gateway/README.md).

## 6. Carried gates

- **N1:** peer leaves before 1 s/7 s intro transitions, intentional expected failure.
- **F2:** coordinator socket-send locking/WAN backpressure, before WAN or more than two peers.
- **F4:** simultaneous duplicate hero selection, before arbitrary selection.
- **UDP/KCP:** lost-stop/redundancy/loss/reorder; current movement remains TCP.
- **Reconnect:** dead-building footprint rebuild and state reconstruction UNKNOWN.
- **SendGameLoaded:** external callback unimplemented; re-gate dependent results,
  game-over, reconnect and hall-return lifecycle.
- **D1/D2/D3:** trace reset, push-out timing and target-bound movement before authentic
  collision mutation. Door-68 OBB parity and fresh per-match dynamic-registry ownership
  are also required then. No such object is introduced in 7E-1.
- Full fog/AOI, arbitrary geometry/radii and concurrent production matches remain unproven.

- 7F-1 hardening (review NB-1): make the drain-time reward recheck fail closed without
  dropping the death, before any non-scheduler damage caller is added.

7F-1 review is done; the next milestone awaits owner scoping. Detailed older history
stays in each phase report and git.
