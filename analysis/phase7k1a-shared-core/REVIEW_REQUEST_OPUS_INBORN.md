# Independent review request: inborn batch and speed-oracle tooling

2026-10-24. Author: Opus implementer rotation. The author cannot approve this work.
The reviewer works read-only, sequentially, and makes no file, DB, device, ADB,
gateway or native change.

## A. Authored 7K-1A source batch (INBORN_CONTRACT_K1A.md)

Files:

- `server/combat_gateway/kit_inborn.py` (new), `kit_inborn_data.json` (new, generated)
- `server/combat_gateway/kit_core.py` (KitInborn wiring/close; `statistic_cast`;
  `cast_ring_warning_time` refusal moved before start state)
- `server/combat_gateway/kit_casting.py` (`cannot_forbid` outcome check)
- `analysis/phase7k1a-shared-core/inborn_source_k1a.py` / `inborn_source_k1a.json`
- `analysis/phase7k1a-shared-core/test_inborn_k1a.py` (20 cases)
- `analysis/phase7k1a-shared-core/test_kit_casting_v3.py` (guarded successor of v2)
- `analysis/phase7-autonomous-foundations/register_inborn_k1a.py`, runner selection

Please check against the pinned recovered source (read as text only):

1. `FastCastSpell`/`CheckSpellCaster`/`CastPassiveSpellInborn` ordering, checks and
   exception policy; the claim that refusing the whole inborn set up front (rather
   than logging 10018) is fail-closed and not a behavioural claim.
2. The learned sequence: slots, switch chains, common/summoner/interact; whether the
   10018-versus-10014 finding is right; whether 10039 is correctly non-passive.
3. The `cannot_forbid` change: is the getter's value truly unobservable whenever the
   non-root path returns False? Is anything else in `spellIsForbid` mis-ordered?
4. `common_lv_up`: level limit, `force_upgrade`, XF/BMXF skip, ON_TAKE_DAMAGE keyed by
   buff GUID, delete-callback unsubscription, soldier check via `unit_type`.
5. Captain passive and shield_util: subscription keys, range dict, spl2 switch/power
   sequence, `NotifyUISpellPowered` recipient, weapon notify/event order, and the early
   shield-go refusal before any state change.
6. `statistic_cast` placement in `_start` versus source `StartCastSpell`.
7. Whether the v3 successor supersedes only the obsolete assertion and keeps intent.

## B. Speed-oracle native tooling, before any capture

`analysis/phase7k0b-native-contracts/speed_k1a/speed_oracle_k1a.py` and
`device_session_k1a.py`. Nothing is frozen or captured yet. Please check:

1. Source consumer: `_ModUnitAttr_Speed` → `mapper.SetSpeed(guid, max(round(speed, 2), 1e-05))`.
2. The probe mirrors the accepted 7C-9 oracle setup (`MoveOneStep`, 15 Hz deltas,
   trace reset, layer-3 tile switch) and adds only `SetSpeed` calls and initial speeds.
3. Predictions use the unchanged production `StaticMapper` with `speed` set before the
   frame's step. Held-out seed, 44 cases × 60 frames, two repetitions.
4. GX criterion is exact equality, as 7C-9. SetSpeed returns are recorded and must be
   explained; any mismatch is evidence for a proposal, never a self-approved bound.
5. Device restoration reuses the reviewed 7K-0 helper; the capture file uses the
   allowed `phase7k0-` prefix. Raw material stays under ignored `private/`.

Return the verdicts with CONFIRMED / INFERRED / UNKNOWN labels and any required
corrections as numbered findings. The parent records them unedited in
`REVIEW_OPUS_INBORN.md` (A) and
`../phase7k0b-native-contracts/speed_k1a/REVIEW_TOOLING_K1A.md` (B).
