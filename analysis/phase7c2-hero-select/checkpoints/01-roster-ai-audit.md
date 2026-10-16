# Original roster and AI policy

CONFIRMED active CombatGame._InitCombatGame_Template accepts server-side
faction_players and checks their count against map-rule faction_slot_num. The
installed match6 maps to pvp_5v5_match_pre_com, rule sync_5v5_basic_com inherited
from sync_1v1: faction_slot_num=(5,5), is_ai_fill=True. It fills every missing
slot in both factions before hero selection. The synchronous online receiver
UnpackCombatGame does not execute that constructor or generate any participants.

Original fill record: is_fill_robot=True, guid='ai_fill_'+IdManager.id2str(genid()),
name='', is_robot=True, icon41. UnpackMatch sets type AI2, global position=slot+1;
the second faction starts at slot5. Filled AI has fake=False, unlike pre-supplied
matchmaking robots which become fake=True. They live in ai_combat_member_dict;
humans live in combat_member_dict. Both are CombatMembers and share the position
map. No bot account, avatar entity, SQL role, ownership or credential is required.

INFERRED adapter: apply this recovered core policy in the replacement combat
server to the bounded hall allocation [[existing human],[]]. This yields one
human at position1, allied AI positions2..5, enemy AI positions6..10. Human
GUID/name/group/hall_stub/role_guid are preserved; only the prior phase's pos0
is corrected to the original slot+1 rule. Allocation remains one real human.
AI GUIDs use ai_fill_ plus fresh opaque 24 lowercase hex characters, the observed
ObjectId string shape. Replacement generation uses token_hex(12); original
ObjectId timestamp/counter internals and unavailable service allocator are not
claimed. Bots have no aid, role_guid, hall_stub or group_guid fields.

Answers: human teammates originate in match allocation, not this client;
vacant slots and enemies originate in the core fill rule. AI are CombatMembers,
not persistent players. Roster exists before 1400 and is delivered in 223.mem,
not inserted into hero_select_info. is_ai_fill, rather than the word aitrain,
controls filling. aitrain controls the selection policy. One human plus fill
is supported by the recovered core constructor. Whether the original production
queue ever admitted a solo human without four other matched humans is UNKNOWN;
this milestone does not claim to reconstruct that proprietary queue policy.

Source paths and installed archive/source hashes are in source_evidence.json.
The archive matches the fresh device inventory a06eb4d5... and was inspected as
data without importing recovered game modules.
