# 7I-2 SCOPING addendum v1: owner-authorized correction (F1, F2)

This addendum corrects the frozen `SCOPING.md`, which stays byte-identical and pinned.
Where the two disagree, this addendum governs. Authority is `owner_approval_v3.json`
(Option B), based on `checkpoints/FINAL_REVIEW-pre-correction.md` findings F1 and F2.
F3 and all unrelated native limitations are explicitly excluded.

Source paths are under `recovered-client/original/py`. They are read as text or data, and
bytecode is read only through `xdis` disassembly. Nothing recovered is imported or executed.

## Correction 1: pedestals are BUILDING_FLAG and are protected (F1)

**Retracted.** The frozen sentence "Pedestals are BUILDING_GOD and skipped, as are doors" is
wrong.

**CONFIRMED source.**

- Unit rows 4301–4320 ("tower pedestal") have `sub_type` 66, which is
  `EUnitSubtype.BUILDING_FLAG` (`d52f40e4.py:1064`). BUILDING_GOD is 67.
- `CreateBuildingImpl` sets `building_proto` for every building except doors, which return
  early (`1a331826.py:98-110`).
- `InitTowersAttackOrder` skips only BUILDING_DOOR (65) and BUILDING_GOD (67), and buildings
  with an empty `pre_die_list` (`1a331826.py:145-167`).

The protection set therefore has 26 buildings:

- the 14 tower/base chain members;
- the 12 pedestals that have a predecessor:

| Pedestal | Predecessor | Pedestal | Predecessor |
|---|---|---|---|
| 45 | 22 | 55 | 31 |
| 46 | 23 | 56 | 32 |
| 49 | 24 | 57 | 36 |
| 50 | 25 | 58 | 37 |
| 51 | 29 | 61 | 38 |
| 52 | 30 | 62 | 39 |

Each pedestal gets buff 100036 / immunity template 104 at start, and loses it when its
predecessor dies.

**Order.** `building_dict` uses int keys 21–62 in a 128-slot CPython 2.7 table, so iteration
is ascending (INFERRED from the dict implementation). Protection keys are therefore
allocated 21…40, then 45…62. `post_tower_guids` follows the same order: tower 22 unlocks 21,
then 45.

**Unchanged.** Pedestals already carry `default_immune_effect` 104 and are never attack
targets. Wells (64, empty list) and doors (65) remain unprotected by the chain.

## Correction 2: protection buff notifications 661/662 (F2)

**CONFIRMED source.**

Buff 100036 has `notify_client: true` and the default `notify_client_type` ALL
(`22e8e966.py:51,70`).

`AddBuffFromProto` (`3bf1b4b8.py:136-162`) runs these steps:

1. allocates `buff.guid`;
2. `AddImmune(target, buff.guid, 104)` sends 669;
3. sends `NotifyAddBuff` (661).

The 661 arguments are:

- `unit`;
- `caster`: the building itself, because there is no spell (`22e8e966.py:79`);
- `buff_id` 100036;
- `buff_guid`, the same key as the 669;
- `left_duration`: `GetExpire()`, which is 0 because the buff has no timer, minus
  `total_tick_time`. This is 0 at world start (`22e8e966.py:133-139,166-167`);
- `max_duration` 0;
- `amount` 1;
- `spell_id` None;
- `is_dispel_debuff` False (`22e8e966.py:71`);
- `extra_proto` None.

`DelBuffFromUnit` (`3bf1b4b8.py:476-502`) sends `DelImmune` (670) first, then
`NotifyDelBuff` (662) with `(unit, buff_id, buff_guid, caster)`.

There is no server-side `sfx` buff code (`3bf1b4b8.py:8-10`), so no other packet is sent.

**CONFIRMED bytecode.** `Notify.NewPackParams` (`5c357121.pyc`, disassembled) passes the
`inspect.getargspec(...)` ArgSpec to `callable()`. That returns False, so no trailing default
is ever trimmed, and all ten 661 arguments travel explicitly. The bundled `inspect` is the
standard one (`27b14f2e.py:584-592`).

**Original receivers** (`a5449be1.py:8-43`, `0a9e44d3.py:28-75`):

- 661 → `buff_visual.AddBuffFromProto`, which stores `unit.buff_info_dict[buff_guid]`;
- 662 → `DelBuffFromProto`, which pops it.

The visual `sfx` code is gated off for buildings: `sfx_enable_type` [0] versus unit type 6
(`22e8e966.py:286`). So no visible change is expected; this is INFERRED.

## Wire contract added

| Opcode | Arguments before opcode | Order |
|---|---|---|
| 661 | unit ref, the same unit ref (caster), 100036, integer key, `-tick` (0 at start), 0, 1, None, False, None | immediately after that unit's 669 |
| 662 | unit ref, 100036, integer key, unit ref (caster) | immediately after that unit's 670, before the dying building's 248 |

## Verification obligations

- **Tests:** 7I-2 candidate tests for the skip rule, pairing order, unlock order, and
  receiver arity/types parsed from the hash-gated source AST.
- **Seal:** a new `golden_structures_v2.json` with in-hook adjacency checks. The v1 seal and
  generator are preserved.
- **Successors:** v2 bodies for the four affected successors under the same eight historical
  slots. The v1 module is preserved in `checkpoints/pre-correction/`.
- **Live:** a bounded original-client check of 661/662 receiver completion and
  `buff_info_dict` state.
