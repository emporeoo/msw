# Original local battle preparation

Client creates map/roster, initializes nonsync core/visual, locally dispatches
NotifyPlayerData/Login and sends hall StartLocalGame{} once. SelectUI appears.
Original public availability integrity succeeds. Actual owned-hero map remains{};
the client's ordinary default per-hero settings cache is not ownership.

Real selection: Captain America1001, default skin. Original local engine creates
one ai_fill_ opposing F2 member and selects the same hero by its supported
training behavior. No bot account/player/avatar is created by the project.

Start button -> NotifyPlayerConfirmSelectHero -> final adjustment period ->
core CombatSystem.StartLoading -> original resource loading -> local
NotifyPlayerLoadingPercent -> NotifyPlayerFinishLoading ->
CombatSystem.PlayerFinishLoading -> local StartServerGame/NotifyStartGameGo ->
CombatUI. The StartServerGame function name describes core simulation startup;
it does not create a network server in nonsync client execution.

Live practice-05 proves game_typeLOCAL=2, mapm1, match301, visual_syncfalse,
PLAYING=4 and initialized hero1001. No server ready, assignment, endpoint, token,
roster or start callback is required. battle_handoff.json records their absence.
