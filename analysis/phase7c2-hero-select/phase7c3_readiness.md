# Exact next boundary

Phase7C-2 is complete at the captured unanswered NotifyPlayerSelectHero1452
[existing human GUID,1001,false] from the real original hero tile. Reuse
--stage select, existing guest2, the ten-member temporary roster and group_info.
No additional7C-2 live attempt is needed.

Next bounded work: selection period activation and first accepted human pick.
Original StartHeroSelect sends1400 before EnterNextPeriod(WAITING1). WAITING has
zero duration here. Next original engine update enters SELECT_HERO3 with45000ms,
active_player_list containing the roster and member selection statusSELECT1.
Audit1402 NotifyUpdatePeriod, PlayerStartSelectHero and1405 NotifySelectHero
including PackSelectHeroInfo/GetHeroSelectInfo defaults before implementing them.

The captured request is correctly decoded but has not been applied: periodNONE0,
hero0/status0 remain, no ack, no lock. Do not treat the visible catalogue or
the UI's default displayed number12 as a running authoritative selection timer.
AI selection remains server-owned and unimplemented; source uses benefitaihero
lane-aware picks and timed selection after entering SELECT_HERO, not client fill.

Keep any next milestone separately scoped. Do not let selection completion start
loading implicitly. No loading, battlefield entry or synchronization belongs to
this completed milestone. Read REPORT.md, all four checkpoints, hero_select_info,
first_selection_request, roster_model, ai_policy and source_evidence first.
