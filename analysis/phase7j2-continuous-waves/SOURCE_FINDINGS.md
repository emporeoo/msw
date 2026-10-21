# 7J-2 continuous-wave source findings

CONFIRMED means recovered Python/data read as text or restricted AST, never imported or
executed. No native probe was run for this investigation. These are client-source
reconstructions, not dedicated-server parity claims.

## W3: combined mods and frame position

CONFIRMED. `mod_system.py` (`51b65e1b.py`:117-145) collects unique changed attribute names
per GUID. The frame flush resolves the unit, skips missing units and dead non-heroes,
and builds `[(guid, [(DUAL_NOTIFY_ATTR[attr_name], mod.PackNotifyData()), ...]), ...]`.
It clears the accumulation map and sends `NotifyAll('NotifyCombineUnitMod', notify_list)`.
`2268c82d.py`:221 maps this notification to opcode 261.

`84b05cb8.py`:281-289 packs an unchanged attribute as `int(org * 1000)`, otherwise as
`(int(org * 1000), int(calc_result * 1000))`. A level-10 soldier speed mod is therefore
attribute 14 carrying `(22000, 22400)`, after its creation template's original 22000.

`combat_update.py` (`61ccb70a.py`:288-340) orders movement, bullet, timers, command, trigger,
AI, summon, spawn queue, buildings, animation, map, damage, periodic work, SFX notifications,
then the combined-mod flush, then death checking. The source speed update in
`unit_system.py` (`6832c884.py`:1881-1885) is accumulated in the creation frame and is
flushed near that frame's end. The max-health/attack percentage buff uses this same flush.

## W4: super-enhance buff notifications

CONFIRMED. Restricted inheritance expansion of `MapUnitBuffProto` 2043021 gives exactly
`attr=[{id:1043,value:0.3},{id:1044,value:1.0}], buff_code_name_list=['attr'], can_clear=False`.
Its parent 2043001 also lacks `notify_client`; neither row adds that key.
`AttrProto` 1043 is `max_health`/`pct`, and 1044 is `atk_damage`/`pct`.

`buff.py` (`22e8e966.py`:70) sets `is_notify_client` to
`'notify_client' in proto and proto['notify_client']`. `buff_system.py`
(`3bf1b4b8.py`:50-55, 143-166) constructs the buff, modifies its attributes, and sends
`NotifyAddBuff` only when that flag is true. `SendBuffNotify`:185-187 refuses again when
the flag is false. Therefore 2043021 sends no add-buff packet. It still changes the
attributes and produces their combined 261 notification.

There is an additional immediate health packet. `attr_trigger.py` (`4bf6b2f4.py`:30-44)
adds a non-equipment max-health increase to current health through `ModifyUnitHealth`.
`mod_system.py`:61-82 sends `NotifyUnitHealth(unit, cur_health, play_anim)` with default
`play_anim=True`. `2268c82d.py`:215 maps it to 255. This occurs during buff application,
before the later combined-mod flush. The original receiver accepts `(unit, health,
play_anim=True)` (`01913d0a.py`:821-836).

## W5: buildings counted per way

CONFIRMED. `building_system.py` (`1a331826.py`:114-119) adds any created building with
a `waypoint_id` in its MapUnitProto to the corresponding set. Its death path removes
the building from that set (:204-206). `GetTowerCountByWay`:283-291 counts the remaining
members of the requested faction without filtering their subtype.

A restricted AST expansion of every MapUnitProto row finds 78 building rows with a
waypoint, all of subtype 631, 632 or 633. No other building subtype has the key.
The `5v5_marvel` catalogue uses 18 of these rows:

- way 1: 4063-4068;
- way 2: 4051-4053 and 4059-4061;
- way 3: 4069-4074.

All tower-pedestal rows 4301-4320 are subtype 66 and lack `waypoint_id`. They do not
contribute. The new production `way_buildings` projection retains all 78 source rows;
the match's actual live-building catalogue determines which are counted.

## Siege and super attack timing

CONFIRMED. `spell_system.CalcSpellAnimRate` (`a5e7d797.py`:516-544) uses default
`anim_speed_type=2`, `normal_atk_len=1000/atk_speed`, and when animation end time is at
least that interval, `anim_rate=anim_len/(normal_atk_len+100.0)`. Both new kinds have
`atk_speed=1.0`, animation end 1000, so cooldown is 1000 ms and animation rate is
1000/1100. Model-6 missile animation time is 210 ms; model-7 hit time is 266 ms.
The rate advances animation time, so those raw animation offsets are not wall-clock
offsets. Source model radii are 2.5 for melee/ranged, 3.0 for siege, and 4.5 for super.

## Extraction validation

The new `extract_wave_schedule_data.py` imports only accepted, hash-gated project
readers. Those readers parse recovered tables as AST. It does not read either research
JSON oracle for production derivation. It independently expands all 44 events and
16 unit rows, computes 51 levels with Python-2 integer division, templates, speed
scaling and rewards, and checks active/base spells and animations agree.

Two fresh derivations reproduced production bytes. Independent comparison against
`wave2_research_tables.json` passed all 816 level rows, 4,080 attribute values, 816 speed
values and 816 reward pairs. A deliberately mismatched helper expected-hash refused
before import. The focused test file additionally checks all events, independently
packed template mods, restricted evaluator rejection, siege/super damage rows,
animations, priorities, tower indices, and timing.

Production data SHA-256:
`cd0af410d05b7fb9a98b5bcef0ac3fd805e367de0e4351b49006aa274842e558`.
Historical `wave_data.json` remains unchanged:
`b5227556f4524dfefc284e2bdf4894b2633bf71055f4ef43dcba203c34f1351e`.

Supplemental inspected source hashes:

| Recovered source | SHA-256 |
|---|---|
| 3bf1b4b8.py, buff_system | b9ec3b5005f8783a96bf20079d0636c1698362612ee12ba2be7e9478ae7bb30f |
| 22e8e966.py, buff | 7e2c8d5afc8e90093d4fc714f2f8f56390b1494da822aa7ed39ab1348c2bde79 |
| 84b05cb8.py, attribute mod | c341ae8e83a06a81c1f0b9bb67b2192aa74a3d3d96a562dcb30ff6232d417172 |
| 2268c82d.py, notify ids | e0b8f4e5c686086583326a88da0ae3de414df2f5bda0835b90bace7b87adc30c |
| 51b65e1b.py, mod_system | 6196fd3d7e573aa2132f1de10e1234403d0b3a4b08abb06c9fd06fbf16b62096 |
| 61ccb70a.py, combat_update | 596f6302fef568d05a0a273776450ea2cdbd432c965ab9637c7c5ac83535ef66 |
| 1a331826.py, building_system | 17e20113acd83cecf2f1a7f613aca4d500ffd7d1b7ff56772db48a9dd90fd903 |
| 8f9ea8a0.py, MapUnitProto | 6d170ed790ed347ae211f44b0f97fede6810e84c647561bb1409d2b588f3cd38 |
| 4bf6b2f4.py, attr_trigger | 34dce8f67f5a9e3e37b94fa62afbbe88d5627f9f08a8be6b2baa370e10d455c4 |

The handoff's `source_hashes.json` and 7J-1 hash-gated reader manifest retain the other
source hashes and table provenance. No historical evidence was edited.
