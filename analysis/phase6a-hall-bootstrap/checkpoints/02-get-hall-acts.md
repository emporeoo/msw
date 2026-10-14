# GetHallActs semantics

CONFIRMED active player_activity_logic.py (4358cc51 unchanged active blob):
RequestHallActivity -> CallServerMethod('GetHallActs', {}) -> native entity proxy.
C->S IGateService.entity_message=3, EntityMessage, PlayerAvatar raw MSWLOGIN0001,
inner index 1110560292, MessagePack {}. No async request ID or direct result.

CONFIRMED GetHallActivityCb is CLIENT_STUB with no declared typed args, but its
function takes hall_acts. rpcdecorator.RpcMethod.call expands parameters['_'] when
present. Therefore response is S->C entity_message=5 to the same raw entity ID,
salt-0 index for GetHallActivityCb, MessagePack {'_': [[]]}. The outer list passes
one empty list as the argument. A named hall_acts field would call the function
without arguments and is invalid. Reliable omitted defaults true.

Callback increments update_hall_acts_count then UpdateHallActs converts the empty
list to set(). With both old/new sets empty, it returns without activity content,
reward or notification side effects. Minimum valid value: empty list [].

CONFIRMED 100ms retries stop after the proxy accepts local submission, not after
the callback. The 10s timer refreshes local activity UI; day change can request
again. INFERRED callback is the intended server response to GetHallActs; original
server implementation is unavailable. UNKNOWN original server activity policy.
No activity events or rewards are fabricated.

Additional consumer confirmed: activity_show_ui.py (e981f3d2), lines 101-108,
waits up to 10s for update_hall_acts_count > 0 before deciding which existing
activity popup panels apply. Empty list callback completes this dependency.

Wire schema reuses the matched ARM64 Phase 5D EntityMessage descriptor. Persistent
zlib test covers all splits of login plus activity/pong frames. Live receipt and
original callback completion were still pending at this checkpoint. Iteration 3
subsequently proved both with one empty callback and no activity wait timeout.
