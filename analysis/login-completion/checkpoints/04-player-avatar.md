# Player bootstrap audit

CONFIRMED selected installed source: 126 modules checked against actual updater
then base archive. PlayerAvatar and base/event/status modules equal original
blobs. Four player components are updater replacements and selected explicitly.
Selection and SHA256: source_evidence.json. Initializer excerpts:
private/initializers.txt. Recovered Python was never executed.

Construction: valid unique ObjectId and constructor component defaults. Wire:
existing native create_entity index 3/EntityInfo. Promotion: inherited no-arg
become_player index 1487976255 via native entity_message index 5.

Required safe initialization: svr_time numeric epoch milliseconds (original
init_time_data divides by 1000); base_comp map (direct indexed access);
hero_comp, combat_comp, rank_comp and display_comp maps (callers pass None when
absent, consumers use map operations). Empty maps use original defaults. Other
component maps are already defaulted to {} by PlayerAvatar.init_from_dict.
No hero/inventory/rank records, currencies or progression are populated.

Compatibility identity: base account='msw-development', aid=1, role_guid=1.
These are project-owned identifiers, not SDK UIN/SESSION or signed credentials.
aid must support int() in SDK success reporting. role_guid is a numeric local
data key. login_entry=950104 is the selected server number, hall_stub=0 retains
the constructor default, region=4 matches actual login. Name/level/currency use
original defaults. gs_name/host_id/login_type/reconnect code are not needed by
the immediate success path; leave their existing defaults and never fabricate
an official reconnect token.

CONFIRMED live-2: PlayerAvatar class index=1873386716, unique raw ID MSWLOGIN0001
(4d53574c4f47494e30303031). Constructor, original init_from_dict and creation
callback completed; proxy owner/stub match; received_seq=3; aid=1, region=4.
No initializer/local-data traceback or entity dispatch error. Full evidence:
private/live-2-runtime.txt and private/live-2/player_create_sent.json.

The original activity constructor scheduled RequestHallActivity when its server
proxy was not yet installed. Its 100ms retry sent GetHallActs after creation and
before the host's PlayerAvatar promotion release. This is an observed lobby data
boundary. The server sent no promotion and no lobby response. Stop applies.

UNKNOWN: requirements beyond the first hall/lobby boundary, and absent-auth.u
local bookkeeping. OnLoginSucc returns early when auth.u is absent, but its
caller continues into SDK reporting and hall_main.Start. No UID placeholder is
needed by the audited transition. Creation is proven; promotion/success remain
unverified because the task stopped at the earlier lobby request.
