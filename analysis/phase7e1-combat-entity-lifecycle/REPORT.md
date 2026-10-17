# Phase 7E-1: combat-entity lifecycle without collision mutation

2026-10-17. Baseline: committed 7D-2, `64b6525`. No commit or push performed.

## Verdict

**BOUNDED-COMPLETE.** The move-stage runtime now implements the 36 delay-show placements,
six authentic tier-1 tower cures, spell-conditional cure clearing, and sight-only static
building release. Static collision is preserved. The report and review package are ready
for independent review; no later implementation phase is started.

There is no damage, attack, targeting, healing, skill, objective or results engine.
The opt-in live trigger proves lifecycle machinery, not authentic damage gameplay.
Original dedicated-server parity remains UNKNOWN.

## Prerequisites and evidence

CONFIRMED before editing: clean tracked/untracked working tree, 7D-2 committed, and a
fresh hash of the installed ARM64 library matching
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
See `prerequisites.json`. ADB initially needed host access; the prerequisite was then
verified, not waived.

Read the required operating/current-state/architecture/operations documents, the five
7D-2 closure documents, and the actual cited recovered source before implementing.
`source_hashes.json` pins 17 recovered files, including `unit_comp`, building/unit
systems, unit notifications, notification dispatch, unit/GUID managers, yield manager,
opcode/constants, unit visuals and the relevant config/placement tables. Seven data
and literal-reader hashes are pinned separately in `data_hashes.json`.

Recovered Python was read as source or AST data, never run as host game code.
The accepted 7D-2 ARM64 radius/removal evidence is reused, not re-probed. No Ghidra
session or broad native search was used. That tier is client native in RUN_ENV_SERVER,
not the original dedicated server. In that probe, SetDisableQuery returned False
on cures because it searches the native unit map, not BuildingManager. SetSightRange
does fall back to BuildingManager. False is explained, not discarded.

## Runtime behavior (CONFIRMED from source and tests)

### Delay-show

`delay_show_inventory.json` identifies **36** placements: **18 towers and 18 pedestals**.
`StaticWorld.create_buildings` emits the 42 ordinary building 245s, followed by one 350
with all 36 relative millisecond deadlines. Autocard returns before building construction
or delay-show notifications, matching CreateBuildings' source guard.

For each delayed placement:

1. Initially, the pending audience is the other faction.
2. An entering hostile hero within the configured distance sends 351 only to that
   hero's pending faction, then may create a cure. That faction is removed from pending.
3. The normal timer sends individual 351s to the remaining faction(s) plus the owner,
   then may create a cure. It never blanket-broadcasts 351.
4. Proximity/timer overlap does not duplicate the cure. Timers complete once.

The runtime samples current hero positions, including owned movement and both bounded
paired peers. The distance is the source 800 yards converted to 80 map units. Exact
native boundary geometry and external scheduler tie ordering remain UNKNOWN; due timers
are processed before sampled proximity. The historical `sync` diagnostic remains
clock-only; normal lifecycle updates run with `move`.

### Six cures

| Tower GUID | Unit config | Faction | Timer |
|---|---|---|---|
| 23 | 4063 | 1 | 13 s |
| 24 | 4066 | 2 | 13 s |
| 30 | 4069 | 1 | 13 s |
| 31 | 4072 | 2 | 13 s |
| 37 | 4051 | 1 | 10 s |
| 38 | 4059 | 2 | 10 s |

Only these subtype-631 towers create **4999 / BUILDING 6 / MAP_CURE 73**, radius **0**,
model radius 7, sight 70. Cures use ordinary 245, actor 0, the tower faction, and the
source base/mod template. No special cure packet is introduced. The isolated runtime
allocates IDs after the accepted 1..65 actor/hero/building/helper namespace, without
reuse during the match. Exact original GUID numbers are not claimed.

Position is `tower_position - (cos(tower_o), sin(tower_o)) * 20`, using full core
orientation. Wire position/orientation follow source rounding and MessagePack float32.
The six core positions exactly match the accepted native probe inputs; see
`cure_tower_mapping.json`.

Source first calculates position, then replaces a falsy cure orientation with the visual
main hero orientation. The pure helper reproduces that facing fallback when supplied;
the server rejects orientation zero because it has no source-backed visual main hero.
It rejects before sending any part of that show/cure transition. All six current towers
have nonzero orientation.

Catalog/source joins are keyed and validated, including length, uniqueness, identity,
faction, geometry and explicit six-tower config/subtype checks. No unsafe positional zip.

### Release and ordering

`notification_order.md` records the exact local transition order and receiver types.
For a tier-1 tower whose relevant tower-spell entry exists:

`kill_tower -> pop spell -> cure release -> 248(cure) -> 362 -> tower release -> 248(tower)`

The next scheduler tick sends `249(cure), 249(tower)`. Without the spell entry, only
tower release/248/249 happens; the cure remains. `ClearAllTowerCure` is never called.
The hook records source spell ownership without implementing attacks or targeting.

Release zeroes registered sight. `disable_query=True` is documented solely as Python
call intent, never stored as mapper state. Static mapper registrations and footprints
remain through death and list deletion. Cure removal deletes its mapper registration,
then its unit-list entry, with zero collision cells removed. The client mirrors these
effects through original 245/248/249 receivers.

`release()` now preserves the actual remove return in `building_removed`; it reports
collision removal only when removal succeeded and radius is positive. Repeated failed
removal no longer reports a collision effect.

The match owns transient entities, audiences, spell hooks and pending deletion. Paired
clients share one lifecycle and use independent faction-filtered notification cursors.
The final peer teardown releases it. There is no SQL persistence and no dynamic-grid
registration/revision change. Socket sends occur after the lifecycle lock is released.

## Production changes

- `building_lifecycle.py`: wording, actual result, validated joins/six mappings, safe facing.
- `building_entities.py`: bounded lifecycle state and notifications.
- `lifecycle_data.json`: extracted minimal catalog and cure replication template.
- `static_world.py`: initialize the lifecycle and source-backed autocard guard.
- `gameplay_start.py`: move-stage clock/proximity updates and evidence snapshots.
- `paired_match.py`: one match-owned lifecycle, current peer positions and final teardown.

Collision, mapper, dynamic-obstacle, movement, replication and fountain implementations
are unchanged, with hashes in `collision_source_hashes.json`. D1/D2/D3 are not altered.

## Tests

**374 run: 373 pass, 1 intentional N1 expected failure.** 254 combat, 101 dev, 19 real
PostgreSQL; zero failures, errors, skips or unexpected successes. **31 new tests**.
Accepted result: `tests.json`. All 37 previously committed test/fixture sources are
byte-identical, with the older 29/22/36 pin sets retained as well.

Focused checks cover all requested inventory/audience/config/position/orientation/
dedup/release/conditional-clear/result/source/persistence boundaries. The real static
masks and all 48 recorded cure-crossing case inputs produce identical server traces
before/after creation and release. This is a server regression check against accepted
inputs, not a fresh native differential.

A preliminary 26-test focused run hit five sandbox temporary-directory errors. Full
tests used host access. The initial full run exposed the clock-only diagnostic regression
(`tests-initial.json`); fixing move-stage gating preserved the accepted test unchanged.
The final full runner includes 17 recovered-source and seven data/tool locks. Native
probes were not rerun. Only documentation/evidence tooling changed after that full run.

## Live client proof

Two attempts used the **same one retained client**, original PvE Easy/selection/lock
controls and reversible development overrides. No second client was needed. Both
bounded runs ended at 28 s of gameplay. `live_proof.json` contains sanitized results;
raw logs, screenshots, account proofs and packet captures stay ignored under `private/`.

- Attempt 1 reached all six cures and both tower trigger branches, with standard
  receiver completions and no traceback. Its added observer was overwritten by the
  connection fallback, so it supplied no mapper snapshots. That instrumentation defect
  was fixed and the proof repeated, without changing server lifecycle behavior.
- Attempt 2 captured **50 lifecycle snapshots**. The original client created six cure
  models and six radius-zero mapper registrations through ordinary 245.
- At 18 s, the explicitly registered spell on tower 37 allowed nested clear: cure 66
  disappeared from mapper and unit lists; the tower's mapper object remained.
- At 23 s, tower 38 without a spell died while cure 67 remained registered and alive.
- Sender and receiver order matched: **248, 362, 248, 249, 249, 248, 249** across the two
  transitions. The client received 350 for all 36 entries and 36 faction-1 timer 351s.
- The client's **361-cell** collision window, including **98 blocked samples**, was
  identical before/after add/removal/release. The tower-37 center remained blocked.
  All four server mask hashes also remained identical.
- Zero receiver traceback, custom observer error or protocol/malformed-packet error.

This proves lifecycle machinery and client mirror behavior. It does not prove attacks,
damage, healing or moving a real hero across the cure positions. Early hostile-hero
audiences and opposite-faction receipt remain source/test-only in this live proof.

## Integrity and documentation

`db_integrity.json`: retained **2 accounts / 2 players**, identical profiles/timestamps/
migrations to before and the accepted baseline. No reset or transient state persisted.
PostgreSQL was stopped again with data retained.

`device_integrity.json`: **113 documents** restored byte-identically, along with neox
config and APK/OBB/native package hashes. The retained guest is unchanged. Original
NPKs and masters were not written; generated staging files were removed. The extracted
host ARM64 library also matches the expected image.

`integrity.json`: client, gateway/proof processes and project PostgreSQL stopped;
22104/22105/22114/22115/55432 are free. Emulator retained. `secret_audit.json` checks
both guests, DB secrets, SDK/device/session values, including these new captures.
Publishable matches: **zero**. `changed_files.json` inventories the reviewable changes.

HANDOFF and ROADMAP now describe this bounded result and independent review as the next
action. Combat operations document the supported lifecycle and opt-in proof. README and
ARCHITECTURE only receive the small related current-behavior corrections. CLAUDE and
earlier accepted phase evidence/tests are unchanged.

## Confidence, gates and next action

**CONFIRMED:** source contracts, passing tests, the two bounded live mechanisms and the
second attempt's client mapper observations, collision neutrality within measured evidence,
preserved database/device state and the release-result fixes.

**INFERRED:** sampled center-distance proximity is an adequate reconstruction away from
the exact trigger boundary. No native AOI/timing parity claim is made.

**UNKNOWN:** exact boundary/tie scheduling, original dedicated server, enemy fog/AOI,
reconnect footprint rebuilding, original GUID sequence and authentic damage gameplay.
Full carried boundaries are in `unresolved.md`.

N1, F2, F4, UDP/KCP, reconnect, SendGameLoaded, D1/D2/D3, OBB and the older process-scoped
dynamic registry remain gated. The next bounded action is **independent review of 7E-1**.
Further implementation scope should follow that review, not an invented later roadmap.
