# Phase 7J-2 review package

**READY FOR OPUS REVIEW.** Sol's implementation and required validation are complete.
Independent Opus review and owner acceptance are pending.

## Scope and baseline

Owner authorized Sol to implement only continuous minion waves under
`PHASE7J2_DEEPSEEK_IMPLEMENTATION_HANDOFF.md`. HEAD was independently verified as
`213347257fbb61f8634431d24cfa44169bc39489`, `main`, empty index, clean tracked tree.
No staging, commit or push. Unrelated untracked phase folders are preserved.

## Review order

1. Read REPORT.md, SOURCE_FINDINGS.md and unresolved.md for claims and boundaries.
2. Verify `implementation-entry.json`, `implementation_pins_v9.json` and
   `preflight.py`. Historical content checks retain 2,135 analysis/test paths,
   1,886 older protected paths and 154 frozen 7J-0 files, without obsolete HEAD locks.
3. Inspect the 13 scoped production successors and two new wave-schedule files.
   The reason for every production file is in REPORT.md and the pins.
4. Inspect the independent extractor/data oracle tests, scheduler, special combat,
   rewards, passives, paired-session, OVER and retention tests under `tests/`.
5. Read `tests-final-6.json` (979 run / 978 successful / N1 only), final performance and natural-lifetime
   records, first-wave successor record, continuous golden and replay.
6. Read each `live-acceptance-*.json`, device restoration, final integrity,
   service and publication audit records. Raw original-client evidence stays ignored.

## Acceptance mapping

| Gates | Evidence |
|---|---|
| G1-G2, R1 | Independent 30-minute push oracle, limited-event removal, paired concurrent/stale polling tests |
| G3 | All 816 level rows, independent 245 mods, speed 261/WALK, cap and DirectKill tests |
| G4 | Delayed once-only enhance branches, born-and-died skip, hero exclusion and no take reduction tests |
| G5 | All six production tower-death triggers, permanent lane switch, three-tier-3 buff/full-health tests |
| G6 | Siege/super spell timing, ranges, missile flight, tower priorities/indices and super building approach tests |
| G7 | Per-level human last hit, sharing/pool, special soldiers and natural overlapping-wave deaths |
| G8, R5 | Real paired rocker/attack, hero death/respawn, source KILL_BASE, surrender, teardown and fresh allocation tests; natural lifecycle record |
| R2-R3 | Match allocator, launched-missile identity collision rejection, per-unit cleanup and attribution retention tests |
| R4 | Slow two-session consumer and recorder tests, absolute cursor compaction, zero retained drained entries at benchmark checkpoints |
| R6 | `performance-final-v2.json`, full 1,800,000 ms / 27,000 frames, inputs unchanged |
| R7, V2 | First-wave v3 byte-identical to v2; historical golden replay and full no-wave suite; continuous prefix through 37,933 ms |
| V1 | `tests-final-6.json`: 979 run / 978 successful / N1 sole expected failure; retained PostgreSQL; zero exclusions |
| V3-V5 | `live-acceptance-attempt-3-final-v2.json`: LW1-LW8 and packet correspondence pass; original-client logs, videos/screenshots, exact level-1 rewards, surrender/results/hall/fresh wave, and restoration records |


## Final evidence records

- `tests-final-6.json`: 979 run, 978 successful, N1 sole expected failure; no
  failure, error, skip, exclusion or unexpected success. Includes 53 new tests.
- `data-determinism-final-1.json`: two fresh byte-exact extractions, all 44 events,
  16 units and 816 level rows against an independent source oracle.
- `first-wave-successor-v3.json`: first-wave v3 equals accepted v2 byte for byte.
  `golden_continuous_v1_replay.json`: two exact replays and first-wave prefix.
- `performance-final-v2.json`: full 30 minutes / 27,000 frames, mean 7.511719 ms,
  p99 29.0233 ms, max 45.3689 ms; 339 peak live soldiers and empty drained journals.
  Raised benchmark base HP is disclosed; production soldier/tower stats unchanged.
- `natural-lifetime-final-v1.json`: unstaged base HP, KILL_BASE at 571.066 seconds,
  OVER freeze, once-only shutdown and empty teardown.
- `live-acceptance-attempt-3-final-v2.json`: all eight live gates pass. Exact receipt
  timing on waves 0/1/2 in all lanes, level scaling/siege, two 39/57 human last hits,
  staged top-tier-3 super, surrender and original results/hall/fresh level-0 wave.
  18,193 receiver completions, zero exceptions or unmatched records. Model 6/7 and
  lifecycle visuals are identified by hashes in private `video-review.json`.
- `live-acceptance-attempt-1-final.json` and `live-acceptance-attempt-2-final-v2.json`:
  incomplete earlier attempts retained, including observer scene-unload errors.
  Observer/evaluator diagnoses are preserved; final attempt 3 uses the repaired
  passive observer. No historical gate or production packet was weakened. Attempt 2 v2 also fails
  LW6: its later surrender cannot credit an earlier natural-end requeue. Earlier
  final-labelled records remain preserved, and the v2 records supersede them.
- `integrity-final-1.json`, `live/device_integrity-attempt-{1,2,3}.json`, and
  `service-after-final-2.json`: historical/source/golden checks, all three 113-document
  restorations, unchanged original packages/guest and database rows/migrations;
  database and gateways stopped as at entry.
- `publication-audit-final-1.json`: final public artifact secret audit, ignored raw
  evidence and empty-index checks, with candidate hashes.

Raw evidence remains in ignored `private/live/attempt-{1,2,3}`. Attempt 3 videos
cover 600 seconds across four verified segments. The later requeue has original
screenshots and complete receiver/server logs. Segment boundaries/gaps remain
visible. The same top-tier-3 stage also ran in generation 2; the evaluator isolates
generation 1 for primary super proof. No soldier spawn/stat/reward was staged.

## Concrete review points

Continuous is opt-in. The accepted `wave_data.json` is untouched. The new production
extractor reads recovered AST, never imports recovered game code and never consumes
the independent research oracle. The event objects remain mutable while queued,
matching source. Soldier level is taken from current global level at creation.

The source super buff has no client-buff notification; health changes immediately
and combined attribute mods flush through 261. `soldier_enhance`'s take callback
returns a discarded number, so a reduction would be a deviation. Structure death
runs before the new subscriber. Missile authorization checks exact shooter/victim
objects and the active resolving missile, not the repeated magic GUID alone.

Journal compaction is continuous-only and waits for all registered live consumers.
Audience index maps use local list offsets, while consumer cursors are absolute.
All first-wave/no-wave paths keep their historical storage. Diagnostic caps are
continuous-only; the evidence recorder drains every frame.

The benchmark raises base HP only in its fixture to sustain thirty minutes, which
is disclosed in the record. Natural base victory, freeze and once-only shutdown are
proven separately with unmodified base HP. Late tower scaling is deferred, not fixed
by altering source soldier stats or acceptance tolerances.

## Reproduction

Use `.venv\Scripts\python.exe`. Start the retained PostgreSQL with
`-m server.persistence.dev_db start`, never reset it, then run
`analysis/phase7j2-continuous-waves/run_tests.py <fresh-label>`. Return the database
to its entry stopped state afterward. Never run an older phase runner.

`extract_wave_schedule_data.py --check` and `derive_7j2_research.py --check` verify
production and independent research derivation. `golden_continuous.py --verify 1`
replays twice plus prefix. `performance.py --label <fresh-label>` measures the full
stress run. Preserve earlier evidence and always use fresh labels.

Live reproduction and reversible preservation commands are in `live/PROCEDURE.md`.
The production 180-second combat capture boundary is unchanged; only the phase
driver extends its own window. Fresh native probes were optional and not rerun.
