# Fresh login continuation

CONFIRMED in the installed archive selection (source_evidence.json):

1. mb/components/player_combat_logic.py:286 ConnectCombatSuccCb calls
   InitCombatData, CallCombatServiceMethod('PlayerLoginCombat', {'data':...}),
   MATCH_IDLE and IN_BATTLE. No pending request callback or login result.
2. InitCombatData installs the combat proxy, creates synchronous VisualEnv at
   LOGIN=1, sets player_guid, disconnect callback and server time generator.
3. gcore/notifys/visual_notify.py:85 NotifyPlayerLogin finds the existing member,
   marks it online/login, PackCombatGame, then explicitly sends NotifyInitCombatGame
   before calling combat_system.PlayerLoginGame. The proprietary CombatService
   adapter between the RPC and this internal notify is unavailable, hence that
   adapter association is INFERRED. Ordering inside the recovered handler is explicit.
4. The fresh notification sets visual step INITCOMBAT=2, initializes mapper,
   visual unit systems and a client CombatGame by unpacking server data. It does
   not invoke the core constructor, hero selection, scene loading or frame sync.
5. PlayerLoginGame calls rebuild_system.Rebuild. LOGINING packs [False,{}], an
   empty rebuild, with no further state transition. SELECTHERO instead packs
   hero-selection data. That branch belongs to 7C-2.

No new login timeout/retry callback exists in the sender. Socket disconnect uses
the original reconnect machinery with the verification label and a different
PlayerRequestReconnectCombatData flow. Combat time refresh runs every 60 seconds;
TCP ping waits for its pong before another ping. Neither advances LOGIN.

Passive-01: real login received with only Phase 7B replies. Visual LOGIN=1,
game/map/member absent, synchronous mode true, FSM [11,2,15,5]. Observe stage
retains the combat socket for 75 seconds, leaving all post-login RPCs unanswered.
Raw logs/screens/frames are ignored under private/passive-01 and private/.
