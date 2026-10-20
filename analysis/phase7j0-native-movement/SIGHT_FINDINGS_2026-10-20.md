# Bounded Stage A sight and faction findings

2026-10-20. **READY FOR OWNER SCOPE DECISION.** This is a finding and proposal,
not a resolved B1 gate or Stage B/C authorization. Client ARM64 in RUN_ENV_SERVER
remains a stand-in, never evidence of original dedicated-server parity.

The established waypoint result is preserved: `fit_rule_v3.py` and its verification
record were hash-checked, not edited or re-fitted. No contrary movement evidence arose.
All work in this pass is new phase-local analysis, read-only native export or source reading.

## Findings

**CONFIRMED (ARM64 static and existing oracle):** faction delivery is mask-based. Each
ordinary record contains a destination mask; a faction query selects its `1 << faction`
bit. It is not a broadcast caused by MESSAGE_REMOTE or by this map's lack of displayed fog.
An ordinary unit retains its own-faction bit. Sight-map results add enemy-faction bits,
with per-faction last-seen times and fade retention. The native iterator also has a
non-AOI forced-send bypass; this is not evidence that the probe's ordinary records broadcast.

For these cases, the mover initially has mask 4 (faction 2) and the observer mask 2
(faction 1). Near sight adds the opposite bit: both masks become 6. The far case
never acquires the opposite bit during the capture. These masks are supported by the
static mask paths and observed lists; the capture did not directly log mask fields.

**CONFIRMED (ARM64 static):** base unit initialization sets previous/current masks to
0xff, then AddUnit queries the initially empty sight buffers, applies own-faction
visibility and reports the resulting mask delta through 0xa50994. That produces the
initial AOI records with `speed=0` for unseen factions. They are startup visibility
initialization, not evidence that the units were previously visible during gameplay.
They are queued before the path command, explaining their frame-0 positions and order.

**CONFIRMED (ARM64 static):** after an ordinary Update, 0xa5087c computes:

- newly visible bits: current mask AND NOT previous mask;
- newly hidden bits: previous mask AND NOT current mask.

For newly visible bits it appends AOI-enter, then calls the normal movement-record
builder using the unit's current state and those destination bits. A moving path
therefore gets a fresh WALK; an idle unit gets STOP. Newly hidden bits get AOI-leave.
This explains the fresh record without restarting movement or changing its timing.

## Why entry occurs at frame 6

**CONFIRMED (installed ARM64 defaults):** the mapper constructor loads main refresh
200 ms, secondary/full refresh 400 ms, sight fade 800 ms and sight height threshold 50.
These are constructor defaults, not values read back by the probe.
The captured probe creates a fresh mapper and does not call ApplyCommonConfiguration.

**CONFIRMED (ARM64 control flow plus capture):** the sight grid has alternating buffers.
Full refresh draws stationary viewers and the priority-2 fixture. The intervening
partial pass handles the relevant moving priority-0 class, so it does not establish
this pair's cross-faction visibility. When a refresh draws sight, Update returns from
that sight phase without assigning per-unit masks. A following Update with no new
draw applies the buffered sight result to the units. Mask deltas are then converted
to records, after the movement substeps and before GetAllMovementInfo drains them.

| Frame | Elapsed | Sight action for this captured setup |
|---|---|---|
| 0 | 66 ms | Startup AOI-leave records already queued; initial WALK remains faction 2 only |
| 2 | 200 ms | Main/partial refresh; no full draw of this pair |
| 5 | 400 ms | First full refresh draws sight; per-unit mask assignment is deferred |
| 6 | 466 ms | Apply buffered masks at current positions; emit AOI-enter then current-state WALK/STOP |

The frame-6 number follows the default configuration, dt grid and sight-phase order.
It must not become a literal frame-number special case. The source-derived clock trace
in `sight-evidence-final-2.json` obtains the same frame without reading the observed entry frame.
That trace models refresh scheduling only, not sight rasterization or complete visibility.

**CONFIRMED (recovered source, not runtime measurement):** server startup in
`49a0d5ef.py:396-427` changes main/secondary to 100/100 ms, fade to 350 ms, and the
Marvel height threshold to 12. It also applies a grass-blocking setting. The Stage A
probe did not apply this configuration. Under the same simplified startup/draw conditions,
the static clock predicts first post-build mask application at frame 2 (200 ms).
That is **INFERRED for that configuration**, not a new native observation, replacement
oracle, or claim about the unavailable dedicated server. Do not copy frame 6 into a
different configuration and call it source parity.

## C8-near and C8-far

**CONFIRMED (preserved final raw capture and oracle):**

| Case / faction | Native records returned by the faction query |
|---|---|
| Near / 1 | Mover AOI-leave at 0; mover AOI-enter then WALK at 6; WALK at 14 and 35; STOP at 54 |
| Near / 2 | Observer AOI-leave then mover WALK at 0; observer AOI-enter then observer STOP at 6; mover WALK at 14 and 35; mover STOP at 54 |
| Far / 1 | Mover AOI-leave at 0 only; no WALK or STOP throughout 120 frames |
| Far / 2 | Observer AOI-leave then mover WALK at 0; mover WALK at 14 and 35; mover STOP at 54 |
| Both / 0 | Initial AOI-leave for mover and observer only; no WALK/STOP |

The near observer is stationary. Its frame-6 STOP is a visibility-entry snapshot to
faction 2, not a stop command or movement of the human rocker path. Faction 2 continues
to receive the mover's own records because own-faction visibility is retained.

The mover's sampled separation from the near observer ranges from 27.7248 to 54.1890
units; far ranges from 387.4481 to 418.5589. Both units have sight 100 in the probe.
The far pair cannot reveal each other through these local sight ranges, and the captured
lists show no other source granting the relevant opposite bit. The near pair does gain
the bit after the first full refresh. **Do not generalize this into a Euclidean-distance
visibility implementation:** the native path rasterizes map cells with height/blocking,
buffering, masks and fade rules. Its observed near/far result is confirmed; a general
replacement query is not established by this experiment.

At near frame 6, faction 1 receives these source-shaped records, in this order:

```text
[900001, 4, -44200, -34973, 1]
[900001, 1, -44200, -34973, -44200, -34000, -47200, -34000, 2200]
```

WALK x1/z1 is the post-Update current position, not the original command position.
The native builder retains the current and following path targets. It does not
restart the path or send a teleport. At frame 54 the faction-1 STOP is:

```text
[900001, 2, -47198, -36934]
```

The captured near entry-to-STOP window is 3,200 ms and contains 47 distinct authoritative
positions, including two later waypoint WALKs. This is sufficient time/segment coverage
in the native oracle for the existing live criterion. It is **not original-client live
proof**: rendering, delivery and receiver health remain Stage C gates.

## Raw pool, source records and wire

**CONFIRMED (ARM64 static):** records occupy reused 52-byte pool slots. Allocation fills
identity, position, type, flags, destination mask and other common fields; WALK then
fills its path targets and speed. AOI does not initialize unused path-target fields.
Cleanup resets the pool count, not the slot bytes. The pre-sight pass removes older
WALKs for the same unit within that pool pass and compacts the remaining records.

This explains the near observer's frame-6 AOI carrying the mover's old x2/x3 values:
those bytes survived pool reuse. They are not a path for the observer. Its immediately
following STOP is likewise an idle-state snapshot, not an instruction to walk that path.
Reimplementing allocator residue would add no source-visible behavior.

**CONFIRMED (recovered source):** `32acf5e0.py` executes Update, mirrors positions,
queries player factions and NEUTRAL, then clears the native pool and processes the
copied records. GetMovementInfo drops unknown/dead units, handles TRANS separately,
and discards ordinary NEUTRAL records before notification. There are no TRANS records
in this oracle. For the projection here the probe's added mover/observer are treated
as known live units, corresponding to the scripted fixture and registered observer.

| Record | Fields packed by source |
|---|---|
| WALK | id, type, x1/z1/x2/z2/x3/z3 times 100 truncated toward zero, speed |
| STOP / TELE | id, type, x1/z1 times 100 truncated toward zero |
| AOI | id, type, x1/z1 times 100 truncated toward zero, speed as visibility flag |
| NEUTRAL ordinary records | No player notification |

The record's `id`, not its auxiliary `guid`, is the wire unit identity. Opcode 6 carries
one nonempty list per faction in the source envelope `[records, 6]`. The client receiver
consumes AOI's visibility flag, then WALK/STOP state. **AOI-enter alone does not resume
walking:** the current-state WALK emitted after it is necessary for this path.

Across all 11 cases, the inventory contains **67 returned faction-list records**:
54 player-faction records and 13 neutral records discarded before transmission.
These counts include the same underlying record returned to multiple factions.
The inventory projects existing observations; it is not a new predictive sight model,
an independent production implementation test, or B2 frame-byte verification.

**Additional A2 conflict:** §4 requires records in GUID order. Near/far frame 0's
faction-2 list is observer 900002 followed by mover 900001. The recovered sender does
not sort this list. Source/native emission order must be preserved to match the oracle;
global GUID sorting would change the required sequence. Within a native scan, units
may be visited in GUID order, but that is not a global ordering rule for all pool records.

## B1 boundary and the minimum fixture behavior

The explicit deferral of full AOI/sight does not make faction-1 delivery irrelevant.
The original-client recipient is faction 1. Ignoring its AOI and entry WALK, or copying
all faction-2 movement into faction 1, contradicts these measurements and the source.
Likewise, requiring byte equality of unused AOI pool fields would demand internal slot
history that the recovered sender never exposes.

The minimum receiver-facing behavior is a per-unit visibility mask and delta lifecycle:
own-faction records remain available; a newly entitled player faction receives AOI-enter
then a current-state WALK/STOP; unseen factions receive no ordinary movement; subsequent
movement reaches the entitled faction; leaves use AOI-leave; neutral records are never
sent. The observer's visibility-entry STOP must remain represented in the relevant
acceptance stream. No movement command to the human path is needed.

The harder, separate question is **where the entitlement mask comes from**. Native uses
the sight grid, refresh buffers and fade state. The minimum record reducer does not
prove that geometry. Recovered source also has an explicit visibility entitlement path,
`AddUnitSightByFaction` / `SetInSightFaction` plus NotifyUnitSight 143, but the captured
cases did not exercise it. Using that path would change the experiment and live scope;
it is not a free substitute for the frozen C8 acceptance target and is not proposed
as an automatic bypass.

The recommended, narrowly bounded decision is in `OWNER_SCOPE_PROPOSAL_SIGHT_v1.md`:
clarify B1's observable fields, preserve every case and both player-faction streams,
allow only the fixture/one-observer visibility subset if it can be source-proven for
the constrained clear-ground setup, and correct §4's global GUID-sort requirement.
It does not approve an AOI engine, recorded-frame lookup, unconditional broadcast,
externally supplied oracle masks presented as reproduced sight, or production changes.

**UNKNOWN / still required:** a source-supported implementation of that constrained
mask eligibility, and its complete offline replay. Default-native and recovered-server
configuration profiles must not be conflated. No full B1 pass is claimed in this pass.

## Evidence and preservation

ARM64 image hash:
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
Mapped hash: `cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`.
Exports use hash-gated `export_native_sight.py`, the unchanged frozen exporter,
`arm64-final`, `-readOnly -noanalysis`, and verified discard markers. Interactive
ARMv7 was not used. Raw exports are ignored under `private/`; public metadata hashes them.

| Native address | Evidence role | Export metadata |
|---|---|---|
| 0xa50240, 0xa4f934, 0xa5087c, 0xa427ec | Pool fields/reuse, dedup, mask delta, sight-phase timing | `sight-export-pool-1.json` |
| 0xa42980, 0xa42ef0 | Full/partial raster scheduling and per-unit mask assignment | `sight-export-refresh-1.json` |
| 0xa6f8b4, 0xa50c90, 0xa434cc | Own bit, last-seen/fade, record iterator, sight contributions | `sight-export-settings-1.json` |
| 0xa2c900, 0xa2c914, 0xa2ebe4 | Config offsets and EnableSightMap's record filtering switch | `sight-export-config-2.json` |
| 0xa255b4, 0xa3fe6c | Constructor defaults and initially zero sight buffers/counters | `sight-export-defaults-2.json` |
| 0xa65b44 | AddUnit initial mask query and initialization record call | `sight-export-unit-2.json` |
| 0xa50994, 0xa6f6a0, 0xa43298 | Initial mask delta, 0xff base masks, buffered sight query | `sight-export-initialization-1.json` |
| 0xa50b1c, 0xa50638 | Faction filtering and current-state WALK/STOP builder | Preserved producer/pool exports |

Recovered source was read as text only: `32acf5e0.py:81-116,171-247`,
`49a0d5ef.py:396-427`, `d2fcdf88.py:184-219`, `7d81771c.py:274-295`,
`4734ca0b.py:593-597`, `2268c82d.py` opcode 143. Their hashes are recorded.
Auxiliary boundary-search exports and the empty Ghidra reference query are preserved
as diagnostics; they are not used to infer missing behavior.

- `sight-evidence-final-2.json`: full case/faction inventory, source projection,
  configuration provenance and clock trace; no native sight parity claim.
- `sight-entry-2026-10-20.json`: takeover preservation snapshot.
- `sight-preservation-final-1.json`, `sight-analysis-pins-v1.json` and
  `publication-audit-sight-final-1.json`: final integrity and publication checks.
- Preflight verifies 1,886 protected paths and 99 production files. Established movement
  evidence and all prior public records remain unchanged. Frozen scope remains unchanged.
- No database, device, overlay or guest operation was performed. No new device probe
  was needed to explain these records. Any future probe requires separate permission.
- Full suite not rerun: no production/test/golden/pin changed. The previous independent
  result remains 814 run / 813 successful / N1 only, `tests-sol-diagnosis-1.json`.
  Native static analysis and this source projection are separate evidence tiers.
- No Stage B/C, staging, commit or push. No top-level status rewrite: the frozen scope
  leaves that owner-controlled; these new findings/proposal own this pass's status.

**Verdict: READY FOR OWNER SCOPE DECISION, not READY FOR STAGE B AUTHORIZATION.**
