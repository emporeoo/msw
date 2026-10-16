# Exact Phase 7C starting boundary

Phase 7B is complete at the captured, unanswered CombatService.PlayerLoginCombat
1790729274. Reuse the existing persisted guest, hall allocation and separate combat
gateway. Begin with a bounded active-source audit of the **first server battle
bootstrap expected after PlayerLoginCombat**, its dispatch channel and complete
minimum data contract. Do not assume a PlayerLoginCombatResult exists.

Read checkpoints/04-player-login-combat.md, player_login_combat.json,
combat_session_map.md, combat_response_catalog.json and transport_verification.json.
RequestCombatServerTime precedes login but does not block it; the automatic ping
afterward is telemetry, not proof of a battle bootstrap. Time/pong responses may be
the next small lifecycle work if the separately scoped Phase 7C needs a longer session.

Do not replay private UDID/device data from fixtures. The real client supplies it.
No login response, combat roster, AI fill, hero selection, loading or synchronization
has been implemented. Those contracts require new evidence and tests. The original
server verification generator/expiry and reconnect acceptance are still unknown;
the fresh login path does not require them.

Start with server/combat_gateway/README.md. Final suite: 148 passing, including all
120 historical tests with unchanged sources. Database, guest and packages retained.
