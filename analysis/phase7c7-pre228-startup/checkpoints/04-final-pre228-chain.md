# Checkpoint 04 — final pre-228 chain

After MapInit, StartServerGame runs (bytecode-verified order):

1. `InitMapQuanshuiTrigger` — two spring trigger circles; no `sfx` key → no packet.
2. `InitMapFactionSpell` — F1 base learns 10016 `computer_map_passive`; its SpellStart
   adds buff 100161 to every F1 building (NotifyAddBuff) and starts a 2000 ms soldier
   timer. Buff + recurring timer → **deferred** (hard stop on buffs/periodic behavior).
   It is not referenced by the 228 receiver.
3. `RuleSystem.InitGameStart` — God unit 2085 (245, implemented); `send_gold_sec`
   absent; game-over timer deferred.
4. `WorldViewSoundSystemStart` — shipped `IS_USE_WORLD_VIEW_SOUND=False` → returns before
   `NotifyLoadBank`. INFERRED that the original server used the same switch.
5. `GameStart_DynamicSys` — starts the 10 s statistic coroutine; first statement is a
   yield → no packet; recurring → deferred.
6. `GamingMvpSystemStart` — reads `show_gaming_mvp`; server-only.
7. `HeroInteractSystemStart` — builds interaction managers; server-only.
8. **228 `NotifyStartGameGo` — withheld.**

Complete required client-facing pre-228 set, in order:
`409 | 591 556 ×3 | 245(4086) 245(4099) | 245(2085)`. `Pregame.start_prerequisites`
returns an empty list at the live boundary. The exact next source action is 228.
