# AccountAvatar promotion in the active build

This path is matched to the installed ARM64 library SHA256
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
The inner entity method is registered and indexed by active Python, rather than
being a separate native protobuf service method.

```mermaid
flowchart TD
    A[Persistent inflate and plain RPC frame] --> B[IGateClient.entity_message index 5]
    B --> C[Native callback: reliable, id, raw, index, parameters]
    C --> D[Increment received_seq for reliable delivery]
    D --> E[ObjectId conversion and EntityManager lookup]
    E --> F[INDEX2RPC resolves become_player]
    F --> G[Empty parameters become an empty map]
    G --> H[Inherited AvatarEntity.become_player decorator]
    H --> I[AccountAvatar.on_become_player]
    I --> J[genv.account = self]
    J --> K[StartListenHallDisconnect and hall_net_status NORMAL]
    K --> L[Original AccountLogic.login]
    L --> M[Read device metadata, SDK SAUTH_JSON and region]
    M --> N{OVERSEA and region is zero?}
    N -->|Yes, observed| O[GotoLoginStage]
    O --> P[Destroy account, clear registry and disconnect gate]
    N -->|No, source prediction| Q[Send TryLoginGame, then is_doing_login = True]
```

## Native forwarding

Read-only bounded Ghidra export: [native/entity-message.txt](native/entity-message.txt).
It uses the existing AARCH64 mapped image, derived SHA256
cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c.
The mapping and relocation provenance remain in
../phase5b-connect-reply/native/mapping.json. No ARMv7 address is used here.

| ARM64 ELF VA | Evidence |
| --- | --- |
| 0x13eed80 | IGateClient::CallMethod case 5 selects virtual slot +0x58 |
| 0x13ef7b4 | IGateClient_Stub::entity_message selects method descriptor +0x118, index 5 |
| 0x13be9e4 | mb_gate_client::entity_message forwards bool,string,string,int,string to Python |
| 0x13faacc | EntityMessage::IsInitialized checks presence bit 2, required method field |
| 0x13f6094 | Md5OrIndex::IsInitialized returns true; its fields are optional |

The callback reads reliable from EntityMessage +0x38, id from +0x20,
parameters from +0x28, method from +0x30, and method.md5/index from
Md5OrIndex +0x18/+0x20. Its Boost Python helper signature independently establishes
argument order. routes is not forwarded.

## Routing and conditions

Active sources: 2a773c5f AsioUdpGateClient.py:404, 4e3a1e41 ClientEntity.py:73,
1f09877d rpcdecorator.py:24, 17c141ab RpcIndex.py:28,
70d9efcf account_avatar_class.py:26 and 6662fb62 account_reconnect_logic.py:18.
Archive selection and source hashes are in source_evidence.json. These modules
are unchanged active OBB entries. Selected bytecode is inspected as data in
bytecode_audit.json, including the region early return.

The AccountAvatar must already be in EntityManager under the same canonical
ObjectId. It must have its AsioServerProxy with owner=self and the connected gate
as stub for later login sends. A fresh registry, matching salt '0', resolved
become_player index and received_seq=1 are host proof requirements before the
single promotion. The Python dispatcher itself does not compare an expected
sequence number: reliable delivery increments the local counter first.
There is no sequence field in the protobuf or frame and no immediate ack here.

Use the raw 12-byte ID MSW5CACC0001, hex 4d5357354341434330303031. An arbitrary
other canonical ID is not an alias for this entity. The special id='channel'
route reads genv.player.id and is inappropriate before a player exists.
Missing entities are logged and skipped, after the reliable counter increment.
An unresolved index logs a decode failure and can send ShowServerRPCMethodByIndex.
A raw method name takes a different path that sends set_send_rpc_salt. The
indexed path avoids both extra requests.

Omitting parameters is supported explicitly: the gate calls method({}) when
the native bytes are empty. become_player declares CLIENT_STUB with no arguments;
RpcMethod.call validates a map then invokes the original function with self only.
No UID, SDK token, region, profile or PlayerAvatar field belongs to this RPC.

## Immediate semantics and live result

AccountAvatar.on_become_player logs its ID, assigns genv.account=self, installs
the hall disconnect callback and invokes self.login(). StartListenHallDisconnect
sets hall_net_status from NONE(0) to NORMAL(1), unregisters the existing callback
then registers ResponseOnHallDisconnected. No ONLINE transition or player login
event occurs at this point. is_doing_login becomes true only after TryLoginGame
is sent. It remained false in this experiment.

The original callback completed. At login entry, genv.account was exactly the
registered entity, both proxy relationships were true, received_seq=2 and
hall_net_status=1. This proves promotion independently of socket send success.
After reading region 0, login invoked GotoLoginStage. InitLoginStage calls
ClearLoginConnection, which destroys the account, clears genv.account/player,
disconnects and clears genv.gate_client. This removes the entity and its proxy.
The callback then returns normally, so final account absence is an observed
downstream reset, not failed promotion. See live_evidence.txt and
post_promotion_observation.json.

At connect_reply, login_step was LOGIN(3). A normal discovery refresh changed
it to WAIT(2) before creation/promotion during the host-proof delay. Promotion
entered with WAIT(2); the region restart changed it to HTTP(1). stage remained
LOGIN(0). The observer's last gate object still reports status=5/con_type=1
after the global gate is cleared; the peer EOF proves the socket was closed.
Do not interpret that retained object's numeric status as a surviving connection.
