# Identity and roster model

| Identity | Representation | Lifetime |
|---|---|---|
| Account aid / player role_guid | existing SQL integers2 /2 | durable, unchanged |
| PlayerAvatar entityid | raw12-byte MSWLOGIN0001 | existing transport routing handle |
| Human combat GUID |24-byte ASCII hex of that entity handle | current allocation/session |
| Group GUID | hall-owned24-character ASCII handle | existing temporary team |
| Map GUID | allocation-owned24-character ASCII handle | existing temporary match |
| AI GUID | ai_fill_ plus fresh24 lowercase hex chars | temporary combat member only |
| Hero config ID | integer, e.g.1001 | config reference, not entity GUID |
| Hall slot | zero-based0 for existing human | team allocation |
| Combat position | globally unique1..10 | recovered UnpackMatch(slot+1) |
| Faction | F1=1 positions1..5, F2=2 positions6..10 | map rule assignment |

Server supplies all10 members in NotifyInitCombatGame.mem before1400. Client
creates CombatMember objects by unpacking those records, generates zero extra
participants, and divides humans/AI into separate dictionaries. AI are not
PlayerAvatar entities or persisted players. Human group_info is required by the
original hero team panel even for a one-person group. AI have no group mapping.
No AI heroes, skins, loadouts or permanent ownership are preselected at this edge.
