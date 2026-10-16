# Static construction and deferred original systems

The installed pvp_5v5_match_pre_com MapInfoProto selects rule sync_5v5_basic_com,
scene5v5_marvel and event data5v5_marvel. The rule disables fog. Born positions
come from born[position-1], not invented coordinates. Orientation is the negative
radian conversion of the middle field, rounded to two decimals by245 PackParms.
spawn_positions.json records all ten entries.

CreateHeroForPlayer iterates sorted positions and finds actors by member GUID.
CreateServerUnit emits245, followed by246 only for the human's first control
unit. The source initializes AI after creating the heroes. The bounded adapter
creates the required records and exact constructor notifications, with no AI
brain, waypoints, strategy, salary, passive casts, buffs or gameplay advancement.
The client executes its original constructor and spell-component initialization.

245 has21 arguments. Unit IDs are positive integer11..20 for heroes,21..62 for
buildings; actor IDs1..10 and member GUIDs remain separate. This isolated ID
allocation reproduces type and uniqueness, not original global consumption by
timers/spells. Human aid2, role_guid2, PlayerAvatar raw ID, CombatMember GUID,
actor1, hero unit11, config1001, map GUID, slot0/position1 and faction1 are distinct
identities even where two numeric values happen to coincide.

Base data uses installed COMBAT_UNIT_MAP integer keys. Heroes start level1,
exp0, health from their installed max_health, original mana/resource values and
MapSalaryProto initial gold300. Mod data uses DUAL_NOTIFY_ATTR integer keys:
org*1000 when equal to the calculated result, otherwise [org*1000,calc*1000].
max_res is a direct number. The extraction tool reads AST literals and interprets
only required numeric arithmetic at the initial level. It never imports or
executes recovered game modules. Full combat stat/loadout/passive parity is not
claimed or required for the map receiver.

CreateBuildings uses42 installed placements from map_data/5v5_marvel/building.
All42 creation receivers complete. Two4077 doors, IDs43/44, follow the original
client branch that excludes BUILDING_DOOR from unit_mgr.unit_dict. Therefore the
correct registered total is50: ten heroes and40 buildings. This is not packet
loss. Models are constructed through the original visual path. The350 packet
contains the source delay-show pairs. No server timer is advanced to reveal or
activate towers. Spring cosmetic SFX are safely deferred;409 does not use them.

InitGrasses emits100325 packets from installed GrassProto entries for this scene.
Position is EXT44 containing MessagePack [int(x*100),int(y*100),int(z*100)]; type1
SYSTEM, BIN proto ID, radius16. The client already constructs these100 grasses
during225 loading, so OnCreateGrass's original duplicate check retains100 without
duplicating mapper entries. Static mapper grasses are scene-owned and emit no
server packet. Dynamic grasses and grass simulation are outside scope.

Server-only AI waypoint/statistic setup has no required client payload here.
Tower attack ordering, invincibility buffs, passive spells and triggers implement
gameplay and are deferred. They are not referenced by MapVisual.MapInit. Original
building cosmetic SFX also do not supply map component context. The minimum
client-facing construction subsequence is preserved without these optional or
simulation actions; this is not a claim to reproduce every production startup
notification or authoritative combat state.
