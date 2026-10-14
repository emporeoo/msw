# Battle entry and scope boundary

practice-05: first sampled CombatUI/PLAYING at device21:36:46.085. Captain America
1001 is at[-165,1,-165]. At21:37:44.516 real joystick input moves it to
[-151.0889,1,-155.0188], followed by about[-94.1021,1,-120.2542]. Gate remains5,
visual_syncfalse, core game type2 and clock advancing.78 playing samples cover
155.517 device seconds. Original local bot and minions are visible and active.

NotifySetInputAction, NotifyUpgradeSpell and NotifyLeftAutoAttack run locally.
No movement/ability/damage/frame/snapshot replication arrives at the gateway.
Ability upgrade and attack inputs are observed; damage effects were not separately
measured. This is enough to prove basic controllability without expanding combat.

Original Settings -> Quit Game invokes local NotifyGmForceGameOver and the
client's result UI. It reports ClientCombatGameOver{'gi':...}, match301/local=true,
then LeaveCombatGame{'is_play_again':False} on Leave. These are one-way reports;
no reply is awaited. No rewards/progression/result tables were implemented.
Client returns connected HallUI, FSM[11,1,16,5], local core/visual absent and
server session null. No Phase7 network boundary was encountered on this path.

Exact next boundary is a separately scoped online battle allocation/handoff
audit. Do not reinterpret local NotifyServer function names as wire traffic or
invent a combat synchronization packet to label Phase7.
