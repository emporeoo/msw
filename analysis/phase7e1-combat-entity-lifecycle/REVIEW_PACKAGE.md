# Phase 7E-1 review package

## Outcome to challenge

BOUNDED-COMPLETE: 36 delay-show placements, six ordinary cure-4999 spawns, conditional
tower-spell clear, and sight-only static release. Collision remains unchanged. No damage
engine is claimed. This is ready for independent review, not independently reviewed yet.

Start with [REPORT](REPORT.md), [notification order](notification_order.md),
[unresolved](unresolved.md), [source pins](source_hashes.json),
[live proof](live_proof.json), [tests](tests.json) and [integrity](integrity.json).

## Review surface

| Production file | Main question |
|---|---|
| `server/combat_gateway/building_entities.py` | Do audiences, local ordering, conditional spell ownership, registry effects and teardown match source? |
| `server/combat_gateway/building_lifecycle.py` | Are call intent, actual removal and collision effect distinct; are mapping and orientation fail-closed? |
| `server/combat_gateway/lifecycle_data.json` | Does the generated catalog/template match pinned source and accepted geometry? |
| `server/combat_gateway/static_world.py` | 42 building 245s, one 36-entry 350, autocard return and correct lifecycle ownership? |
| `server/combat_gateway/gameplay_start.py` | Move-stage updates use current hero positions; clock-only diagnostic stays unchanged? |
| `server/combat_gateway/paired_match.py` | One registry, separate faction cursors, peer position sampling and final teardown, without sends under the lock? |

`server/combat_gateway/tests/test_phase7e1_entities.py` adds 31 tests. All earlier
37 test/fixture files remain untouched, with historical pin sets preserved. Final:
**374 run, 373 pass, one intentional N1 expected failure**, 254 combat/101 dev/19
PostgreSQL. The earlier diagnostic regression and sandbox errors are disclosed in REPORT.

Run with PostgreSQL started normally, never reset:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7e1-combat-entity-lifecycle/run_tests.py review
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Use a label for independent reruns; no label writes this phase's accepted tests.json.
If the DB was already running, retain its original running state instead of stopping it.

## Evidence boundaries

- 17 recovered sources and seven data/reader artifacts are hash-locked. No recovered
  game Python ran on the host. Exact installed ARM64 hash is recorded in prerequisites
  and cleanup. ARMv7 Ghidra was never used. Native 7D-2 probes were not rerun.
- The six tower identities are 23/24/30/31/37/38, configs
  4063/4066/4069/4072/4051/4059. Inventory is 18 delayed towers plus 18 pedestals.
- 350 is all-client metadata; 351 is faction-only. Early trigger discards only its
  faction, while timer adds the owner and sends to the remaining factions.
- Falsy orientation fallback changes cure facing after position was already calculated.
  Runtime rejects zero without a source-backed visual hero; the helper tests fallback.
- Death without the tower spell leaves the cure. ClearAllTowerCure is not scheduled.
- SetDisableQuery is a native no-op on buildings. No mapper query-disabled field exists.
  248 client PostNotify releases mapper before visual RunNotify; 249 removes unit lists.
- Cure registration/removal never mutates the collision grid or revisions. Six previous
  collision/movement implementations are hash-unchanged; D1/D2/D3 are untouched.

## Live proof and its limits

`run_live.py --prove-lifecycle --out <fresh phase-private attempt>` is an explicitly
opted-in analysis entry point. It registers the pinned tower-37 spell at 18 s and calls
the same kill_tower lifecycle future damage would use. Tower 38 at 23 s has no spell.
It adds no combat RPC and no SQL state. The script is not ordinary damage gameplay.

Two attempts, one retained client. Attempt 1 lacked added mapper snapshots because the
observer was overwritten during fallback; it is retained as such. Corrected attempt 2:
50 snapshots, six model/mapper creations at radius 0, cure 66 cleared with spell,
cure 67 retained without spell, both dead tower mapper objects retained. The 361-sample
window remained identical, with the tower center blocked. Sender/receiver death order
was 248/362/248/249/249 then 248/249. No traceback or malformed/protocol error.

Early-trigger/opposite-faction delivery, autocard and zero orientation are source/test
proof, not live proof. Native trigger boundary and scheduler tie order, full fog/AOI,
dedicated-server parity and hero traversal across cures are not claimed. Native query
and full-map/movement radius-zero evidence comes from accepted 7D-2, with its original
layer-3 positive-control limit intact.

## Retained state

Two accounts/two players and all profiles/timestamps/migrations match before/baseline.
113 documents/config/packages restored byte-identically; guest unchanged; original NPKs
and masters not written. Client/proof/gateway/DB processes stopped, project ports free,
generated staging removed, raw evidence ignored, secret audit clean. No commit/push.

## Specific challenges

1. Does the explicit ownership hook preserve the source condition without implying a
   complete tower-spell implementation?
2. Is center-distance proximity sufficiently bounded given the UNKNOWN native boundary?
3. Are simultaneous timer/trigger and delayed-peer cursors safe within this fixed match?
4. Does release_result report a failed remove accurately, without claiming lost cells?
5. Does the remaining-without-spell cure correctly survive until teardown?

Do not repair N1/F2/F4/UDP/KCP/D1-D3, add damage, or start a later milestone during review.
