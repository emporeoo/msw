# Player promotion and ordering audit

CONFIRMED selected active ClientEntity.AvatarEntity.become_player is an inherited
CLIENT_STUB with no arguments. Account promotion already validates its salt-0
inner index 1487976255 and native IGateClient.entity_message gate index 5.
Player target raw MSWLOGIN0001, ObjectId hex 4d53574c4f47494e30303031.
Exact plain promotion:
180000000500120c4d53574c4f47494e303030311a0610fedc858b0b
EntityMessage fields: id=2 bytes, method=3 required Md5OrIndex/index=2 sint32,
parameters absent (dispatch {}), reliable absent (default true), routes absent.

CONFIRMED selected active AsioUdpGateClient.create_entity increments sequence,
creates/registers entity, installs proxy, calls init and creation before return.
The following entity_message resolves that same registry entry synchronously.
Live prior task proves the minimal profile and PlayerAvatar creation at sequence 3.

CONFIRMED original activity component schedules a 100ms retry after the
constructor's no-proxy GetHallActs attempt. Prior host proof polling loses that
ordering window. This run will encode the proven creation then promotion with
one persistent compressor, concatenate wire continuations in one sendall and
require fresh post-dispatch evidence. No activity callback or timer is modified.

Source-backed expectation: reliable promotion sequence=4; Player FSM NONE ->
ONLINE invokes EventOnPlayerLogin, sets genv.player, calls OnLoginSucc and SDK
reporting, then hall_main.Start. This is not live proven until the next checkpoint.

CONFIRMED selected active GUI.GotoUi calls ClearCurrentStage, resets login_ui=None
and selects HallUI for UI_TYPE_HALL_UI. hall_main.Start calls InitHall, sets stage
HALL, then GotoUi/StartLoadUI. Observe original UI state before/after these calls.
The login panel may be retained temporarily during hall resource loading; no
claim of a fully loaded hall is implied by a UI stage switch.

49/49 tests pass before the planned live send, including all 44 prior tests.
New checks cover exact promotion, one paired send after account proof, every
compressed-pair split, unanswered GetHallActs, and full loopback CLI ordering.
Synthetic compressed examples are labeled in synthetic_pair.json; actual wire
continuations depend on the live timestamp and are recorded separately.
