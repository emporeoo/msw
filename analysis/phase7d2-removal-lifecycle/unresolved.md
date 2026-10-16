# Remaining boundaries after 7D-2

## Settled by 7D-2 (no longer open)

- Towers, bases and every catalogued footprint keep their collision through death. Only
  match teardown removes them.
- There is no hidden native gameplay caller of the building remove path in this ARM64
  build.
- Native `RemoveBuilding` and `AddBuilding` never reset unit traces.

## Open

- **Hero-skill summon doors (68).** wrf 1121301 and yxy 1075403 are OBB footprints
  (r5/r2 19.5, r4/r2 35) that *do* add and remove collision. They are created by hero
  spells.
  - Their exact spawn spell flow, lifetime and OBB parity are not traced, because that
    needs the skill engine.
  - They are the first authentic collision-changing lifecycle any future phase would
    meet.
  - They need OBB native differentials before use.
- **Server trace semantics D1.** The server resets every mover's trace on a grid
  revision; native keeps traces, including far observers' traces. This is reachable only
  through the dev mutation today. Align it (the no_reset replay is exact) before
  authentic mutation relies on mid-run parity.
- **Server push-out D2.** Native relocates overlapping units at `AddBuilding` when
  r ≥ 2. The server corrects lazily at the next step, to the same cell. This is a timing
  difference only, for stopped units.
- **Target-bound movement on removal.** Native ends movement aimed at the removed object
  (reason 103) and notifies bind/lock movements. Not modelled; no server movement has an
  object target.
- **Tower cures are not spawned by the server.** The server sends 350 but runs no
  delay-show timers, so the six 4999 cures (collision-neutral healing devices) are never
  created. This is a gameplay-entity gap, not a collision gap.
- **Reconnect rebuild of dead buildings.** `PackRebuildData_Main` and
  `UnpackRebuildData_*` rebuild ruin visuals. Whether a reconnecting client re-registers
  dead-tower footprints, which the server still holds, is UNKNOWN. Re-gate this with
  reconnect.
- **Registry lifetime.** It is still process-scoped. Bind a fresh registry per match
  before any non-analysis wiring.
- **N1 early-disconnect F1 boundary.** Unchanged; the expected-failure test remains.
- **F2, F4 and UDP/KCP gates.** Unchanged and not touched.
- **Evidence limits.** The evidence is client native in RUN_ENV_SERVER, not an original
  dedicated server. Dedicated-server callbacks are UNKNOWN.

No damage, tower attack, HP, skill, minion, jungle, death/respawn, objective, game-over or
results engine was added.

## Added by the final review (see FINAL_REVIEW.md)

- **Release is sight-only at the mapper.** `SetDisableQuery` is called by Python but is a
  native no-op on buildings, so the server must not model a mapper query-disabled
  building. Dead-building targetability is Python/unit state (D5).
- **7E-1 source details (D6):**
  - delay-show covers 36 placements;
  - 351 is per faction;
  - `is_autocard` skips delay-show;
  - cure clear runs only for a tower with a tower spell;
  - tower orientation 0 falls back to the hero's orientation in source; handle it
    fail-closed.
- **`building_lifecycle` before wiring:**
  - `release()` should report whether `world.remove()` actually removed anything;
  - `tower_cure_positions` should refuse o = 0 and mismatched inputs;
  - pin the `unit_comp` source hash.
- **Probe limits:** the layer-3 zero-cell result is non-discriminating (the radius-2
  control changed no layer-3 cells).
