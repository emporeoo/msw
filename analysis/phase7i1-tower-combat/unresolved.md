# Phase 7I-1 unresolved items and explicit gaps

Every item states its evidence tier. Nothing here is silently approximated. The
independent review ([FINAL_REVIEW.md](FINAL_REVIEW.md)) corrected U1, U2, U3 and U6 as
delivered. The delivered wording is in git history and in FINAL_REVIEW Part A.

## U1 Tower-kill record (review: REPAIRED; no longer a gap)

As delivered, a tower kill skipped 461 entirely. Source `KillUnit` does the following, and
the server now does the same:

- **Credit.** `ExtractAssistsInfo` hands the kill to the newest hero damage maker inside the
  window, and the accepted 7H hero branch then pays that hero.
- **No such hero.** `KillHero` runs with the tower as killer: the tower faction's kill count
  goes up, the event is `[NORMAL_KILL]`, **461** is sent with `gold_obtain_info None`, 248
  carries `None` reward infos, and `is_shutdown` is computed.
- **Payment.** No bounty, EXP or assist payment is made. That is CONFIRMED source
  (`_CalcGoldAndExp` returns nothing for a non-hero killer).

CONFIRMED source, integration and original client (review-1/3: the client's death count
and score updated from 461).

## U2 Tower reception and destruction live (review: reception CONFIRMED live; destruction bounded)

As delivered, hero→tower damage was unreachable from the client.

**Reception (now wired).**
- Path: attack input → `MoveToUnit` chase → melee hit → 252/253.
- Live, review-3: three 8-HP hits, with the client's own tower HP going 5000 → 4992 →
  4984 → 4976.

**Destruction.** CONFIRMED at integration tier through the production path, with a
test-only HP preset. The 248/362/248/249 lifecycle was already live-proven by 7E-1.

**Not captured live.** A lone level-1 hero needs 625 unanswered hits in the opening 180 s,
or 239 afterwards, against a tower that kills him in about 4.6 s. That is the source's
no-soldier defence design. **Owner decision A: accepted limitation**, per the closure
prompt and [addendum A2](CLOSURE_SCOPE_ADDENDUM.md). No prolonged run or low-HP live
fixture was performed in closure. No full-chain live destruction claim is made.

## U3 Guided-bullet flight timing (INFERRED; source speed now used)

The delivered claim of "no `missile` row" was wrong: every tower attack spell carries
`missile[0].speed = 100`. Arrival is the straight-line distance at fire time divided by
that speed. Native guided flight and re-targeting stay UNKNOWN.

The original client now renders the bullet. The delivered string-keyed payload raised
`KeyError: 21` for every bullet. `BULLET_TYPE_SMART_GUIDED = 3` is CONFIRMED ARM64 static
data (`native_bullet_types.json`).

## U4 Sight query is a distance model (INFERRED)

`mapper.IsInSightOfByFaction` is modelled as the pinned `sight_day` radius on this no-fog
map. Height occlusion and the native sight-map algorithm are not reproduced.

## U5 Trigger membership is polled, not native (INFERRED)

The source feeds `hero_enemy_set`/`total_enemy_set` from native radius triggers with
`tick_interval=0`. This project recomputes membership each frame from authoritative
positions, within `attack radius + HERO_RADIUS`. The native trigger's radius semantics and
edge timing inside one frame are UNKNOWN. The hate gate subtracts a hero unit radius of 2,
the native dynamic-obstacle radius (INFERRED).

## U6 Tower defensive state (review: corrected)

CONFIRMED and implemented:
- `_ModifyBuildingDefenseAttr(False)` **adds** the `bd_damage_reduce` `pctr` 0.7, plus REAL
  immunity.
- The passive `common_add_buff` adds the opening 180 s `damage_reduce` `pctr`: 0.6 top/mid,
  0.4 bottom.
- The tower stack buff caps at 3 and expires 3000 ms after the last add.
- `_AddtionDamage` merges `damage[5]` (REAL, 2 % of the target's max HP × the ratio).

**Not modelled:**
- `BuildingLevelUp` over match time (UNKNOWN trigger on this map; towers stay at
  `base_level`);
- the tier-3 opening shield `tower_passive1` (tier 3 is protected until 7I-2);
- `is_in_bd_state` visuals and low-health effects (visual only);
- the creation-time `NotifyUnitMod`, which precedes any client.

## U7 Tower-destruction rewards and announcement (implemented under owner decision B)

Master §12 puts `_CalcGoldAndExp_Building`, `statistic_system.KillTower` /
`NotifyUIKillTowerEvent` and building assist extraction under tower death. The frozen 7I-1
gates neither require nor exclude them. The owner authorized the separate closure
[addendum A2](CLOSURE_SCOPE_ADDENDUM.md). Missing gold, 462, faction tower counts and
hero building bookkeeping are now implemented, with once-only settlement and 248 infos.
All 18 templates lack exp_formula, so zero EXP is source-correct.

CONFIRMED source/integration only; not newly observed live. New tests cover recipients,
rounding, dead teammates, both factions, duplicate deaths, the exact banner, lifecycle
ordering and shared sync state. Seventeen focused tests and the 755/754/N1 complete suite
pass. No new supersession. Independent closure review ([CLOSURE_REVIEW_v1.md](CLOSURE_REVIEW_v1.md))
repaired the 462 unit encoding (ExtType 43, R1); the suite is now 759/758/N1. The Aggregate
radius value is CONFIRMED (inherited spell `distance` equals `shape[1]` for all 18 towers);
only its circle-edge semantics stay INFERRED.

The cure is a MONSTER-type unit with no gold/EXP proto row, so its zero reward is CONFIRMED.
Whether the source cure 248 carries `None` or empty/zero-gain info dicts is UNKNOWN. The
accepted 7E-1 `None` bytes are retained (display-only).

Building-assist proximity uses an INFERRED centre-distance circle proxy; the exact native
Aggregate edge is UNKNOWN. This affects only assist-building statistics, not gold (whose
centre distance <=80 is explicit Python), kill credit or notification audiences. Spectator
watch-first-building events, achievement/MVP services and dedicated-server parity are not
implemented or claimed. No 7I-2 protection-chain, well or victory behavior was added.

## U8 Carried gates (unchanged)

These are unchanged:
- N1 (peer leaves before the intro);
- F2 (WAN backpressure);
- F4 (duplicate hero selection);
- UDP/KCP loss and reorder;
- reconnect/state reconstruction;
- D1-D3 with the door-68 OBB and a fresh dynamic registry;
- the 180 s stock capture boundary;
- 7G-2B F1 (attack-speed cooldown UI rescale, owner-accepted to 7K).

From 7H-2, two items still lack proof: original-client proof of the joystick
chase-cancellation repair, and the unmodelled `_moveCheckRocker` early clear.

## U9 Not claimed

None of these is claimed:
- full 5v5 PvP;
- autonomous bots;
- lane waves;
- hero skill kits;
- jungle;
- natural base-kill victory;
- tower-protection chain (7I-2);
- original dedicated-server parity.

## U10 Match-end objective summaries (outside closure scope)

CONFIRMED by inspection of `server/combat_gateway/match_end.py:41`: the inherited result
builder takes actual total gold but retains skeletal hero/faction objective statistics.
The new transient tower counts and building destroy/assist counters are not projected
into result summaries. Existing hero statistics have the same older limitation. Record
this for future result integration; no result-summary parity or new settlement is claimed
by the bounded reward/banner addendum, and no unrelated result code was changed.
