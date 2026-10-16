# Real1405 acceptance

At05:44:42.610328Z server sends gate8 NotifySelectHero:
[EXT47(human GUID),{BIN select_hero:1001,BIN select_status:1,BIN hero_info:{}},1405].
EXT47 resolves to the original existing CombatMember. This is a single-member
update, no slot/faction/timer/skin or whole-roster payload.

Original UI renders Captain America's model, selected tile and team portrait,
and exposes Lock Hero. Runtime independently has selected/display1001,
has_selected=True, human hero1001/status1, period3/client_step3,10 members/9AI.
49 distinct accepted connected sample ticks span25.277s; stale disconnect samples
are excluded. Zero tracebacks. Combat zlib and independent hall stream validate.
Screens/logs stay private; live_state_evidence.json and transport_verification.json
contain the publishable proof. UI plus runtime acceptance is confirmed.
