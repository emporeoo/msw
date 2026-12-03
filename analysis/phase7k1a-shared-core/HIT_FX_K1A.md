# Source combined hit-FX producer (7K-1A)

> **Corrected 2026-10-25 (REVIEW_DEEPSEEK_K1A.md F1, reviewed in REVIEW_OPUS_CORRECTIONS_K1A.md):** source `UpdateFrame_NotifyCreateHitFx` returns when the per-target dict is empty, so coexistence rows publish only in a frame that also has a dict row. The statements below that coexistence rows publish in their own frame are superseded; `test_hit_fx_k1a_v2.py` pins the source behaviour.

2026-10-24. Source/integration tier only. Author work; independent review pending.
No native, device, live or original-client claim.

## Gap

The ACCEPTANCE_CHECKLIST "Full damage/cure pipeline" row lists "complete producer
FX/selection bookkeeping" as open. Kit spell damage in the incoming tree emitted no hit
FX at all: `Action_DealDamage` never published `NotifyCombineCreateFxTypeHit`, so a
kit-driven hit was invisible to the client's hit-effect layer even though every loaded
attack spell carries `hit_sfx` rows (e.g. 100101 and 100121 each have two).

The plain basic-attack path already publishes opcode 58 (`basic_attack.flush_fx`), so
the wire contract was established; only the kit producer was missing.

## CONFIRMED source

Four `CombineCreateHitFx` call sites exist in `damage_action.py`, all gated on a non-None
`fx_proto_index`:

- `:98` `_DamageHitSfx`, called from `Action_DealDamage` inside the target loop **after**
  the `target is None / is_dead / INVINCIBLE / IMMUNE_DAMAGE` skip and **before** the
  `DIRECT_DAMAGE` vs calculated branch. So a skipped target produces no hit FX.
- `:151` `Action_DealCure`, after the `if not cure: continue` skip and before the
  cure-type branch.
- `:190` `Action_AddCardRage` (card-rage damage has no modelled match resource here).
- `:228` `Action_ReduceResource`, after the `if not real_reduce: continue` skip and
  before the `REDUCE_MANA` branch.

Details:

- `damage_action.py:96` `_DamageHitSfx(spell, attacker, target, fx_proto_index, fx_ori)`:
  calls `sfx_system.CombineCreateHitFx(...)` only when `fx_proto_index is not None`.
- `damage_action.py:23` `if fx_proto_index is not None and spell.is_normal_crit and
  'crit_hit_sfx_index' in spell.proto: fx_proto_index = spell.proto['crit_hit_sfx_index']`
  - promoted once, before the target loop, and only in the damage path.
- `damage_action.py:10` `Action_DealDamage` forwards `extra_cure`, `pct` and `show_text`
  to `Action_DealCure` but **does** forward `fx_proto_index` positionally (second
  argument), which is why the cure/reduce dispatch keeps the FX index.
- `sfx_system.py` `CombineCreateHitFx`: returns when `caster`/`target` is falsy; returns
  when the spell proto has no `hit_sfx` or the index is out of range; reads
  `hit_sfx_proto.get('is_coexistence')`; appends to `combine_hit_fx_list` when
  coexistence, otherwise assigns `combine_hit_fx_dict[target.guid] = fx_data`.
- `sfx_system.py:51` `UpdateFrame_NotifyCreateHitFx`: publishes the dict values as one
  `NotifyCombineCreateFxTypeHit`, clears it, then publishes the list as a second frame
  and clears it. Both frames carry 4-tuples `(caster_guid, target_guid, spell_id,
  proto_index)` (or a 5-tuple when `fx_ori` is given).
- `notify_schema_typed.json` `NotifyCombineCreateFxTypeHit`: opcode 58, one
  `array[MessagePack-value] | null` parameter; observed elements are 4-int lists.

## Implementation

`KitDamage.deal_damage` takes an explicit `fx_proto_index=None`, validates it as a
non-negative integer, promotes it through `crit_hit_sfx_index` for a pre-rolled critical,
and calls `_hit_fx` at the source position in the target loop. `deal_cure` and
`reduce_resource` take the same argument, validate it the same way, and call `_hit_fx`
after their zero-amount skip. `deal_damage`'s cure/reduce dispatch forwards the index to
both.

`_hit_fx` mirrors `CombineCreateHitFx`: silent return when there is no index, no
`hit_sfx` row, or the index is out of range; a non-coexistence row replaces the pending
row for that target; a coexistence row appends. It refuses a row whose `id` is not an
integer rather than emitting a malformed packet.

`CombatDamage` gains `hit_fx` (the coexistence list) and `hit_fx_by_target` (the pending
dict) plus `flush_hit_fx()`, called once per frame right after the accepted
`attacks.flush_fx()`. `flush_hit_fx` reproduces source order: dict frame first, then the
list frame, each clearing only what it sent.

## Deliberately not modelled

- `Action_AddCardRage`'s FX site: card-rage damage is refused outright because the match
  has no modelled card-rage resource, so the site is unreachable rather than dropped.
- `CombineCreateHitFx`'s `unitIsInSight(target)` branch (which would send
  `NotifySetModelPosition` to the caster's faction) needs the C-SIGHT contract. The
  sight read is skipped, not faked; that branch stays an open C-SIGHT dependency.
- `fx_ori` (the optional 5-tuple orientation) is not plumbed: no loaded C content passes
  it, and the schema marks the element domain INFERRED/UNKNOWN.
- The client-side rebuild/verify path (`PackVerifyData`, `AddSfx`/`AddLocSfx`) is a
  different subsystem and stays unported.

## Defect found and fixed after the first capture (FX leak on refusal)

The first implementation called `_hit_fx` before the port's `_victim` fail-closed gate,
mirroring the source order where `_DamageHitSfx` precedes `DealDamage`. That ordering is
wrong **for this port**: source `DealDamage` simply returns when its checks fail, whereas
the port raises `UnsupportedCombat`. A refusal therefore left the row in
`hit_fx_by_target`, and the next `flush_hit_fx()` would publish an FX frame for a victim
the damage path had rejected.

Reproduced with a probe: an unregistered soldier target raised
`non-hero spell victim has no authoritative lifecycle` and still left
`{999: (11, 999, 100101, 0)}` buffered.

Fix: `_victim` now runs before `_hit_fx` in `deal_damage`. The observable source order is
unchanged for every accepted target (the gate raises or passes before any FX is
buffered); only the refusal path differs, and it now leaves no state. `deal_cure` and
`reduce_resource` were checked for the same class of bug: cure validates all targets
before its loop, so it was already clean; reduce-resource buffers only after its own
zero-amount skip, which is correct.

Two regression cases pin both behaviours.

## Tests

`test_hit_fx_k1a.py`, 16 cases: per-victim buffering and once-per-frame flush; no index
means no FX and no frame; out-of-range index silently ignored; a second non-coexistence
hit replaces the pending row; two victims keep independent rows; coexistence rows append
and publish in their own frame; dead/invincible targets produce no FX; critical
promotion through `crit_hit_sfx_index`; malformed index and malformed row refused before
any buffer; the flushed payload byte-equals `kit_notify.pack` for the same arguments;
cure and reduce-resource FX gated on the zero-amount skip; `deal_damage` forwarding the
index to the cure and reduce rows; both rejecting a malformed index before mutation; and a refused damage or cure victim leaving no buffered FX row.

Focused C 851/851 before the full. Full result is recorded in
`../phase7-autonomous-foundations/TEST_STATUS.md`.

## Boundaries

No module, hero allowlist, geometry contract, native domain or milestone approval
follows. The sight-dependent branch remains a C-SIGHT dependency. Original
dedicated-server parity is UNKNOWN.
