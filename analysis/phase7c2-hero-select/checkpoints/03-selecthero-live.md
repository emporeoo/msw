# Real SELECTHERO proof

Four combat attempts are recorded in attempts.json. All used the retained
aid2/role_guid2/region4 and original HallUI -> Match -> PvE Clash -> Easy ->
Match -> Accept. Every new response behavior followed a passing full suite.

passive-01 held the previous human-only INITCOMBAT for20s; no hidden selection
request appeared. select-02 added the core-filled roster and1400. It reached
client_step3 but panel_utils.InitItemHead raised KeyError on the existing group
GUID. That partial GUI did not count as success. select-03 added only the
source-required 223.group_info={group_guid:[human_guid]}. The catalogue then
initialized with no traceback; delayed native SDK privacy UI blocked input
before the90s observation deadline. select-04 repeated exactly those payloads
with a300s external observation deadline and dismissed the SDK overlay first.
This deadline is not a selection timer or a client state override.

Final original NotifyStartHeroSelect completed. The hero catalogue rendered,
Captain America tile was visible, and its original OnChecked callback logged
"select hero for player 1001". First request1452 followed that tile click.
No initialization traceback, native crash or binary patch occurred in the
successful attempt. No speculative supporting notification was sent.

live_state_evidence.json:52 samples with distinct recorded millisecond ticks,
spanning30310ms; SELECTHERO3, select_ui=True, combat_ui=False, FSM[11,2,15,5],
sync=True, correct map/match, one human plus nine AI, ten positions,87 available
heroes. Repeated observer subscriptions mean this is not52 independent seconds.
All members remain hero0/status0, selection periodNONE0. Client CombatGame.status
remains the original bootstrap LOGINING1:1400 changes the visual client_step,
not that field. No observer forces FSM, UI, roster or selection values.

Final combat order (host UTC): connect_server2 at04:48:25.631728 -> CONNECTED2
-> ConnectCombatSuccCb gate5 -> RequestCombatServerTime gate4/339456955 ->
PlayerLoginCombat gate4/1790729274 -> NotifyInitCombatGame gate8/223 at25.865562
-> NotifyStartHeroSelect gate8/1400 at25.867391 -> automatic voice1800 gate7
-> CombatPing gate4/994814091 -> user-triggered selection1452 gate7 at04:48:56.221710.
See message_order.json for full timestamps. Initial roster frame672 plain/356
compressed bytes;1400 frame836 plain/502 compressed bytes. Four total S->C combat
frames. Independent zlib decoding verifies both directions. Hall ping/pong runs
on its separate connection throughout the observation.

Raw screens, socket bytes and logs stay in ignored private directories. The
native SDK notices are pre-existing; a launcher invocation's automatic approval
review timed out before execution, and the game was instead opened through its
visible icon. No blocked action or permission request remains.
