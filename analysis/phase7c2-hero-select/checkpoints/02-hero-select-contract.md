# Contract before live response

CONFIRMED HeroSelectSystem.StartHeroSelect sets core game status SELECTHERO2,
initializes AI cosmetic metadata and every period, sends NotifyStartHeroSelect,
then enters WAITING1. Thus the fresh 1400 payload has select_period=NONE0, not
SELECT_HERO3. Initial AI hero/status are zero. Timers are absent from 1400.

Gate8 IGateClient.notify_message, required NotifyMessage field1 bytes:
MessagePack [hero_select_info,1400]. Every named key and select_id uses BIN,
numeric hero keys use integers. No entity RPC hash, callback ID or service route
exists inside this notification. The combat socket implicitly selects genv.player.

Minimal implemented info: select_id=aitrain, select_type=NORMAL1,
select_period=NONE0, can_cancel_confirm=False, can_exchange_hero=False,
can_hero_repeat_in_game=True, can_hero_repeat_in_faction=False, ban_hero_pool=[],
select_hero_pool=91 installed allhero/openhero intersection,
own_hero_dict=87 heroes mapped to 0. Optional best-player/history, ban state,
combat-cancel state and waiting extras use audited receiver defaults.

aitrain inherits test -> default: herolist_set=SET2, hero_list=(allhero,),
limit_hero_list=pay_hero_list, com_hero_list=benefitaihero, pick_mode=NORMAL1,
same-faction duplicates disallowed, opposite-faction duplicates allowed.
BaseSelectHero.InitSelectOwnHeros exposes unowned pool entries with value0,
excluding the four pay-only heroes unless owned. No SQL ownership is granted.
This is the online subsystem's own pool, not reuse of the training shortcut.

Receiver: NotifyStartHeroSelect -> client_step SELECTHERO3 -> UnpackHeroSelect
-> InitFactionPlayers sorted by member position -> InitSelectHeroAnonymous
-> gui.GotoHeroSelect -> RebuildCombatCancel. Team data comes from existing
CombatGame; heroes/skins/loadouts per member remain initial zero/defaults.
No captain/leader selection state is required for normal aitrain.

Original next server edge is NotifyUpdatePeriod1402(WAITING1,{left_duration:0}),
then SELECT_HERO3 with 45000ms and active_player_list, from the period engine.
These are not required merely to enter the UI and are initially unsent here.
Human click source SelectHero -> NotifyServer NotifyPlayerSelectHero1452,
arguments (player_guid,hero_id,auto_confirm=False), gate7 NotifyMessage.
No selection completion, confirmation, loading or sync is implemented.
