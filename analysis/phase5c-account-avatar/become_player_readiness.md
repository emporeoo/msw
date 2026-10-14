# become_player readiness

Not attempted in Phase 5C. AccountAvatar creation is accepted, but promotion is
deferred under the strict no-ambiguity continuation rule.

Known wire catalog: server-to-client IGateClient.entity_message index 5,
mobile.server.EntityMessage. Optional routes=1 bytes, id=2 bytes (default empty),
required method=3 Md5OrIndex, optional parameters=4 bytes, optional reliable=5
bool (default true). Bytes/messages use wire 2; reliable uses wire 0.
Md5OrIndex.index is sint32 ZigZag. Salt-0 become_player hash is 1487976255.
Reuse the same AccountAvatar ID. The inherited ClientEntity become_player RPC
declares no arguments; the decorator accepts a decoded empty map and calls
AccountAvatar.on_become_player. No PlayerAvatar is needed. EntityMessage and
Md5OrIndex match active Python and matched ARM64 descriptors in
create_entity_schema.json. This is catalog/source evidence, not a tested
promotion packet or a new ARM64 entity_message forwarding audit.

Immediate side effects: set genv.account=self, register the hall disconnect
listener, call AccountLogic.login. That method reads normal startup/SDK globals,
device versions, account_info, GetSauthJson and UID-derived region, mutates
account_info with client metadata, and sends TryLoginGame only after its region
guard. It returns through GotoLoginStage when OVERSEA is true and region absent.
Those are downstream session prerequisites, not AccountAvatar init fields.

The diagnostic SDK path has native_login=False and empty UID, UIN and SESSION.
Runtime repeatedly reports GetLocationCodeByUid cannot get UID, before and after
creation. This task did not establish a usable SDK/region context or behavior of
GetSauthJson on promotion in that context. It did not invent authentication or
region data. The immediate login continuation is therefore not fully established.
Transport has no new encryption ambiguity: compression true, encryption false,
sessionseed None. Class salt 0 was confirmed live.

Next bounded audit: matched ARM64 entity_message forwarding, active promotion,
SDK and UID-region preconditions. Establish whether an unchanged empty-identity
promotion can be observed safely, with its expected region early-exit accounted
for. Then validate one promotion packet, recreate the accepted AccountAvatar in
a fresh connection, and send one become_player using the same compressor.
Observe genv.account, gate/FSM and any next RPC. Answer no unknown request and
fabricate no PlayerAvatar.
