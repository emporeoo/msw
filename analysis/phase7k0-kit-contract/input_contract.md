# Original-client input contract

CONFIRMED by passive receipts in `input_oracle.json`. The original retained guest used unchanged
online gateways with a pass-through observer. No kit handling was added. Raw frames, timing and UI
screenshots remain private; public examples redact the retained-player reference.

## Actual receipts

| Operation | Client opcode | Decoded arguments before the trailing opcode |
|---|---:|---|
| Learn spl1 / spl2 | 124 `NotifyUpgradeSpell` | `[Ext43("11"), "spl1"]` and `[Ext43("11"), "spl2"]` |
| Recall | 489 action 3 | `[Ext43("11"), 3, [10000,"common10000",-49500,-51900], true, {btn_info:{down_time:0,spell_dir_idx:-1,move_length:0}}, true, null]` |
| Heal / First Aid | 489 action 3 | `[Ext43("11"), 3, [10009,"summoner10009",-51973,-45351], true, {btn_info:{down_time:0,spell_dir_idx:-1,move_length:48}}, true, null]` |
| Flash / Blink, directional gesture | 489 action 3 | `[Ext43("11"), 3, [10005,"summoner10005",-45727,-49942], false, {btn_info:{down_time:475,spell_dir_idx:-1,move_length:32}}, true, null]` |
| Change hero-select summoners | 1455 `NotifyPlayerSelectHeroInfo` | `["<retained-player>",1001,1,[10005,10009]]` |

All three 489 requests were refused with `unsupported_attack_form`, `applied=false`, `queued=false`,
`persisted=false`. Opcode 124 was unhandled; learning did not unlock the online buttons. The final
summoner selection emitted its request and the current selection handler ignored the info change;
this capture proves receipt, not authoritative summoner selection support.

The earlier summoner attempt only emitted skin info type 6. A fresh session successfully pressed
Swap **and Use**, producing type 1 (`ESelectHeroInfo.SUMMONER_SPELLS`). Both captures are preserved.
Opcode 486 packets are loading/progress traffic, not skill learning. No claim relies on the earlier
misidentification.

## Not emitted, with UI evidence

1001 has slots **spl1, spl2, spl4**, with its ultimate implemented by a script named `spl3`.
The original online buttons stayed locked after the two learning requests. Directional gestures
on spl1/spl2 and a targeted ultimate tap produced no skill-slot 489. Their before/after screenshots
and action journal are hashed in `input_oracle.json`. No fake packet was sent to fill these gaps.

Actions 5 (charge), 7 (charge orientation) and 8 (rocker direction) were not emitted by these locked
1001 gestures. Action 4 was absent: none of EQ-1's seven supported items provides an active spell.
This is an explicit absence in the bounded UI fixture, not evidence that the protocol lacks those
actions. Other-hero or active-item wire shapes remain source tier until future authentic receipt.

## Source and encoding facts for 7K-1A

`NotifySetInputAction.RunNotify(unit, atype, data, auto_cast, custom=None,
is_set_rocker_state=True, private_dict_data=None)` is client opcode 489. Its receiver treats `data`
as a tagged union, not a map. Four-element action-3 data contains spell ID, slot token, x*100 and
z*100, except the source's empty-string target form. The receiver also handles a shorter spell form.
Those unobserved branches are **CONFIRMED source**, not captured wire behavior.

Actions 1/2 accept scalar or paired rocker data; source divides orientation by 10000. Action 7
divides its orientation by 100. Action 8 constructs a vector from a two-element direction pair.
Actions 4/5 require their later port's source-specific interpretation. The typed inventory retains
every receiver signature, direct `IS_SYNC` usage, defaults and source pin.

Existing encoders are the contract: ExtType **43** carries an ASCII unit GUID; ExtType **44** carries
an inner MessagePack integer xyz triple truncated at scale 100; ExtType **47** is used by existing
server combat-member references. Floats use the existing `use_single_float=True` frame encoder.
Client hero-select player references are plain string/bin values, not unit Ext43 or server Ext47.

**Packer correction:** source and normalized bytecode show a `callable(inspect.getargspec(...))`
branch. A dummy class probe on the installed client returned `ArgSpec`, `callable=false`, and
`NewPackParams(7,None) == (7,None)`. The real 489 receipts also retain the final `None`. Therefore
the earlier audit's general claim that trailing defaults are trimmed is not supported. An omitted
argument at a caller, such as 124's default `is_notify=True`, is a separate mechanism. The generic
packer port must preserve the installed behavior and verify each custom `PackParms` separately.

`notify_schema_typed.json` contains 629 classes and 107 conservatively reachable/input classes.
Runtime argument-type observations supplement source constraints. Nested extension payloads and
overloaded dictionaries remain labelled; inferred names are not stronger evidence than a receiver
or sender. The full inventory remains available for dynamic callback edges omitted by static reachability.
