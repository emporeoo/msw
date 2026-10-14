# Practice dependency map

CONFIRMED means selected active source plus live acceptance where applicable.
INFERRED means server policy inferred from the client contract. UNKNOWN marks
unavailable original backend behavior. Source/packet details: request and response
catalogues, source_evidence.json and battle_runtime.json.

| Order | Dependency | Subsystem | Classification | Result/owner |
| --- | --- | --- | --- | --- |
| 1 | Trusted guest association, SQL LOAD, account/player bootstrap | HALL | CONFIRMED | Same aid2/role_guid2/MAS4; database unchanged. |
| 2 | Public open_heroes in PlayerAvatar init | HALL | CONFIRMED | Exact active openhero91 list; SetOpenHeroList computes original integrity digest. No ownership. |
| 3 | Hall FSM, activities, pong and time | HALL | CONFIRMED | Existing responses, stable [11,1,16,5]. |
| 4 | Match -> Training(UI330) -> Hero Training | HALL | CONFIRMED | Original panel and guards via real input. |
| 5 | StartLocalGame(301), m1 and test_pick_formal | PRACTICE SESSION | CONFIRMED | Original local initializer. Game LOCAL=2, sync=false. |
| 6 | Local map ID, F1 human slot0, faction slot counts | ROOM | CONFIRMED | Client structures only. No server room allocation or public room service. |
| 7 | Fill F2 one AI member | PRACTICE SESSION | CONFIRMED | Original is_ai_fill and CombatGame; no bot accounts or SQL rows. |
| 8 | NotifyPlayerData and NotifyPlayerLogin | BATTLE PREPARATION | CONFIRMED | NotifyManager executes locally. Avatar own_heros remains{}. |
| 9 | StartLocalGame{} hall notification | PRACTICE SESSION | CONFIRMED | Gate3/index351309359; no reply awaited; backend records LOCAL_REPORTED. |
| 10 | Matching/queue/confirmation | MATCHMAKING | CONFIRMED absent | Selected entry bypasses RequestMatch and online allocation. |
| 11 | SelectUI, configured accessible heroes and Captain America1001 | BATTLE PREPARATION | CONFIRMED | Local hero pool; original free training selection. Hall Thor display unrelated. |
| 12 | Original human confirm and bot selection | BATTLE PREPARATION | CONFIRMED | NotifyPlayerSelectHero/ConfirmSelectHero local; no ready RPC to hall. |
| 13 | FINAL_PREPARE -> local StartLoading | BATTLE PREPARATION | CONFIRMED | Core CombatSystem sets LOADING, AI progress100, NotifyStartLoading. |
| 14 | Original map/resource loading and NotifyPlayerFinishLoading | BATTLE PREPARATION | CONFIRMED | Progress and completion execute locally. |
| 15 | Local combat start -> CombatUI -> PLAYING | COMBAT | CONFIRMED | Map m1, game status4, advancing tick and initialized hero. |
| 16 | Endpoint/token/handshake | GAME SERVER | CONFIRMED absent | No combat endpoint requested or separate battle handshake observed. |
| 17 | Joystick, spell upgrade, attack, bot/minions | COMBAT | CONFIRMED local | NotifySetInputAction/UpgradeSpell/LeftAutoAttack sync=false, no continuous network semantics. |
| 18 | Original Quit Game -> local game over | COMBAT | CONFIRMED | Original UI invokes NotifyGmForceGameOver; no project code invokes it. |
| 19 | ClientCombatGameOver{'gi':...} | COMBAT | CONFIRMED | Gate3/index749229985, one result report. No reply awaited; no result/reward persistence. |
| 20 | Leave -> LeaveCombatGame{'is_play_again':False} | PRACTICE SESSION | CONFIRMED | Gate3/index1376388969; record cleared, local objects released. |
| 21 | Return to connected HallUI | HALL | CONFIRMED | Original [11,1,16,5], loading clear; optional mail/awards/social remain unanswered. |
| Policy | Original backend's local match bookkeeping and reward rules | PRACTICE SESSION | UNKNOWN | No original server code; project records lifecycle only and grants nothing. |
| Policy | Public list originally supplied by server based on openhero | HALL | INFERRED | Contract and exact active client catalogue confirmed; original server policy unavailable. |

Server bootstrap availability is necessary. Practice creation/preparation and
combat simulation are client-owned in this supported flow. Arrival proximity
does not turn background hall requests or result uploads into battle handshakes.
