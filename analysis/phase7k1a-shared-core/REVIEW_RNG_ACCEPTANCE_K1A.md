# Independent review: incoming RNG/healing correction

2026-10-24. Read-only reviewer pass over the incoming `random-acceptance-v1` batch.
The author approves nothing here; this review is separate from implementation.

**VERDICT: SOUND WITH REQUIRED FIXES R1-R2. Both were reproduced and corrected.**

## Entry verification

- 47 scoped production hashes matched `tests-random-recording-v1.json` before any edit.
- Incoming full records `random-acceptance-v1` (1893 run / 1892 successful / 804 C / 35 E)
  and `random-recording-v1` (1899 / 1898 / 810 C / 35 E) both report N1 as the sole
  expected failure and `passed: true`. Both were inspected, not re-executed, because the
  production tree was unchanged at entry.
- Index empty, HEAD `4109ce4`, project PostgreSQL stopped. A sealed entry record is at
  `analysis/phase7-autonomous-foundations/private/random-review-entry-v1.json`.

## R1 - CONFIRMED production defect: combat snapshot is not JSON-serializable

`KitAttrMod.mutex` is keyed by the `(mutex, field)` tuple (`kit_attributes.py:119`).
`Combat.snapshot()` published `asdict(hero)` unchanged (`combat_damage.py:1587`), so any
hero carrying a mutex-masked attribute produced a dict with tuple keys. The dev gateway
serializes that snapshot with `json.dumps` (`server/dev_gateway/capture.py:44,50`), which
raises `TypeError: keys must be str, int, float, bool or None, not tuple`.

Reproduced twice before the fix:

- `test_random_recording_k1a` errored in 2 of 7 cases, both on `json.dumps(snapshot)`.
- A direct walk of the live snapshot reported exactly two unsafe keys:
  `speed.mutex` `('speed_reduce_mutex','pctr')` and
  `heal_factor.mutex` `('heal_factor_reduce_mutex','pctr')`.

This is reachable from real content: the source slow buff `1010041101` and the heal-factor
reduction path both create mutex entries. It therefore invalidates the claim that a real
gateway evidence record can be written for such a match.

Correction: `Combat.snapshot()` now republishes `mutex` as an ordered list of
`{key: [...], values: [...]}`. The live `KitAttrMod.mutex` object is untouched; only the
snapshot projection changes, so arithmetic and notify frames are unaffected.

## R2 - CONFIRMED source-fidelity defect: cure-through-damage does not carry `extra_crit`

The incoming correction added `extra_info` forwarding to `deal_damage`'s cure dispatch
(`kit_damage.py:278`), and `RNG_ACCEPTANCE_K1A.md` claims the bonus is preserved
"including cure-through-damage". Pinned source contradicts that:

- `0e910edd.py:10` - `Action_DealDamage` dispatches to `Action_DealCure` with
  `extra_cure=`, `pct=` and `show_text=` only. `extra_info` is **not** forwarded.
- `0e910edd.py:128,136` - only `Action_DealCure` reads `extra_info.get('extra_crit', 0)`.
- `e28b19dd.py:35` - the single producer in the recovered tree calls `Action_DealCure`
  directly with `extra_info={'extra_crit': ...}`.

So the bonus reaches cure only from a direct `Action_DealCure` caller. The forwarded path
was a superset, not source parity. Correction: the dispatch no longer forwards
`extra_info`; the direct-cure capability and its source-shaped roll are retained. The
unaccepted fixture `test_cure_routed_through_damage_keeps_negative_extra_crit` was
renamed and re-based onto the source behaviour, and the pre-correction log is retained.

`test_cure_extra_critical_chance_is_shared_and_preserves_metadata` still passes: a direct
cure with `extra_crit=1.` on a `crit=0` caster crits through the shared single roll, and
the caller's metadata dict is not mutated.

## What this review does not establish

- No native, device, gateway or original-client tier was exercised. Unit/source results do
  not replace those tiers.
- The replacement-server seed policy, standalone RNG invalidation and original seed parity
  remain as recorded: fixed seed, no reseed API, `UNKNOWN` parity.
- RANDOM target selection, `_CheckCanDodge` and `DamageIsDodge` remain unported or
  out-of-map. This audit does not close them.
- No new module, allowlist, geometry contract, GB bound or GM primitive is approved, and
  no milestone acceptance follows.

## Residual follow-ups (open, not regressions)

- `combat_damage.snapshot()` now has a projection step for `mutex`; other tuple-keyed
  structures would still fail, and none were found in a full walk of the live snapshot.
- Source `Action_DealCure` also accepts `calc_unit`, which remains unported; no C content
  script in the ten pinned checklists passes it.
