# Phase 7H-1 — independent review mandate (Opus)

You are the independent implementation and architecture reviewer for Phase 7H-1. The
author was also the scoper, in a deliberate single-agent capability experiment. Do not
assume the author's conclusions are right, and do not accept the milestone as closed.

## Read in this order

1. `SCOPING.md` and `scoping_frozen.json` — what the author chose **before** writing any
   code, with source hashes and a timestamp. Judge the implementation against *this*, not
   against the final report.
2. `REPORT.md` §2–§5 — the source pipeline, the numbers and the wire rows.
3. `REVIEW_PACKAGE.md` — change map, claim register, what to challenge.
4. `unresolved.md` — every unsupported branch and every carried gate.
5. The code: `server/combat_gateway/combat_damage.py`,
   `server/combat_gateway/hero_lifecycle.py`,
   `server/combat_gateway/match_runtime.py`,
   `server/combat_gateway/tests/test_phase7h1_hero_death.py`.

## Write frozen pre-repair findings first

Before changing anything, write `FINAL_REVIEW.md` with your findings frozen: severity,
evidence, and whether each is a **defect**, an **undisclosed limitation** or an
**acceptable bound**. Then repair only confirmed bounded defects, re-verify, and record
what you changed. Major scope or source-policy changes stop for owner approval.

## Mandatory challenges

1. **Source arithmetic.** Recompute the bounty row, the first-blood bonus, the level
   difference ratio and the `int()` truncation from `hero_death_data.json` and the cited
   recovered functions, without trusting `hero_lifecycle.py`. Check `reborn_time_ms` at
   299 999 / 300 000 / 330 000 / 900 000 ms and at the 70 s cap.
2. **Assist and share logic.** Confirm the claim that a solo kill yields
   `assist_hero_num == 0` and therefore `{}` protos, all ratios 1.0, and a zero EXP weight.
   Decide whether refusing every second kill is acceptable for 7H-1.
3. **Death/respawn packet order and shapes.** 253 → 258 → 461 → 248 → 251, then 249, then
   247. Compare each payload against the recovered packers, including
   `gold_infos`/`exp_infos` key types, the `kill_data` map, `victim_left_shangjin`, and the
   trailing-default trimming in `NewPackParams`.
4. **Recipient delivery.** Every 7H-1 row is `ALL`-scoped. Prove no `RECIPIENT` leak, no
   duplicate under two cursors, no drop across a journal mirror.
5. **Entity lifetime.** The server keeps the hero; only `units` is touched by
   `pending_delete`. Check a second lethal attempt, a stale `death_queue` entry, and
   `close()` during the dead window.
6. **Locks, clocks, cursors, OVER.** `reborn_phase` inside `_phases` under
   `CombatDamage.lock`; the lag lump path; the OVER freeze; `advance_to` staleness.
7. **Accepted-test provenance.** Confirm the 7G-2B closure runner, its records, the 7G-2B
   golden candidate and the 7G-2A traces are byte-identical, and that
   `pin_supersession.json` lists exactly `combat_damage.py` and `match_runtime.py` as
   changed production files.
8. **The 36 exclusions.** `tests-full-5.json` records `coverage_complete: false`. Decide
   whether that is acceptable or whether the suite must be re-run before closure, and check
   the disclosed `probe_*` schema side effect on the retained database.
9. **Live observability.** Judge "prepared, not executed" and the claim that a visible kill
   is unreachable without 7M/7I. If you consider live proof mandatory for 7H-1, say so
   explicitly as a scope finding.

## Deliverable

`FINAL_REVIEW.md` in this folder: frozen findings, repairs (if any), re-verification
counts, and an explicit verdict — **SOUND**, **SOUND WITH REQUIRED FIXES**, or
**UNSOUND** — plus the list of gates that must be carried forward. Do not stage, commit or
push; the owner commits after your review.
