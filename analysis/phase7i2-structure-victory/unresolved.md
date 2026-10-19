# 7I-2 limitations and carried gates

The candidate was independently reviewed and the owner-authorized F1/F2 correction was
applied (`owner_approval_v3.json`, `SCOPING_ADDENDUM_v1.md`). It is not owner-accepted.

Carried after the correction:

- **F3 (excluded by the owner; UNKNOWN delivery).** The client holds only the protection
  immunity keys. CONFIRMED live (`live-proof-correction-1.json`): there are no default
  (key = GUID) immunities, which are 103 for towers/bases, 104 for pedestals and 102 for
  doors. Source applies these at unit creation, and the door 100036 buff too.
  - After unlock, pedestal 49 has no client immunity, where source keeps its default.
  - Before the correction, pedestals had none at all.
  - Pedestals are never attack targets server-side, so gameplay impact is INFERRED none.
    Client selectability of unlocked pedestals was not tested.
- **Prior-phase wire observation (not 7I-2 scope).** The original `NewPackParams`
  bytecode passes an ArgSpec to `callable()`, so it never trims trailing defaults. The
  accepted 7G-2B claim that 255 `NotifyUnitHealth` trims `play_anim` is therefore not
  source-faithful. The client default makes it receiver-equivalent (INFERRED). This needs
  a separate owner decision.
- **Correction live check.** It covered the initial 669/661 and one unlock (tower 24 →
  25, pedestal 49), not every pedestal unlock or a second allocation. The rest are
  integration-tier.

- CONFIRMED source: spell 10016 applies permanent faction-1 building .2 damage_reduce
  pctr; buff 100162 is unused. Its soldier branch awaits the separately scoped wave
  milestone. The former uncertainty is resolved, not silently carried as harmless.
- CONFIRMED live mechanisms use disclosed initial positions and HP 1 immediately
  before actual objective hits. Natural full-health lane/base destruction and match
  balance remain unproved. No prerequisite death was staged.
- CONFIRMED live well attack/heal receiver state; off-screen animations are unproved.
  Native flight, sight, polled trigger boundaries and building-assist edge are INFERRED.
- UNKNOWN original dedicated-server behavior. Recovered client/native is the stand-in.
- Existing skeletal result statistics omit accurate KDA/objective detail. WIN/faction,
  result transport, release and fresh allocation are proved; statistics parity is not.
- The current-world seal is now v2 (`golden_structures_v2.json`); v1 is preserved. An
  independent stream oracle (`opus-review-oracle-v2.json`) found the only residual
  against isolated history to be a uniform +26 GUID shift. Historical replay uses explicit
  feature isolation, not production byte identity. Every original remains intact; see
  all three owner approval records.
- No two-client live test. Paired cursors, races and lethal candidates are integration tier.
- Tower level-up over time, general skills/buffs/interceptors, soldiers/waves, AI,
  full fog/AOI and arbitrary concurrent production matches are outside this milestone.
- N1 remains the sole expected failure: peer leaves before intro transitions.
- F2 WAN backpressure and F4 simultaneous duplicate selection remain open.
- UDP/KCP loss/reorder/redundancy and reconnect/state reconstruction remain open;
  movement uses TCP. External SendGameLoaded parity is UNKNOWN.
- D1-D3 trace reset/push-out/target-bound movement, door-68 OBB parity and fresh dynamic
  registry ownership remain gates before authentic collision mutation.
- Stock entry/sync/move capture boundary is still 180 s. Only analysis observation
  windows changed. The F1 cooldown UI rescale omission remains owner-accepted to 7K.
- The prior 7H-2 joystick-chase cancellation live carry and source 200 ms rocker early
  clear nuance were not separately closed here. This run used ordinary joystick travel,
  not a dedicated live verification of those boundary cases.
- The old 7I-1 lack of a live 462/banner observation is advanced by this phase's staged
  Destroy banners and original 462 completion. Cure 248 detail should still be reviewed
  against source; no broader native or dedicated-server claim follows from it.

No gate above authorizes 7J, Phase 8 settlement or scope expansion.
