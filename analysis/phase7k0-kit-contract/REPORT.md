# Phase 7K-0: kit contract and oracle spike

**Opus-reviewed: READY FOR OWNER CONTRACT DECISIONS** ([FINAL_REVIEW.md](FINAL_REVIEW.md)). Review
corrections are applied in place and summarised under "Review and next action". Implementation
acceptance and owner geometry decisions remain pending. No production code, accepted test,
golden, pin or historical evidence was changed. Nothing was staged, committed or pushed.

## Entry and authority

The accepted master scope v2 and `7K0_OUTLINE_v2.md` govern this work. Entry HEAD was the actual
owner scope-publication commit **d13025f1f4d22f19052439479073f666bc2c66c7**, on `main`, containing
7J-2 commit `94ae3ce`. The old HANDOFF/ROADMAP statement that scope publication was uncommitted
was stale. `implementation-entry.json` records the empty index, all 2,458 tracked file hashes,
1,886 inherited protected paths, goldens and stopped database entry state.

The retained database was started without reset. Entry suite: **983 run / 982 successful / N1**.
The old runner's obsolete HEAD lock was adapted in memory to the verified owner descendant;
successor authorization still resolves against its original owner commit. Content checks were
not relaxed. No recovered client Python was imported or executed on the host.

## A: source-derived pipeline and contract inventory

CONFIRMED: the promoted restricted reader resolves installed active-1327 source before P4-repaired
base and published base. `source_lock.json` gates 437 selected source files and seven project inputs
before interpretation. Literal tables and single-argument arithmetic lambda ASTs are interpreted;
calls, attributes, comprehensions, conditionals, extra arguments and nonnumeric constants fail closed.
Python 2 integer division is preserved. No `eval`, recovered module import or transpilation is used.

Outputs reproduce byte-for-byte with `--check`:

- 32 pool `kit_data` files, including 1001; spell/buff/missile/shape/damage/force/knock rows,
  charge/switch/shared cooldown fields, animation events, and AI parameter rows.
- 13 checklists: seven 1001 scripts, recall, return_end, common_lv_up, Flash, Heal and the
  additionally required home-speed helper. All 147 `Action_*` sites match an independent lexical
  count. Functions, event registrations, yields and custom keys are enumerated.
- 43 roster-weighted case-matrix rows across all 91 kits, including data variants, defaults,
  parameter extrema and behavioral cases. `case_coverage.json` distinguishes measurements from
  unresolved source/native enum binding.
- 629 notification classes, 107 conservative reachable/input names (106 with a notification class;
  `NotifyUI` has none), zero parse failures.
  Receiver types, defaults, direct IS_SYNC branches, custom pack/unpack flags, call sites and
  observed training argument types are retained. Broad nested containers stay explicitly typed
  as unions; narrower payload domains remain a source-guided port responsibility.
- Eight independent 1001 comparisons agree with accepted basic attack, hero combat and economy
  data, including level growth 1-18 and animation-event times. The old basic-attack victim radius
  2.5 is not confused with the hero's model radius 5.5.

Two earlier reader assumptions required correction: empty tuple AI rows represent empty data, not
extraction errors; animation data is a list table keyed by model ID. All 32 animation records exist.
Five heroes have no own AIHeroParamProto row: **1035, 1042, 1055, 1060, 1075**. They remain `null`,
not fabricated defaults. Their runtime fallback is for the later AI investigation. Nineteen rows
in the source AI table are explicitly empty. Generated public data excludes recovered UI prose.

## B: authentic input receipt

CONFIRMED: three original 489 action-3 requests for recall/Heal/Flash, two opcode-124 learning
requests, and a fresh original opcode-1455 summoner-change request with info type 1. Public decoded
examples and raw hashes are in `input_oracle.json`; details are in `input_contract.md`.

The server refused all three unsupported cast forms. Learning remained unhandled, so spl1/spl2/spl4
online buttons stayed locked; each attempted skill gesture has screenshot evidence and an explicit
not-emitted result. Charge/orientation/direction actions 5/7/8 did not emit in that fixture. EQ-1's
seven items have no active spell, so action 4 was absent. These absences do not establish protocol
support for other heroes. No synthetic input fills a missing wire observation.

The original summoner swap attempt accidentally captured skin changes instead. The final session
pressed Swap and Use and confirmed `[player,1001,1,[10005,10009],1455]`. Opcode 486 was independently
identified as progress traffic, not learning. Those corrections are preserved in the report trail.

Installed-client dummy packer probe and normalized bytecode independently refute the earlier audit's
general trailing-default-trimming claim: `NewPackParams(7,None)` retains both arguments. The three
actual 489 receipts retain the trailing `None`. This matters to the 7K-1A generic packer.

## C: native oracle and proposed contracts

CONFIRMED: exact installed ARM64 hash, RUN_ENV_SERVER, FPS 30, original obstacle table,
static buildings/collision, original sight settings, fresh mapper for every case and repetition.
Final captures contain **149 unique cases / 298 repetitions / 21,030 frame or query records**,
zero probe exceptions, all finite values, and identical decoded repeats. Raw captures and build
hashes are sealed in `native_kit_oracle.json`.

`CONTRACT.md` and `native_model_comparison.json` propose **38 GX / 50 GB / 61 GM candidate
case projections** (39/50/60 before review reclassified the defective crowding fixture), with seven
family-level open GM entries. All projections hold only on the measured domain: ±x headings at speed
100, orientation-0 shapes, x-axis motion and |coordinate| 126 to 350. Proposed position bounds reach
0.000031 units, direction 0.000019, speed 0.000001; event-frame tolerance is zero. Bounds are
not approved acceptance criteria. General routing differences of 5.75/6.65 units are explicitly
model failures, not enlarged GB tolerances.

The native work independently resolved the penetrate landing branches, actual flying sub-tile
behavior, trigger enter/leave timing, per-faction invisibility/true sight, projectile acceleration,
direction-getter quirks, near-tangency hit/miss boundaries and direct hero WALK/STOP behavior.
It also identifies the remaining ordered-shape, large-query, track-resource, terrain-callback,
full-source force/knock, general route and AOI gaps. No full-kit native parity is claimed.

Important methodological corrections are in CONTRACT: class-12 artificial buildings are passable
under the original table; SetFlying alone is not the flying layer; source missile type integers do
not choose the native AddBullet type without Action_* overrides. Exploratory bad registrations,
early NaNs and an address-zero read-only export remain private diagnostics, never final evidence.

ARM64 static exports use only read-only `arm64-final`, noanalysis and verified discard markers.
The interactive ARMv7 program was not used. Existing 7C-9/7J-0 contracts are unchanged.

## D: bounded Hero Training pilot

**NO-GO for an unconditional full tier-T sequence oracle.** Four natural casts per pilot, heroes
1001 and preflight-selected ranged 1014, with no staging, seed or GM interaction. Final traces contain
**20,182 and 16,937 records** respectively. Own notification names are stable, but 1001's event
sequence differs at the same natural level and HP/mana arguments vary. No event is filtered out
to force agreement. `trace_pilot.md` states the diagnostic-only reuse boundary and capture cost.

The initial observer's gameplay-class-reload gap was repaired before the training pilots. Leaving
local training also exposed the current hall gateway's ended-match precondition on LeaveCombatGame.
The second pilot used a fresh restored session; no production fix or staging was introduced.

## Validation and preservation

Final full suite: **997 run / 996 successful / N1 sole expected failure**, zero other failures,
errors, skips or unexpected successes. This is all 983 inherited tests plus 14 phase-local tool tests,
with 126 historical test-source pins. `tests-final-windows.json` and its inherited record carry the
exact results and component golden verification.

An earlier UTF-8-mode rerun had 3 failures/2 errors in inherited CP1252 approval-record tests.
The record is retained as `tests-final.json`; the runner now starts the inherited suite with
`-X utf8=0`, matching the passing entry environment. No accepted byte or assertion was changed.
The final Windows-mode rerun passed. All six offline reproduction commands passed.

Nine device sessions restored every one of the 113 documents, configuration and original packages
byte-identically, with the retained guest unchanged. Raw backups remain ignored/private.
PostgreSQL account/player/migration fingerprints agree before and after; database data was never
reset and PostgreSQL was stopped again. `preservation.json`, `service-after.json` and
`secret_audit.json` record final checks. HANDOFF/ROADMAP alone update current project state.

No prior native probes or old live-client goldens were rerun; the new native sessions and two new
training pilots are distinct evidence tiers. No production ability, equipment, bot, networking or
other milestone was implemented.

## Review and next action

Opus reviewed and corrected this package ([FINAL_REVIEW.md](FINAL_REVIEW.md)). Corrections:

- `path-crowding` was a fixture defect (crowd units `SetNoObstacle`) and is no longer GX.
- The native domain (±x headings, orientation 0, x-axis motion, |coordinate| 126 to 350) is now stated on
  every affected row. GB residuals are one float32 ULP and scale with coordinate magnitude.
- C-FORCEMOVE measured only the penetrate branches. The non-penetrate path, including 1001 spl2 needed
  by 7K-1A, is open. C-KNOCK has 18 track-resource rows.
- C-SHAPE is narrower than stated. Hostile static buildings explain every large-query mismatch, and
  on-grid membership and distance order reproduce in 33/33. Tie order, rotation and `AGGREGATE_IS_SIGHT`
  stay open.
- The trace NO-GO stands, with corrected reasons: timing jitter and ambient buff events, not same-level
  state drift.

Owner decisions are still required for proposed GB numbers and every GM primitive. The seven
exception-register entries remain open work, never completed heroes or reduced coverage. 7K-1A
must not start until the owner resolves C-SHAPE and the 1001 spl2 non-penetrate LEAP (FINAL_REVIEW §8).
