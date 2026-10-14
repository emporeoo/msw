# Passive original practice request

passive-02, hall request order45: StartLocalGame=351309359, C->S gate3,
mobile.server.EntityMessage, PlayerAvatar raw MSWLOGIN0001, parameters=80 ({}).
Original visual_main.StartLocalGame first allocates map/roster and sends local
NotifyPlayerData/Login. This RPC is a hall notification, not a match request or
an async result. Its same-named S->C callback requires match_id/combat_info and
would launch another battle; sending it here would be incorrect.

Real UI: Match -> Training -> Hero Training. Original SelectUI appears with
match301/mapm1, stageMAP=2, visual_sync=false, local game statusSELECTHERO=2.
Only one human uses the persisted player routing ID. Original core allocates
local AI. No separate game-server transport is requested.

Earliest actual blocker is the empty public hero catalogue from minimal login:
PlayerAvatar.init_from_dict calls SetOpenHeroList(content.get('open_heroes',[])).
Empty input clears availability but leaves its previous integrity digest, so
CheckOpenHeroListValid fails and the original UI empties all hero candidates.
This is neither inventory ownership nor missing practice callback.

Installed OpenHeroProto differs from original archive. Exact active 3.23.1327
openhero has91 IDs, no disable list. AST literal extraction preserves order and
source hashes in practice_catalogue.json. Add that public catalogue only to the
opt-in practice bootstrap, keep hero_comp and saved JSONB profile empty. Do not
disable data_check or manufacture ownership. Run full regressions before sending.

Original Back succeeds without a reply, emits LeaveCombatGame=1376388969 with
{'is_play_again':False}, releases local core/visual and returns HallUI. Backend
will record start/leave only; the empty start RPC does not identify mode/map/hero.
