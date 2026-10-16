# Evidence limits

- CONFIRMED: gate8/opcode223 exact contract, original initialization completion,
  LOGIN1 -> INITCOMBAT2, correct existing human/map and independent hall connection.
- INFERRED: proprietary CombatService.PlayerLoginCombat calls the recovered
  internal NotifyPlayerLogin. That handler explicitly sends223 first; the adapter
  itself was not recovered. The live edge establishes client compatibility.
- UNKNOWN: original full PvE roster construction and camp balancing policy, AI
  selection/controller identity. Minimum human-only initialization does not prove
  a complete five-human-vs-AI roster or playable battle.
- UNKNOWN: full hero_select_info and later ownership/loadout contracts, left for
  Phase7C-2. Its first source-defined callback1400 is identified and not sent.
- No actual hero/roster/loading request was emitted. Next client packet1800 is
  voice metadata; no response implemented. UI remains existing match/team view.
- UNKNOWN: original session label generation/expiry/reconnect semantics, as in7B.
  Planned teardown causes original reconnect attempts, which remain unserved.
- No native blocker/crash appeared. Existing7A crash-handler dump is retained;
  no package/native binary modification or broad Ghidra investigation was needed.
