# 7F-2 supported notification contract

CONFIRMED source/test contract; actual one-client final run confirms reception except
238, which correctly has no human recipient. No dedicated-server parity claim.

| Stage | Opcode | Contract |
|---|---|---|
| Original intent | C->S 489 | `[ref(hero),3,[1,target_guid],F,None,T,None,489]` |
| Stop repeat | C->S 297 | Owned hero ref; pending source-valid hit may still land |
| Facing |16|Hero ref, target xyz quantized times 10, param 1 target ref |
| Movement transition |1|Hero ref and current x/z, only when movement was active |
| Start |85|Hero ref, allocated cast GUID, 100101, initial CD 0, HP/mana/resource times 100, `{1:T,5:target_guid}`, orientation |
| Play |183|Same hero/cast/spell, CD 999, `{4:90}` plus key 1 attack2/attack3 when selected |
| End |84|Same hero/cast, NORMAL 2, NONE 0/MOVE 1/SELF 5, orientation, parallel 0; disconnect uses DEATH 4 (development policy, no source disconnect path; INFERRED) |
| Nonlethal |252|`(hero,target,0,1,100,F,T,F,T)` and absolute target HP |
| Exact lethal |253|Hero/target refs, health placeholder 0, physical 1, 226, F, T, F, T |
| Hit FX flush |58|`(hero_guid,target_guid,100101,index)`; indexes 0/1/0 for combo 0/1/2 |
| Vision |238|Hero ref, victim faction 2, allocated sight GUID, 2000ms; faction 2 only |
| EXP |258|Hero ref, current 52, total 52 |
| Death/release |248|Hero/target refs, F, gold/EXP maps, T, F, F, F |
| Next advance |249|Target ref |
| Later sync |235|Hero 33800/33800, own soldier bounty 3800; EXP retained in state/258/248 |

Normal action processing creates facing/start/play before the hit. Exact-zero 253
is immediate; vision is produced by the damage path, 252 flush follows animation,
then hit FX 58 and death drain 258/248. Deletion is deferred. The replacement's sync
send remains after combat advancement, preserving accepted reward behavior; no
universal source scheduler tie order is claimed.

GUIDs are runtime values. Final proof happened to use hero 11, target 72, casts 73..93
at odd values. Numeric target data is never replaced by EXT 43 inside the input list.
Runtime GUID allocation is shared with cures and sight IDs. No 516 was observed.
