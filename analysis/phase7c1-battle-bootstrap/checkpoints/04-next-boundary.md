# Stop before hero / roster preparation

CONFIRMED accepted boundary: visual INITCOMBAT2, map and human CombatGame created,
without selection or loading. Server remains at a one-shot BOOTSTRAP_SENT record.

Next source-defined subsystem begins with NotifyStartHeroSelect opcode1400:
gate8 NotifyMessage [hero_select_info,1400] ->
gcore/notifys/hero_select_2clt_notify.py:8 RunNotify -> client_step SELECTHERO3 ->
hero_select_visual.UnpackHeroSelect -> InitFactionPlayers -> InitSelectHeroAnonymous
-> gui.GotoHeroSelect -> RebuildCombatCancel. This packet was not sent.

NotifyRebuildSystem441 with RebuildSelectHeroSys can also carry PICK_HERO data,
whose nested NotifyRebuildSelectHero442 opens the same UI. At LOGINING it is
empty and changes no state. No empty rebuild was needed in the live proof.

Phase7C-2 should begin at the accepted INITCOMBAT state and audit the AI training
selection contract (configuration token 'aitrain'), full combat roster and AI
ownership before implementing the minimum NotifyStartHeroSelect edge. Do not
infer enemy AI from the hall confirmation placeholders or create SQL bot accounts.
Capture the first actual selection-side client request only after that separately
scoped response is proven. No first hero request exists in this phase's captures.

NotifyStartLoading225 and map/scene entity initialization409 belong later.
NotifyStartGameGo228 and frame/skill/movement synchronization remain untouched.
