# Selection state map

| Edge | Server period/member | Client effect | Evidence |
|---|---|---|---|
|1400 StartHeroSelect|NONE0, hero0/status0|client_stepSELECTHERO3/catalogue|source and live|
|1402 WAITING|WAITING1,0ms|period1, no active list|source and live|
|1402 SELECT_HERO|period3,45s, all10 active/statusSELECT1|period3/active list/countdown; member replicas stay0|source and live|
|1452 pick|validate human/1001/false; hero1001/status1|awaits1405|source and live|
|1405 NotifySelectHero|same temporary member|EXT47 resolves member; hero1001/status1, model/tile/Lock UI|source and live|
|1453 Lock|capture only, remainSELECT1|optimistic Unlock/skin UI, replica still1|source and live|
|1406 NotifyConfirmSelectHero|would setCONFIRM2|would update lock replica|source only, unimplemented|
|all confirmed or timeout|auto-select/confirm thenFINAL_PREPARE4/20s|next1402|source only, unimplemented|
|END5|StartLoading ->225|loading|source only, unimplemented|

Server game status becomesSELECTHERO2 at period activation. The client game's
bootstrap status staysLOGINING1;1400/1402 use visual client_step/select_period.
No observer forces either field. All temporary selection state is removed at
disconnect. Expiry in this experiment closes the connection before continuation.
