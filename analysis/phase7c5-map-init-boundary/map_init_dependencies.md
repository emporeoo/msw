# Original online startup ordering

CONFIRMED by active archive selection, recovered source and normalized bytecode:

1. 487 -> CombatSystem.PlayerFinishLoading(guid, False): member progress100,
   SetPlayerCreated(guid, True), no completion notification.
2. A later CoreGameUpdate in LOADING checks IsMemberFinishLoading. It requires
   all online human members and watchers, excluding the separate AI dictionary.
3. Set server game PLAYING4; reset current and total tick time to0.
4. CombatSystem.StartServerGame first broadcasts NotifyTickTimeSync235 with
   total_tick_time, empty tuple, True, multi_tick_times. The receiver is
   RunNotify(server_tick_time, sync_list, is_force=False, multi_tick_times=1).
5. CreateActorForPlayer sorts all ten roster positions. CreateActorWithBattleMember
   creates actors and broadcasts NotifyCreateActor222. This is before409.
6. Initialize AI waypoints/statistics; CreateHeroForPlayer creates server units
   for the actors from selected heroes and map born positions. This is before409.
7. CreateBuildings; InitGrasses. These are also before409.
8. MapSystem.MapInit(map_name) first broadcasts NotifyInitMapVisual409 with zero
   parameters. Then it creates and initializes the core map components.
9. Initialize spring triggers, faction spells, rules, sound and other gameplay
   systems. Later StartServerGame broadcasts NotifyStartGameGo228 and combat VX.

409 is therefore not the first post-loading server action. Sending it directly
after487 would skip the original startup sequence. Implementing its prerequisites
would cross the requested hard stop before tick synchronization and spawning.
No production map-init sender is added. The first pending notification is235;
the first pending entity notification is222. Both remain disabled.

409's receiver only calls MapVisual.MapInit(visual_env.map_name). For this5v5
map it constructs visual SPAWN, RES_OCCUPY, MONSTER and BOOM components and calls
Play_Init on them. Their inherited Play_Init is empty; BOOM construction loads
a sound bank. The message carries no map, seed, tick, faction, roster, unit or
scene payload, and emits no explicit client acknowledgment. The surrounding
online source is the evidence, rather than a copied local-training capture.

The first post409 wire message depends on core component initialization and
the remaining startup systems.228 is later, not proven immediately next.
That wire sequence remains unobserved because409 is disabled at this scope stop.
