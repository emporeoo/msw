# Independent review: Opus inborn batch

2026-10-24. Reviewer: a separate sequential read-only review agent (Assignment 1
targeted-scrutiny authority). It made no repo edit and ran no runner, device, DB,
gateway or native work. Commands it ran: `inborn_source_k1a.py --check` (reproduced);
`test_inborn_k1a.py` + `test_kit_casting_v3.py`, 33 run OK; `git status` identical
before and after. Its verdict is recorded below without edits to its substance.

## Verdict A: SOUND WITH REQUIRED FIXES

- **A1 CONFIRMED.** Shield-back refusals happen after state has changed.
  `SetHasShield` changes weapon state, publishes `ON_SET_WEAPON_VISIBLE` and emits
  `NotifySetWeaponVisible` before `_OnShieldBack` can refuse (neutral clock, unpinned
  buff, switch refusal, range miss). Repro: passive cast, `time_rate=.5`,
  `SetHasShield(h, True)` → refusal with `weapon_status {(11,0): True}` and
  `NotifySetWeaponVisible` emitted, no buff. Latent: no 7K-1A producer publishes it.
- **A2 CONFIRMED.** `cast_inborn` refuses before any state change only for unported
  modules; an `UnsupportedCombat` mid-loop leaves earlier passives subscribed. Repro
  with patched inborn set `[100151, 10013]` and `forbids['10013']`.
- **A3 INFERRED.** The `cannot_forbid` logic is correct against `spellIsForbid`, but
  the cited review does not explicitly state the getter is pure; cite the static
  traversal or note the RUN_ENV_SERVER path.
- **A4 INFERRED, latent.** `switch_index(guid, 'atk1')` is always 0 because switching
  never records atk1; must be modelled before shield-go is enabled.
- **A5 INFERRED, minor.** `fast_cast` omits `aiProcessGoal`; moot for human kits but
  unlabelled.

Checked sound: FastCastSpell/CheckSpellCaster order and fail-closed refusals;
CastPassiveSpellInborn skips; learning sequence; map data and the 10018-versus-10014
finding; common_lv_up (limit, force_upgrade, XF/BMXF, keys, unsubscribe, soldier
check, refresh); Captain passive/shield_util keys, range rows, spl2 order, NotifyOne,
event-before-notify; `_start` statistics; v3 successor scope and hash guard.
The reviewer approved no milestone, native contract, GB bound or owner decision.

## Author response

See the "Review corrections" section of INBORN_CONTRACT_K1A.md. Corrections are
authored and need the reviewer's recheck before approval.

## Reviewer recheck, 2026-10-24

All five A findings RESOLVED (A2 with the narrower guarantee stated). No new
CONFIRMED defect. The reviewer reran its A1/A2 probes against the corrected code
(both now refuse with no state change), ran 36 unit cases OK and `--check`
reproduced; a natural three-call shield-back probe with spl2 learned showed no
regression. Noted the out-of-range shield-index case as synthetic but valid.
Within the inspected source domain the batch is **independently approved**; this is
not 7K-1A acceptance, native-contract approval or any owner decision.
