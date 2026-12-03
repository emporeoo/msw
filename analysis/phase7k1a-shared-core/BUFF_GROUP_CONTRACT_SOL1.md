# Grouped buff replacement and inherited expiry

2026-10-22. Implemented offline; independent review pending.

CONFIRMED recovered-source contracts, buff_group_source.json:

- buffAddBuff tracks truthy group_id to buff_id; deletion removes that mapping.
  AddBuffFromProto resolves the existing group member before the same-ID path.
  Same-ID refresh/stacking keeps the existing GUID. A lower-ID variant returns without
  replacing. A higher-ID variant adds the previous amount to the request, caps against
  the new maximum, deletes old effects and creates the new object/GUID/group mapping.
- Supported attribute removal/addition is preflighted against a combined cloned model
  before old-buff deletion. Unsupported new consumers therefore leave old state intact.
  Deletion callbacks can still have source side effects; no generic transaction exists.
- MULTI_LOOP_TIMER copies positive remaining per-stack durations only when their count
  matches the capped new amount; otherwise all new timers use the new duration.
  REMAIN_TIMER copies the old whole-buff remaining duration when truthy. Other modes
  start from the new duration. NewTimer integer/minimum semantics remain unchanged.
- Recovered server ALL_BUFF_COMPS_DICT has only model/anim_hack/buff_spell handlers.
  Its dispatcher skips other tags. The port now accepts sfx alongside supported attr/
  effect consumers, using ordinary NotifyAddBuff/DelBuff for client presentation.
  It does not invent a server FX allocation for sfx metadata.

Eleven integration tests cover rank/amount/attribute replacement, same-ID reuse,
whole/per-stack inheritance and count mismatch, single-amount cap, preflight rejection,
stale GUID/death cleanup, and real source sfx-only buff1001117. No new live spell is
allowed; its presentation has not been verified on a client. Dedicated-server parity
remains UNKNOWN, and equal-deadline scheduling remains the existing INFERRED policy.

Both100161/100162 source rows use AttrProto1056, damage_reduce/pctr/value0.2. During
new-test development, two expectations wrongly treated the new row as a positive val;
they were corrected against the pinned metadata to ratios0.4/0.8. Original/accepted
assertions were not changed. The preimplementation11 errors and development note are
retained privately.

OPEN: same-ID is_reset_timer=False replacement, cross-caster buffs, scaled clocks,
shield/control/debuff/code handlers, and remaining add/amount lifecycle callbacks.
Grouped replacement is a bounded lifecycle increment, not full buff-engine closure.

Sol2 continuation: explicit cross-caster ownership and single-stack non-reset replacement
are now implemented in CROSS_CASTER_CONTRACT_SOL2.md, pending independent review. This
supersedes only those two entries in the historical OPEN list above.
