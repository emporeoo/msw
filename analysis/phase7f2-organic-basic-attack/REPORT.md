# Phase 7F-2: one organic melee basic-attack path

2026-10-17. Committed baseline: `43610220b134c4ef8682dc51fe90df3385257960`.

## Verdict

**BOUNDED-COMPLETE, independent review pending.** The original attack control, operated
with real ADB UI gestures, naturally selects the stationary enemy 4039. Its genuine
489 starts hero 1001's configured 100101 physical attack. Source animation crossings,
server repeats, a real movement/297 stop, resume, eleven hits, one death and one
38-gold/52-EXP settlement are confirmed in the retained original client.

This is reconstruction from recovered client Python/data, not original dedicated-server
parity. Placement is controlled. There is no injected cast, submitted analysis damage,
type-7 fallback, AI, chase, general skill runtime or collision mutation in the proof.

The final attempt's private evidence writer failed after the minimum live checks,
including three later reward-retaining syncs. The optional six-second aggregate is
absent. This limitation is retained below and in `capture_fault.json`; it is not a
clean driver-termination claim.

## Prerequisites and scope

**CONFIRMED:** HEAD is the required 7F-1 commit. Pre-existing changes were only the
documented HANDOFF correction and `analysis/next-basic-attack-scope/`. The attachment
matches that SCOPING.md exactly. All inherited locks verified before production edits:
54 source, four data/reader, 14 tool, nine implementation/test, 53 inherited-test,
two observer and 47 scoping-source entries. All 44 committed 7F-1 closure files match
the baseline. No private/proprietary file was tracked or staged. See `prerequisites.json`.

The pre-existing HANDOFF bytes and diff are preserved in phase evidence. Canonical
HANDOFF maintenance then resumes under this implementation prompt's authorization.
The scoping folder and accepted earlier phase evidence remain unchanged.

Required operating, architecture, operations, scoping and accepted 7F-1 closure
documents were read. Recovered Python was inspected as source/data only. The accepted
restricted AST/literal/arithmetic readers extract the bounded data; recovered game
code is not imported or executed on the host. No native analysis or probe was run.

## Implementation

Seven production files changed:

| File | Responsibility |
|---|---|
| `attack_input.py` | Original 489/BTN_SPELL two-item atk1 form, metadata and owner checks; real 297; null resend no-op |
| `basic_attack.py` | Match-owned bounded command/cast/repeat state, source animation crossings, movement gating, physical calculation and FX/vision |
| `basic_attack_data.json` | Selected hero/spell/stats, three animation rows, inactive modifier defaults and conservative secondary-swing exclusion bound |
| `combat_damage.py` | Hero resources, separate physical entry, shared HP application, retained death-drain candidates and faction-filtered cursors |
| `gameplay_start.py` | Session-owned input, movement gating, actual frame deltas and faction delivery |
| `paired_match.py` | Shared attack ownership, consistent movement locking, per-owner disconnect cancellation |
| `static_world.py` | Bind the ordinary world catalog for isolation checks |

`test_phase7f2_attack.py` adds 47 tests. RuntimeGuids, movement.py, collision, mapper,
fountain, replication, sync, persistence and accepted damage data are unchanged.

**CONFIRMED source contract:** only human hero 1001/level 1/faction 1/current atk1 100101,
with AD100 and effective speed 1.001, and the exact registered enemy 4039/level 0/type 4/
subtype 42/faction 2/maxHP 1226 are executable. Unsupported selection, spaces/layers,
immunities, active modifiers/callbacks, shields and reward states fail closed. Registered
identity and fixed supported faction are bounded guards, not new claims about general
source hit-time faction filtering. Hit processing does not repeat visibility/grass
selection checks. Out-of-range requests do not chase or spend cooldown.

The source start bound is center distance **<27.5**, using target model_radius2.5.
The independent hit bound is **<=52.5**. Neither uses collision radius 3 or observed
native radius 4. Secondary damage is bounded by rejecting a nonempty conservative
85-unit circle, containing the source fan plus the largest registered catalog model
radius 60 (containment is INFERRED: the fan query is native `mapper.Aggregate`, not
inspected). No secondary victim is silently suppressed. The live driver additionally
requires every other hero to be farther than 110 from the placement.

No 516 was sent in either combat attempt, so no lock-input implementation was added.
Other well-formed skill forms remain explicit unsupported inputs. Malformed/foreign
ownership follows the existing validation error path. No new RPC or network field exists.

## Timing, commands and movement

**CONFIRMED from source, independent tests and final live observation:**

- attack1/2/3 hit events 201/202/195, POST_CAST 300/301/300, end 1000 animation ms.
- Cooldown `int(1000/1.001)=999`; full server animation rate 0.9099172802472503;
  183 wire rate 90. The server does not schedule from the quantized wire rate.
- Source integer conversion occurs on every update, with +1 when conversion leaves
  time unchanged. Commands run before animation events. A newly started animation
  advances to 1 in its acceptance frame; later updates use actual movement deltas.
- In this 15 Hz run, each hit crossed from 181 to 241 animation ms, **267 simulated ms**
  after cast start. That observed crossing is independently recomputed from source
  rules by `summarize_live.py`; no fixed 221-ms damage timer exists.
- Same-target packets cannot accelerate cooldown or create parallel casts. Eleven
  casts followed two actual attack packets. The final index sequence was
  `0,1,2,0,0,1,2,0,1,2,0`, including the >3000-ms pause reset.
- Cast start faces the victim and stops movement. MAIN_CAST blocks normal steering;
  a new POST_CAST movement command may end the cast with MOVE. The source 170-ms
  early-rocker exception and direct 297 distinction are covered by tests.
- Real 297 stops future repeats while an already valid pending hit may finish. The
  final UI gesture leaves HP 826 unchanged between server ticks 60266 and 63000,
  with repeat state empty and movement resumed. A later real button press resumes.
  *Review correction:* live, the 297 arrived 9 ms after hit 4 and was followed by
  rocker-downs, which also stop repeats in source and broke POST_CAST with 84 MOVE.
  Live therefore confirms a real 297 as the first stop signal, not 297 in isolation
  or a pending hit surviving 297; those two are source/test CONFIRMED only.
  The 1000-ms live repeat cadence assumes input/auto-attack runs in the same frame
  before command processing; that external order is UNKNOWN (see FINAL_REVIEW.md).

The 15 Hz cadence and dropped-stall-time policy remain development reconstruction.
Original external scheduler frequency/ties remain UNKNOWN.

## Physical HP, death and NB-1

**CONFIRMED:** a distinct physical entry requires one active cast's actual hit
crossing, consumes it once, derives source 20 AD times power 1, applies source integer
clamps/truncation, and uses physical type 1 with flags F/T/F/T. It never calls the
controlled type 7 API. Both callers share the internal HP/batch/death/reward machinery.
Cast GUID, real caster, spell 100101, target and hit-event provenance are retained.

The source DirectKill check uses pre-hit health strictly below `max_health*.2`, with
no-wave cutoff 0. Ten 100-point hits then one 226-point hit produce:

`1226 -> 1126 -> 1026 -> 926 -> 826 -> 726 -> 626 -> 526 -> 426 -> 326 -> 226 -> 0`.

253 is immediate at exact zero; 252 retains signed overkill semantics for controlled
actions. FX 58 flushes after the frame damage batch. 258 precedes 248;249 follows on
the next advance. Gold 338 and EXP 52 persist in authoritative state and later 235s.
There is one mapper release and payout. No death/reward implementation is forked.

**NB-1 CONFIRMED by tests:** reward eligibility is re-evaluated at drain time. On
unsupported state, the current and all unprocessed candidates remain in order,
with one replaceable blocked diagnostic. There is no partial payout/release or
escaping UnsupportedCombat exception. Repeated invalid frames do not grow the queue
or diagnostics. A later valid state settles exactly once; teardown clears pending work.

Default FX are retained. Source/test evidence confirms victim-faction-only 238 with a
fresh shared-allocator sight GUID. No faction 2 human is present, so the attacker
correctly receives no 238. Full server sight/AOI is outside the visible fixture claim.

## Live evidence and capture limitation

One retained client, one fresh backup/restoration cycle:

1. Attempt 1: wrong watcher argument, account setup stopped before combat. No attack claim.
2. Attempt 2: authentic selection/input, eleven physical hits, visible first bar change
   and lethal rewards. The observer's `main.level` lookup raised; its state output
   is not accepted for installed stats/timing. A too-small joystick gesture failed
   to exercise cancellation. Both defects were retained, not relabelled as proof.
3. Attempt 3: listener-only setup, canceled before connection to load the final cast
   consumption guard and source-derived exclusion bound. No combat claim.
4. **Attempt 4:** corrected read-only `lv` observer and final production implementation.
   Original UI selection chose GUID 72. Actual packet:
   `[EXT43(11),3,[1,72],false,null,true,null,489]`. Human hero GUID11, target 72;
   cast GUIDs 73, 75, 77, 79, 81, 83, 85, 87, 89, 91, 93. These are observed allocations, not constants.

Attempt 4 confirms installed 1001/level 1/current 100101, AD100, speed 1.001, mana 330,
zero selected attack modifiers, all three installed timing rows, victim armor 0 and
model_radius2.5. The observer's unused `no_select` lookup returned None; it is not
used as a measured flag value. Actual natural selection and ordinary 245 are proven.

The original receiver completes eleven 85/183/84, eleven 58, ten 252, one 253 and one
258/248/249. HP is 1226 at the first 183 and 1126 after the first hit. Screenshots show
the airborne swing, physical 100 text and shrinking bar; final 226, death pose, +38
and HUD338 are visible together. Initial full bar is hidden. The immediate selection
HUD briefly shows 1000/1000 before refresh; its cause is UNKNOWN and no initial full-HP
HUD claim is made. Initial 1226 comes from the client unit observer.

Death/deletion client ticks 108033/108103 preserve order. Three later client and
server 235s retain gold 338/EXP 52. No client receiver traceback, observer error,
unresolved reference, malformed packet or protocol error occurred in the final attempt.
Six cures remain. All four server masks and the client 361-cell/98-blocked window are unchanged.

After those three syncs, the private EvidenceWriter raised WinError 5 replacing
gameplay.json. The final six-second aggregate was not written. Immutable attack-state
files, the readable raw journal, client log and screenshots establish the checks above.
An isolated probe reproduces WinError 5 when a reader holds the destination open;
the original collision with the frequent screenshot poller is **INFERRED**. Production
capture code was not changed. Future analysis watchers should read immutable state
files, avoiding this mutable-file polling pattern. This is recorded as a capture
limitation, not a clean shutdown or an unexplained combat failure.

See `live_proof.json`, `visual_qa.json`, `capture_fault.json` and ignored `private/`.

## Tests, ownership and integrity

**465 run, 464 pass, one intentional N1 expected failure:**345 combat, 101 dev,
19 real PostgreSQL. Zero other failures/errors/skips/unexpected successes.47 new tests.
The earlier checkpoint record is 458/457/one N1. No accepted test or tolerance changed.
Final runner verifies 80 source, six data/reader, 55 inherited-test and 44 prior-evidence
locks. Final manifests additionally pin production and phase tools.

Real registered peer fixtures and eight-thread calls prove once-per-tick advancement,
owner rejection, complete delayed cursors, recipient filtering and survivor/final
disconnect behavior. Shared movement uses shared->combat lock order. New attack
frames return before socket sends. Existing F2 remains carried. Shared unit/cure/cast/
sight allocation is non-reusing; RuntimeGuids itself is unchanged.

All 113 device documents, neox and APK/OBB/NPK/native hashes restore byte-identically;
guest unchanged, generated staging removed, client stopped. Retained PostgreSQL
returns to its initial stopped state, with two accounts/two players and unchanged
profiles/timestamps/migrations. No reset or combat persistence. Relevant ports and
phase processes are checked by `verify_integrity.py`. Secret audit and final hashes
are in the phase records. No commit or push was made.

Not rerun: native probes, two-client live combat, previous tower-release live triggers.
Their earlier evidence is retained, not promoted to a new gameplay claim. Native
radius 3 input versus observed 4 remains UNKNOWN. Carried N1/F2/F4/UDP/KCP, reconnect,
SendGameLoaded/results, D1-D3/door 68, full fog/AOI and concurrent production-match gates
remain. Next action: independent review of this package, with no later milestone started.
