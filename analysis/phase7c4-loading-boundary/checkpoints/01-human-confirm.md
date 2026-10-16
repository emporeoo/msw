# Authoritative human confirmation

lock-01 sends only the new1406. Real1453 validates owner session/current hall player,
allocation/map/member identity, GUID/role/type, SELECT_HERO3, active membership,
unexpired45s deadline, already-selected equal hero1001, SELECT1 and BOOLtrue.
Only in-memory status changes toCONFIRM2; hero_info stays{}.

Exact gate8 payload is [EXT47(human GUID),{BIN select_hero:1001,
BIN select_status:2,BIN hero_info:{}},1406]. No confirmation boolean or timer.
NotifyAll broadcasts one member. No immediate period mutation; next period update
checks completion. False cancellation is disabled by aitrain.can_change_hero=False.
Wrong hero original core sends1405 correction; bounded adapter rejects/disconnects
invalid traffic. Duplicate true lock does not mutate or send a second ack.

Client runtime independently changes status1 to2 and retains hero1001/period3.
Original locked skin UI and model agree. AI remain hero0 and no loading occurs.
Normalized bytecode revalidated: true branch skips cancellation at236->320.
