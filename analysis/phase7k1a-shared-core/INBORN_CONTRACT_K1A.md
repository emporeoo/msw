# Inborn passives, common_lv_up and Captain passive

2026-10-24, Opus implementer rotation (owner-authorized). **INDEPENDENTLY REVIEWED WITHIN ITS SOURCE DOMAIN
(REVIEW_OPUS_INBORN.md, final recheck).** 7K-1A remains incomplete. No live allowlist, native contract
or milestone acceptance follows from this document.

## What the source does (CONFIRMED, pinned)

`inborn_source_k1a.py` pins 53 recovered functions by the SHA-256 of their source
lines and reads constants only as literals. No recovered code is executed.

- `CreateServerUnit` → `InitUnitSpellComp` learns, in order: proto slots
  (`SPELL_NAME_LIST` with switch chains), the map's `common_spells`, summoner spells,
  talent, interact (taunt), map-hero and activity spells. It then calls
  `CastPassiveSpellInborn`, which runs `FastCastSpell` on every learned spell whose
  proto has a falsy `active` key, unless `spellCanLevelUp` (its slot is in
  `spell_lv_dict`). Each failure is logged and the loop continues.
- Map `pvp_5v5_match_pre_com` has `common_spells` **10000, 10013, 10018, 10039**.
  This map's home refresh is **10018** (buff 100024). The existing `kit_core_data.json`
  carries fixed id 10014 (buff 100014), which this map never learns. No consumer
  used 10014, so nothing was wrong at runtime, but 10018 is the row to port.
- 10039 `monster_jump` has no `active` key, so it is not passive and not inborn.
- For Captain 1001 the inborn set is **100151 (passive), 10013, 10018**.
- `FastCastSpell` checks `CheckSpellCaster`, sets `start_cast_time`, runs
  `SpellStart`, publishes `ON_SPELL_END` (with `event_spell` only) and records
  `statisticCastSpell`. It sends no packet itself for a passive.
- `spellIsForbid` checks `None` first, then the `cannot_forbid` root-tile exemption,
  then slot/id/category keys. `spellCheckBuff` returns True for `cannot_forbid`.
- `common_lv_up` subscribes `ON_UNIT_LV_UP` (skipped if 10001/10002 is learned). At
  level ≤ 6, without `force_upgrade`, it adds buff 100130, subscribes the caster's
  `ON_TAKE_DAMAGE` under the buff GUID, and unsubscribes in the buff's delete callback.
  A non-soldier hit deletes the buff.
- The Captain passive subscribes the custom shield go/back string events. Back adds the
  level-ranged shield buff (1001112-1001115) and powers a learned spl2 switch. Go adds
  the speed buff 1001111 (attribute 1012), the effect buff and the shield-go buff, then
  switches `atk1`. Only `meiguoduizhang_spl1` (bullets, 7K-1B) publishes these events.

## What is implemented

`server/combat_gateway/kit_inborn.py` and `kit_inborn_data.json`:

- `KitInborn.cast_inborn`: checks that the server's levelable slots and the inborn set
  match the pinned sequence, then **refuses before any state change** if any inborn
  module is unported. Ordinary module exceptions are logged and the loop continues;
  `UnsupportedCombat` propagates.
- `KitInborn.fast_cast` for zero-cost passive rows: death, foreground spell, forbid,
  amount and cooldown checks; `SpellStart` through the match coroutine service;
  `ON_SPELL_END`; cast statistics. Active, visual, casting-immune, costed or
  `SpellCheck` rows refuse.
- `CommonLevelUp`, `CaptainPassive` and `ShieldUtil` port the source modules. Weapon
  visibility publishes `ON_SET_WEAPON_VISIBLE` then `NotifySetWeaponVisible`.
  `NotifyUISpellPowered` goes only to the owning human, as the source `NotifyOne` does.
- `kit_casting.is_forbidden`: a `cannot_forbid` spell returns False without a tile read
  when the non-root path would also return False. It still refuses when the result
  depends on the parent tile. INFERRED (see A3 below): the getter is a pure read (reviewed instruction
  chain in REVIEW_IMPLEMENTER2_SOL1.md), so its value is unobservable in that case.
  The registered-root candidate is **not consumed**.
- `kit_core._start` now records `statisticCastSpell` after the fast/passive end, as
  `StartCastSpell` does, and refuses `cast_ring_warning_time` before any start state.

## Bounds and gates (not closed by this batch)

- **Inborn activation is not enabled in any match.** For Captain it refuses on 10018.
  `home_speed_refresh` needs `Action_AddTriggerUnit` (C-TRIGGER, a 7K-1B contract) and
  buff 100024 reaches the native speed path. Both are unapproved.
- Shield-go refuses before any weapon or buff change: its first action is the speed
  buff, and `atk1` switching is also unported. Shield-back works for the ported shield
  rows and spl2 switching, but no 7K-1A producer publishes the event.
- INFERRED: the server learning sequence uses the startup template's summoner spells
  and no talent or activity spells. Learned-spell GUIDs are allocated lazily from the
  match allocator; no original allocation-order claim. Python 2 dict iteration order of
  `spell_id_dict` is not modelled; the supported modules' start effects are
  order-independent subscriptions.
- `force_upgrade` is read with a False default because only `xifu_passive` sets it.
- Soldier-attacker `ON_TAKE_DAMAGE` is exercised by a labelled synthetic publication;
  the hero-attacker branch uses the real damage producer.

## Tests

`test_inborn_k1a.py`: 20 cases. Guarded successor `test_kit_casting_v3.py` supersedes
only the unaccepted blanket `cannot_forbid` refusal in `test_kit_casting_v2.py`; all
other v2 cases are inherited and v2 bytes are hash-guarded. Full regression results
belong in Assignment 1 TEST_STATUS.md.

## Consequence for 7K-1A closure (CONFIRMED dependency)

Several original 7K-1A content requirements consume contracts that SCOPING_v2 §5.2
schedules for 7K-1B: home_speed_refresh needs C-TRIGGER; Flash needs C-TELEPORT; Heal
needs C-SIGHT; the Captain passive's shield events come from spl1's bullets. The speed
path (7K-1A's own item) gates home_speed_refresh and the passive's shield-go. These are
recorded as blockers in ACCEPTANCE_CHECKLIST.md; they are not waived.

## Applied review corrections (reviewer recheck resolved A1-A5)

REVIEW_OPUS_INBORN.md verdict: SOUND WITH REQUIRED FIXES.

- A1: `SetHasShield(True)` now runs `CaptainPassive.precheck_shield_back` for passive
  subscribers before any weapon state, event or notify: neutral clock, range row,
  in-range buff index, pinned buff and spl2 switching ownership. Residual: a refusal
  raised later inside the switch service itself, or by an unknown subscriber, still
  follows the weapon change; no 7K-1A producer publishes shield-back.
- A2: `cast_inborn` now also checks every inborn row's pinned spell and runs the pure
  `is_forbidden` before starting any passive, so a tile-dependent forbid refuses with no
  state change. The narrower guarantee: other mid-loop `UnsupportedCombat` (for example
  from a module) can still leave earlier passives started.
- A3: the getter's purity is INFERRED from the static instruction chain read in
  PARENT_TILE_STATIC_SOL2.md / REVIEW_IMPLEMENTER2_SOL1.md on the RUN_ENV_SERVER path;
  the wrapper's runtime/environment checks were not shown to be side-effecting. Not a
  native contract.
- A4/A5: `atk1` switch index always 0 and the omitted `aiProcessGoal` are now labelled
  in code; both are latent (refused shield-go path; human-only kits).
- Three additive cases in `test_inborn_review_k1a.py` reproduce the reviewer's A1/A2
  probes and pass after the fix.
