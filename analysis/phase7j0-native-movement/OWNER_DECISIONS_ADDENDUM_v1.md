# 7J-0 owner decisions addendum v1 (recorded 2026-10-20, during implementation)

This addendum records four owner clarifications given in chat during the 7J-0 implementation
session, after `OWNER_DECISIONS.md` and `scope_freeze_final.json` were frozen. It **does not
amend** `OWNER_DECISIONS.md`, `SCOPING.md`, `RESEARCH.md`, `DEEPSEEK_HANDOFF.md`,
`DEEPSEEK_HANDOFF_FINAL.md`, `owner_approval.json`, `scope_freeze.json`,
`scope_freeze_final.json`, `entry.json`, `source_hashes.json` or `native_movement.json`. It is
a new, phase-local record; it changes no frozen byte and authorizes nothing beyond the four
items below. D1–D4 of `OWNER_DECISIONS.md` remain the standing approvals, and every STOP
condition there still applies.

## C1 — narrow, versioned supersession of two production files

**Owner ruling:** the two production files the approved scope requires 7J-0 to edit may be
superseded in a narrow, versioned way:

| Path | Original hash (historical evidence, preserved) | Recorded in |
|---|---|---|
| `server/combat_gateway/combat_damage.py` | `46e66895fd6d8f4e5836ec984382ba671842d2e96fafc8f416e2491bb1347a79` | `entry.json` `production`; EQ-1 `implementation_pins_v3.json` |
| `server/combat_gateway/match_runtime.py` | `a9b7a50f42670601a1d7c9581ef769e2cab8e72fc48dd2eb7ae61bc34acd50c6` | `entry.json` `production`; 7I-2 `implementation_pins_v7.json` |

Binding conditions:

- original hashes stay recorded unchanged in every historical record; no historical manifest,
  entry snapshot, pin file, golden or seal is edited;
- the resulting hashes are recorded in a **new phase-local** manifest,
  `implementation_pins_v1.json` (then `v2`, …; never overwritten), under `superseded`, with the
  original hash, the resulting hash and this authorization's name;
- the 7J-0 runner verifies the authorized successors **and** continues to enforce every other
  inherited protection: every other pin, every protected path, every golden, seal and frozen
  file, and the empty index;
- any difference that is not exactly these two paths is rejected. There is **no broad
  production exemption**.

## C2 — death-path removal of AI movement state

**Owner ruling:** AI movement state is removed beside the existing unit-death removal paths,
not only during the next movement tick. Tests must prove immediate removal and the absence of
any further movement records for that unit.

## C3 — the staged path must satisfy the 3-second live proof

**Owner ruling:** the staged walking path must be long enough to satisfy the required 3-second
live movement proof, using the Stage A measurements. The acceptance criterion is **not**
reduced to fit a short path.

## C4 — no coincident fixture spawn

**Owner ruling:** do not spawn the 4039 fixture at exactly the hero's coordinates if that would
introduce collision or steering. Use verified non-overlapping test positions while preserving
every frozen visibility, clearance, distance and 3-second movement requirement. Measure the
resulting path in Stage A before implementing it.

## Standing conditions

All STOP conditions of `OWNER_DECISIONS.md`, `SCOPING.md` §8 and
`DEEPSEEK_HANDOFF_FINAL.md` §1 and §3 remain in force, including: no test, pin, golden, seal,
protected path or frozen file may change; exact reproduction at tolerance 0; device restoration
and integrity; and no Git staging, commit or push by any agent.
