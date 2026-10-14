# Practice entry audit

Installed updater/archive selection confirms original practice modules unchanged.
See source_evidence.json. Original game code is read as data, never executed on
the host or staged to the device.

Selected path: HallUI mode selector -> Training (UI mode 330) -> Training Camp
-> Hero Training -> Panel.OpenHeroesTraining -> visual_main.StartLocalGame(301).
CheckCanStartLocalGame checks out_of_jade; team_InGroupMatchCombat forbids an
existing group battle. No internal-build gate occurs on this visible original
entry. Match 301 maps to m1, select_id test_pick_formal, game type LOCAL=2.

StartLocalGame builds the roster from the real player, allocates a local map ID,
sets F1 slot0/nonrobot and empty other factions based on MapRuleProto, initializes
core and visual with is_sync_mode=False and dispatches NotifyPlayerData/Login
locally. Only afterward it sends hall StartLocalGame {} and enters IN_BATTLE.
No response is awaited at this point. Do not send the same-named client callback
just because it exists: that callback launches another local battle.

test_pick_formal uses ALONE_ONLINE=5, herolist_set SET=2 inherited from test,
hero_list allhero and limit_hero_list pay_hero_list. Original local selection
builds accessible candidates independently of persisted ownership and restricts
pay-only heroes. No inventory grant is justified. Live acceptance remains pending.

This is the smallest exposed practice flow: no matching, room allocation or
combat endpoint required by source. Revival login's hidden map selector is a
separate UI entry; its bypass is unused. Whether the visible flow actually works
and which hall bookkeeping is required will be determined by passive live capture.
