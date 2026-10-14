# Final boundary and success assessment

CONFIRMED first lobby dataset request: GetHallActs, C->S IGateService index 3,
EntityMessage, target PlayerAvatar MSWLOGIN0001, inner salt-0 index 1110560292,
parameters=80 ({}), reliable omitted/default true. No routes or extra fields.
Selected active source 4358cc51 (player_activity_logic.py) proves constructor
InitActsLogic -> RequestHallActivity -> retry after 100ms if proxy absent.
Actual creation then retry matches live runtime behavior.

Plain frame:
1b0000000300120c4d53574c4f47494e303030311a0610c8b88ea308220180

Actual 27-byte compressed continuation of the incoming login zlib stream:
92668057983efeee9e7ed00af3c48ebec51c4a8c0d00000000ffff

Host UTC captured 2026-10-14T09:06:14.823381+00:00. Device outgoing observation
17:06:11.940 is labeled separately. Full packet: first_lobby_request.json.

This boundary arrives BEFORE PlayerAvatar promotion, not after login success.
Final pre-close state: account active/doing login; PlayerAvatar registered and
initialized; genv.player absent; player FSM [NONE,NONE,NONE,NONE]; login_step
LOGIN(3), stage LOGIN(0). No EventOnPlayerLogin, OnLoginSucc, ONLINE transition,
hall_main.Start or login UI exit was observed. No PlayerAvatar promotion sent.

The gateway deliberately closed at the boundary. Subsequent connection failure
and account cleanup are harness-induced. No server failure response was sent.

Hard stop honored: this is a lobby dataset request beyond login bootstrap.
No GetHallActs response or broad lobby implementation. Login success milestone
is INCOMPLETE, despite the early lobby boundary being confirmed. Recommended
follow-up: audit a tightly ordered proven creation/promotion pair before the
100ms activity retry, verify ONLINE/EventOnPlayerLogin/hall_main.Start and stop
with GetHallActs unanswered. Source prediction is not live success.
