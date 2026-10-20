# Phase 7J-0 independent diagnosis and erratum

2026-10-20, Sol takeover. **BLOCKED on faction delivery / observed sight records.**
The waypoint transition is resolved for the existing oracle. This is not approval for
Stage B or Stage C. No production implementation or dedicated-server parity is claimed.

This new record corrects earlier findings without changing any historical document,
model, capture, oracle, test, pin, golden or frozen scope. Read it alongside, and as a
correction to, `REPORT.md`, `REVIEW_PACKAGE.md`, `stage_a_audit.md`,
`CONTRACT_CONFLICT.md`, `native_oracle.md` and the DeepSeek handoffs.

## Reproduction and evidence integrity

**CONFIRMED (independent execution):** preserved `fit_rule_v2.py` returns 1 with
**4 exact / 7 failing**, maximum x/z position error **1.6397922820837385**.
The exact cases are C1, C4, C6 and C10. C2 has exact positions but wrong record timing.
The older 5/11 and six-failing claims are incorrect. Even the four matches describe
only the old comparator's limited projection, not full B1 exactness.

The old comparison reads faction 2 only. It also compares AOI and observer records found
in that faction, but discards their identity/speed and replaces non-WALK x2/x3 with zero.
It does not deliberately filter to the mover's WALK/STOP. This matters in C8-near:
the expected faction-2 list contains AOI and a STOP for stationary observer 900002.
The old comparison omits faction 1, faction 0, record `id`, `guid`, `speed`, position
presence after removal, `y` and `o`.

**CONFIRMED (capture comparison):** all 11 case definitions and all recorded frame
payloads, including positions, issued values, observers and every faction's records,
match between the private final capture and the public oracle. Sparse empty faction
lists are the only representation difference. All recorded issued values are True;
there is no unexplained False return in this final capture.

Dataset counts, with their denominators stated explicitly:

- 1,520 frame slots, 1,410 present positions, 110 absent positions after C10 removal.
- 35 case/frame rows with records; 61 nonempty frame/faction lists; 67 raw records.
- The number 61 is not a count of distinct frame rows. Older 49-frame prose and
  coordinates/timings in `native_oracle.md` refer to a different, stale account.

Machine record: `sol-diagnosis-verification-1.json`. The unchanged v2 console reproduction
is retained in ignored `private/sol-v2-verification-1.txt`. Earlier development diagnostics
are preserved separately.

## Waypoint transition

**CONFIRMED (ARM64 static plus exact replay of the existing measurements):**

1. The mapper owns a global clock. Each Update adds dt, and due substeps consume
   integer `1000 / 30 = 33` ms. The clock advances even while a unit is idle or queued.
2. The deferred path queue drains once per outer Update, before the substep loop.
3. A moving path checks arrival before taking the next substep. The target predicate
   uses squared distance less than the stored squared radius, here 1.0. A final
   arrival emits STOP immediately in that substep.
4. An intermediate arrival removes the completed path point and queues trace/path
   continuation. The unit is skipped for remaining substeps of that Update. The next
   Update drains the queue, selects the next heading and emits WALK before movement.
5. An initially complete leg follows the same rule. No C7-specific exception exists.

This replaces DeepSeek's post-step arrival plus manually charged settle-frame model.
There is no separate frame-start arrival test required by these measurements. The
apparent distinction between next-frame and same-frame STOP follows from whether another
substep is due after the movement that first puts the unit within the arrival radius.

| Evidence | Result explained |
|---|---|
| C2/C3 last first-leg movement at frame 12 | Frame 13 detects arrival and queues; frame 14 emits WALK and moves |
| C3 last second-leg movement at frame 33 | Frame 34 detects arrival and queues; frame 35 emits WALK and moves |
| C7 starts on its first surviving target | Frame 0 queues without moving; frame 1 emits WALK and moves; STOP 21 |
| C1/C2 final movement exhausts the frame's budget | STOP on the next due substep, frames 13/34 |
| C3 final frame has budget after one moving substep | STOP in frame 54, after that movement |
| C3 frame 49 | Three due substeps on the global clock, including time spent queued |

There really are stationary transition frames 13 and 34. The older audit's wording
about no mid-leg stationary frames does not establish the clock or emission rule.
Its claim that the clock accumulates only over moving frames is incorrect.

**CONFIRMED (ARM64 static):** trim first selects the nearest input point, then advances
one point if projection along that point's following segment places the unit beyond it.
The surviving suffix becomes the command. This is neither nearest-point-only trim nor
the unrestricted repeated forward-drop rule in v2. C6/C7 reproduce under this rule.

The scalar step is `f32(22 / 30)`, approximately 0.73333335. Two accumulated axial
steps at these coordinates change position by 1.4666748046875. Older text incorrectly
calls that accumulated displacement a single `f32(22 / 30)` step.

### Native provenance

All native work used the installed ARM64 image SHA-256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`,
with a shell hash check before every export. The frozen `ExportMovement.java` also
checks AARCH64 and the mapped-image hash. Existing `arm64-final:/arm64-mapped.bin`
was opened headless with `-readOnly -noanalysis`. Successful logs record discarded
read-only changes. The interactive ARMv7 session was not used.

| Address | Documented semantics used |
|---|---|
| 0xa2df88 (existing export) | Global Update clock; queue service before due substeps |
| 0xa2ea90 | Per-unit substep iteration skips units with queued-work flag |
| 0xa677dc | Path state handler tests arrival before displacement; advances path at intermediate arrival |
| 0xa66a70, 0xa51108 | Trace exhaustion schedules continuation and marks queued state |
| 0xa51068 | Clears queued flag and services continuation before substeps |
| 0xa66cb4, 0xa66dd0 | Resolves remaining path and emits the next leg's WALK |
| 0xa68eec, 0xa6cfdc | Radius-one target predicate construction and strict squared-distance check |
| 0xa28020 (existing export) | Nearest-point selection followed by forward projection and suffix installation |
| 0xa50b1c (existing export) | Faction-mask-dependent record iteration; no basis for unconditional broadcast |

New raw exports remain ignored/private: `sol-native-transition-{1,2,3}.txt` and
`sol-native-arrival-predicate.txt`. Successful headless logs are
`sol-ghidra-transition-{2,3,4}.log` and `sol-ghidra-arrival.log`.
Earlier launcher failures are retained as diagnostics and are not native evidence.
`native_bindings.py` was rerun to a new private output and verified the existing five
exports' image markers and read-only logs. No recovered gameplay Python was executed.

No new device differential was necessary: the existing capture and ARM64 control flow
determine the transition rule. No device tool, overlay, backup or guest operation was run.

## Corrected analysis model and comparison coverage

New `fit_rule_v3.py` is an analysis helper only. It consumes case inputs and computes
the 15 Hz dt grid itself; its simulator does not read expected positions or records.
It uses no case-name branches, fitted coordinates, tolerance relaxation or excluded cases.
The strict native arrival radius is a movement rule, not an acceptance tolerance.

**CONFIRMED (comparison):** all 11 cases reproduce every mover position as four float32
bit patterns (`x,y,z,o`), including absent positions after removal. Maximum x/z error is
zero. All 34 of the mover's own faction-2 WALK/STOP records match frame, identity,
speed, guid and all semantically used coordinates exactly.

This is a bounded movement result. It is not full oracle parity. The same verifier
also compares every raw record and every source-shaped wire record, in order, for
factions 0, 1 and 2, across all 1,520 frame slots. Missing sight/AOI behavior remains
visible as failures, and the program deliberately exits 1. **Full-record exact cases:
0/11; full gate ready: false.** Raw comparisons additionally expose unused pool fields,
which must not be confused with the source's actual wire fields.

The verifier's own-stream diagnostic is explicitly a projection. Its all-record
comparison does not exclude AOI, observers, empty lists, scenarios or factions.
Neutral lists are compared as native observations; the source drops neutral records
before wire delivery, so no faction-0 packet is required or proposed.

## Faction and AOI erratum, and the frozen gate

**CONFIRMED (raw capture and oracle):** the previous claim that a faction-1 observer
receives a faction-2 mover's WALK/STOP at both near and far distances is false.

| Case / faction | Actual measured records |
|---|---|
| C8-near, faction 1 | AOI leave at 0; AOI enter plus fresh current-position WALK at 6; WALK at 14 and 35; STOP at 54 |
| C8-far, faction 1 | AOI leave at 0 only; zero WALK and zero STOP throughout 120 frames |
| C8-near, faction 2 | Initial observer AOI; mover WALKs at 0/14/35 and STOP at 54; observer AOI enter plus observer STOP at 6 |
| C8-far, faction 2 | Initial observer AOI; mover WALKs at 0/14/35 and STOP at 54 |
| Faction 0, all cases | Initial AOI leave records, one per added unit; no WALK/STOP |

C8-near's fresh WALK at 6 has x1/z1 equal to the already updated mover position
(-442, -349.7332763671875). It is not the original WALK from frame 0. The delayed enter
at 6 is observed even though this observer was already geometrically near at frame 0.
A direct Euclidean-radius test alone is therefore not an established delivery rule.
There is no faction-1 AOI at frame 44 in the preserved far case.

**CONFIRMED (scope/source text):**

- A1 and Stage A require all factions' raw records and AOI observations. Those observations
  must remain intact regardless of production non-goals.
- B1 requires exact in-scope positions and record sequence; §4 Emit explicitly includes
  observed cadence and faction set. Faction-1 delivery is essential because the human
  recipient is faction 1. Its missing frame-6 WALK is an in-scope movement discrepancy,
  independently of whether AOI records are implemented.
- Recovered `32acf5e0.py:171-247`, read only as text, drops NEUTRAL before notifications
  but packs AOI for player factions. Neutral observations are not neutral wire traffic.
- §3 defers full AOI/sight, fog, grass and `IsInSightOfByFaction`. This does not authorize
  silently dropping measured player-faction AOI or declaring a partial movement comparison
  full oracle parity. Conversely, this diagnosis does not authorize a full AOI engine.
- A2/§8 requires reporting measured behavior that conflicts with §4. The minimal
  WALK/STOP-only production plan does not yet account for the observed sight refresh and
  faction filtering. Keeping the path geometrically near does not prove immediate sight.

**UNKNOWN:** the exact source-supported bounded sight refresh / faction mask rule and
minimal treatment of observed player-faction AOI under the frozen production scope.
The new model intentionally supplies no invented rule for these. The previously
reported C8 conclusion cannot be used to bypass this gap.

## Verification, preservation and next action

- `preflight.py verify`: 1,886 protected paths, 99 production paths and all inherited
  checks pass. Both authorized production successors remain unchanged.
- `tests-sol-diagnosis-1.json`: **814 run / 813 successful / N1 sole expected failure**;
  zero failures/errors/skips/unexpected successes, coverage complete, golden_error null.
  7I-2 v2, EQ-1 and component seals reproduce unchanged. No tests were added or edited.
- `environment-sol-before-1.json` and `environment-sol-after-1.json`: retained accounts,
  players and migration row hashes match the original entry. PostgreSQL started without
  reset for verification and was stopped afterwards. Initial sandboxed starts could not
  maintain access; the successful start, suite and stop used approved local access.
- `sol-entry-2026-10-20.json` seals every pre-existing public phase file plus HANDOFF
  and ROADMAP. Final preservation checks verify all those hashes and every v4 pin.
  Top-level documents were audited but preserved: the frozen scope does not authorize
  rewriting them in this pass. This erratum owns the corrections to prior phase prose.
- `publication-audit-sol-diagnosis-1.json` records the phase publication audit;
  `sol-diagnosis-pins-v1.json` seals this pass's new public analysis artifacts and private
  evidence references. No staging, commit, push or index write occurred.
- Native device probes and original-client live proof were not rerun. Read-only native
  exports and offline model replay are separate from the regression and live tiers.

Reproduce the corrected comparison (exit 1 is required while full records differ):

```powershell
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/fit_rule_v3.py <fresh-label>
```

**Recommended next action:** a bounded Stage A source investigation of the existing
sight-refresh / movement-pool routing path, using the preserved C8-near/far records as
the acceptance target. Resolve the A2 scope conflict explicitly: specify the minimal
handling of those observed player-faction records while retaining the full-AOI deferral.
Require all relevant faction records, including the visibility-entry WALK, in the gate;
do not reduce B1 to four cases or to faction 2. Only consider another reversible device
measurement if that source/evidence investigation cannot distinguish the remaining rules.

**Verdict: BLOCKED. Not READY FOR STAGE B AUTHORIZATION.** The old waypoint blocker is
resolved for the captured cases; bounded sight-dependent delivery and its scope contract
remain unresolved. Stage B and Stage C remain unstarted pending owner approval.
